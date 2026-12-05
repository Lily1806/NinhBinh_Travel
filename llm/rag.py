"""Hỏi đáp có cấu trúc (Structured + Fuzzy RAG) trên dữ liệu đã kiểm chứng (`poi`, `restaurant`, `lodging`, `season_event`).

Nguyên tắc: chỉ trả lời từ bản ghi có trong DB kèm nguồn; nếu không tìm thấy nói rõ không có dữ liệu.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from rapidfuzz import fuzz

from engine.models import Itinerary
from engine.repo import KnowledgeBase
from llm.parse import EXTRA_ALIASES


def _norm(s: str) -> str:
    s = s.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", s.lower()).strip()


@dataclass
class ChatAnswer:
    answer: str
    sources: list[dict[str, str]]
    matched_ids: list[str]


def answer_question(question: str, kb: KnowledgeBase, itinerary: Itinerary | None = None) -> ChatAnswer:
    qn = _norm(question)
    sources: list[dict[str, str]] = []
    matched_ids: list[str] = []

    # 0. Nếu người dùng hỏi trực tiếp về lịch trình đang mở
    if itinerary is not None and itinerary.status == "ok":
        if any(k in qn for k in ("tong chi phi", "het bao nhieu", "chi phi lich trinh", "ngan sach")):
            cb = itinerary.cost_breakdown
            b_str = f" / ngân sách {itinerary.budget:,} đ" if itinerary.budget else ""
            ans = (
                f"**Tổng chi phí ước tính của lịch trình hiện tại:** {itinerary.total_cost:,} đ{b_str}.\n"
                f"- Vé & thuyền: {cb.get('ve_va_thuyen', 0):,} đ\n"
                f"- Ăn uống: {cb.get('an_uong', 0):,} đ\n"
                f"- Lưu trú: {cb.get('luu_tru', 0):,} đ\n"
                f"- Di chuyển: {cb.get('di_chuyen', 0):,} đ"
            )
            return ChatAnswer(answer=ans, sources=[], matched_ids=[itinerary.id])
        if any(k in qn for k in ("o dau", "luu tru o", "homestay nao", "khach san nao")):
            lod_ids = list(dict.fromkeys(d.lodging_id for d in itinerary.days if d.lodging_id and d.lodging_id in kb.lodgings))
            if lod_ids:
                lines = ["Lưu trú trong lịch trình hiện tại:"]
                for lid in lod_ids:
                    lod = kb.lodgings[lid]
                    matched_ids.append(lid)
                    p_lo = lod.price_per_night_low or 0
                    p_hi = lod.price_per_night_high or p_lo
                    lines.append(
                        f"- **{lod.name}** ({lod.type}, vùng `{lod.zone_id}`): "
                        f"~{p_lo:,}–{p_hi:,} đ/đêm"
                    )
                    if lod.primary_source and lod.primary_source.url:
                        sources.append({"key": lid, "title": lod.name, "url": lod.primary_source.url})
                return ChatAnswer(answer="\n".join(lines), sources=sources, matched_ids=matched_ids)

    # 1. Tìm POI khớp tốt nhất (kết hợp tên chính, alias và từ đồng nghĩa ngắn trong EXTRA_ALIASES)
    extra_by_pid: dict[str, list[str]] = {}
    for al, pid in EXTRA_ALIASES.items():
        extra_by_pid.setdefault(pid, []).append(al)

    scored_pois: list[tuple[int, int, str]] = []
    for pid, poi in kb.pois.items():
        names = [poi.name_vi, poi.name_en or "", *poi.aliases, *extra_by_pid.get(pid, [])]
        best = 0
        best_len = 0
        for nm in names:
            nn = _norm(nm)
            if not nn or len(nn) < 4:
                continue
            if re.search(rf"(?<![a-z0-9]){re.escape(nn)}(?![a-z0-9])", qn):
                sc = 100
                if sc > best or (sc == best and len(nn) > best_len):
                    best, best_len = sc, len(nn)
            else:
                sc = round(fuzz.partial_ratio(nn, qn))
                if sc > best:
                    best, best_len = sc, len(nn)
        if best >= 82:
            scored_pois.append((best, best_len, pid))
    scored_pois.sort(reverse=True)

    if scored_pois:
        top_pid = scored_pois[0][2]
        poi = kb.pois[top_pid]
        matched_ids.append(poi.id)
        opt = poi.default_option()
        cost_lines = []
        for c in opt.costs:
            if c.billing_unit == "per_person":
                c_str = f"{c.label_vi}: người lớn {c.price_adult:,} đ" if c.price_adult is not None else c.label_vi
                if c.price_child is not None:
                    c_str += f", trẻ em {c.price_child:,} đ"
                if c.price_senior is not None:
                    c_str += f", người cao tuổi {c.price_senior:,} đ"
                cost_lines.append(c_str)
            else:
                cost_lines.append(f"{c.label_vi}: {c.price_min:,}–{c.price_max:,} đ/{c.billing_unit}")

        hrs = []
        for s in poi.open_hours.seasons:
            iv = ", ".join(f"{a}–{b}" for a, b in s.weekday)
            hrs.append(f"{s.name}: {iv} (vào cuối {s.entry_close})")
        closed_s = f" Đóng cửa thứ: {', '.join(poi.open_hours.closed_weekdays)}." if poi.open_hours.closed_weekdays else ""

        ans_parts = [
            f"**{poi.name_vi}** ({poi.address or poi.ward_new or 'Ninh Bình'}):",
            poi.description_vi or "",
            f"- **Giờ mở cửa:** {'; '.join(hrs)}.{closed_s}",
            f"- **Chi phí ({opt.name_vi}):** {'; '.join(cost_lines) if cost_lines else 'Chưa có dữ liệu'}.",
            f"- **Thời lượng gợi ý:** ~{opt.duration_min} phút · Mức vận động: {poi.effective_physical_level(opt)}/5 · Đi khi mưa: {'Có' if poi.effective_rain_ok(opt) else 'Không khuyến nghị'}.",
        ]
        if poi.phone:
            ans_parts.append(f"- **Hotline:** {poi.phone}")
        if poi.meta.needs_review:
            ans_parts.append("- *Lưu ý:* Dữ liệu đang gắn `needs_review`, vui lòng xác nhận lại giá/giờ trước khi đi.")

        for sk, sv in poi.sources.items():
            if sv.url:
                sources.append({"key": sk, "title": sv.title or sk, "url": sv.url})
        return ChatAnswer(answer="\n".join(ans_parts), sources=sources, matched_ids=matched_ids)

    # 2. Kiểm tra câu hỏi về mùa vụ / lễ hội / thời tiết
    if any(k in qn for k in ("mua", "thang", "le hoi", "lua chin", "sen", "buom", "thoi tiet")):
        hits = []
        for ev in kb.events:
            if fuzz.partial_ratio(_norm(ev.name_vi), qn) >= 68 or any(w in _norm(ev.name_vi) for w in qn.split() if len(w) >= 4):
                hits.append(ev)
        if hits:
            lines = ["Thông tin mùa vụ / lễ hội liên quan tại Ninh Bình:"]
            for ev in hits[:4]:
                matched_ids.append(ev.id)
                lines.append(f"- **{ev.name_vi}** (tháng {ev.solar_months}): {ev.note or ''}")
                for sk, sv in ev.sources.items():
                    if sv.url:
                        sources.append({"key": sk, "title": ev.name_vi, "url": sv.url})
            return ChatAnswer(answer="\n".join(lines), sources=sources, matched_ids=matched_ids)

    # 3. Kiểm tra câu hỏi về đặc sản / quán ăn
    if any(k in qn for k in ("an gi", "dac san", "de nui", "com chay", "mien luon", "chay", "quan an", "nha hang")):
        want_veg = "chay" in qn and "com chay" not in qn
        want_goat = "de" in qn
        cands = []
        for r in kb.restaurants.values():
            if want_veg and not (r.vegetarian_friendly or "chay" in r.cuisine_tags):
                continue
            if want_goat and "de_nui" not in r.cuisine_tags:
                continue
            cands.append(r)
        if cands:
            lines = ["Một số quán ăn trong dữ liệu Ninh Bình phù hợp yêu cầu:"]
            for r in cands[:5]:
                matched_ids.append(r.id)
                lines.append(f"- **{r.name}** (vùng `{r.zone_id}`): ~{r.price_per_person_min:,}–{r.price_per_person_max:,} đ/người")
                if r.primary_source and r.primary_source.url:
                    sources.append({"key": r.id, "title": r.name, "url": r.primary_source.url})
            return ChatAnswer(answer="\n".join(lines), sources=sources, matched_ids=matched_ids)

    return ChatAnswer(
        answer="Hiện tại hệ thống chưa có dữ liệu xác minh cho câu hỏi này trong phạm vi Ninh Bình cũ. Bạn có thể hỏi về các điểm tham quan (Tràng An, Tam Cốc, Hang Múa, Bái Đính, Cúc Phương, Phát Diệm...), quán ăn, lưu trú hoặc mùa vụ/lễ hội.",
        sources=[],
        matched_ids=[],
    )
