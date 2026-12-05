"""CLI lập lịch trực tiếp từ dòng lệnh: `uv run python -m engine.plan P01` hoặc file JSON."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from engine.models import TripRequest
from engine.repo import load_kb
from engine.solver import plan_trip
from engine.validator import validate_itinerary

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Lập lịch du lịch Ninh Bình bằng OR-Tools TOPTW")
    parser.add_argument("target", help="Mã persona (vd P01) hoặc đường dẫn file JSON TripRequest")
    parser.add_argument("--json", action="store_true", help="In JSON đầy đủ")
    args = parser.parse_args()

    kb = load_kb()
    p_path = Path(args.target)
    if p_path.exists():
        raw = json.loads(p_path.read_text(encoding="utf-8"))
        req = TripRequest.model_validate(raw)
    else:
        personas = yaml.safe_load((ROOT / "eval" / "personas" / "personas.yaml").read_text(encoding="utf-8"))["items"]
        hit = next((x for x in personas if x["id"] == args.target), None)
        if not hit:
            raise SystemExit(f"Không tìm thấy persona '{args.target}'")
        req = TripRequest.model_validate(hit["trip_request"])

    it = plan_trip(req, kb)
    val = validate_itinerary(it, kb)
    if args.json:
        print(it.model_dump_json(indent=2))
        return

    print(f"Itinerary {it.id} | status={it.status} | validator={'PASS' if val.ok else 'FAIL'}")
    if it.status == "infeasible":
        print("Lý do:", it.infeasible_reasons)
        print("Đề xuất:", it.suggestions)
        return
    print(f"Tổng chi phí: {it.total_cost:,} đ / Ngân sách: {it.budget:,} đ | Chi tiết: {it.cost_breakdown}")
    for d in it.days:
        print(f"\n--- Ngày {d.day_index} ({d.date}) | Lưu trú: {d.lodging_id or 'Không'} ---")
        for item in d.items:
            c_str = f" | {item.cost_vnd:,} đ" if item.cost_vnd else ""
            print(f"  {item.start}-{item.end} [{item.type:9s}] {item.name}{c_str}")
            if item.why:
                print(f"      Vì sao: {'; '.join(item.why)}")
    if it.warnings:
        print("\nCảnh báo:")
        for w in it.warnings:
            print(f"  - [{w.severity}] {w.message}")


if __name__ == "__main__":
    main()
