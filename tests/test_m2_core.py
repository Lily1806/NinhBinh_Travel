"""Kiểm thử lõi M2: OR-Tools TOPTW, Replan, Parser 100 câu, Narrator Guard, RAG và FastAPI."""

from __future__ import annotations

from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from api.main import app
from engine.models import TripRequest
from engine.replan import ReplanRequest, replan_itinerary
from engine.repo import load_kb
from engine.solver import plan_trip
from engine.validator import validate_itinerary
from llm.guard import check_narrative_grounding
from llm.narrate import narrate_itinerary
from llm.parse import parse_trip_request

ROOT = Path(__file__).resolve().parent.parent
client = TestClient(app)


def test_parse_accuracy_above_90_percent_on_100_utterances() -> None:
    kb = load_kb()
    utts = yaml.safe_load((ROOT / "eval" / "parse_testset" / "utterances.yaml").read_text(encoding="utf-8"))["items"]
    assert len(utts) == 100
    exact = 0
    for u in utts:
        got = parse_trip_request(u["text"], kb).request.model_dump()
        ok = True
        for k, exp_v in u["expected"].items():
            gv = got.get(k)
            if isinstance(exp_v, list):
                if set(exp_v) != set(gv or []):
                    ok = False
            elif exp_v != gv:
                ok = False
        if ok:
            exact += 1
    assert exact >= 90, f"Parser accuracy {exact}/100 < 90%"


def test_ortools_solver_and_replan_actions() -> None:
    kb = load_kb()
    req = TripRequest(
        budget_vnd=4_000_000,
        budget_scope="total",
        num_days=2,
        num_people=2,
        must_visit=["trang-an", "hang-mua"],
        transport_mode="motorbike",
        group_type="cap_doi",
        interests=["thien_nhien", "chup_anh"],
        activity_level=4,
    )
    it = plan_trip(req, kb)
    assert it.status == "ok"
    assert validate_itinerary(it, kb).ok
    assert len(it.alternatives) > 0

    # Narrator + Guard 0% bịa đặt
    text, guard, _ = narrate_itinerary(it, kb)
    assert guard.ok, f"Guard failed: {guard.issues}"
    # Thử bơm giá bịa vào văn bản -> Guard phải bắt được
    fake_guard = check_narrative_grounding(text + "\nVé đặc biệt 999.000 đ lúc 23:45.", it, kb)
    assert not fake_guard.ok

    # Replan: trời mưa -> không còn Hang Múa (rain_ok=False)
    rain_it = replan_itinerary(it, ReplanRequest(action="rain_mode"), kb)
    assert rain_it.status == "ok"
    assert validate_itinerary(rain_it, kb).ok
    rain_pois = [x.ref_id for d in rain_it.days for x in d.items if x.type == "poi"]
    assert "hang-mua" not in rain_pois

    # Replan: đổi điểm
    swap_it = replan_itinerary(it, ReplanRequest(action="swap_poi", target_poi_id="hang-mua"), kb)
    assert swap_it.status == "ok"
    assert validate_itinerary(swap_it, kb).ok
    swap_pois = [x.ref_id for d in swap_it.days for x in d.items if x.type == "poi"]
    assert "hang-mua" not in swap_pois


def test_fastapi_endpoints_end_to_end() -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["pois"] >= 40

    r_list = client.get("/poi", params={"zone_id": "tam_coc_bich_dong"})
    assert r_list.status_code == 200
    assert any(p["id"] == "tam-coc" for p in r_list.json())

    r_poi = client.get("/poi/trang-an")
    assert r_poi.status_code == 200
    assert r_poi.json()["id"] == "trang-an"
    assert client.get("/poi/khong-ton-tai").status_code == 404

    r_miss_parse = client.post("/parse", json={"text": "Gợi ý lịch Tràng An 2 ngày"})
    assert r_miss_parse.status_code == 200
    assert "budget_vnd" in r_miss_parse.json()["missing_fields"]
    assert 1 <= len(r_miss_parse.json()["followup_questions"]) <= 2

    r_parse = client.post("/parse", json={"text": "2 người đi Ninh Bình 2N1Đ ngân sách 3 củ, thích Tràng An và Hang Múa."})
    assert r_parse.status_code == 200
    tr = r_parse.json()["trip_request"]
    assert tr["budget_vnd"] == 3_000_000
    assert tr["num_days"] == 2
    assert tr["num_people"] == 2

    r_plan = client.post("/plan", json={"request": tr, "rain_mode": False})
    assert r_plan.status_code == 200
    body = r_plan.json()
    assert body["itinerary"]["status"] == "ok"
    assert body["guard_ok"] is True
    assert len(body["markers"]) >= 2

    it_id = body["itinerary"]["id"]
    r_replan = client.post("/replan", json={"itinerary_id": it_id, "change": {"action": "rain_mode"}})
    assert r_replan.status_code == 200
    assert r_replan.json()["guard_ok"] is True

    r_chat = client.post("/chat", json={"question": "Giá vé và giờ mở cửa Tràng An?", "itinerary_id": it_id})
    assert r_chat.status_code == 200
    assert "trang-an" in r_chat.json()["matched_ids"]
    assert "300,000" in r_chat.json()["answer"] or "300.000" in r_chat.json()["answer"]
    assert len(r_chat.json()["sources"]) >= 1

    r_miss = client.post("/chat", json={"question": "Giá vé cáp treo Fansipan là bao nhiêu?"})
    assert r_miss.status_code == 200
    assert "chưa có dữ liệu" in r_miss.json()["answer"].lower()
