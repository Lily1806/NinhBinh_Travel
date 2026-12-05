"""Xử lý điều chỉnh lịch trình động (/replan): đổi điểm, bỏ điểm, trời mưa, giảm chi phí, trễ giờ."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from engine.models import Itinerary, TripRequest, hhmm_to_min
from engine.repo import KnowledgeBase
from engine.scoring import load_scoring_config
from engine.solver import plan_trip


class ReplanRequest(BaseModel):
    itinerary_id: str | None = None
    action: Literal["swap_poi", "remove_poi", "rain_mode", "reduce_budget", "running_late"]
    target_poi_id: str | None = None
    replacement_poi_id: str | None = None
    new_budget_vnd: int | None = None
    current_day: int | None = None
    current_time: str | None = None


def replan_itinerary(
    prev: Itinerary,
    change: ReplanRequest,
    kb: KnowledgeBase,
) -> Itinerary:
    """Giữ các phần đã chốt và giải lại phần thay đổi theo yêu cầu của khách."""
    req: TripRequest = prev.request.model_copy(deep=True)
    rain_mode = False
    note = ""

    if change.action == "remove_poi" and change.target_poi_id:
        pid = change.target_poi_id
        if pid in req.must_visit:
            req.must_visit.remove(pid)
        if pid not in req.avoid:
            req.avoid.append(pid)
        note = f"Đã bỏ '{pid}' theo yêu cầu và xếp lại tuyến tối ưu."

    elif change.action == "swap_poi" and change.target_poi_id:
        old_id = change.target_poi_id
        if old_id in req.must_visit:
            req.must_visit.remove(old_id)
        if old_id not in req.avoid:
            req.avoid.append(old_id)
        if change.replacement_poi_id and change.replacement_poi_id in kb.pois:
            if change.replacement_poi_id not in req.must_visit:
                req.must_visit.append(change.replacement_poi_id)
            note = f"Đã đổi '{old_id}' sang '{change.replacement_poi_id}'."
        else:
            note = f"Đã loại '{old_id}' và chọn điểm thay thế phù hợp nhất."

    elif change.action == "rain_mode":
        rain_mode = True
        # Giữ nguyên các must_visit có rain_ok; loại các điểm ngoài trời không ổn khi mưa
        req.must_visit = [
            pid for pid in req.must_visit
            if pid in kb.pois and (kb.pois[pid].rain_ok or kb.pois[pid].indoor_outdoor == "indoor")
        ]
        note = "Đã kích hoạt phương án trời mưa: ưu tiên điểm trong nhà / có mái che."

    elif change.action == "reduce_budget":
        cur_budget = req.total_budget() or prev.total_cost
        target = change.new_budget_vnd or int(cur_budget * 0.8)
        req.budget_vnd = target
        req.budget_scope = "total"
        note = f"Đã điều chỉnh ngân sách mục tiêu xuống {target:,} đ."

    elif change.action == "running_late" and change.current_day and change.current_time:
        # Giữ nguyên các điểm đã đi trước current_time; lùi day_start nếu đang ở ngày 1
        kept_days = [d for d in prev.days if d.day_index < change.current_day]
        cur_day_plan = next((d for d in prev.days if d.day_index == change.current_day), None)
        done_pois = set()
        for d in kept_days:
            for item in d.items:
                if item.type == "poi" and item.ref_id:
                    done_pois.add(item.ref_id)
        if cur_day_plan:
            ct = hhmm_to_min(change.current_time)
            for item in cur_day_plan.items:
                if item.type == "poi" and item.ref_id and hhmm_to_min(item.end) <= ct:
                    done_pois.add(item.ref_id)
        # Loại các điểm đã đi để giải lại phần còn lại trong các ngày còn lại
        req.avoid = list(set(req.avoid) | done_pois)
        req.must_visit = [p for p in req.must_visit if p not in done_pois]
        if change.current_day == 1:
            req.day_start = change.current_time
        note = f"Đã cập nhật lịch trình sau mốc trễ giờ ngày {change.current_day} lúc {change.current_time}."

    cfg = load_scoring_config(rain_mode=rain_mode)
    new_it = plan_trip(req, kb, scoring_cfg=cfg)
    if note:
        new_it.repair_log.insert(0, note)
    return new_it
