"""Baseline Greedy Planner (Mốc M1 & Baseline B1 cho thí nghiệm đồ án).

Thuật toán tham lam có ý thức ràng buộc:
1. Kiểm tra tiền khả thi (mâu thuẫn must_visit/avoid, điểm đóng cửa theo thứ, ngân sách tối thiểu, quỹ thời gian).
2. Chọn vùng lưu trú trọng tâm + cơ sở lưu trú phù hợp ngân sách (nếu num_days > 1).
3. Sắp xếp `must_visit` trước, sau đó chọn thêm POI gần nhất có độ phổ biến cao theo khung giờ mở cửa.
4. Gắn bữa trưa & bữa tối tại quán gần nhất thoả mở cửa, chay/dị ứng và ngân sách.
5. Nếu vượt ngân sách: giảm dần (đổi lưu trú rẻ hơn -> đổi quán rẻ hơn -> bỏ POI không bắt buộc) và chạy Validator H1–H12.
"""

from __future__ import annotations

import math
import uuid
from datetime import date as Date
from datetime import timedelta

from engine.models import (
    DayPlan,
    Itinerary,
    ItineraryItem,
    Lodging,
    Poi,
    Restaurant,
    TripRequest,
    Warning,
    hhmm_to_min,
    min_to_hhmm,
)
from engine.repo import (
    KnowledgeBase,
    haversine_km,
    option_mandatory_cost,
    poi_is_open_on,
    select_best_option,
)
from engine.validator import max_allowed_physical, validate_itinerary

BUFFER_PARKING_MIN = 8


def _maps_url(lat: float, lon: float) -> str:
    return f"https://www.google.com/maps/search/?api=1&query={lat:.6f},{lon:.6f}"


def _travel_mode(req: TripRequest) -> str:
    return "motorbike" if req.transport_mode == "motorbike" else "car"


def _estimate_intercity_and_transport_cost(req: TripRequest, kb: KnowledgeBase, total_nb_km: float) -> int:
    n = req.num_people or 1
    days = req.num_days or 1
    mode = req.transport_mode or "car"
    cost = 0

    if req.budget_includes_intercity and req.origin == "ha_noi":
        if mode == "bus_train":
            # limousine / tàu khứ hồi ~ 260k/người
            cost += n * 260_000
        elif mode == "motorbike":
            bikes = math.ceil(n / 2)
            cost += bikes * 100_000  # xăng khứ hồi HN-NB
        elif mode == "car":
            cars = math.ceil(n / 5)
            cost += cars * (380_000 + 220_000)  # xăng + 2 chiều cao tốc
        elif mode == "rental_car_driver":
            # thuê xe có tài xế HN-NB
            if n <= 4:
                cost += 1_800_000 + max(days - 1, 0) * 1_100_000
            elif n <= 7:
                cost += 2_100_000 + max(days - 1, 0) * 1_300_000
            else:
                cost += 2_600_000 + max(days - 1, 0) * 1_800_000
            return cost  # đã gồm di chuyển nội tỉnh

    # Di chuyển nội tỉnh
    if mode == "motorbike":
        bikes = math.ceil(n / 2)
        cost += bikes * days * 35_000
    elif mode == "car":
        cars = math.ceil(n / 5)
        cost += cars * max(int(total_nb_km * 2_200), days * 80_000)
    elif mode == "bus_train":
        # thuê xe máy nội tỉnh (nhóm <=2) hoặc taxi/Grab nội tỉnh
        if req.group_type in ("mot_minh", "cap_doi") and (req.num_children == 0 and req.num_seniors == 0):
            bikes = math.ceil(n / 2)
            cost += bikes * days * 130_000
        else:
            cars = math.ceil(n / 4)
            cost += cars * max(int(total_nb_km * 14_000), days * 250_000)
    elif mode == "rental_car_driver":
        rate = 1_100_000 if n <= 4 else (1_300_000 if n <= 7 else 1_800_000)
        cost += days * rate
    return cost


def _pick_lodging(
    req: TripRequest,
    kb: KnowledgeBase,
    anchor_lat: float,
    anchor_lon: float,
    max_per_night_total: int | None = None,
) -> tuple[Lodging, int]:
    n = req.num_people or 1
    candidates = list(kb.lodgings.values())
    if req.lodging_pref != "any":
        pref = [l for l in candidates if l.type == req.lodging_pref]
        if pref:
            candidates = pref

    def nightly_cost(l: Lodging) -> int:
        cap = max(l.max_guests or 2, 2)
        rooms = math.ceil(n / 2) if cap <= 2 else math.ceil(n / min(cap, 4))
        base = l.price_per_night_low or 450_000
        return rooms * base

    if max_per_night_total is not None:
        affordable = [l for l in candidates if nightly_cost(l) <= max_per_night_total]
        if affordable:
            candidates = affordable
        else:
            # mở rộng ra mọi loại lưu trú rẻ nhất
            all_aff = [l for l in kb.lodgings.values() if nightly_cost(l) <= max_per_night_total]
            if all_aff:
                candidates = all_aff

    best = min(
        candidates,
        key=lambda l: (
            haversine_km(anchor_lat, anchor_lon, l.lat, l.lon) * 0.6
            + (nightly_cost(l) / 500_000.0) * 0.4
        ),
    )
    return best, nightly_cost(best)


def _pick_restaurant(
    req: TripRequest,
    kb: KnowledgeBase,
    meal_slot: str,  # "trua" | "toi"
    near_lat: float,
    near_lon: float,
    d: Date,
    meal_start_min: int,
    max_per_person: int | None = None,
    used_ids: set[str] | None = None,
) -> Restaurant:
    used = used_ids or set()
    cands = []
    for r in kb.restaurants.values():
        if meal_slot not in r.meal_types:
            continue
        if req.vegetarian and not (r.vegetarian_friendly or "chay" in r.cuisine_tags):
            continue
        if any(alg in r.cuisine_tags for alg in req.allergies):
            continue
        if not r.open_hours.always_open and not r.open_hours.unknown:
            ivs, _, site_close = r.open_hours.schedule_for(d)
            if not ivs or not any(a <= meal_start_min <= b for a, b in ivs):
                continue
            if site_close is not None and meal_start_min + 50 > site_close + 15:
                continue
        cands.append(r)

    if not cands:
        # fallback: mọi quán thoả chay/dị ứng đang mở
        for r in kb.restaurants.values():
            if req.vegetarian and not (r.vegetarian_friendly or "chay" in r.cuisine_tags):
                continue
            if any(alg in r.cuisine_tags for alg in req.allergies):
                continue
            cands.append(r)

    if max_per_person is not None:
        cheap = [r for r in cands if (r.price_per_person_min or 80_000) <= max_per_person]
        if cheap:
            cands = cheap

    def score_r(r: Restaurant) -> float:
        dist = haversine_km(near_lat, near_lon, r.lat, r.lon)
        price = (r.price_per_person_min or 90_000) / 100_000.0
        repeat_pen = 5.0 if r.id in used else 0.0
        specialty_bonus = -1.5 if ("am_thuc" in req.interests and "de_nui" in r.cuisine_tags and not req.vegetarian) else 0.0
        return dist + 0.5 * price + repeat_pen + specialty_bonus

    return min(cands, key=score_r)


def _prefeasibility_check(req: TripRequest, kb: KnowledgeBase) -> tuple[list[str], list[str]]:
    reasons: list[str] = []
    suggestions: list[str] = []
    days = req.num_days or 1
    base_date = req.start_date or Date(2027, 3, 20)
    trip_dates = [base_date + timedelta(days=i) for i in range(days)]
    max_phys = max_allowed_physical(req)

    # 1. Mâu thuẫn must_visit và avoid
    overlap = set(req.must_visit) & set(req.avoid)
    if overlap:
        reasons.append(f"Mâu thuẫn yêu cầu: địa điểm {sorted(overlap)} vừa nằm trong bắt buộc vừa nằm trong danh sách tránh.")
        suggestions.append(f"Bỏ {sorted(overlap)} khỏi một trong hai danh sách must_visit hoặc avoid.")

    # 2. Kiểm tra từng must_visit tồn tại, mở cửa ít nhất 1 ngày trong chuyến, và tổng thời lượng / chi phí
    min_ticket_cost = 0
    total_must_dur = 0
    for pid in req.must_visit:
        if pid not in kb.pois:
            reasons.append(f"Địa điểm '{pid}' không có trong cơ sở dữ liệu Ninh Bình.")
            suggestions.append("Chọn địa điểm từ danh sách điểm tham quan Ninh Bình hiện có.")
            continue
        poi = kb.pois[pid]
        if not any(poi_is_open_on(poi.open_hours, d) for d in trip_dates):
            reasons.append(f"'{poi.name_vi}' đóng cửa trong toàn bộ các ngày chuyến đi ({', '.join(str(d) for d in trip_dates)}).")
            suggestions.append(f"Đổi ngày khởi hành sang ngày '{poi.name_vi}' mở cửa hoặc bỏ điểm này.")
        opt = select_best_option(poi, max_phys)
        if poi.effective_physical_level(opt) > max_phys:
            reasons.append(f"'{poi.name_vi}' yêu cầu mức vận động tối thiểu {poi.effective_physical_level(opt)} > giới hạn {max_phys}.")
            suggestions.append(f"Tăng mức vận động (activity_level) lên ≥ {poi.effective_physical_level(opt)} hoặc thay bằng điểm nhẹ nhàng hơn.")
        min_ticket_cost += option_mandatory_cost(poi, opt, req.num_adults, req.num_children, req.num_seniors)
        total_must_dur += opt.duration_min

    # 3. Kiểm tra tổng thời lượng must_visit so với quỹ thời gian khả dụng
    avail_day_min = hhmm_to_min(req.day_end) - hhmm_to_min(req.day_start)
    # mỗi ngày cần ~120p ăn + di chuyển; ngày 1 đi từ HN mất thêm ~110p
    usable_min = days * max(avail_day_min - 150, 240) - (110 if req.origin == "ha_noi" else 0)
    if total_must_dur > usable_min:
        reasons.append(
            f"Tổng thời lượng các điểm bắt buộc ({total_must_dur} phút) vượt quá quỹ thời gian tham quan khả dụng trong {days} ngày (~{usable_min} phút)."
        )
        suggestions.append(f"Tăng số ngày lên ít nhất {math.ceil((total_must_dur + 110) / max(avail_day_min - 180, 300))} ngày hoặc giảm bớt số điểm must_visit.")

    # 4. Kiểm tra sàn chi phí tối thiểu (vé + ăn tối thiểu + lưu trú tối thiểu + vận chuyển tối thiểu)
    budget = req.total_budget()
    if budget is not None:
        n = req.num_people or 1
        min_meals = n * days * 90_000  # tối thiểu ~45k x 2 bữa/ngày
        min_lodging = (days - 1) * math.ceil(n / 4) * 200_000 if days > 1 else 0
        min_transport = _estimate_intercity_and_transport_cost(req, kb, total_nb_km=20.0)
        floor_cost = min_ticket_cost + min_meals + min_lodging + min_transport
        if floor_cost > budget:
            shortfall = floor_cost - budget
            reasons.append(
                f"Ngân sách ({budget:,} đ) thấp hơn chi phí tối thiểu ước tính ({floor_cost:,} đ: vé {min_ticket_cost:,} đ, di chuyển {min_transport:,} đ, ăn {min_meals:,} đ, ở {min_lodging:,} đ)."
            )
            suggestions.append(f"Tăng ngân sách thêm tối thiểu {shortfall:,} đ (lên ~{floor_cost:,} đ), đổi phương tiện tiết kiệm hơn hoặc bớt điểm có vé cao.")

    return reasons, suggestions


def plan_greedy(req: TripRequest, kb: KnowledgeBase) -> Itinerary:
    """Sinh lịch trình bằng thuật toán tham lam (Baseline B1), tự động hạ bậc chi phí nếu vượt ngân sách và chạy Validator."""
    it_id = f"it-{uuid.uuid4().hex[:8]}"
    reasons, suggestions = _prefeasibility_check(req, kb)
    if reasons:
        return Itinerary(
            id=it_id,
            status="infeasible",
            request=req,
            budget=req.total_budget(),
            infeasible_reasons=reasons,
            suggestions=suggestions,
        )

    days = req.num_days or 1
    n = req.num_people or 1
    budget = req.total_budget()
    base_date = req.start_date or Date(2027, 3, 20)
    t_mode = _travel_mode(req)
    max_phys = max_allowed_physical(req)

    # Thử tối đa 4 mức thắt chặt ngân sách (bình thường -> hạ ăn/ở -> cắt POI phụ)
    repair_log: list[str] = []
    configs = [
        {"max_opt_pois_per_day": 3 if req.pace == "day" else (1 if req.pace == "thong_tha" else 2), "meal_cap": None, "lodg_cap": None, "tag": "chuẩn"},
        {"max_opt_pois_per_day": 2, "meal_cap": 110_000, "lodg_cap": 600_000 * math.ceil(n / 2), "tag": "giảm mức ăn & lưu trú"},
        {"max_opt_pois_per_day": 1, "meal_cap": 80_000, "lodg_cap": 350_000 * math.ceil(n / 2), "tag": "chọn quán/nhà nghỉ tiết kiệm & giảm POI phụ"},
        {"max_opt_pois_per_day": 0, "meal_cap": 65_000, "lodg_cap": 250_000 * math.ceil(n / 2), "tag": "chỉ giữ các điểm must_visit với chi phí tối thiểu"},
    ]

    last_it: Itinerary | None = None
    for cfg in configs:
        it = _build_greedy_attempt(
            it_id=it_id,
            req=req,
            kb=kb,
            days=days,
            base_date=base_date,
            t_mode=t_mode,
            max_phys=max_phys,
            max_opt_per_day=cfg["max_opt_pois_per_day"],
            meal_cap=cfg["meal_cap"],
            lodg_cap=cfg["lodg_cap"],
            repair_log=list(repair_log),
        )
        res = validate_itinerary(it, kb)
        if res.ok:
            return it
        last_it = it
        # nếu lỗi là vượt ngân sách (H4), thử vòng thắt chặt tiếp theo
        if any(code == "H4" for code, _ in res.violations):
            repair_log.append(f"Vượt ngân sách ({it.total_cost:,} > {budget:,} đ): thử {cfg['tag']}.")
            continue
        # nếu vẫn lỗi thời gian / đóng cửa -> báo infeasible thay vì trả lịch sai
        break

    # Nếu mọi vòng đều vượt ngân sách hoặc không nhét đủ must_visit hợp lệ
    val_errs = validate_itinerary(last_it, kb).violations if last_it else []
    min_needed = last_it.total_cost if last_it else 0
    inf_reasons = [msg for _, msg in val_errs] or ["Không xếp được lịch trình thoả mãn toàn bộ ràng buộc cứng."]
    inf_sugg = []
    if budget is not None and min_needed > budget:
        inf_sugg.append(f"Tăng ngân sách lên tối thiểu {min_needed:,} đ (hiện thiếu {min_needed - budget:,} đ) hoặc giảm số điểm có vé cao.")
    else:
        inf_sugg.append("Giảm số điểm must_visit hoặc kéo dài thêm 1 ngày để đủ thời gian di chuyển và tham quan.")
    return Itinerary(
        id=it_id,
        status="infeasible",
        request=req,
        budget=budget,
        infeasible_reasons=inf_reasons,
        suggestions=inf_sugg,
        repair_log=repair_log,
    )


def _build_greedy_attempt(
    it_id: str,
    req: TripRequest,
    kb: KnowledgeBase,
    days: int,
    base_date: Date,
    t_mode: str,
    max_phys: int,
    max_opt_per_day: int,
    meal_cap: int | None,
    lodg_cap: int | None,
    repair_log: list[str],
) -> Itinerary:
    n = req.num_people or 1
    day_start = hhmm_to_min(req.day_start)
    day_end = hhmm_to_min(req.day_end)
    warnings: list[Warning] = []

    # Chọn tâm vùng lưu trú dựa trên trọng tâm must_visit (hoặc Tam Cốc mặc định)
    if req.must_visit:
        lats = [kb.pois[p].lat for p in req.must_visit if p in kb.pois]
        lons = [kb.pois[p].lon for p in req.must_visit if p in kb.pois]
        anchor_lat = sum(lats) / len(lats)
        anchor_lon = sum(lons) / len(lons)
    else:
        anchor_lat, anchor_lon = 20.228, 105.930

    lodging: Lodging | None = None
    lodging_nightly = 0
    if days > 1:
        lodging, lodging_nightly = _pick_lodging(req, kb, anchor_lat, anchor_lon, max_per_night_total=lodg_cap)

    # Cảnh báo mùa vụ / lễ
    for i in range(days):
        d = base_date + timedelta(days=i)
        if d in kb.holidays:
            warnings.append(
                Warning(
                    code="HOLIDAY_CROWD",
                    severity="warning",
                    message=f"Ngày {d} rơi vào dịp {kb.holidays[d]['name']}: điểm tham quan rất đông và giá phòng có thể tăng.",
                )
            )
    clim = kb.climate.get(base_date.month)
    if clim and clim.get("rain_risk") == "high":
        warnings.append(
            Warning(
                code="RAIN_SEASON",
                severity="info",
                message=f"Tháng {base_date.month} là mùa mưa tại Ninh Bình (trung bình {clim['rain_mm']:.0f} mm); nên mang áo mưa và dự phòng phương án trong nhà.",
            )
        )

    # Chia must_visit trước (nhóm có ngày đóng cửa cụ thể được xếp vào ngày mở cửa)
    unassigned_must = [pid for pid in req.must_visit if pid in kb.pois]
    used_pois: set[str] = set()
    used_rests: set[str] = set()
    day_plans: list[DayPlan] = []
    ticket_total = 0
    meal_total = 0
    total_nb_km = 0.0

    # Pool ứng viên phụ (sắp theo độ phổ biến + wish_visit)
    optional_pool = [
        p for p in kb.pois.values()
        if p.id not in req.avoid
        and p.id not in req.must_visit
        and p.parent_id is None
        and p.effective_physical_level(select_best_option(p, max_phys)) <= max_phys
    ]
    optional_pool.sort(key=lambda p: (-(10 if p.id in req.wish_visit else 0), -p.popularity, p.id))

    for day_idx in range(1, days + 1):
        d = base_date + timedelta(days=day_idx - 1)
        items: list[ItineraryItem] = []

        # Thời gian & vị trí xuất phát trong ngày
        if day_idx == 1 and req.origin == "ha_noi":
            # Đi từ Hà Nội
            hub_start = "hub_ha_noi"
            first_target = unassigned_must[0] if unassigned_must else (lodging.id if lodging else "trang-an")
            dur_hn, km_hn = kb.travel(hub_start, first_target if first_target in kb.pois else "trang-an", t_mode)
            dur_hn = min(max(dur_hn, 85.0), 150.0)
            arr_t = day_start + round(dur_hn)
            items.append(
                ItineraryItem(
                    type="intercity",
                    start=min_to_hhmm(day_start),
                    end=min_to_hhmm(arr_t),
                    from_id="hub_ha_noi",
                    to_id=first_target,
                    mode=t_mode,
                    distance_km=km_hn,
                    name="Di chuyển Hà Nội → Ninh Bình",
                )
            )
            cur_t = arr_t
            cur_loc = "zone_trang_an_hoa_lu"
        else:
            cur_t = day_start
            cur_loc = lodging.id if lodging else "zone_tam_coc_bich_dong"

        # Ngày cuối về Hà Nội sớm hơn một chút (dành ~110p nếu muốn)
        eff_day_end = day_end - (120 if (day_idx == days and req.origin == "ha_noi") else 0)
        eff_day_end = max(eff_day_end, 16 * 60 + 30)

        lunch_done = False
        dinner_done = False
        opt_added = 0

        # Chọn tập điểm mục tiêu cho ngày này: lấy các must_visit còn lại mở cửa ngày này (chia đều theo số ngày còn lại)
        days_left = days - day_idx + 1
        must_for_today = [pid for pid in unassigned_must if poi_is_open_on(kb.pois[pid].open_hours, d)]
        quota_must = math.ceil(len(must_for_today) / days_left) if must_for_today else 0
        # Ưu tiên xếp các điểm bị đóng cửa ở ngày sau vào ngày hôm nay
        must_for_today.sort(
            key=lambda pid: (
                sum(1 for k in range(day_idx, days) if poi_is_open_on(kb.pois[pid].open_hours, base_date + timedelta(days=k))),
                kb.travel(cur_loc, pid, t_mode)[0],
            )
        )
        day_must_queue = must_for_today[: max(quota_must, 1)] if must_for_today else []
        # Nếu là ngày cuối, cố xếp hết tất cả must còn lại
        if day_idx == days:
            day_must_queue = list(must_for_today)

        def try_insert_meal(
            slot: str, anchor_id: str, now_t: int, day_d: Date = d, day_items: list[ItineraryItem] = items
        ) -> tuple[int, str, bool]:
            nonlocal meal_total, total_nb_km
            coords = kb._coords_of(anchor_id) or (anchor_lat, anchor_lon)
            rest = _pick_restaurant(req, kb, slot, coords[0], coords[1], day_d, now_t, max_per_person=meal_cap, used_ids=used_rests)
            tr_min, tr_km = kb.travel(anchor_id, rest.id, t_mode)
            tr_min_i = max(round(tr_min), 5)
            if tr_min_i > req.max_leg_min:
                return now_t, anchor_id, False
            if tr_min_i > 0:
                day_items.append(
                    ItineraryItem(
                        type="travel",
                        start=min_to_hhmm(now_t),
                        end=min_to_hhmm(now_t + tr_min_i),
                        from_id=anchor_id,
                        to_id=rest.id,
                        mode=t_mode,
                        distance_km=tr_km,
                        name=f"Di chuyển đến {rest.name}",
                        maps_url=_maps_url(rest.lat, rest.lon),
                    )
                )
                total_nb_km += tr_km
                now_t += tr_min_i
            m_dur = 55
            m_price_pp = rest.price_per_person_min or 90_000
            m_cost = m_price_pp * n
            meal_total += m_cost
            used_rests.add(rest.id)
            day_items.append(
                ItineraryItem(
                    type="meal",
                    start=min_to_hhmm(now_t),
                    end=min_to_hhmm(now_t + m_dur),
                    ref_id=rest.id,
                    name=f"Ăn {'trưa' if slot == 'trua' else 'tối'} tại {rest.name}",
                    cost_vnd=m_cost,
                    maps_url=_maps_url(rest.lat, rest.lon),
                    confidence=rest.meta.confidence,
                    why=[f"Gần chặng hiện tại ({tr_km:.1f} km)", f"Khoảng giá {m_price_pp:,} đ/người"],
                )
            )
            return now_t + m_dur, rest.id, True

        def try_visit_poi(
            poi: Poi,
            now_t: int,
            loc_id: str,
            day_d: Date = d,
            day_end_limit: int = eff_day_end,
            day_items: list[ItineraryItem] = items,
        ) -> tuple[int, str, bool]:
            nonlocal ticket_total, total_nb_km
            if poi.id in used_pois:
                return now_t, loc_id, False
            opt = select_best_option(poi, max_phys)
            if poi.effective_physical_level(opt) > max_phys:
                return now_t, loc_id, False

            tr_min, tr_km = kb.travel(loc_id, poi.id, t_mode)
            tr_min_i = 0 if loc_id == poi.id else max(round(tr_min), 5)
            if tr_min_i > req.max_leg_min:
                return now_t, loc_id, False

            arrive = now_t + tr_min_i
            if not poi.open_hours.always_open and not poi.open_hours.unknown:
                ivs, entry_close, site_close = poi.open_hours.schedule_for(day_d)
                if not ivs:
                    return now_t, loc_id, False
                fitted_start: int | None = None
                for a, b in ivs:
                    st = max(arrive, a)
                    if st <= b:
                        fitted_start = st
                        break
                if fitted_start is None:
                    return now_t, loc_id, False
                season = poi.open_hours.season_for_month(day_d.month)
                ls = opt.effective_latest_start_min(season.name if season else None)
                if entry_close is not None and fitted_start > entry_close:
                    return now_t, loc_id, False
                if ls is not None and fitted_start > ls:
                    return now_t, loc_id, False
                end_t = fitted_start + opt.duration_min
                if site_close is not None and end_t > site_close:
                    return now_t, loc_id, False
                if end_t > day_end_limit:
                    return now_t, loc_id, False
                arrive = fitted_start
            else:
                end_t = arrive + opt.duration_min
                if end_t > day_end_limit:
                    return now_t, loc_id, False

            if tr_min_i > 0 and now_t < arrive:
                t_travel_start = max(now_t, arrive - tr_min_i)
                day_items.append(
                    ItineraryItem(
                        type="travel",
                        start=min_to_hhmm(t_travel_start),
                        end=min_to_hhmm(arrive),
                        from_id=loc_id,
                        to_id=poi.id,
                        mode=t_mode,
                        distance_km=tr_km,
                        name=f"Di chuyển đến {poi.name_vi}",
                        maps_url=_maps_url(*poi.routing_coords()),
                    )
                )
                total_nb_km += tr_km

            p_cost = option_mandatory_cost(poi, opt, req.num_adults, req.num_children, req.num_seniors)
            ticket_total += p_cost
            used_pois.add(poi.id)
            if poi.id in unassigned_must:
                unassigned_must.remove(poi.id)

            why = []
            if poi.id in req.must_visit:
                why.append("Địa điểm bắt buộc bạn đã chọn")
            else:
                why.append(f"Điểm nổi bật cùng tuyến (độ phổ biến {poi.popularity}/5)")
            if opt.id != poi.default_option().id:
                why.append(f"Chọn phương án '{opt.name_vi}' phù hợp mức vận động của đoàn")

            day_items.append(
                ItineraryItem(
                    type="poi",
                    start=min_to_hhmm(arrive),
                    end=min_to_hhmm(end_t),
                    ref_id=poi.id,
                    option_id=opt.id,
                    name=poi.name_vi,
                    cost_vnd=p_cost,
                    maps_url=_maps_url(*poi.routing_coords()),
                    why=why,
                    confidence=poi.meta.confidence,
                )
            )
            return end_t + BUFFER_PARKING_MIN, poi.id, True

        # Vòng lặp xếp lịch trong ngày
        for _step in range(10):
            # Chèn bữa trưa vào khoảng 11:30–13:15
            if not lunch_done and cur_t >= 11 * 60 + 15:
                cur_t, cur_loc, lunch_done = try_insert_meal("trua", cur_loc, cur_t)
                continue

            # Chèn bữa tối nếu đã qua 17:45 và ngày còn hoạt động sau 18:00
            if not dinner_done and cur_t >= 17 * 60 + 40 and cur_t + 65 <= eff_day_end:
                cur_t, cur_loc, dinner_done = try_insert_meal("toi", cur_loc, cur_t)
                continue

            # Ưu tiên xếp must_visit của hôm nay
            placed = False
            for pid in list(day_must_queue):
                if pid in used_pois:
                    day_must_queue.remove(pid)
                    continue
                poi = kb.pois[pid]
                # Nếu điểm dài (vd >150p) và gần giờ trưa (sau 10:30), chèn ăn trưa trước nếu chưa ăn
                opt = select_best_option(poi, max_phys)
                if not lunch_done and cur_t >= 10 * 60 + 30 and cur_t + opt.duration_min > 13 * 60 + 45:
                    cur_t, cur_loc, lunch_done = try_insert_meal("trua", cur_loc, max(cur_t, 11 * 60 + 15))
                new_t, new_loc, ok = try_visit_poi(poi, cur_t, cur_loc)
                if ok:
                    cur_t, cur_loc = new_t, new_loc
                    day_must_queue.remove(pid)
                    placed = True
                    break
            if placed:
                continue

            # Thêm điểm phụ gần nhất nếu chưa đủ số lượng
            if opt_added < max_opt_per_day:
                # ưu tiên điểm gần vị trí hiện tại + nổi tiếng
                rem = [p for p in optional_pool if p.id not in used_pois and poi_is_open_on(p.open_hours, d)]
                rem.sort(key=lambda p: (kb.travel(cur_loc, p.id, t_mode)[0] - p.popularity * 4.0))
                for p in rem[:12]:
                    opt = select_best_option(p, max_phys)
                    if not lunch_done and cur_t >= 10 * 60 + 45 and cur_t + opt.duration_min > 13 * 60 + 45:
                        continue
                    new_t, new_loc, ok = try_visit_poi(p, cur_t, cur_loc)
                    if ok:
                        cur_t, cur_loc = new_t, new_loc
                        opt_added += 1
                        placed = True
                        break
                if placed:
                    continue

            # Bảo đảm có bữa trưa trước khi kết thúc ngày
            if not lunch_done and cur_t <= 14 * 60:
                cur_t, cur_loc, lunch_done = try_insert_meal("trua", cur_loc, max(cur_t, 11 * 60 + 30))
                continue

            # Bảo đảm có bữa tối nếu qua 17:15 và không phải ngày về sớm
            if not dinner_done and day_idx < days and cur_t + 65 <= eff_day_end:
                cur_t, cur_loc, dinner_done = try_insert_meal("toi", cur_loc, max(cur_t, 18 * 60))
                continue
            break

        # Nếu là ngày cuối và xuất phát từ Hà Nội, thêm chặng về Hà Nội
        if day_idx == days and req.origin == "ha_noi":
            dur_back, km_back = kb.travel(cur_loc if cur_loc in kb.pois else "trang-an", "hub_ha_noi", t_mode)
            dur_back = min(max(dur_back, 85.0), 150.0)
            items.append(
                ItineraryItem(
                    type="intercity",
                    start=min_to_hhmm(cur_t),
                    end=min_to_hhmm(min(cur_t + round(dur_back), 23 * 60 + 30)),
                    from_id=cur_loc,
                    to_id="hub_ha_noi",
                    mode=t_mode,
                    distance_km=km_back,
                    name="Di chuyển Ninh Bình → Hà Nội",
                )
            )

        day_plans.append(
            DayPlan(
                day_index=day_idx,
                date=d,
                items=items,
                lodging_id=lodging.id if (lodging and day_idx < days) else None,
            )
        )

    lodging_total = lodging_nightly * max(days - 1, 0)
    transport_total = _estimate_intercity_and_transport_cost(req, kb, total_nb_km=total_nb_km)
    total_cost = ticket_total + meal_total + lodging_total + transport_total

    return Itinerary(
        id=it_id,
        status="ok",
        request=req,
        days=day_plans,
        cost_breakdown={
            "ve_va_thuyen": ticket_total,
            "an_uong": meal_total,
            "luu_tru": lodging_total,
            "di_chuyen": transport_total,
        },
        total_cost=total_cost,
        budget=req.total_budget(),
        warnings=warnings,
        repair_log=repair_log,
        data_version="v1-m1",
    )
