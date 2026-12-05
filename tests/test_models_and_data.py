"""Unit tests cho Pydantic models, kiểm tra dữ liệu và ràng buộc provenance."""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from engine.models import Meta, OpeningHours, SourceRef, SourceType, TripRequest
from etl.validate_data import validate_all


def test_meta_low_confidence_requires_review() -> None:
    with pytest.raises(ValidationError):
        Meta(collected_at=date(2026, 12, 5), confidence="low", needs_review=False)


def test_source_url_required_for_web_sources() -> None:
    with pytest.raises(ValidationError):
        SourceRef(type=SourceType.official, accessed_at=date(2026, 12, 5))
    # derived/field_survey/phone không bắt buộc url
    ref = SourceRef(type=SourceType.derived, accessed_at=date(2026, 12, 5), note="tổng hợp")
    assert ref.url is None


def test_opening_hours_seasonal_and_last_entry() -> None:
    oh = OpeningHours(
        default=[("07:00", "17:00")],
        last_entry="16:00",
        seasonal=[
            {"months": [11, 12, 1, 2], "intervals": [("07:30", "16:30")], "last_entry": "15:30"}
        ],
    )
    iv_summer, last_summer = oh.intervals_for(date(2026, 6, 15))
    assert iv_summer == [(420, 1020)]
    assert last_summer == 960

    iv_winter, last_winter = oh.intervals_for(date(2026, 12, 15))
    assert iv_winter == [(450, 990)]
    assert last_winter == 930


def test_trip_request_total_budget() -> None:
    r_total = TripRequest(budget_vnd=3_000_000, budget_scope="total", num_days=2, num_people=2)
    assert r_total.total_budget() == 3_000_000

    r_pp = TripRequest(budget_vnd=1_500_000, budget_scope="per_person", num_days=2, num_people=3)
    assert r_pp.total_budget() == 4_500_000


def test_staging_data_validates_with_zero_errors() -> None:
    rep = validate_all()
    assert len(rep.errors) == 0, f"Validation errors: {rep.errors}"
    assert len(rep.pois) >= 15
    assert len(rep.zones) >= 5
