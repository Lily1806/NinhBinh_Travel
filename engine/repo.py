"""Kho dữ liệu chỉ đọc nạp từ PostgreSQL (hoặc cache trong bộ nhớ) cho engine, solver và validator."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date as Date

from engine.models import (
    CostItem,
    CostModelItem,
    Lodging,
    OpeningHours,
    Poi,
    PoiOption,
    Restaurant,
    SeasonEvent,
    Zone,
)
from etl.db import get_conn
from etl.validate_data import validate_all


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.asin(math.sqrt(a))


@dataclass
class KnowledgeBase:
    pois: dict[str, Poi]
    restaurants: dict[str, Restaurant]
    lodgings: dict[str, Lodging]
    zones: dict[str, Zone]
    cost_model: dict[str, CostModelItem]
    events: list[SeasonEvent]
    holidays: dict[Date, dict]
    climate: dict[int, dict]
    # (from_id, to_id, mode) -> (duration_min, distance_km)
    matrix: dict[tuple[str, str, str], tuple[float, float]]

    def travel(self, from_id: str, to_id: str, mode: str) -> tuple[float, float]:
        if from_id == to_id:
            return 0.0, 0.0
        m = "motorbike" if mode == "motorbike" else "car"
        hit = self.matrix.get((from_id, to_id, m))
        if hit is not None:
            return hit
        # fallback Haversine cho quán ăn / lưu trú chưa nằm trực tiếp trong bảng ma trận
        p1 = self._coords_of(from_id)
        p2 = self._coords_of(to_id)
        if p1 and p2:
            d = haversine_km(p1[0], p1[1], p2[0], p2[1]) * 1.3
            spd = 32.0 if m == "motorbike" else 38.0
            return round(d / spd * 60.0, 1), round(d, 2)
        return 15.0, 6.0

    def _coords_of(self, ref_id: str) -> tuple[float, float] | None:
        if ref_id in self.pois:
            return self.pois[ref_id].routing_coords()
        if ref_id in self.restaurants:
            r = self.restaurants[ref_id]
            return r.lat, r.lon
        if ref_id in self.lodgings:
            l = self.lodgings[ref_id]
            return l.lat, l.lon
        if ref_id.startswith("zone_") and ref_id[5:] in self.zones:
            z = self.zones[ref_id[5:]]
            return z.lat, z.lon
        if ref_id == "hub_ha_noi":
            return 21.0285, 105.8542
        if ref_id == "hub_ga_ninh_binh":
            return 20.2442, 105.9781
        if ref_id == "hub_ben_xe_ninh_binh":
            return 20.2588, 105.9756
        return None


def load_kb() -> KnowledgeBase:
    """Nạp đầy đủ POI/quán/lưu trú từ YAML đã chuẩn hoá + travel_matrix/holidays/climate từ PostgreSQL."""
    rep = validate_all()
    if rep.errors:
        raise RuntimeError(f"Dữ liệu staging có lỗi: {rep.errors[:3]}")

    matrix: dict[tuple[str, str, str], tuple[float, float]] = {}
    holidays: dict[Date, dict] = {}
    climate: dict[int, dict] = {}

    with get_conn() as conn, conn.cursor() as cur:
        for fid, tid, mode, dur, dist in cur.execute(
            "SELECT from_id, to_id, mode, duration_min, distance_km FROM travel_matrix"
        ).fetchall():
            matrix[(fid, tid, mode)] = (float(dur), float(dist))

        for d, name, kind, lvl in cur.execute(
            "SELECT date, name, kind, crowd_level FROM holiday_calendar"
        ).fetchall():
            holidays[d] = {"name": name, "kind": kind, "crowd_level": int(lvl)}

        for m, tmin, tmax, rmm, rrisk in cur.execute(
            "SELECT month, temp_min_c, temp_max_c, rain_mm, rain_risk FROM weather_climate"
        ).fetchall():
            climate[int(m)] = {
                "temp_min_c": tmin,
                "temp_max_c": tmax,
                "rain_mm": rmm,
                "rain_risk": rrisk,
            }

    return KnowledgeBase(
        pois={p.id: p for p in rep.pois},
        restaurants={r.id: r for r in rep.restaurants},
        lodgings={l.id: l for l in rep.lodgings},
        zones={z.id: z for z in rep.zones},
        cost_model={c.id: c for c in rep.cost_items},
        events=rep.events,
        holidays=holidays,
        climate=climate,
        matrix=matrix,
    )


def select_best_option(poi: Poi, max_physical: int, rain_mode: bool = False) -> PoiOption:
    """Chọn PoiOption phù hợp nhất (tôn trọng giới hạn vận động & chế độ trời mưa)."""
    candidates = list(poi.options)
    if rain_mode:
        rain_ok = [o for o in candidates if poi.effective_rain_ok(o)]
        if rain_ok:
            candidates = rain_ok
    phys_ok = [o for o in candidates if poi.effective_physical_level(o) <= max_physical]
    if phys_ok:
        # ưu tiên default nếu nằm trong nhóm phù hợp, không thì chọn mức vận động thấp nhất
        for o in phys_ok:
            if o.is_default:
                return o
        return min(phys_ok, key=lambda o: poi.effective_physical_level(o))
    return min(candidates, key=lambda o: poi.effective_physical_level(o))


def option_mandatory_cost(
    poi: Poi,
    opt: PoiOption,
    num_adults: int,
    num_children: int,
    num_seniors: int,
) -> int:
    total = 0
    for c in opt.costs:
        if c.mandatory:
            total += c.estimate_vnd(num_adults=num_adults, num_children=num_children, num_seniors=num_seniors)
    return total


def poi_is_open_on(oh: OpeningHours, d: Date) -> bool:
    if oh.always_open or oh.unknown:
        return True
    ivs, _, _ = oh.schedule_for(d)
    return len(ivs) > 0


__all__ = [
    "CostItem",
    "KnowledgeBase",
    "haversine_km",
    "load_kb",
    "option_mandatory_cost",
    "poi_is_open_on",
    "select_best_option",
]
