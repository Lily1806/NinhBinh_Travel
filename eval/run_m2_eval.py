"""Đánh giá tự động Mốc M2 (chạy trên toàn bộ 40 persona + 100 câu parse test).

So sánh 4 biến thể phục vụ chương Thực nghiệm đồ án:
1. OR-Tools Full (cá nhân hoá + mùa/thời tiết + tối ưu đa ngày + break)
2. Baseline B1 (Greedy theo độ phổ biến & khoảng cách)
3. Ablation A1 (OR-Tools bỏ cá nhân hoá — chỉ dùng popularity)
4. Ablation A2 (OR-Tools bỏ mùa vụ & thời tiết)

Đo đồng thời:
- Tỉ lệ qua Validator ràng buộc cứng H1–H12 (mục tiêu 100%)
- Tỉ lệ must_visit (mục tiêu ≥ 95%)
- Thời gian sinh lịch trình trung bình & p95 (mục tiêu ≤ 15s)
- Chỉ số cá nhân hoá (khoảng cách Jaccard trung bình giữa các persona khả thi — càng cao càng đa dạng)
- Điểm cá nhân hoá trung bình, độ đa dạng thể loại, thời gian di chuyển nội tỉnh
- Tỉ lệ bịa đặt của Narrator (mục tiêu 0%)
- Độ chính xác trích xuất TripRequest trên 100 câu tiếng Việt (mục tiêu ≥ 90%)
"""

from __future__ import annotations

import time
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from engine.baseline_greedy import plan_greedy
from engine.models import Itinerary, TripRequest, hhmm_to_min
from engine.repo import KnowledgeBase, load_kb
from engine.scoring import load_scoring_config, score_all_pois
from engine.solver import plan_trip
from engine.validator import validate_itinerary
from llm.narrate import narrate_itinerary
from llm.parse import parse_trip_request

ROOT = Path(__file__).resolve().parent.parent
PERSONAS_PATH = ROOT / "eval" / "personas" / "personas.yaml"
PARSE_PATH = ROOT / "eval" / "parse_testset" / "utterances.yaml"
REPORT_PATH = ROOT / "eval" / "m2_eval_report.md"


def _eval_planner(
    name: str,
    fn,
    personas: list[dict[str, Any]],
    kb: KnowledgeBase,
    check_narrator: bool = False,
) -> dict[str, Any]:
    val_pass = 0
    feas_match = 0
    must_ok = 0
    must_tot = 0
    guard_fail = 0
    times_ms: list[float] = []
    poi_sets: list[set[str]] = []
    pers_scores: list[float] = []
    travel_ratios: list[float] = []
    cat_diversities: list[float] = []

    full_cfg = load_scoring_config()

    for p in personas:
        req = TripRequest.model_validate(p["trip_request"])
        t0 = time.time()
        it: Itinerary = fn(req, kb)
        dt = (time.time() - t0) * 1000.0
        times_ms.append(dt)

        val = validate_itinerary(it, kb)
        if val.ok:
            val_pass += 1
        if (it.status == "ok") == p["expect_feasible"]:
            feas_match += 1

        if check_narrator:
            _, g, _ = narrate_itinerary(it, kb)
            if not g.ok:
                guard_fail += 1

        if it.status == "ok":
            visited = [x.ref_id for d in it.days for x in d.items if x.type == "poi" and x.ref_id]
            vset = set(visited)
            poi_sets.append(vset)
            if p["expect_feasible"] and req.must_visit:
                must_tot += len(req.must_visit)
                must_ok += sum(1 for m in req.must_visit if m in vset)

            # Chấm điểm bằng bộ chấm điểm đầy đủ (thước đo chung công bằng giữa các phương án)
            sc_map = score_all_pois(req, kb, full_cfg)
            if visited:
                pers_scores.append(sum(sc_map[pid].score for pid in visited) / len(visited))
                cats = {kb.pois[pid].category for pid in visited}
                cat_diversities.append(len(cats) / len(visited))

            # Tỉ lệ thời gian di chuyển nội tỉnh / tổng thời gian hoạt động (poi + meal + travel)
            tr_m = 0
            act_m = 0
            for d in it.days:
                for x in d.items:
                    if x.type == "intercity":
                        continue
                    dur = max(0, hhmm_to_min(x.end) - hhmm_to_min(x.start))
                    act_m += dur
                    if x.type == "travel":
                        tr_m += dur
            if act_m > 0:
                travel_ratios.append(tr_m / act_m)

    # Khoảng cách Jaccard trung bình giữa các cặp persona khả thi (đo độ cá nhân hoá)
    jacc_dists: list[float] = []
    for i in range(len(poi_sets)):
        for j in range(i + 1, len(poi_sets)):
            u = poi_sets[i] | poi_sets[j]
            if u:
                jacc_dists.append(1.0 - len(poi_sets[i] & poi_sets[j]) / len(u))

    times_sorted = sorted(times_ms)
    return {
        "name": name,
        "val_pass_pct": val_pass / len(personas) * 100.0,
        "feas_match_pct": feas_match / len(personas) * 100.0,
        "must_pct": (must_ok / must_tot * 100.0) if must_tot else 100.0,
        "mean_ms": sum(times_ms) / len(times_ms),
        "p95_ms": times_sorted[int(len(times_sorted) * 0.95)],
        "avg_poi_score": sum(pers_scores) / len(pers_scores) if pers_scores else 0.0,
        "jaccard_dist": sum(jacc_dists) / len(jacc_dists) if jacc_dists else 0.0,
        "travel_ratio_pct": (sum(travel_ratios) / len(travel_ratios) * 100.0) if travel_ratios else 0.0,
        "cat_diversity": sum(cat_diversities) / len(cat_diversities) if cat_diversities else 0.0,
        "hallucination_pct": guard_fail / len(personas) * 100.0,
    }


def _eval_parser(kb: KnowledgeBase) -> dict[str, Any]:
    utts = yaml.safe_load(PARSE_PATH.read_text(encoding="utf-8"))["items"]
    exact_all = 0
    field_hits: dict[str, int] = {}
    field_tots: dict[str, int] = {}
    mismatches: list[str] = []

    check_fields = [
        "budget_vnd", "budget_scope", "num_days", "num_people", "num_children",
        "must_visit", "avoid", "transport_mode", "group_type", "vegetarian",
        "pace", "lodging_pref", "missing_fields", "unmatched_places",
    ]
    for u in utts:
        got = parse_trip_request(u["text"], kb).request
        exp = u["expected"]
        all_ok = True
        for f in check_fields:
            if f not in exp:
                continue
            field_tots[f] = field_tots.get(f, 0) + 1
            gv = getattr(got, f)
            ev = exp[f]
            if isinstance(ev, list):
                ok = set(gv) == set(ev)
            else:
                ok = gv == ev
            if ok:
                field_hits[f] = field_hits.get(f, 0) + 1
            else:
                all_ok = False
                mismatches.append(f"{u['id']}.{f}: got={gv!r} != exp={ev!r}")
        if all_ok:
            exact_all += 1

    per_field = {f: field_hits.get(f, 0) / field_tots[f] * 100.0 for f in field_tots}
    return {
        "total": len(utts),
        "exact_pct": exact_all / len(utts) * 100.0,
        "per_field": per_field,
        "mismatches": mismatches[:10],
    }


def main() -> None:
    kb = load_kb()
    personas = yaml.safe_load(PERSONAS_PATH.read_text(encoding="utf-8"))["items"]

    print("Đang chạy đánh giá M2 (OR-Tools Full, Baseline Greedy, Ablation A1/A2, Parser 100 câu)...")
    r_full = _eval_planner("OR-Tools Full", lambda r, k: plan_trip(r, k, time_limit_ms=600), personas, kb, check_narrator=True)
    r_greedy = _eval_planner("Baseline B1 (Greedy)", plan_greedy, personas, kb)
    r_no_pers = _eval_planner(
        "Ablation A1 (No Personalization)",
        lambda r, k: plan_trip(r, k, load_scoring_config(disable_personalization=True), time_limit_ms=600),
        personas,
        kb,
    )
    r_no_sea = _eval_planner(
        "Ablation A2 (No Season/Weather)",
        lambda r, k: plan_trip(r, k, load_scoring_config(disable_season_weather=True), time_limit_ms=600),
        personas,
        kb,
    )
    p_res = _eval_parser(kb)

    rows = [r_full, r_greedy, r_no_pers, r_no_sea]
    lines = [
        "# Báo cáo đánh giá tự động — Mốc M2",
        "",
        f"Ngày chạy: **{date.today()}** · Tập dữ liệu: **{len(kb.pois)} POI, {len(kb.restaurants)} quán ăn, {len(kb.lodgings)} lưu trú** · **{len(personas)} personas** · **{p_res['total']} câu parse test**.",
        "",
        "## 1. So sánh thuật toán & Ablation trên 40 persona",
        "",
        "| Phương án | Qua Validator | Khớp khả thi | Must-visit | Điểm cá nhân hoá TB | Jaccard (đa dạng persona) | Tỉ lệ di chuyển | Đa dạng thể loại | p95 (ms) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| **{r['name']}** | {r['val_pass_pct']:.1f}% | {r['feas_match_pct']:.1f}% | {r['must_pct']:.1f}% "
            f"| {r['avg_poi_score']:.3f} | {r['jaccard_dist']:.3f} | {r['travel_ratio_pct']:.1f}% "
            f"| {r['cat_diversity']:.3f} | {r['p95_ms']:.0f} |"
        )

    lines.extend(
        [
            "",
            "## 2. Kiểm tra mục tiêu nghiệm thu (Mục 11.1)",
            "",
            f"- **Qua validator ràng buộc cứng H1–H12:** `{r_full['val_pass_pct']:.1f}%` (ngưỡng 100%) {'✅' if r_full['val_pass_pct'] == 100.0 else '❌'}",
            f"- **Tỉ lệ địa điểm khách chỉ định (`must_visit`):** `{r_full['must_pct']:.1f}%` (ngưỡng ≥ 95%) {'✅' if r_full['must_pct'] >= 95.0 else '❌'}",
            f"- **Thời gian sinh lịch trình (p95):** `{r_full['p95_ms']/1000.0:.2f} giây` (ngưỡng ≤ 15 giây) {'✅' if r_full['p95_ms'] <= 15000 else '❌'}",
            f"- **Tỉ lệ LLM/Narrator bịa địa điểm hoặc giá:** `{r_full['hallucination_pct']:.1f}%` (ngưỡng 0%) {'✅' if r_full['hallucination_pct'] == 0.0 else '❌'}",
            f"- **Trích xuất `TripRequest` chính xác trọn câu (100 câu):** `{p_res['exact_pct']:.1f}%` (ngưỡng ≥ 90%) {'✅' if p_res['exact_pct'] >= 90.0 else '❌'}",
            "",
            "## 3. Chi tiết độ chính xác trích xuất `/parse` theo từng trường",
            "",
            "| Trường | Độ chính xác |",
            "|---|---:|",
        ]
    )
    for f, pct in sorted(p_res["per_field"].items()):
        lines.append(f"| `{f}` | {pct:.1f}% |")

    if p_res["mismatches"]:
        lines.append("")
        lines.append("### Một số ca lệch trên `/parse` (tối đa 10)")
        for m in p_res["mismatches"]:
            lines.append(f"- `{m}`")

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"\nĐã lưu báo cáo -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
