"""FastAPI backend cho hệ thống AI cá nhân hoá hành trình du lịch Ninh Bình.

Endpoints:
- GET  /health
- GET  /zones
- GET  /poi           (lọc theo zone_id, category, rain_ok, q)
- GET  /poi/{poi_id}
- POST /parse         (câu tự do -> TripRequest + followup_questions)
- POST /plan          (TripRequest -> Itinerary JSON + narrative + guard_ok + route geometries)
- POST /replan        (itinerary_id + ReplanRequest -> Itinerary mới + narrative)
- POST /chat          (hỏi đáp có nguồn trên DB & ngữ cảnh lịch trình)
"""

from __future__ import annotations

import json
import uuid
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from engine.models import Itinerary, TripRequest
from engine.replan import ReplanRequest, replan_itinerary
from engine.repo import KnowledgeBase, load_kb
from engine.scoring import load_scoring_config
from engine.solver import plan_trip
from engine.validator import validate_itinerary
from etl.db import get_conn
from llm.narrate import narrate_itinerary
from llm.parse import parse_trip_request
from llm.rag import answer_question

_KB: KnowledgeBase | None = None
_ITINERARY_STORE: dict[str, Itinerary] = {}


def get_kb() -> KnowledgeBase:
    global _KB
    if _KB is None:
        _KB = load_kb()
    return _KB


@asynccontextmanager
async def lifespan(_app: FastAPI):
    get_kb()
    yield


app = FastAPI(
    title="Ninh Binh AI Trip Planner API",
    version="0.2.0",
    description="API cá nhân hoá hành trình du lịch Ninh Bình (OR-Tools TOPTW + Knowledge Base + LLM Guard).",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ParseBody(BaseModel):
    text: str


class PlanBody(BaseModel):
    request: TripRequest
    rain_mode: bool = False


class ReplanBody(BaseModel):
    itinerary_id: str
    change: ReplanRequest


class ChatBody(BaseModel):
    question: str
    itinerary_id: str | None = None


def _log_request_anon(req: TripRequest, it: Itinerary) -> None:
    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO request_log (id, trip_request, itinerary) VALUES (%s, %s::jsonb, %s::jsonb)",
                (
                    str(uuid.uuid4()),
                    json.dumps(req.model_dump(mode="json"), ensure_ascii=False),
                    json.dumps(it.model_dump(mode="json"), ensure_ascii=False),
                ),
            )
            conn.commit()
    except (OSError, ValueError) as exc:
        print(f"Warn: request_log failed: {exc}")


def _build_markers(it: Itinerary, kb: KnowledgeBase) -> dict[str, dict[str, Any]]:
    markers: dict[str, dict[str, Any]] = {}
    for d in it.days:
        if d.lodging_id and d.lodging_id in kb.lodgings:
            l = kb.lodgings[d.lodging_id]
            markers[l.id] = {
                "type": "lodging",
                "name": l.name,
                "lat": l.lat,
                "lon": l.lon,
                "lodging_type": l.type,
                "price_min": l.price_per_night_low,
                "price_max": l.price_per_night_high,
                "address": l.address,
            }
        for item in d.items:
            if item.type == "poi" and item.ref_id in kb.pois:
                p = kb.pois[item.ref_id]
                lat, lon = p.routing_coords()
                markers[p.id] = {
                    "type": "poi",
                    "name": p.name_vi,
                    "lat": lat,
                    "lon": lon,
                    "category": p.category,
                    "zone_id": p.zone_id,
                    "rain_ok": p.rain_ok,
                    "physical_level": p.physical_level,
                    "needs_review": p.meta.needs_review,
                }
            elif item.type == "meal" and item.ref_id in kb.restaurants:
                r = kb.restaurants[item.ref_id]
                markers[r.id] = {
                    "type": "meal",
                    "name": r.name,
                    "lat": r.lat,
                    "lon": r.lon,
                    "address": r.address,
                    "price_min": r.price_per_person_min,
                    "price_max": r.price_per_person_max,
                }
    return markers


def _attach_route_geometries(it: Itinerary, kb: KnowledgeBase) -> dict[str, list[list[float]]]:
    """Lấy polyline tuyến đường từ `travel_matrix` cho bản đồ frontend."""
    pairs: set[tuple[str, str]] = set()
    for d in it.days:
        for item in d.items:
            if item.type in ("travel", "intercity") and item.from_id and item.to_id:
                pairs.add((item.from_id, item.to_id))
    if not pairs:
        return {}
    geoms: dict[str, list[list[float]]] = {}
    pref_mode = "motorbike" if it.request.transport_mode == "motorbike" else "car"
    try:
        with get_conn() as conn, conn.cursor() as cur:
            for a, b in pairs:
                row = cur.execute(
                    "SELECT route_geometry FROM travel_matrix WHERE from_id=%s AND to_id=%s AND mode=%s",
                    (a, b, pref_mode),
                ).fetchone()
                if not (row and row[0]) and pref_mode != "car":
                    row = cur.execute(
                        "SELECT route_geometry FROM travel_matrix WHERE from_id=%s AND to_id=%s AND mode='car'",
                        (a, b),
                    ).fetchone()
                if row and row[0]:
                    geoms[f"{a}->{b}"] = row[0]
    except (OSError, ValueError) as exc:
        print(f"Warn: geometry lookup failed: {exc}")
    return geoms


@app.get("/health")
def health() -> dict[str, Any]:
    kb = get_kb()
    return {
        "status": "ok",
        "pois": len(kb.pois),
        "restaurants": len(kb.restaurants),
        "lodgings": len(kb.lodgings),
        "zones": len(kb.zones),
    }


@app.get("/zones")
def list_zones() -> list[dict[str, Any]]:
    kb = get_kb()
    return [z.model_dump(mode="json") for z in kb.zones.values()]


@app.get("/poi")
def list_pois(
    zone_id: str | None = None,
    category: str | None = None,
    rain_ok: bool | None = None,
    q: str | None = Query(default=None, description="Tìm kiếm theo tên"),
) -> list[dict[str, Any]]:
    kb = get_kb()
    out = []
    ql = q.lower().strip() if q else None
    for p in sorted(kb.pois.values(), key=lambda x: (-x.popularity, x.name_vi)):
        if zone_id and p.zone_id != zone_id:
            continue
        if category and p.category != category:
            continue
        if rain_ok is not None and p.rain_ok != rain_ok:
            continue
        if ql and ql not in p.name_vi.lower() and not any(ql in a.lower() for a in p.aliases):
            continue
        opt = p.default_option()
        adult_cost = sum(c.estimate_vnd(num_adults=1) for c in opt.costs if c.mandatory)
        out.append(
            {
                "id": p.id,
                "name_vi": p.name_vi,
                "zone_id": p.zone_id,
                "category": p.category,
                "tags": p.tags,
                "lat": p.lat,
                "lon": p.lon,
                "popularity": p.popularity,
                "physical_level": p.physical_level,
                "rain_ok": p.rain_ok,
                "default_duration_min": opt.duration_min,
                "default_cost_adult_vnd": adult_cost,
                "confidence": p.meta.confidence,
                "needs_review": p.meta.needs_review,
            }
        )
    return out


@app.get("/poi/{poi_id}")
def get_poi(poi_id: str) -> dict[str, Any]:
    kb = get_kb()
    if poi_id not in kb.pois:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy POI '{poi_id}'")
    return kb.pois[poi_id].model_dump(mode="json")


@app.post("/parse")
def parse_endpoint(body: ParseBody) -> dict[str, Any]:
    kb = get_kb()
    res = parse_trip_request(body.text, kb)
    return {
        "trip_request": res.request.model_dump(mode="json"),
        "missing_fields": res.request.missing_fields,
        "unmatched_places": res.request.unmatched_places,
        "followup_questions": res.followup_questions,
        "engine": res.engine,
    }


@app.post("/plan")
def plan_endpoint(body: PlanBody) -> dict[str, Any]:
    kb = get_kb()
    req = body.request
    cfg = load_scoring_config(rain_mode=body.rain_mode)
    it = plan_trip(req, kb, scoring_cfg=cfg)
    val = validate_itinerary(it, kb)
    if not val.ok:
        raise HTTPException(
            status_code=500,
            detail={"message": "Lịch trình không qua validator ràng buộc cứng", "violations": val.violations},
        )
    narrative, guard, nar_engine = narrate_itinerary(it, kb)
    _ITINERARY_STORE[it.id] = it
    _log_request_anon(req, it)

    return {
        "itinerary": it.model_dump(mode="json"),
        "narrative": narrative,
        "guard_ok": guard.ok,
        "narrative_engine": nar_engine,
        "markers": _build_markers(it, kb),
        "route_geometries": _attach_route_geometries(it, kb),
    }


@app.post("/replan")
def replan_endpoint(body: ReplanBody) -> dict[str, Any]:
    kb = get_kb()
    prev = _ITINERARY_STORE.get(body.itinerary_id)
    if prev is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy itinerary_id '{body.itinerary_id}'")
    updated = replan_itinerary(prev, body.change, kb)
    val = validate_itinerary(updated, kb)
    if not val.ok:
        raise HTTPException(status_code=500, detail={"violations": val.violations})
    narrative, guard, nar_engine = narrate_itinerary(updated, kb)
    _ITINERARY_STORE[updated.id] = updated
    return {
        "itinerary": updated.model_dump(mode="json"),
        "narrative": narrative,
        "guard_ok": guard.ok,
        "narrative_engine": nar_engine,
        "markers": _build_markers(updated, kb),
        "route_geometries": _attach_route_geometries(updated, kb),
    }


@app.post("/chat")
def chat_endpoint(body: ChatBody) -> dict[str, Any]:
    kb = get_kb()
    it = _ITINERARY_STORE.get(body.itinerary_id) if body.itinerary_id else None
    ans = answer_question(body.question, kb, itinerary=it)
    return {
        "answer": ans.answer,
        "sources": ans.sources,
        "matched_ids": ans.matched_ids,
    }
