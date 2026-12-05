"""Kiểm thử hồi quy cho các module M4: Baseline B0 và bộ hậu kiểm Baseline B2."""

from __future__ import annotations

from engine.models import TripRequest
from engine.repo import load_kb
from eval.baselines.llm_pure_b2 import audit_pure_llm_text
from eval.baselines.static_b0 import plan_static_b0


def test_static_b0_generates_fixed_template_days() -> None:
    kb = load_kb()
    req = TripRequest(budget_vnd=4_000_000, num_days=2, num_people=2, transport_mode="car")
    it = plan_static_b0(req, kb)
    assert it.status == "ok"
    assert len(it.days) == 2
    pois = [x.ref_id for d in it.days for x in d.items if x.type == "poi"]
    assert "trang-an" in pois


def test_b2_pure_llm_audit_detects_out_of_scope_and_price_error() -> None:
    kb = load_kb()
    bad_text = "Ngày 1 đi Chùa Tam Chúc và Tràng An giá vé 120.000 đ/người."
    res = audit_pure_llm_text(bad_text, expect_feasible=False, kb=kb)
    assert res["has_issue"] is True
    assert "Chùa Tam Chúc" in res["out_of_scope_hits"]
    assert res["feasibility_error"] is True
    assert len(res["price_mismatches"]) >= 1
