"""Trích xuất câu tiếng Việt tự do thành `TripRequest` có cấu trúc.

Hoạt động theo mô hình lai:
- Khi có API LLM live (`LLM_PROVIDER=gemini|openai|ollama`): gọi structured JSON output rồi hậu kiểm POI theo DB.
- Mặc định / fallback cục bộ: bộ phân tích tiếng Việt + chuẩn hoá tiền tệ ("3 củ", "2 triệu rưỡi", "1tr2/người") +
  so khớp tên/alias POI trong DB + phát hiện địa điểm ngoài phạm vi Ninh Bình cũ (`unmatched_places`) +
  sinh tối đa 2 câu hỏi ngắn nếu thiếu thông tin bắt buộc (`missing_fields`).
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass

from engine.models import TripRequest
from engine.repo import KnowledgeBase
from llm.provider import LlmProvider

# Các địa danh phổ biến ngoài phạm vi MVP Ninh Bình cũ (Hà Nam cũ, Nam Định cũ, tỉnh khác)
OUT_OF_SCOPE_PLACES: list[str] = [
    "Chùa Tam Chúc",
    "Tam Chúc",
    "Đền Trần Nam Định",
    "Đền Trần",
    "Phủ Dày",
    "Phủ Giày",
    "Biển Quất Lâm",
    "Quất Lâm",
    "Thịnh Long",
    "Xuân Thủy",
    "Hạ Long",
    "Sapa",
    "Cát Bà",
    "Đà Nẵng",
    "Phú Quốc",
]

# Từ đồng nghĩa ngắn thường gặp của người dùng -> poi_id trong DB
EXTRA_ALIASES: dict[str, str] = {
    "trang an": "trang-an",
    "tam coc": "tam-coc",
    "hang mua": "hang-mua",
    "bai dinh": "chua-bai-dinh",
    "chua bai dinh": "chua-bai-dinh",
    "co do hoa lu": "co-do-hoa-lu",
    "den vua dinh": "co-do-hoa-lu",
    "van long": "dam-van-long",
    "dam van long": "dam-van-long",
    "cuc phuong": "vuon-quoc-gia-cuc-phuong",
    "rung cuc phuong": "vuon-quoc-gia-cuc-phuong",
    "phat diem": "nha-tho-da-phat-diem",
    "nha tho phat diem": "nha-tho-da-phat-diem",
    "nha tho da phat diem": "nha-tho-da-phat-diem",
    "thung nham": "thung-nham",
    "vuon chim thung nham": "thung-nham",
    "vuon chim": "thung-nham",
    "bich dong": "chua-bich-dong",
    "chua bich dong": "chua-bich-dong",
    "tuyet tinh coc": "tuyet-tinh-coc-am-tien",
    "am tien": "tuyet-tinh-coc-am-tien",
    "dong am tien": "tuyet-tinh-coc-am-tien",
    "pho co hoa lu": "pho-co-hoa-lu",
    "dich long": "chua-dich-long",
    "chua dich long": "chua-dich-long",
    "non nuoc": "nui-non-nuoc",
    "nui non nuoc": "nui-non-nuoc",
    "thai vi": "den-thai-vi",
    "den thai vi": "den-thai-vi",
    "kenh ga": "minawa-kenh-ga",
    "resort kenh ga": "minawa-kenh-ga",
    "suoi nong kenh ga": "minawa-kenh-ga",
    "trai bao ton gau": "co-so-bao-ton-gau-ninh-binh",
    "bao ton gau": "co-so-bao-ton-gau-ninh-binh",
    "trai gau": "co-so-bao-ton-gau-ninh-binh",
    "dong chuong": "ho-dong-chuong",
    "ho dong chuong": "ho-dong-chuong",
    "thien ha": "dong-thien-ha",
    "dong thien ha": "dong-thien-ha",
    "thung ui": "dan-kinh-thien-trang-an",
    "dan kinh thien": "dan-kinh-thien-trang-an",
    "bao tang ninh binh": "bao-tang-ninh-binh",
    "cho rong": "cho-rong-ninh-binh",
    "ban long": "chua-ban-long",
    "thung nang": "thung-nang",
    "van lam": "lang-theu-van-lam",
    "ninh van": "lang-da-ninh-van",
    "buffalo cave": "hang-trau-buffalo-cave",
    "hang trau": "hang-trau-buffalo-cave",
}


def _norm(text: str) -> str:
    s = text.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", s.lower()).strip()


@dataclass
class ParseResult:
    request: TripRequest
    followup_questions: list[str]
    engine: str


def _parse_money(text_norm: str) -> tuple[int | None, str]:
    scope = "total"
    if re.search(r"(/|moi|tung)\s*(nguoi|dua|ban|khach|ng\b)", text_norm):
        scope = "per_person"

    # 1. Dạng "2 trieu ruoi" / "5 trieu ruoi"
    m = re.search(r"(\d+)\s*(?:trieu|cu|tr)\s*ruoi", text_norm)
    if m:
        return int(m.group(1)) * 1_000_000 + 500_000, scope

    # 2. Dạng "4tr5", "1tr2", "3tr5"
    m = re.search(r"(\d+)\s*tr\s*(\d)\b", text_norm)
    if m:
        return int(m.group(1)) * 1_000_000 + int(m.group(2)) * 100_000, scope

    # 3. Dạng thập phân "1.5 trieu" / "2,5 cu"
    m = re.search(r"(\d+[.,]\d+)\s*(?:trieu|cu|tr\b)", text_norm)
    if m:
        val = float(m.group(1).replace(",", "."))
        return round(val * 1_000_000), scope

    # 4. Dạng nguyên "3 cu", "8tr", "10 trieu"
    m = re.search(r"\b(\d{1,3})\s*(?:trieu|cu|tr\b)", text_norm)
    if m:
        return int(m.group(1)) * 1_000_000, scope

    # 5. Dạng "1500k", "800k", "900k"
    m = re.search(r"\b(\d{3,5})\s*k\b", text_norm)
    if m:
        return int(m.group(1)) * 1_000, scope

    # 6. Dạng VND đầy đủ "3.000.000" / "3000000"
    m = re.search(r"\b(\d{1,2}[.,]\d{3}[.,]\d{3})\b", text_norm)
    if m:
        return int(re.sub(r"[.,]", "", m.group(1))), scope

    return None, scope


def _parse_days(text_norm: str) -> int | None:
    # "2n1d", "3n2d"
    m = re.search(r"\b(\d)\s*n\s*\d\s*d\b", text_norm)
    if m:
        return int(m.group(1))
    # "2 ngay", "3 ngay 2 dem"
    m = re.search(r"\b(\d)\s*ngay\b", text_norm)
    if m:
        return int(m.group(1))
    if any(k in text_norm for k in ("trong ngay", "sang ve toi", "di ve trong ngay")):
        return 1
    return None


def _parse_people_and_group(text_norm: str) -> tuple[int | None, int, int, str | None]:
    num_people: int | None = None
    num_children = 0
    num_seniors = 0
    group_type: str | None = None

    # Số trẻ em
    mc = re.search(r"(\d+)\s*(?:be|tre em|tre nho|em be|nhoc)", text_norm)
    if mc:
        num_children = int(mc.group(1))

    # Số người lớn tuổi (không dùng 'cu' đứng một mình vì trùng '3 củ' = 3 triệu)
    ms = re.search(r"\b(\d+)\s*(?:bac|ong ba|nguoi lon tuoi|cu gia)\b", text_norm)
    if ms:
        num_seniors = int(ms.group(1))
    elif "bo me" in text_norm and re.search(r"6\d|7\d|lon tuoi", text_norm):
        num_seniors = 2

    # Tổng số người
    if "mot minh" in text_norm or "1 minh" in text_norm or "solo" in text_norm:
        num_people = 1
        group_type = "mot_minh"
    elif any(k in text_norm for k in ("2 vo chong", "cap doi", "voi nguoi yeu", "voi ban gai", "voi ban trai", "2 dua")):
        num_people = 2
        group_type = "cap_doi"

    # Kiểm tra số tổng tường minh ("tong 4 nguoi", "nha minh 4 nguoi", "nhom 6 dua", "gia dinh 5 nguoi", "3 chi em")
    mp = re.search(r"(?:tong|nha minh|nhom|doan|gia dinh|cho|di)?\s*(\d{1,2})\s*(?:nguoi|dua|ban|chi em|anh em|vo chong|khach)\b", text_norm)
    if mp:
        val = int(mp.group(1))
        # Tránh nhầm với "2 bac lon tuoi" khi đã có tổng ở trước
        if num_people is None or "tong" in text_norm or val > num_people:
            num_people = val

    # Loại nhóm
    if group_type is None:
        if num_children > 0 or ("gia dinh" in text_norm and "be" in text_norm):
            group_type = "gia_dinh_tre_nho"
        elif num_seniors > 0 or "lon tuoi" in text_norm or "bo me" in text_norm:
            group_type = "nguoi_lon_tuoi"
        elif "gia dinh" in text_norm:
            group_type = "gia_dinh"
        elif any(k in text_norm for k in ("nhom", "ban", "chi em", "anh em", "sinh vien")):
            group_type = "nhom_ban"

    return num_people, num_children, num_seniors, group_type


def _parse_places(text: str, text_norm: str, kb: KnowledgeBase) -> tuple[list[str], list[str], list[str]]:
    # Tách phần "tránh ..." / "không đi ..." sang avoid
    avoid_part = ""
    main_part = text_norm
    m_av = re.search(r"\b(?:tranh|khong di|bo qua)\s+([^.,;!?]+)", text_norm)
    if m_av:
        avoid_part = m_av.group(1)
        main_part = text_norm[: m_av.start()] + " " + text_norm[m_av.end() :]
    # Không nhận diện khu vực lưu trú ("ở homestay gần Tam Cốc") thành điểm tham quan bắt buộc
    main_part = re.sub(r"\b(?:o\s+)?(?:homestay|resort|khach san|nha nghi)\s+(?:gan|khu|vung)\s+[^.,;!?]+", " ", main_part)

    # Dựng bảng alias (dài trước, ngắn sau để khớp cụm dài ưu tiên)
    alias_map: dict[str, str] = dict(EXTRA_ALIASES)
    for pid, poi in kb.pois.items():
        alias_map[_norm(poi.name_vi)] = pid
        for al in poi.aliases:
            alias_map[_norm(al)] = pid
    sorted_aliases = sorted(alias_map.items(), key=lambda kv: -len(kv[0]))

    def match_in(chunk: str) -> list[str]:
        found: list[str] = []
        working = chunk
        for al, pid in sorted_aliases:
            if len(al) < 5:
                continue
            if re.search(rf"(?<![a-z0-9]){re.escape(al)}(?![a-z0-9])", working):
                if pid not in found:
                    found.append(pid)
                working = working.replace(al, " ")
        return found

    must_visit = match_in(main_part)
    avoid = match_in(avoid_part) if avoid_part else []

    # Phát hiện địa điểm ngoài phạm vi Ninh Bình cũ
    unmatched: list[str] = []
    working_u = text_norm
    for place in sorted(OUT_OF_SCOPE_PLACES, key=len, reverse=True):
        pn = _norm(place)
        if pn in working_u:
            unmatched.append(place)
            working_u = working_u.replace(pn, " ")

    return must_visit, avoid, unmatched


def _parse_rule_based(text: str, kb: KnowledgeBase) -> TripRequest:
    tn = _norm(text)
    budget_vnd, budget_scope = _parse_money(tn)
    num_days = _parse_days(tn)
    num_people, num_children, num_seniors, group_type = _parse_people_and_group(tn)
    must_visit, avoid, unmatched = _parse_places(text, tn, kb)

    # Phương tiện
    transport_mode = None
    if any(k in tn for k in ("thue xe co tai xe", "co tai xe", "xe rieng co tai")):
        transport_mode = "rental_car_driver"
    elif any(k in tn for k in ("xe may", "phuot xe may")):
        transport_mode = "motorbike"
    elif any(k in tn for k in ("o to", "xe hoi", "xe nha", "tu lai")):
        transport_mode = "car"
    elif any(k in tn for k in ("tau hoa", "ga ha noi", "limousine", "xe khach", "bus")):
        transport_mode = "bus_train"

    # Sở thích
    interests: list[str] = []
    if any(k in tn for k in ("chup anh", "check in", "song ao", "nhiep anh")):
        interests.append("chup_anh")
    if any(k in tn for k in ("am thuc", "an uong", "de nui", "dac san")):
        interests.append("am_thuc")
    if any(k in tn for k in ("tam linh", "le chua", "hanh huong")):
        interests.append("tam_linh")
    if any(k in tn for k in ("lich su", "di tich")):
        interests.append("lich_su")
    if any(k in tn for k in ("lang nghe", "thu cong")):
        interests.append("lang_nghe")
    if any(k in tn for k in ("nghi duong", "thu gian", "suoi khoang")):
        interests.append("nghi_duong")
    if any(k in tn for k in ("thien nhien", "rung", "hang dong")):
        interests.append("thien_nhien")
    if any(k in tn for k in ("buoi toi", "toi choi", "choi dem", "ve dem", "bar")):
        interests.append("giai_tri_dem")

    # Nhịp độ, lưu trú, ăn chay
    pace = "vua"
    if any(k in tn for k in ("thong tha", "khong can voi", "nhe nhang")):
        pace = "thong_tha"
    elif any(k in tn for k in ("lich day", "di nhieu", "bo cong")):
        pace = "day"

    lodging_pref = "any"
    if "resort" in tn:
        lodging_pref = "resort"
    elif "homestay" in tn:
        lodging_pref = "homestay"
    elif "khach san" in tn or "hotel" in tn:
        lodging_pref = "khach_san"

    vegetarian = any(k in tn for k in ("an chay", "chay truong", "vegetarian", "vegan"))

    missing: list[str] = []
    if budget_vnd is None:
        missing.append("budget_vnd")
    if num_days is None:
        missing.append("num_days")
    if num_people is None:
        missing.append("num_people")

    return TripRequest(
        budget_vnd=budget_vnd,
        budget_scope=budget_scope,  # type: ignore[arg-type]
        num_days=num_days,
        num_people=num_people,
        num_children=num_children,
        num_seniors=num_seniors,
        must_visit=must_visit,
        avoid=avoid,
        transport_mode=transport_mode,  # type: ignore[arg-type]
        group_type=group_type,  # type: ignore[arg-type]
        interests=interests,
        pace=pace,  # type: ignore[arg-type]
        lodging_pref=lodging_pref,  # type: ignore[arg-type]
        vegetarian=vegetarian,
        missing_fields=missing,
        unmatched_places=unmatched,
    )


def build_followup_questions(req: TripRequest) -> list[str]:
    """Sinh tối đa 2 câu hỏi ngắn gọn khi thiếu trường bắt buộc (ngân sách, số ngày, số người)."""
    q: list[str] = []
    if "budget_vnd" in req.missing_fields:
        q.append("Ngân sách dự kiến cho chuyến đi khoảng bao nhiêu (tổng hay theo người)?")
    if "num_days" in req.missing_fields and "num_people" in req.missing_fields:
        q.append("Đoàn mình đi mấy người và dự kiến đi mấy ngày?")
    elif "num_days" in req.missing_fields:
        q.append("Bạn dự định đi Ninh Bình mấy ngày (ví dụ 1 ngày, 2N1Đ, 3N2Đ)?")
    elif "num_people" in req.missing_fields:
        q.append("Đoàn mình đi bao nhiêu người (có trẻ nhỏ hay người lớn tuổi không)?")
    return q[:2]


def parse_trip_request(text: str, kb: KnowledgeBase, provider: LlmProvider | None = None) -> ParseResult:
    prov = provider or LlmProvider()
    if prov.is_live():
        poi_catalog = [f"{p.id}: {p.name_vi}" for p in kb.pois.values()]
        system = (
            "Bạn là bộ phân tích yêu cầu du lịch Ninh Bình. Chỉ trích xuất thông tin có trong tin nhắn, "
            "không suy diễn. Trả về JSON khớp TripRequest. Trường không rõ để null và liệt kê vào missing_fields "
            "(chỉ xét budget_vnd, num_days, num_people). Quy đổi tiền về VND ('3 củ'=3000000). "
            "Địa điểm phải khớp poi_id trong danh sách cung cấp; ngoài danh sách ghi vào unmatched_places."
        )
        user = f"Danh sách POI:\n{', '.join(poi_catalog)}\n\nTin nhắn khách: {text}"
        raw = prov.complete(system, user, json_mode=True)
        if raw:
            try:
                data = json.loads(raw)
                # Hậu kiểm chặt: chỉ giữ poi_id thực sự có trong DB
                data["must_visit"] = [pid for pid in data.get("must_visit", []) if pid in kb.pois]
                data["avoid"] = [pid for pid in data.get("avoid", []) if pid in kb.pois]
                req = TripRequest.model_validate(data)
                return ParseResult(request=req, followup_questions=build_followup_questions(req), engine=prov.provider)
            except (ValueError, KeyError, TypeError):
                return ParseResult(
                    request=_parse_rule_based(text, kb),
                    followup_questions=build_followup_questions(_parse_rule_based(text, kb)),
                    engine="rule_based_fallback",
                )

    req = _parse_rule_based(text, kb)
    return ParseResult(request=req, followup_questions=build_followup_questions(req), engine="rule_hybrid")
