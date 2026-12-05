"""Bộ kiểm tra bịa đặt (Hallucination Guard) cho văn bản diễn giải lịch trình của LLM.

Nguyên tắc bắt buộc #1 & Chỉ số mục 11.1: Tỉ lệ "LLM nhắc địa điểm/giá không có trong dữ liệu" = 0%.
Kiểm tra:
1. Mọi con số tiền tệ (VND) xuất hiện trong văn bản phải nằm trong tập số thực tế của JSON lịch trình.
2. Không nhắc tới bất kỳ tên POI nào có trong DB nhưng KHÔNG nằm trong lịch trình / phương án thay thế.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from engine.models import Itinerary
from engine.repo import KnowledgeBase


def _norm(s: str) -> str:
    s = s.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", s.lower()).strip()


@dataclass
class GuardResult:
    ok: bool
    issues: list[str] = field(default_factory=list)


def check_narrative_grounding(narrative: str, it: Itinerary, kb: KnowledgeBase) -> GuardResult:
    issues: list[str] = []
    if not narrative.strip():
        return GuardResult(ok=False, issues=["Văn bản diễn giải rỗng."])

    # 1. Tập con số hợp lệ từ JSON lịch trình
    allowed_nums: set[int] = {0, it.total_cost}
    if it.budget is not None:
        allowed_nums.add(it.budget)
        allowed_nums.add(abs(it.budget - it.total_cost))
    for v in it.cost_breakdown.values():
        allowed_nums.add(v)
    # Các con số xuất hiện nguyên bản trong infeasible_reasons / suggestions / warnings của JSON lịch trình
    for txt in [*it.infeasible_reasons, *it.suggestions, *(w.message for w in it.warnings)]:
        for m in re.finditer(r"(\d{1,3}(?:[.,]\d{3})+)", txt):
            allowed_nums.add(int(re.sub(r"[.,]", "", m.group(1))))
    for d in it.days:
        for item in d.items:
            allowed_nums.add(item.cost_vnd)
            for cv in item.cost_detail.values():
                allowed_nums.add(cv)
            if item.type == "meal" and item.ref_id in kb.restaurants:
                r = kb.restaurants[item.ref_id]
                if r.price_per_person_min:
                    allowed_nums.add(r.price_per_person_min)
                if r.price_per_person_max:
                    allowed_nums.add(r.price_per_person_max)

    # Trích mọi số tiền dạng "300,000 đ" / "300.000 VNĐ" / "1,500,000 đồng"
    for m in re.finditer(r"(\d{1,3}(?:[.,]\d{3})+)\s*(?:đ|d|vnd|vnđ|đồng)\b", narrative, flags=re.IGNORECASE):
        val = int(re.sub(r"[.,]", "", m.group(1)))
        if val not in allowed_nums:
            issues.append(f"Số tiền '{m.group(0)}' ({val:,}) không xuất hiện trong JSON lịch trình.")

    # Kiểm tra mọi mốc giờ HH:MM xuất hiện trong văn bản phải khớp JSON lịch trình
    allowed_times: set[str] = {it.request.day_start, it.request.day_end}
    for txt in [*it.infeasible_reasons, *it.suggestions, *(w.message for w in it.warnings)]:
        for tm in re.findall(r"\b([0-2]\d:[0-5]\d)\b", txt):
            allowed_times.add(tm)
    for d in it.days:
        for item in d.items:
            allowed_times.add(item.start)
            allowed_times.add(item.end)
    for tm in re.findall(r"\b([0-2]\d:[0-5]\d)\b", narrative):
        if tm not in allowed_times:
            issues.append(f"Mốc giờ '{tm}' không xuất hiện trong JSON lịch trình.")

    # 2. Kiểm tra tên POI ngoài lịch trình & ngoài danh sách thay thế / must_visit / tên quán-lưu trú đã chọn
    allowed_poi_ids: set[str] = set(it.request.must_visit)
    selected_entity_names: list[str] = []
    for d in it.days:
        if d.lodging_id and d.lodging_id in kb.lodgings:
            selected_entity_names.append(_norm(kb.lodgings[d.lodging_id].name))
        for item in d.items:
            selected_entity_names.append(_norm(item.name))
            for why_txt in item.why:
                selected_entity_names.append(_norm(why_txt))
            if item.type == "poi" and item.ref_id:
                allowed_poi_ids.add(item.ref_id)
                if item.ref_id in kb.pois:
                    selected_entity_names.append(_norm(kb.pois[item.ref_id].name_vi))
                    for o in kb.pois[item.ref_id].options:
                        if o.id == item.option_id:
                            selected_entity_names.append(_norm(o.name_vi))
            elif item.type == "meal" and item.ref_id and item.ref_id in kb.restaurants:
                selected_entity_names.append(_norm(kb.restaurants[item.ref_id].name))
    for w in it.warnings:
        selected_entity_names.append(_norm(w.message))
    for alt in it.alternatives:
        allowed_poi_ids.update(alt.candidates)
        for cid in alt.candidates:
            if cid in kb.pois:
                selected_entity_names.append(_norm(kb.pois[cid].name_vi))

    nar_norm = _norm(narrative)
    for ent in sorted(selected_entity_names, key=len, reverse=True):
        if ent:
            nar_norm = nar_norm.replace(ent, " ")
    for pid, poi in kb.pois.items():
        if pid in allowed_poi_ids:
            continue
        pname = _norm(poi.name_vi)
        if len(pname) >= 10 and pname in nar_norm:
            issues.append(f"Văn bản nhắc tới POI '{poi.name_vi}' không có trong lịch trình/thay thế.")

    return GuardResult(ok=len(issues) == 0, issues=issues)
