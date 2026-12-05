"""Google OR-Tools TOPTW Multi-day Solver cho bài toán cá nhân hoá hành trình Ninh Bình.

Mô hình hoá:
- Mỗi ngày = 1 vehicle (xe) với khung giờ xuất phát/kết thúc riêng (tính chặng Hà Nội ngày đầu & cuối).
- Mỗi POI = 1 node tuỳ chọn (`AddDisjunction` với penalty tỉ lệ điểm cá nhân hoá từ `engine/scoring.py`;
  `must_visit` có penalty rất lớn để luôn được ưu tiên tuyệt đối).
- Ràng buộc cứng trong solver: giờ mở cửa, `latest_start`, ngày đóng cửa theo thứ (`VehicleVar.RemoveValue`),
  khung nghỉ trưa (`SetBreakIntervalsOfVehicle`), giới hạn số điểm/ngày theo `pace`, không vượt `max_leg_min`.
- Hàm mục tiêu kết hợp: tối đa hoá tổng điểm cá nhân hoá − thời gian di chuyển − phạt đổi vùng xa − phạt lặp thể loại/thuyền.
- Chọn vùng lưu trú tối ưu (thử 2–3 vùng ứng viên), gắn quán ăn & lưu trú thực tế, sinh phương án mưa/thay thế,
  chạy vòng sửa ngân sách và bắt buộc qua Validator H1–H12 (fallback sang `plan_greedy` nếu solver không tìm ra nghiệm).
"""

from __future__ import annotations

import math
import uuid
from datetime import date as Date
from datetime import timedelta

from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from engine.baseline_greedy import (
    BUFFER_PARKING_MIN,
    _estimate_intercity_and_transport_cost,
    _maps_url,
    _pick_lodging,
    _pick_restaurant,
    _prefeasibility_check,
    _travel_mode,
    plan_greedy,
)
from engine.models import (
    Alternative,
    DayPlan,
    Itinerary,
    ItineraryItem,
    Lodging,
    Poi,
    TripRequest,
    Warning,
    hhmm_to_min,
    min_to_hhmm,
)
from engine.repo import (
    KnowledgeBase,
    option_mandatory_cost,
    poi_is_open_on,
    select_best_option,
)
from engine.scoring import PoiScore, ScoringConfig, load_scoring_config, score_all_pois
from engine.validator import max_allowed_physical, validate_itinerary


def _candidate_hubs(req: TripRequest, kb: KnowledgeBase, scores: dict[str, PoiScore]) -> list[str]:
    """Chọn 2 vùng lưu trú ứng viên tốt nhất dựa trên vị trí must_visit & sở thích."""
    hub_zones = [z for z in kb.zones.values() if z.is_lodging_hub]
    if not hub_zones:
        return ["tam_coc_bich_dong"]
    if (req.num_days or 1) == 1:
        return ["trang_an_hoa_lu"]

    # Tính trọng số từng vùng theo must_visit (x5) và top-8 điểm cao nhất
    z_weight: dict[str, float] = {z.id: 0.0 for z in hub_zones}
    for pid in req.must_visit:
        if pid in kb.pois and kb.pois[pid].zone_id in z_weight:
            z_weight[kb.pois[pid].zone_id] += 5.0
    top_scored = sorted(scores.values(), key=lambda s: -s.score)[:10]
    for sc in top_scored:
        zid = kb.pois[sc.poi_id].zone_id
        if zid in z_weight:
            z_weight[zid] += sc.score
    # Ưu tiên nhẹ Tam Cốc và TP Ninh Bình vì nguồn lưu trú & ăn tối phong phú
    if "tam_coc_bich_dong" in z_weight:
        z_weight["tam_coc_bich_dong"] += 0.6
    if "tp_ninh_binh" in z_weight:
        z_weight["tp_ninh_binh"] += 0.4

    ranked = sorted(z_weight.keys(), key=lambda zid: -z_weight[zid])
    return ranked[:2]


def _queue_wait(poi: Poi, d: Date, kb: KnowledgeBase) -> int:
    if not poi.queue_wait_min:
        return 0
    if d in kb.holidays:
        return min(poi.queue_wait_min.holiday, 30)
    if d.weekday() >= 5:
        return min(poi.queue_wait_min.weekend, 20)
    return min(poi.queue_wait_min.weekday, 10)


def _solve_ortools_sequence(
    req: TripRequest,
    kb: KnowledgeBase,
    scores: dict[str, PoiScore],
    candidates: list[Poi],
    hub_zone_id: str,
    base_date: Date,
    t_mode: str,
    max_phys: int,
    rain_mode: bool,
    time_limit_ms: int = 1200,
) -> list[list[str]] | None:
    """Giải bài toán TOPTW nhiều ngày bằng OR-Tools, trả về danh sách `poi_id` theo từng ngày."""
    days = req.num_days or 1
    if not candidates:
        return [[] for _ in range(days)]

    hub_node_ref = f"zone_{hub_zone_id}"
    # Node 0 = depot (hub lưu trú), Node 1..N = candidates
    node_refs = [hub_node_ref] + [p.id for p in candidates]
    n_nodes = len(node_refs)
    day_start = hhmm_to_min(req.day_start)
    day_end = hhmm_to_min(req.day_end)

    # Tính thời gian phục vụ & ma trận travel (phút nguyên)
    opts = {p.id: select_best_option(p, max_phys, rain_mode=rain_mode) for p in candidates}
    service_min = [0] + [opts[p.id].duration_min + BUFFER_PARKING_MIN for p in candidates]

    travel_min_mat: list[list[int]] = [[0] * n_nodes for _ in range(n_nodes)]
    for i in range(n_nodes):
        for j in range(n_nodes):
            if i == j:
                continue
            dur, _ = kb.travel(node_refs[i], node_refs[j], t_mode)
            travel_min_mat[i][j] = max(round(dur), 4)

    manager = pywrapcp.RoutingIndexManager(n_nodes, days, 0)
    routing = pywrapcp.RoutingModel(manager)

    # 1. Arc cost = thời gian di chuyển + phạt chuyển vùng + phạt lặp thể loại / lặp đi thuyền
    def arc_cost_cb(from_index: int, to_index: int) -> int:
        u = manager.IndexToNode(from_index)
        v = manager.IndexToNode(to_index)
        if u == v:
            return 0
        t_min = travel_min_mat[u][v]
        # Cấm chặng nội tỉnh quá max_leg_min
        if u != 0 and v != 0 and t_min > req.max_leg_min:
            return 10_000_000
        cost = t_min * 220
        if u != 0 and v != 0:
            pu, pv = candidates[u - 1], candidates[v - 1]
            if pu.zone_id != pv.zone_id:
                cost += 4_500
            if pu.category == pv.category:
                cost += 4_000
            if "thuyen" in pu.tags and "thuyen" in pv.tags:
                cost += 12_000
        return cost

    cost_cb_idx = routing.RegisterTransitCallback(arc_cost_cb)
    routing.SetArcCostEvaluatorOfAllVehicles(cost_cb_idx)

    # 2. Time dimension (bao gồm service time + travel time)
    def time_cb(from_index: int, to_index: int) -> int:
        u = manager.IndexToNode(from_index)
        v = manager.IndexToNode(to_index)
        return service_min[u] + travel_min_mat[u][v]

    time_cb_idx = routing.RegisterTransitCallback(time_cb)
    routing.AddDimension(
        time_cb_idx,
        180,          # slack tối đa (chờ mở cửa / nghỉ trưa)
        24 * 60,      # max cumul
        False,        # không bắt đầu từ 0 (dùng phút thực trong ngày)
        "Time",
    )
    time_dim = routing.GetDimensionOrDie("Time")

    # Khung giờ xuất phát / kết thúc theo từng ngày (tính thời gian đi từ Hà Nội ngày 1 & về ngày cuối)
    hn_dur = 115 if t_mode == "car" else 135
    for v_idx in range(days):
        start_idx = routing.Start(v_idx)
        end_idx = routing.End(v_idx)
        s_lo = day_start + (hn_dur if (v_idx == 0 and req.origin == "ha_noi") else 0)
        e_hi = day_end - (hn_dur if (v_idx == days - 1 and req.origin == "ha_noi") else 0)
        e_hi = max(e_hi, 16 * 60 + 30)
        time_dim.CumulVar(start_idx).SetRange(s_lo, min(s_lo + 45, e_hi))
        time_dim.CumulVar(end_idx).SetRange(s_lo, e_hi)

        # Khung nghỉ ăn trưa ngay trong OR-Tools để không có điểm nào vắt ngang qua giờ trưa
        lunch_break = routing.solver().FixedDurationIntervalVar(
            11 * 60 + 15,
            13 * 60 + 15,
            60,
            False,
            f"lunch_day_{v_idx}",
        )
        node_visit_transit = [0] * routing.Size()
        for n_i in range(n_nodes):
            idx = manager.NodeToIndex(n_i)
            if idx >= 0:
                node_visit_transit[idx] = service_min[n_i]
        time_dim.SetBreakIntervalsOfVehicle([lunch_break], v_idx, node_visit_transit)

    # 3. Time window + ngày mở cửa cho từng POI node + Disjunction penalty theo điểm cá nhân hoá
    must_set = set(req.must_visit)
    for n_i, poi in enumerate(candidates, start=1):
        idx = manager.NodeToIndex(n_i)
        opt = opts[poi.id]

        # Xác định ngày nào POI mở cửa; cấm các vehicle (ngày) đóng cửa
        open_starts: list[int] = []
        open_latest: list[int] = []
        for v_idx in range(days):
            d = base_date + timedelta(days=v_idx)
            if not poi_is_open_on(poi.open_hours, d):
                routing.VehicleVar(idx).RemoveValue(v_idx)
                continue
            if poi.open_hours.always_open or poi.open_hours.unknown:
                open_starts.append(day_start)
                open_latest.append(day_end - opt.duration_min)
            else:
                ivs, entry_close, site_close = poi.open_hours.schedule_for(d)
                o_start = min(a for a, _ in ivs)
                season = poi.open_hours.season_for_month(d.month)
                ls = opt.effective_latest_start_min(season.name if season else None)
                hi = min(x for x in (entry_close, ls, (site_close - opt.duration_min if site_close else None)) if x is not None)
                open_starts.append(o_start)
                open_latest.append(hi)

        if not open_starts:
            # Đóng cửa mọi ngày -> không cho ghé
            routing.AddDisjunction([idx], 0)
            continue

        lo = max(min(open_starts), day_start)
        hi = min(max(open_latest), day_end - opt.duration_min)
        if lo > hi:
            routing.AddDisjunction([idx], 0)
            continue
        time_dim.CumulVar(idx).SetRange(lo, hi)

        # Disjunction penalty: must_visit cực lớn, điểm khác tỉ lệ thuận với PoiScore
        if poi.id in must_set:
            penalty = 5_000_000
        else:
            sc = scores[poi.id].score
            penalty = max(10_000, round(sc * 120_000))
        routing.AddDisjunction([idx], penalty)

    # 4. Giới hạn số POI mỗi ngày theo nhịp độ (pace) để lịch không bị nhồi
    max_per_day = 2 if req.pace == "thong_tha" else (4 if req.pace == "day" else 3)
    # Nếu must_visit nhiều hơn max_per_day * days thì tự nới lên vừa đủ
    if len(req.must_visit) > max_per_day * days:
        max_per_day = math.ceil(len(req.must_visit) / days) + 1

    def count_cb(from_index: int) -> int:
        return 0 if manager.IndexToNode(from_index) == 0 else 1

    count_cb_idx = routing.RegisterUnaryTransitCallback(count_cb)
    routing.AddDimension(count_cb_idx, 0, max_per_day, True, "Count")

    # 5. Giải bằng PATH_CHEAPEST_ARC + Guided Local Search
    search_params = pywrapcp.DefaultRoutingSearchParameters()
    search_params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    search_params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    search_params.time_limit.FromMilliseconds(time_limit_ms)

    solution = routing.SolveWithParameters(search_params)
    if solution is None:
        return None

    day_routes: list[list[str]] = []
    for v_idx in range(days):
        seq: list[str] = []
        idx = routing.Start(v_idx)
        while not routing.IsEnd(idx):
            node = manager.IndexToNode(idx)
            if node != 0:
                seq.append(candidates[node - 1].id)
            idx = solution.Value(routing.NextVar(idx))
        day_routes.append(seq)
    return day_routes


def _build_alternatives(
    visited_ids: set[str],
    req: TripRequest,
    kb: KnowledgeBase,
    scores: dict[str, PoiScore],
    max_phys: int,
) -> list[Alternative]:
    alts: list[Alternative] = []
    unvisited = [
        p for p in kb.pois.values()
        if p.id not in visited_ids
        and p.id not in req.avoid
        and p.parent_id is None
        and p.effective_physical_level(select_best_option(p, max_phys)) <= max_phys
    ]
    # 1. Phương án trời mưa (cho các điểm ngoài trời rain_ok=False trong lịch)
    rain_pool = sorted(
        [p for p in unvisited if p.rain_ok or p.indoor_outdoor == "indoor"],
        key=lambda p: -scores[p.id].score,
    )
    for pid in sorted(visited_ids):
        poi = kb.pois[pid]
        opt = select_best_option(poi, max_phys)
        if not poi.effective_rain_ok(opt) and rain_pool:
            # ưu tiên điểm rain_ok cùng vùng hoặc gần nhất
            near_rain = sorted(
                rain_pool,
                key=lambda r: (0 if r.zone_id == poi.zone_id else 1, -scores[r.id].score),
            )[:3]
            alts.append(
                Alternative(
                    kind="rain",
                    for_ref_id=pid,
                    candidates=[r.id for r in near_rain],
                    note=f"Thay thế '{poi.name_vi}' khi trời mưa bằng điểm có mái che / trong nhà gần nhất.",
                )
            )

        # 2. Phương án đổi điểm cùng vùng
        near_swap = sorted(
            [u for u in unvisited if u.zone_id == poi.zone_id or u.category == poi.category],
            key=lambda u: (0 if u.zone_id == poi.zone_id else 1, -scores[u.id].score),
        )[:3]
        if near_swap:
            alts.append(
                Alternative(
                    kind="swap",
                    for_ref_id=pid,
                    candidates=[u.id for u in near_swap],
                    note=f"Gợi ý đổi thay cho '{poi.name_vi}' nếu muốn trải nghiệm khác.",
                )
            )
    return alts


def _materialize_itinerary(
    it_id: str,
    req: TripRequest,
    kb: KnowledgeBase,
    scores: dict[str, PoiScore],
    day_poi_seqs: list[list[str]],
    hub_zone_id: str,
    base_date: Date,
    t_mode: str,
    max_phys: int,
    rain_mode: bool,
    meal_cap: int | None,
    lodg_cap: int | None,
    repair_log: list[str],
) -> Itinerary:
    days = req.num_days or 1
    n = req.num_people or 1
    day_start = hhmm_to_min(req.day_start)
    day_end = hhmm_to_min(req.day_end)
    warnings: list[Warning] = []

    hub_z = kb.zones[hub_zone_id]
    lodging: Lodging | None = None
    lodging_nightly = 0
    if days > 1:
        lodging, lodging_nightly = _pick_lodging(req, kb, hub_z.lat, hub_z.lon, max_per_night_total=lodg_cap)

    # Cảnh báo ngày lễ / mùa mưa / mức tin cậy thấp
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
                message=f"Tháng {base_date.month} là mùa mưa (trung bình {clim['rain_mm']:.0f} mm); lịch trình đã đính kèm phương án thay thế khi mưa.",
            )
        )

    day_plans: list[DayPlan] = []
    used_rests: set[str] = set()
    visited_pois: set[str] = set()
    ticket_total = 0
    meal_total = 0
    total_nb_km = 0.0

    for day_idx, poi_seq in enumerate(day_poi_seqs, start=1):
        d = base_date + timedelta(days=day_idx - 1)
        items: list[ItineraryItem] = []

        if day_idx == 1 and req.origin == "ha_noi":
            first_ref = poi_seq[0] if poi_seq else (lodging.id if lodging else "trang-an")
            dur_hn, km_hn = kb.travel("hub_ha_noi", first_ref if first_ref in kb.pois else "trang-an", t_mode)
            dur_hn = min(max(dur_hn, 85.0), 150.0)
            arr_t = day_start + round(dur_hn)
            items.append(
                ItineraryItem(
                    type="intercity",
                    start=min_to_hhmm(day_start),
                    end=min_to_hhmm(arr_t),
                    from_id="hub_ha_noi",
                    to_id=first_ref,
                    mode=t_mode,
                    distance_km=km_hn,
                    name="Di chuyển Hà Nội → Ninh Bình",
                )
            )
            cur_t = arr_t
            cur_loc = f"zone_{hub_zone_id}"
        else:
            cur_t = day_start
            cur_loc = lodging.id if lodging else f"zone_{hub_zone_id}"

        eff_day_end = day_end - (120 if (day_idx == days and req.origin == "ha_noi") else 0)
        eff_day_end = max(eff_day_end, 16 * 60 + 30)

        lunch_done = False
        dinner_done = False

        def insert_meal(slot: str, now_t: int, loc_id: str, day_d: Date = d, day_items: list[ItineraryItem] = items) -> tuple[int, str, bool]:
            nonlocal meal_total, total_nb_km
            coords = kb._coords_of(loc_id) or (hub_z.lat, hub_z.lon)
            rest = _pick_restaurant(req, kb, slot, coords[0], coords[1], day_d, now_t, max_per_person=meal_cap, used_ids=used_rests)
            tr_min, tr_km = kb.travel(loc_id, rest.id, t_mode)
            tr_i = max(round(tr_min), 5)
            if tr_i > req.max_leg_min:
                return now_t, loc_id, False
            day_items.append(
                ItineraryItem(
                    type="travel",
                    start=min_to_hhmm(now_t),
                    end=min_to_hhmm(now_t + tr_i),
                    from_id=loc_id,
                    to_id=rest.id,
                    mode=t_mode,
                    distance_km=tr_km,
                    name=f"Di chuyển đến {rest.name}",
                    maps_url=_maps_url(rest.lat, rest.lon),
                )
            )
            total_nb_km += tr_km
            now_t += tr_i
            m_dur = 55
            m_pp = rest.price_per_person_min or 90_000
            m_cost = m_pp * n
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
                    why=[f"Gần lộ trình ({tr_km:.1f} km)", f"Khoảng giá ~{m_pp:,} đ/người"],
                )
            )
            return now_t + m_dur, rest.id, True

        for pid in poi_seq:
            poi = kb.pois[pid]
            opt = select_best_option(poi, max_phys, rain_mode=rain_mode)

            # Chèn ăn trưa trước nếu đã đến giờ trưa hoặc điểm này kéo dài xuyên qua trưa
            if not lunch_done and (cur_t >= 11 * 60 + 15 or (cur_t >= 10 * 60 + 20 and cur_t + opt.duration_min > 13 * 60 + 45)):
                cur_t, cur_loc, lunch_done = insert_meal("trua", max(cur_t, 11 * 60 + 15), cur_loc)

            # Chèn ăn tối trước nếu điểm là hoạt động buổi tối (vd Phố cổ Hoa Lư) và đã qua 17:30
            if not dinner_done and cur_t >= 17 * 60 + 30 and cur_t + 65 + opt.duration_min <= eff_day_end:
                cur_t, cur_loc, dinner_done = insert_meal("toi", max(cur_t, 17 * 60 + 45), cur_loc)

            tr_min, tr_km = kb.travel(cur_loc, poi.id, t_mode)
            tr_i = 0 if cur_loc == poi.id else max(round(tr_min), 5)
            if tr_i > req.max_leg_min:
                continue
            arrive = cur_t + tr_i
            if not poi.open_hours.always_open and not poi.open_hours.unknown:
                ivs, entry_close, site_close = poi.open_hours.schedule_for(d)
                if not ivs:
                    continue
                fitted = next((max(arrive, a) for a, b in ivs if max(arrive, a) <= b), None)
                if fitted is None:
                    continue
                season = poi.open_hours.season_for_month(d.month)
                ls = opt.effective_latest_start_min(season.name if season else None)
                if entry_close is not None and fitted > entry_close:
                    continue
                if ls is not None and fitted > ls:
                    continue
                end_t = fitted + opt.duration_min
                if site_close is not None and end_t > site_close:
                    continue
                if end_t > eff_day_end:
                    continue
                arrive = fitted
            else:
                end_t = arrive + opt.duration_min
                if end_t > eff_day_end:
                    continue

            if tr_i > 0 and cur_t < arrive:
                items.append(
                    ItineraryItem(
                        type="travel",
                        start=min_to_hhmm(max(cur_t, arrive - tr_i)),
                        end=min_to_hhmm(arrive),
                        from_id=cur_loc,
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
            visited_pois.add(poi.id)

            if poi.meta.confidence == "low" or poi.field_confidence.get("costs") == "low":
                warnings.append(
                    Warning(
                        code="VERIFY_PRICE",
                        severity="info",
                        ref_id=poi.id,
                        message=f"Giá vé/giờ của '{poi.name_vi}' cần kiểm tra lại trước khi đi (độ tin cậy thấp).",
                    )
                )

            items.append(
                ItineraryItem(
                    type="poi",
                    start=min_to_hhmm(arrive),
                    end=min_to_hhmm(end_t),
                    ref_id=poi.id,
                    option_id=opt.id,
                    name=poi.name_vi,
                    cost_vnd=p_cost,
                    maps_url=_maps_url(*poi.routing_coords()),
                    why=scores[poi.id].reasons,
                    notes=poi.tips[:1],
                    confidence=poi.meta.confidence,
                )
            )
            cur_t = end_t + BUFFER_PARKING_MIN
            cur_loc = poi.id

        # Bảo đảm có bữa trưa và bữa tối hợp lệ
        if not lunch_done:
            cur_t, cur_loc, lunch_done = insert_meal("trua", max(cur_t, 11 * 60 + 30), cur_loc)
        if not dinner_done and day_idx < days and cur_t + 65 <= eff_day_end:
            cur_t, cur_loc, dinner_done = insert_meal("toi", max(cur_t, 18 * 60), cur_loc)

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

    # Cảnh báo sát ngân sách (>90%)
    budget = req.total_budget()
    if budget and total_cost > budget * 0.90 and total_cost <= budget:
        warnings.append(
            Warning(
                code="BUDGET_TIGHT",
                severity="warning",
                message=f"Tổng chi phí ({total_cost:,} đ) đạt {total_cost / budget * 100:.0f}% ngân sách; nên dự phòng thêm 5–10% phát sinh.",
            )
        )

    alternatives = _build_alternatives(visited_pois, req, kb, scores, max_phys)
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
        budget=budget,
        warnings=warnings,
        alternatives=alternatives,
        repair_log=repair_log,
        data_version="v2-ortools",
    )


def plan_trip(
    req: TripRequest,
    kb: KnowledgeBase,
    scoring_cfg: ScoringConfig | None = None,
    time_limit_ms: int = 1000,
) -> Itinerary:
    """Bộ lập lịch trình chính bằng Google OR-Tools TOPTW + vòng sửa ngân sách + Validator H1–H12."""
    cfg = scoring_cfg or load_scoring_config()
    it_id = f"it-{uuid.uuid4().hex[:8]}"

    # 1. Kiểm tra tiền khả thi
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
    base_date = req.start_date or Date(2027, 3, 20)
    t_mode = _travel_mode(req)
    max_phys = max_allowed_physical(req)
    trip_dates = [base_date + timedelta(days=i) for i in range(days)]

    # 2. Chấm điểm cá nhân hoá mọi POI
    scores = score_all_pois(req, kb, cfg)

    # 3. Lọc ứng viên đưa vào OR-Tools (tất cả must_visit + top-22 điểm hợp lệ cao nhất)
    eligible: list[Poi] = []
    for pid, poi in kb.pois.items():
        if pid in req.avoid:
            continue
        if not any(poi_is_open_on(poi.open_hours, d) for d in trip_dates):
            continue
        opt = select_best_option(poi, max_phys, rain_mode=cfg.rain_mode)
        if poi.effective_physical_level(opt) > max_phys:
            continue
        if cfg.rain_mode and pid not in req.must_visit and not (poi.effective_rain_ok(opt) or poi.indoor_outdoor == "indoor"):
            continue
        if poi.parent_id is not None and pid not in req.must_visit and pid not in req.wish_visit:
            continue
        eligible.append(poi)

    must_pois = [p for p in eligible if p.id in req.must_visit]
    other_pois = sorted([p for p in eligible if p.id not in req.must_visit], key=lambda p: -scores[p.id].score)
    candidates = must_pois + other_pois[:22]

    # 4. Thử các vùng lưu trú ứng viên, chọn phương án tổng điểm cao nhất
    hubs = _candidate_hubs(req, kb, scores)
    best_valid: tuple[float, Itinerary] | None = None
    repair_tiers = [
        (None, None, "chuẩn"),
        (110_000, 600_000 * math.ceil(n / 2), "hạ mức quán ăn & lưu trú"),
        (75_000, 350_000 * math.ceil(n / 2), "chọn quán ăn & nhà nghỉ tiết kiệm"),
    ]

    for hub_id in hubs:
        seqs = _solve_ortools_sequence(
            req, kb, scores, candidates, hub_id, base_date, t_mode, max_phys, cfg.rain_mode, time_limit_ms=time_limit_ms
        )
        if seqs is None:
            continue

        repair_log: list[str] = []
        # Vòng sửa ngân sách: hạ quán/lưu trú -> cắt dần POI phụ điểm thấp nhất
        cur_seqs = [list(s) for s in seqs]
        for meal_cap, lodg_cap, label in repair_tiers:
            it = _materialize_itinerary(
                it_id, req, kb, scores, cur_seqs, hub_id, base_date, t_mode, max_phys, cfg.rain_mode, meal_cap, lodg_cap, list(repair_log)
            )
            val = validate_itinerary(it, kb)
            if val.ok:
                visited = [x.ref_id for d in it.days for x in d.items if x.type == "poi" and x.ref_id]
                total_score = sum(scores[pid].score for pid in visited) - (it.total_cost / 50_000_000.0)
                if best_valid is None or total_score > best_valid[0]:
                    best_valid = (total_score, it)
                break

            if any(code == "H4" for code, _ in val.violations):
                repair_log.append(f"Vượt ngân sách ({it.total_cost:,} đ): {label}.")
                # thử bỏ 1 POI không bắt buộc có chi phí cao nhất rồi kiểm tra lại
                droppable = [
                    (option_mandatory_cost(kb.pois[pid], select_best_option(kb.pois[pid], max_phys), req.num_adults, req.num_children, req.num_seniors), -scores[pid].score, di, pid)
                    for di, s in enumerate(cur_seqs)
                    for pid in s
                    if pid not in req.must_visit
                ]
                if droppable:
                    droppable.sort(reverse=True)
                    _, _, di, drop_pid = droppable[0]
                    cur_seqs[di].remove(drop_pid)
                    repair_log.append(f"Tạm bỏ điểm phụ '{kb.pois[drop_pid].name_vi}' để giảm chi phí.")
            else:
                break

    if best_valid is not None:
        return best_valid[1]

    # 5. Fallback an toàn sang Baseline Greedy (bảo đảm luôn có kết quả ≤ 15 giây & 100% qua validator)
    fb = plan_greedy(req, kb)
    if fb.status == "ok":
        fb.repair_log.append("Chuyển sang phương án dự phòng Greedy để đảm bảo thoả toàn bộ ràng buộc cứng.")
        visited = {x.ref_id for d in fb.days for x in d.items if x.type == "poi" and x.ref_id}
        fb.alternatives = _build_alternatives(visited, req, kb, scores, max_phys)
        for d in fb.days:
            for item in d.items:
                if item.type == "poi" and item.ref_id in scores:
                    item.why = scores[item.ref_id].reasons
    return fb
