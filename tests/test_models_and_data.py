"""Unit tests cho Schema v2: vocab, giá theo nhóm, giờ mở cửa, confidence và kế thừa."""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from engine.models import (
    CostItem,
    Meta,
    OpeningHours,
    SeasonSchedule,
    SourceRef,
    SourceType,
    TripRequest,
)
from etl.validate_data import validate_all


def test_meta_confidence_rules() -> None:
    # confidence=low bắt buộc needs_review=True
    with pytest.raises(ValidationError):
        Meta(collected_at=date(2026, 12, 5), confidence="low", needs_review=False)
    # confidence=high bắt buộc có last_verified
    with pytest.raises(ValidationError):
        Meta(collected_at=date(2026, 12, 5), last_verified=None, confidence="high")
    ok = Meta(collected_at=date(2026, 12, 5), last_verified=date(2026, 12, 5), confidence="high", needs_review=False)
    assert ok.confidence == "high"


def test_source_url_required_for_web_sources() -> None:
    with pytest.raises(ValidationError):
        SourceRef(type=SourceType.official, accessed_at=date(2026, 12, 5))
    ref = SourceRef(type=SourceType.derived, accessed_at=date(2026, 12, 5), note="tổng hợp")
    assert ref.url is None


def test_opening_hours_seasonal_and_weekend() -> None:
    oh = OpeningHours(
        seasons=[
            SeasonSchedule(
                name="summer",
                months=[4, 5, 6, 7, 8, 9, 10],
                weekday=[("06:30", "17:00")],
                weekend=[("06:00", "17:00")],
                entry_close="16:30",
                site_close="19:30",
            ),
            SeasonSchedule(
                name="winter",
                months=[11, 12, 1, 2, 3],
                weekday=[("07:00", "16:30")],
                entry_close="16:00",
                site_close="18:30",
            ),
        ]
    )
    # 2026-06-13 là thứ Bảy (mùa hè)
    ivs, ec, sc = oh.schedule_for(date(2026, 6, 13))
    assert ivs == [(360, 1020)]
    assert ec == 990 and sc == 1170

    # 2026-12-15 là thứ Ba (mùa đông)
    ivs_w, ec_w, sc_w = oh.schedule_for(date(2026, 12, 15))
    assert ivs_w == [(420, 990)]
    assert ec_w == 960 and sc_w == 1110


def test_cost_item_vocab_and_group_rounding() -> None:
    # cost_type không có trong vocab.yaml -> lỗi
    with pytest.raises(ValidationError):
        CostItem(
            cost_type="ve_linh_tinh",
            label_vi="sai mã",
            billing_unit="per_person",
            price_adult=100000,
        )

    # Vé theo người (người lớn + trẻ em + người cao tuổi)
    ticket = CostItem(
        cost_type="admission_boat_combo",
        label_vi="Vé Tràng An",
        billing_unit="per_person",
        group_size=4,
        rounding_rule="shared_with_others",
        price_adult=300000,
        price_child=150000,
        price_senior=150000,
    )
    assert ticket.estimate_vnd(num_adults=2, num_children=1, num_seniors=1) == 900_000

    # Thuyền theo đò (2 người/đò, khách lẻ 3 người -> làm tròn lên 2 đò)
    boat = CostItem(
        cost_type="boat",
        label_vi="Đò Vân Long",
        billing_unit="per_boat",
        group_size=2,
        rounding_rule="ceil",
        price_min=80000,
        price_max=100000,
    )
    assert boat.estimate_vnd(num_adults=3) == 160_000
    assert boat.estimate_vnd(num_adults=3, use_max=True) == 200_000


def test_trip_request_budget_and_adults() -> None:
    r = TripRequest(budget_vnd=1_500_000, budget_scope="per_person", num_days=2, num_people=4, num_children=1, num_seniors=1)
    assert r.total_budget() == 6_000_000
    assert r.num_adults == 2


def test_staging_v2_validates_and_inheritance_works() -> None:
    rep = validate_all()
    assert len(rep.errors) == 0, f"Validation errors: {rep.errors}"
    assert len(rep.warnings) == 0, f"Validation warnings: {rep.warnings}"
    assert len(rep.pois) >= 40
    assert len(rep.restaurants) >= 80
    assert len(rep.lodgings) >= 60

    by_id = {p.id: p for p in rep.pois}
    # Kế thừa & ghi đè physical_level trên Hang Múa
    hm = by_id["hang-mua"]
    opt_peak = next(o for o in hm.options if o.id == "leo-dinh-ngoa-long")
    opt_base = next(o for o in hm.options if o.id == "tham-quan-chan-nui")
    assert hm.effective_physical_level(opt_peak) == 4  # kế thừa
    assert hm.effective_physical_level(opt_base) == 1  # ghi đè

    # Tràng An dùng tọa độ bến thuyền (entry_point primary) để routing
    ta = by_id["trang-an"]
    assert ta.routing_coords() == (20.252547, 105.917418)
