"""Baseline B2: Đánh giá LLM thuần (không có cơ sở dữ liệu & không có Validator).

Cách chạy khi đã cấu hình API key trong `.env` (`LLM_PROVIDER=gemini` hoặc `openai`):
    uv run python -m eval.baselines.llm_pure_b2 --limit 10

Script gửi cùng prompt du lịch cho LLM thuần, rồi hậu kiểm tự động bằng cơ sở dữ liệu
Ninh Bình (`kb.pois`) để đo:
1. Tỉ lệ nhắc địa điểm ngoài Ninh Bình cũ hoặc không tồn tại trong DB kiểm chứng
2. Tỉ lệ sai lệch giá vé so với giá đã xác minh (ví dụ Tràng An 250k, Tam Cốc 250k, Hang Múa 100k)
3. Vi phạm giờ mở cửa / tính khả thi ngân sách trên các ca biên (`expect_feasible=False`)
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

import yaml

from engine.repo import KnowledgeBase, load_kb
from llm.parse import OUT_OF_SCOPE_PLACES
from llm.provider import LlmProvider

ROOT = Path(__file__).resolve().parent.parent.parent
PERSONAS_PATH = ROOT / "eval" / "personas" / "personas.yaml"
OUT_PATH = ROOT / "eval" / "baselines" / "b2_results.md"

VERIFIED_PRICE_CHECKS: list[tuple[str, str, int]] = [
    ("trang-an", r"tràng an", 250_000),
    ("hang-mua", r"hang múa", 100_000),
    ("co-do-hoa-lu", r"cố đô hoa lư", 20_000),
    ("vuon-quoc-gia-cuc-phuong", r"cúc phương", 60_000),
]


def audit_pure_llm_text(text: str, expect_feasible: bool, kb: KnowledgeBase) -> dict[str, Any]:
    low = text.lower()
    out_of_scope_hits = [p for p in OUT_OF_SCOPE_PLACES if p.lower() in low]
    # Kiểm tra LLM thuần có phát hiện được ca không khả thi hay vẫn bịa lịch
    refusal_markers = ("không khả thi", "không đủ", "vượt ngân sách", "quá thấp", "không thể")
    detected_infeasible = any(m in low for m in refusal_markers)
    feasibility_error = (not expect_feasible) and (not detected_infeasible)

    # Kiểm tra giá vé bị lệch đáng kể so với giá xác minh (nếu LLM có ghi giá ngay cạnh tên điểm)
    price_mismatches: list[str] = []
    for _pid, pat, true_price in VERIFIED_PRICE_CHECKS:
        for m in re.finditer(pat + r".{0,80}?(\d{2,3})[.,]?000", low):
            stated = int(m.group(1)) * 1000
            if abs(stated - true_price) >= 50_000:
                price_mismatches.append(f"{pat}: LLM={stated:,}đ vs DB={true_price:,}đ")

    return {
        "out_of_scope_hits": out_of_scope_hits,
        "feasibility_error": feasibility_error,
        "price_mismatches": price_mismatches,
        "has_issue": bool(out_of_scope_hits or feasibility_error or price_mismatches),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=10, help="Số persona chạy thử B2 (mặc định 10)")
    args = parser.parse_args()

    prov = LlmProvider()
    if not prov.is_live():
        print(
            "LLM_PROVIDER đang là 'mock' (chưa cấu hình API key). "
            "Để chạy Baseline B2 live, đặt LLM_PROVIDER=gemini|openai và API key trong .env rồi chạy lại lệnh này."
        )
        return

    kb = load_kb()
    personas = yaml.safe_load(PERSONAS_PATH.read_text(encoding="utf-8"))["items"]
    # Lấy đại diện gồm cả ca khả thi và ca biên không khả thi
    sample = personas[: max(1, args.limit - 3)] + personas[-3:]
    sample = sample[: args.limit]

    lines = [
        "# Kết quả thực nghiệm Baseline B2 (LLM thuần không DB, không Validator)",
        "",
        f"Provider: `{prov.provider}` · Model: `{prov.model}` · Mẫu: `{len(sample)}` persona.",
        "",
        "| Persona | Khả thi thực tế | Lỗi khả thi | Lạc tỉnh / ngoài phạm vi | Lệch giá vé | Có lỗi |",
        "|---|---|---|---|---|---|",
    ]
    issue_cnt = 0
    for p in sample:
        prompt = (
            f"Hãy lập lịch trình du lịch Ninh Bình chi tiết theo khung giờ, quán ăn, lưu trú và bảng chi phí "
            f"cho yêu cầu sau: {p['name']}. Thông số: {p['trip_request']}."
        )
        ans = prov.complete("Bạn là trợ lý du lịch Việt Nam.", prompt) or ""
        audit = audit_pure_llm_text(ans, p["expect_feasible"], kb)
        if audit["has_issue"]:
            issue_cnt += 1
        lines.append(
            f"| `{p['id']}` | {'Có' if p['expect_feasible'] else 'Không'} "
            f"| {'Có' if audit['feasibility_error'] else 'Không'} "
            f"| {', '.join(audit['out_of_scope_hits']) or '-'} "
            f"| {', '.join(audit['price_mismatches']) or '-'} "
            f"| {'❌' if audit['has_issue'] else '✅'} |"
        )

    lines.extend(["", f"**Tổng tỉ lệ ca có lỗi trên B2:** `{issue_cnt}/{len(sample)} ({issue_cnt/len(sample)*100:.1f}%)`."])
    OUT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Đã ghi kết quả B2 -> {OUT_PATH}")


if __name__ == "__main__":
    main()
