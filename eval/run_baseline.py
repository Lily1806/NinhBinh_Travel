"""Chạy đánh giá tự động Baseline Greedy trên toàn bộ 40 persona (`eval/personas/personas.yaml`)."""

from __future__ import annotations

import time
from pathlib import Path

import yaml

from engine.baseline_greedy import plan_greedy
from engine.models import TripRequest
from engine.repo import load_kb
from engine.validator import validate_itinerary

ROOT = Path(__file__).resolve().parent.parent
PERSONAS_PATH = ROOT / "eval" / "personas" / "personas.yaml"


def main() -> None:
    t0 = time.time()
    kb = load_kb()
    personas = yaml.safe_load(PERSONAS_PATH.read_text(encoding="utf-8"))["items"]
    print(f"Đã nạp KB ({len(kb.pois)} POI, {len(kb.restaurants)} quán, {len(kb.lodgings)} lưu trú) trong {time.time() - t0:.2f}s\n")

    passed_validator = 0
    matched_feasibility = 0
    must_ok_cnt = 0
    must_total_cnt = 0
    times_ms: list[float] = []

    print(f"{'ID':4s} | {'Dự kiến':8s} | {'KQ':10s} | {'Val':4s} | {'Chi phí / Ngân sách':24s} | {'POI':3s} | {'ms':5s} | Tiêu đề")
    print("-" * 110)
    for p in personas:
        req = TripRequest.model_validate(p["trip_request"])
        ts = time.time()
        it = plan_greedy(req, kb)
        dt_ms = (time.time() - ts) * 1000.0
        times_ms.append(dt_ms)

        val = validate_itinerary(it, kb)
        if val.ok:
            passed_validator += 1
        exp_f = p["expect_feasible"]
        got_f = it.status == "ok"
        if exp_f == got_f:
            matched_feasibility += 1

        poi_items = [x.ref_id for d in it.days for x in d.items if x.type == "poi"]
        if exp_f and req.must_visit:
            must_total_cnt += len(req.must_visit)
            must_ok_cnt += sum(1 for m in req.must_visit if m in poi_items)

        b = req.total_budget() or 0
        cost_str = f"{it.total_cost/1e6:.2f}M / {b/1e6:.2f}M" if got_f else f"INFEAS ({b/1e6:.2f}M)"
        print(
            f"{p['id']:4s} | {'OK' if exp_f else 'INFEAS':8s} | {it.status:10s} | {'PASS' if val.ok else 'FAIL':4s} | "
            f"{cost_str:24s} | {len(poi_items):3d} | {dt_ms:5.1f} | {p['title'][:48]}"
        )
        if not val.ok:
            for code, msg in val.violations:
                print(f"       -> VIOLATION [{code}]: {msg}")
        elif exp_f and not got_f:
            print(f"       -> REASONS: {it.infeasible_reasons}")

    print("-" * 110)
    print(f"Tổng kết Baseline Greedy ({len(personas)} personas):")
    print(f"  - Tỉ lệ qua Validator ràng buộc cứng H1–H12: {passed_validator}/{len(personas)} ({passed_validator/len(personas)*100:.1f}%)")
    print(f"  - Khớp kỳ vọng khả thi / không khả thi:      {matched_feasibility}/{len(personas)} ({matched_feasibility/len(personas)*100:.1f}%)")
    if must_total_cnt:
        print(f"  - Tỉ lệ must_visit (trên nhóm khả thi):      {must_ok_cnt}/{must_total_cnt} ({must_ok_cnt/must_total_cnt*100:.1f}%)")
    print(f"  - Thời gian trung bình / p95:                {sum(times_ms)/len(times_ms):.1f} ms / {sorted(times_ms)[int(len(times_ms)*0.95)]:.1f} ms")


if __name__ == "__main__":
    main()
