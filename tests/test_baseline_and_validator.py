"""Kiểm thử Baseline Greedy và Validator ràng buộc cứng H1–H12 trên bộ 40 persona."""

from __future__ import annotations

from pathlib import Path

import yaml

from engine.baseline_greedy import plan_greedy
from engine.models import TripRequest
from engine.repo import load_kb
from engine.validator import validate_itinerary

ROOT = Path(__file__).resolve().parent.parent


def test_baseline_passes_validator_on_all_40_personas() -> None:
    kb = load_kb()
    personas = yaml.safe_load((ROOT / "eval" / "personas" / "personas.yaml").read_text(encoding="utf-8"))["items"]
    assert len(personas) == 40

    for p in personas:
        req = TripRequest.model_validate(p["trip_request"])
        it = plan_greedy(req, kb)
        val = validate_itinerary(it, kb)
        assert val.ok, f"{p['id']} failed validator: {val.violations}"
        if p["expect_feasible"]:
            assert it.status == "ok", f"{p['id']} expected ok, got infeasible: {it.infeasible_reasons}"
        else:
            assert it.status == "infeasible", f"{p['id']} expected infeasible, got ok"


def test_elderly_hang_mua_uses_low_physical_option() -> None:
    kb = load_kb()
    req = TripRequest(
        budget_vnd=7_500_000,
        budget_scope="total",
        num_days=2,
        num_people=4,
        num_seniors=4,
        must_visit=["hang-mua", "tam-coc"],
        transport_mode="rental_car_driver",
        group_type="nguoi_lon_tuoi",
        activity_level=2,
    )
    it = plan_greedy(req, kb)
    assert it.status == "ok"
    hm = next(x for d in it.days for x in d.items if x.ref_id == "hang-mua")
    assert hm.option_id == "tham-quan-chan-nui"
