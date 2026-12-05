"""Diễn giải lịch trình đã qua Validator thành văn bản hướng dẫn viên thân thiện.

Tuân thủ nguyên tắc #1: chỉ sử dụng dữ kiện có trong `Itinerary` JSON đã duyệt.
Luôn chạy `check_narrative_grounding`; nếu LLM vi phạm sẽ sinh lại 1 lần, vẫn vi phạm thì dùng template chuẩn (0% bịa đặt).
"""

from __future__ import annotations

import json

from engine.models import Itinerary
from engine.repo import KnowledgeBase
from llm.guard import GuardResult, check_narrative_grounding
from llm.provider import LlmProvider


def render_template_narrative(it: Itinerary, kb: KnowledgeBase) -> str:
    """Template tiếng Việt tự nhiên, 100% bám sát JSON đầu vào (bảo đảm 0% hallucination)."""
    if it.status == "infeasible":
        lines = ["Không thể lập lịch trình khả thi với các ràng buộc hiện tại vì:"]
        for r in it.infeasible_reasons:
            lines.append(f"- {r}")
        if it.suggestions:
            lines.append("\nĐề xuất điều chỉnh:")
            for s in it.suggestions:
                lines.append(f"- {s}")
        return "\n".join(lines)

    req = it.request
    n = req.num_people or 1
    days = len(it.days)
    lines = [
        f"### Lịch trình gợi ý Ninh Bình ({days} ngày · {n} khách)",
        "",
    ]
    if it.budget is not None:
        diff = it.budget - it.total_cost
        status_b = f"dư {diff:,} đ so với ngân sách {it.budget:,} đ" if diff >= 0 else f"vượt {-diff:,} đ"
        lines.append(f"**Tổng chi phí ước tính:** {it.total_cost:,} đ ({status_b}).")
    else:
        lines.append(f"**Tổng chi phí ước tính:** {it.total_cost:,} đ.")

    cb = it.cost_breakdown
    lines.append(
        f"- Vé & thuyền: {cb.get('ve_va_thuyen', 0):,} đ · Ăn uống: {cb.get('an_uong', 0):,} đ · "
        f"Lưu trú: {cb.get('luu_tru', 0):,} đ · Di chuyển: {cb.get('di_chuyen', 0):,} đ."
    )
    lines.append("")

    need_verify_names: list[str] = []
    for day in it.days:
        d_lbl = f" ({day.date})" if day.date else ""
        lines.append(f"#### Ngày {day.day_index}{d_lbl}")
        for item in day.items:
            if item.type == "travel":
                dist_s = f" ({item.distance_km:.1f} km)" if item.distance_km is not None else ""
                lines.append(f"- `{item.start}–{item.end}` · {item.name}{dist_s}")
            elif item.type == "intercity":
                lines.append(f"- `{item.start}–{item.end}` · **{item.name}**")
            elif item.type == "poi":
                cost_s = f" · Chi phí: {item.cost_vnd:,} đ" if item.cost_vnd > 0 else " · Miễn phí vé cổng"
                why_s = f" — *Vì sao chọn:* {'; '.join(item.why)}." if item.why else ""
                lines.append(f"- `{item.start}–{item.end}` · **{item.name}**{cost_s}{why_s}")
                if item.confidence in ("low", "medium"):
                    need_verify_names.append(item.name)
            elif item.type == "meal":
                lines.append(f"- `{item.start}–{item.end}` · {item.name} (~{item.cost_vnd:,} đ)")
        if day.lodging_id and day.lodging_id in kb.lodgings:
            lod = kb.lodgings[day.lodging_id]
            lines.append(f"- *Lưu trú đề xuất đêm {day.day_index}:* **{lod.name}** ({lod.type})")
        lines.append("")

    if it.warnings:
        lines.append("#### Lưu ý & cảnh báo")
        for w in it.warnings[:6]:
            lines.append(f"- {w.message}")
        lines.append("")

    if it.alternatives:
        rain_alts = [a for a in it.alternatives if a.kind == "rain"][:3]
        if rain_alts:
            lines.append("#### Phương án thay thế khi trời mưa")
            for a in rain_alts:
                names = [kb.pois[c].name_vi for c in a.candidates if c in kb.pois]
                src_name = kb.pois[a.for_ref_id].name_vi if (a.for_ref_id and a.for_ref_id in kb.pois) else ""
                lines.append(f"- Thay cho {src_name}: {', '.join(names)}.")
            lines.append("")

    if need_verify_names:
        lines.append(
            f"*Lưu ý xác minh:* Một số điểm ({', '.join(dict.fromkeys(need_verify_names))}) đang có dữ liệu giá/giờ ở mức tham khảo, bạn nên kiểm tra lại trước ngày khởi hành."
        )

    return "\n".join(lines)


def narrate_itinerary(
    it: Itinerary,
    kb: KnowledgeBase,
    provider: LlmProvider | None = None,
) -> tuple[str, GuardResult, str]:
    """Trả về (narrative, guard_result, engine_used)."""
    prov = provider or LlmProvider()
    if prov.is_live() and it.status == "ok":
        system = (
            "Bạn là hướng dẫn viên Ninh Bình thân thiện. Chỉ sử dụng thông tin trong JSON được cung cấp. "
            "Tuyệt đối không thêm địa điểm, giá, giờ mở cửa hay chi tiết không có trong dữ liệu. "
            "Với mỗi điểm, viết 1 đến 2 câu giải thích vì sao phù hợp với khách này. "
            "Nếu dữ liệu có confidence thấp hoặc needs_review, nhắc khách kiểm tra lại giá và giờ trước khi đi. "
            "Nêu rõ tổng chi phí và so với ngân sách."
        )
        payload = json.dumps(it.model_dump(mode="json"), ensure_ascii=False)
        for _attempt in range(2):
            txt = prov.complete(system, f"JSON lịch trình đã duyệt:\n{payload}")
            if txt:
                g = check_narrative_grounding(txt, it, kb)
                if g.ok:
                    return txt, g, prov.provider

    tpl = render_template_narrative(it, kb)
    g = check_narrative_grounding(tpl, it, kb)
    return tpl, g, "template_grounded"
