"""Baseline B0: Lịch trình tour mẫu cố định theo số ngày (không cá nhân hoá).

Mô phỏng cách du khách tra cứu "lịch trình Ninh Bình 1 ngày / 2N1Đ / 3N2Đ" cố định
trên blog/công ty lữ hành, không xét sở thích, nhóm khách, ngân sách hay điểm chỉ định.
Dùng để so sánh định lượng với OR-Tools Full và Baseline B1 (Greedy) trong Chương 5.
"""

from __future__ import annotations

import uuid
from datetime import timedelta

from engine.baseline_greedy import _estimate_intercity_and_transport_cost, _maps_url
from engine.models import DayPlan, Itinerary, ItineraryItem, Lodging, Restaurant, TripRequest, hhmm_to_min, min_to_hhmm
from engine.repo import KnowledgeBase

STATIC_TEMPLATES: dict[int, list[list[str]]] = {
    1: [["trang-an", "hang-mua", "co-do-hoa-lu"]],
    2: [
        ["trang-an", "co-do-hoa-lu", "hang-mua"],
        ["chua-bai-dinh", "tam-coc", "chua-bich-dong"],
    ],
    3: [
        ["trang-an", "co-do-hoa-lu", "hang-mua"],
        ["chua-bai-dinh", "tam-coc", "thung-nham"],
        ["vuon-quoc-gia-cuc-phuong", "dam-van-long"],
    ],
    4: [
        ["trang-an", "co-do-hoa-lu", "hang-mua"],
        ["chua-bai-dinh", "tam-coc", "chua-bich-dong"],
        ["vuon-quoc-gia-cuc-phuong", "dam-van-long"],
        ["nha-tho-da-phat-diem", "thung-nham"],
    ],
    5: [
        ["trang-an", "co-do-hoa-lu", "hang-mua"],
        ["chua-bai-dinh", "tam-coc", "chua-bich-dong"],
        ["vuon-quoc-gia-cuc-phuong", "dam-van-long"],
        ["nha-tho-da-phat-diem", "thung-nham"],
        ["tuyet-tinh-coc-am-tien", "pho-co-hoa-lu"],
    ],
}


def _default_lodging(kb: KnowledgeBase) -> Lodging | None:
    cands = [l for l in kb.lodgings.values() if l.zone_id == "tam_coc_bich_dong"] or list(kb.lodgings.values())
    cands.sort(key=lambda x: x.price_per_night_low or 600_000)
    return cands[len(cands) // 2] if cands else None


def _default_restaurant(kb: KnowledgeBase, zone_id: str, meal_type: str) -> Restaurant | None:
    cands = [r for r in kb.restaurants.values() if r.zone_id == zone_id and meal_type in r.meal_types]
    if not cands:
        cands = [r for r in kb.restaurants.values() if meal_type in r.meal_types] or list(kb.restaurants.values())
    cands.sort(key=lambda x: x.price_per_person_min or 120_000)
    return cands[len(cands) // 2] if cands else None


def plan_static_b0(req: TripRequest, kb: KnowledgeBase) -> Itinerary:
    """Sinh lịch trình mẫu cố định B0 theo `num_days` (bỏ qua cá nhân hoá & tối ưu ngân sách)."""
    n_days = max(1, min(req.num_days or 2, 5))
    n_people = req.num_people or 2
    n_adults = req.num_adults
    template_days = STATIC_TEMPLATES[n_days]
    t_mode = "motorbike" if req.transport_mode == "motorbike" else "car"

    lodging = _default_lodging(kb) if n_days > 1 else None
    nights = max(0, n_days - 1)
    rooms = max(1, (n_people + 1) // 2)
    lodging_cost = 0
    if lodging and nights > 0:
        p_low = lodging.price_per_night_low or 500_000
        p_high = lodging.price_per_night_high or p_low
        lodging_cost = ((p_low + p_high) // 2) * rooms * nights

    days: list[DayPlan] = []
    ve_total = 0
    an_total = 0
    total_nb_km = 0.0

    for idx, poi_ids in enumerate(template_days, start=1):
        day_date = req.start_date + timedelta(days=idx - 1) if req.start_date else None
        items: list[ItineraryItem] = []
        cur_t = hhmm_to_min(req.day_start)
        end_limit = hhmm_to_min(req.day_end)
        prev_id: str | None = None

        if idx == 1 and req.origin == "ha_noi":
            ic_dur, ic_km = kb.travel("hub_ha_noi", "hub_ga_ninh_binh", t_mode)
            ic_m = max(90, round(ic_dur))
            items.append(
                ItineraryItem(
                    type="intercity",
                    start=min_to_hhmm(cur_t),
                    end=min_to_hhmm(cur_t + ic_m),
                    from_id="hub_ha_noi",
                    to_id="hub_ga_ninh_binh",
                    name="Di chuyển Hà Nội → Ninh Bình",
                    mode=t_mode,
                    distance_km=round(ic_km, 1),
                )
            )
            cur_t += ic_m
            prev_id = "hub_ga_ninh_binh"
        elif lodging:
            prev_id = f"zone_{lodging.zone_id}"

        lunch_done = False
        for pid in poi_ids:
            poi = kb.pois.get(pid)
            if poi is None:
                continue
            opt = poi.default_option()
            if not lunch_done and cur_t >= 11 * 60 + 30:
                rest = _default_restaurant(kb, poi.zone_id, "trua")
                if rest and cur_t + 60 <= end_limit:
                    p1 = rest.price_per_person_min or 120_000
                    p2 = rest.price_per_person_max or p1
                    m_cost = ((p1 + p2) // 2) * n_people
                    an_total += m_cost
                    items.append(
                        ItineraryItem(
                            type="meal",
                            start=min_to_hhmm(cur_t),
                            end=min_to_hhmm(cur_t + 60),
                            ref_id=rest.id,
                            name=f"Ăn trưa: {rest.name}",
                            cost_vnd=m_cost,
                            maps_url=_maps_url(rest.lat, rest.lon),
                        )
                    )
                    cur_t += 60
                    lunch_done = True

            if prev_id:
                dur, dist = kb.travel(prev_id, pid, t_mode)
                tr_m = max(10, round(dur) + 8)
                if cur_t + tr_m < end_limit:
                    items.append(
                        ItineraryItem(
                            type="travel",
                            start=min_to_hhmm(cur_t),
                            end=min_to_hhmm(cur_t + tr_m),
                            from_id=prev_id,
                            to_id=pid,
                            name=f"Di chuyển đến {poi.name_vi}",
                            mode=t_mode,
                            distance_km=round(dist, 2),
                        )
                    )
                    cur_t += tr_m
                    total_nb_km += dist

            visit_m = opt.duration_min
            if cur_t + visit_m > end_limit:
                break
            p_cost = sum(
                c.estimate_vnd(num_adults=n_adults, num_children=req.num_children, num_seniors=req.num_seniors)
                for c in opt.costs
                if c.mandatory
            )
            ve_total += p_cost
            lat, lon = poi.routing_coords()
            items.append(
                ItineraryItem(
                    type="poi",
                    start=min_to_hhmm(cur_t),
                    end=min_to_hhmm(cur_t + visit_m),
                    ref_id=pid,
                    option_id=opt.id,
                    name=f"{poi.name_vi} ({opt.name_vi})",
                    cost_vnd=p_cost,
                    maps_url=_maps_url(lat, lon),
                    why=["Lịch trình mẫu cố định B0"],
                    confidence=poi.meta.confidence,
                )
            )
            cur_t += visit_m
            prev_id = pid

        anchor_zone = lodging.zone_id if lodging else "tam_coc_bich_dong"
        if not lunch_done and cur_t + 60 <= end_limit:
            rest = _default_restaurant(kb, anchor_zone, "trua")
            if rest:
                m_cost = ((rest.price_per_person_min + rest.price_per_person_max) // 2) * n_people
                an_total += m_cost
                items.append(
                    ItineraryItem(
                        type="meal",
                        start=min_to_hhmm(cur_t),
                        end=min_to_hhmm(cur_t + 60),
                        ref_id=rest.id,
                        name=f"Ăn trưa: {rest.name}",
                        cost_vnd=m_cost,
                        maps_url=_maps_url(rest.lat, rest.lon),
                    )
                )
                cur_t += 60

        dinner_start = max(cur_t, 18 * 60)
        if dinner_start + 60 <= end_limit:
            rest_d = _default_restaurant(kb, anchor_zone, "toi")
            if rest_d:
                p1 = rest_d.price_per_person_min or 150_000
                p2 = rest_d.price_per_person_max or p1
                m_cost = ((p1 + p2) // 2) * n_people
                an_total += m_cost
                items.append(
                    ItineraryItem(
                        type="meal",
                        start=min_to_hhmm(dinner_start),
                        end=min_to_hhmm(dinner_start + 60),
                        ref_id=rest_d.id,
                        name=f"Ăn tối: {rest_d.name}",
                        cost_vnd=m_cost,
                        maps_url=_maps_url(rest_d.lat, rest_d.lon),
                    )
                )

        days.append(
            DayPlan(
                day_index=idx,
                date=day_date,
                items=items,
                lodging_id=lodging.id if (lodging and idx < n_days) else None,
            )
        )

    travel_total = _estimate_intercity_and_transport_cost(req, kb, total_nb_km)
    total_cost = ve_total + an_total + lodging_cost + travel_total
    return Itinerary(
        id=f"b0-{uuid.uuid4().hex[:8]}",
        status="ok",
        request=req,
        days=days,
        cost_breakdown={
            "ve_va_thuyen": ve_total,
            "an_uong": an_total,
            "luu_tru": lodging_cost,
            "di_chuyen": travel_total,
        },
        total_cost=total_cost,
        budget=req.total_budget(),
    )
