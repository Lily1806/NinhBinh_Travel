"""Bộ kiểm tra ràng buộc cứng (Validator H1–H12).

Nguyên tắc bắt buộc #5: sau mỗi lịch trình sinh ra PHẢI chạy validator; lịch trình vi phạm ràng buộc cứng
không được trả về người dùng.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date as Date
from datetime import timedelta

from engine.models import Itinerary, TripRequest, hhmm_to_min
from engine.repo import KnowledgeBase


@dataclass
class ValidationResult:
    ok: bool
    violations: list[tuple[str, str]] = field(default_factory=list)  # (rule_code, message)


def max_allowed_physical(req: TripRequest) -> int:
    if req.activity_level is not None:
        return req.activity_level
    if req.group_type == "nguoi_lon_tuoi":
        return 2
    if req.group_type == "gia_dinh_tre_nho":
        return 3
    return 5


def validate_itinerary(it: Itinerary, kb: KnowledgeBase) -> ValidationResult:
    """Kiểm tra đủ 12 ràng buộc cứng H1–H12."""
    v: list[tuple[str, str]] = []
    req = it.request

    # Trường hợp không khả thi hợp lệ: phải có lý do rõ ràng và gợi ý điều chỉnh
    if it.status == "infeasible":
        if not it.infeasible_reasons:
            v.append(("H4", "Trạng thái infeasible nhưng thiếu infeasible_reasons"))
        if not it.suggestions:
            v.append(("H4", "Trạng thái infeasible nhưng thiếu suggestions"))
        return ValidationResult(ok=len(v) == 0, violations=v)

    # Kiểm tra số ngày khớp
    if req.num_days and len(it.days) != req.num_days:
        v.append(("H2", f"Số ngày lịch trình ({len(it.days)}) != yêu cầu ({req.num_days})"))

    budget = req.total_budget()
    if budget is not None and it.total_cost > budget:
        v.append(("H4", f"Tổng chi phí ({it.total_cost:,} đ) vượt ngân sách ({budget:,} đ)"))

    day_start_min = hhmm_to_min(req.day_start)
    day_end_min = hhmm_to_min(req.day_end)
    max_phys = max_allowed_physical(req)
    base_date = req.start_date or Date(2027, 3, 20)
    visited_pois: set[str] = set()

    for day in it.days:
        d = day.date or (base_date + timedelta(days=day.day_index - 1))
        prev_end = -1
        has_lunch = False
        has_dinner = False

        # H7: Lưu trú cho mỗi đêm (trừ ngày cuối)
        if req.num_days and day.day_index < req.num_days:
            if not day.lodging_id:
                v.append(("H7", f"Ngày {day.day_index}: thiếu lưu trú qua đêm"))
            elif day.lodging_id not in kb.lodgings:
                v.append(("H9", f"Ngày {day.day_index}: lodging_id '{day.lodging_id}' không tồn tại trong DB"))

        for item in day.items:
            s_min = hhmm_to_min(item.start)
            e_min = hhmm_to_min(item.end)

            # H3: Thứ tự thời gian, không chồng lấn
            if s_min > e_min:
                v.append(("H3", f"Ngày {day.day_index} '{item.name}': giờ bắt đầu ({item.start}) > kết thúc ({item.end})"))
            if prev_end != -1 and s_min < prev_end:
                v.append(("H3", f"Ngày {day.day_index} '{item.name}': chồng lấn thời gian ({item.start} < {prev_end}p)"))
            prev_end = max(prev_end, e_min)

            # H2: Khung giờ hoạt động ngày (chặng liên tỉnh intercity được phép chênh 30 phút)
            if item.type != "intercity":
                if s_min < day_start_min - 15:
                    v.append(("H2", f"Ngày {day.day_index} '{item.name}': bắt đầu {item.start} sớm hơn {req.day_start}"))
                if e_min > day_end_min + 15:
                    v.append(("H2", f"Ngày {day.day_index} '{item.name}': kết thúc {item.end} muộn hơn {req.day_end}"))

            if item.type == "poi":
                if not item.ref_id or item.ref_id not in kb.pois:
                    v.append(("H9", f"POI '{item.ref_id}' không tồn tại trong DB"))
                    continue
                poi = kb.pois[item.ref_id]
                visited_pois.add(poi.id)

                # H10: Không nằm trong avoid
                if poi.id in req.avoid:
                    v.append(("H10", f"POI '{poi.id}' nằm trong danh sách tránh (avoid)"))

                # Tìm option đã chọn
                opt = next((o for o in poi.options if o.id == item.option_id), poi.default_option())

                # H1: Giờ mở cửa + latest_start + site_close
                if not poi.open_hours.always_open and not poi.open_hours.unknown:
                    ivs, entry_close, site_close = poi.open_hours.schedule_for(d)
                    if not ivs:
                        v.append(("H1", f"Ngày {day.day_index} ({d}): POI '{poi.id}' đóng cửa ngày này"))
                    else:
                        in_any_window = any(a <= s_min <= b for a, b in ivs)
                        if not in_any_window:
                            v.append(("H1", f"Ngày {day.day_index}: đến '{poi.id}' lúc {item.start} ngoài giờ mở cửa"))
                        season = poi.open_hours.season_for_month(d.month)
                        ls = opt.effective_latest_start_min(season.name if season else None)
                        if entry_close is not None and s_min > entry_close:
                            v.append(("H1", f"Ngày {day.day_index}: đến '{poi.id}' lúc {item.start} sau entry_close"))
                        if ls is not None and s_min > ls:
                            v.append(("H1", f"Ngày {day.day_index}: đến '{poi.id}/{opt.id}' lúc {item.start} sau latest_start"))
                        if site_close is not None and e_min > site_close:
                            v.append(("H1", f"Ngày {day.day_index}: rời '{poi.id}' lúc {item.end} sau site_close"))

                # H11: Mức vận động
                eff_phys = poi.effective_physical_level(opt)
                if eff_phys > max_phys:
                    v.append(("H11", f"POI '{poi.id}/{opt.id}' có physical_level={eff_phys} > giới hạn {max_phys}"))

            elif item.type == "meal":
                if not item.ref_id or item.ref_id not in kb.restaurants:
                    v.append(("H9", f"Quán ăn '{item.ref_id}' không tồn tại trong DB"))
                    continue
                res = kb.restaurants[item.ref_id]
                if 10 * 60 + 30 <= s_min <= 14 * 60 + 30:
                    has_lunch = True
                if 17 * 60 <= s_min <= 21 * 60:
                    has_dinner = True
                # H6: Quán đang mở cửa
                if not res.open_hours.always_open and not res.open_hours.unknown:
                    ivs, _, site_close = res.open_hours.schedule_for(d)
                    if ivs and not any(a <= s_min <= b for a, b in ivs):
                        v.append(("H6", f"Ngày {day.day_index}: quán '{res.id}' đóng cửa lúc {item.start}"))
                    if site_close is not None and e_min > site_close + 15:
                        v.append(("H6", f"Ngày {day.day_index}: ăn tại '{res.id}' kết thúc sau giờ đóng cửa"))
                # H12: Chay & dị ứng
                if req.vegetarian and not (res.vegetarian_friendly or "chay" in res.cuisine_tags):
                    v.append(("H12", f"Quán '{res.id}' không hỗ trợ món chay cho khách vegetarian=true"))
                for alg in req.allergies:
                    if alg in res.cuisine_tags:
                        v.append(("H12", f"Quán '{res.id}' có tag dị ứng '{alg}'"))

            elif item.type == "travel":
                leg_dur = e_min - s_min
                # H5: Không chặng nội tỉnh nào vượt max_leg_min
                if leg_dur > req.max_leg_min:
                    v.append(("H5", f"Ngày {day.day_index}: chặng {item.from_id}->{item.to_id} dài {leg_dur}p > {req.max_leg_min}p"))
                # H8: Phương tiện khớp (xe máy phải dùng mode motorbike)
                if req.transport_mode == "motorbike" and item.mode == "car":
                    v.append(("H8", f"Ngày {day.day_index}: khách đi xe máy nhưng chặng dùng mode='car'"))

        # H6: Mỗi ngày phải có bữa trưa (và bữa tối trừ khi ngày cuối về sớm trước 17:30)
        if not has_lunch:
            v.append(("H6", f"Ngày {day.day_index}: thiếu bữa trưa"))
        last_non_intercity = max(
            (hhmm_to_min(x.end) for x in day.items if x.type != "intercity"),
            default=0,
        )
        if last_non_intercity >= 18 * 60 and not has_dinner:
            v.append(("H6", f"Ngày {day.day_index}: hoạt động qua 18:00 nhưng thiếu bữa tối"))

    # H10: Mọi must_visit phải có mặt
    for pid in req.must_visit:
        if pid not in visited_pois:
            v.append(("H10", f"Thiếu địa điểm bắt buộc must_visit '{pid}'"))

    return ValidationResult(ok=len(v) == 0, violations=v)
