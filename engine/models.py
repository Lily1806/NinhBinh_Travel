"""Mô hình dữ liệu v2 (Pydantic v2) dùng chung cho toàn hệ thống.

Các nguyên tắc thiết kế đã chốt:
1. Từ vựng kiểm soát tập trung tại `config/vocab.yaml` (không cho phép tự đặt mã ngoài danh sách).
2. Giá vé chỉ khai báo một nguồn duy nhất ở cấp `PoiOption.costs`; `Poi.ancillary_costs` chỉ chứa phụ phí
   cấp điểm (gửi xe, hướng dẫn viên, tip).
3. Chính sách giá (`PricingPolicy`) và giờ mở cửa theo mùa/ngày trong tuần (`OpeningHours` + `option.latest_start`)
   có cấu trúc để máy đọc và validator kiểm tra mâu thuẫn (`latest_start + duration <= site_close`).
4. Độ tin cậy theo từng trường (`field_confidence`); quy ước `high` CHỈ được phép khi đã có `meta.last_verified`.
5. Kế thừa rõ ràng: `PoiOption.physical_level` và `PoiOption.rain_ok` nếu để `None` sẽ kế thừa từ `Poi`,
   nếu có giá trị sẽ ghi đè.
6. `Poi` không lặp trường `interests`; khớp sở thích qua ánh xạ `category` + `tags` trong `config/vocab.yaml`.
"""

from __future__ import annotations

import math
import re
from datetime import date as Date
from datetime import time
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from engine.vocab import allowed_set

Confidence = Literal["high", "medium", "low"]
Region = Literal["ninh_binh_cu", "ha_nam_cu", "nam_dinh_cu"]
Weekday = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
WEEKDAYS: tuple[str, ...] = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
HHMM = str  # "07:30"


class SourceType(str, Enum):
    official = "official"
    government = "government"
    osm = "osm"
    wiki = "wiki"
    news = "news"
    blog = "blog"
    ota = "ota"
    review = "review"
    field_survey = "field_survey"
    phone = "phone"
    derived = "derived"
    other = "other"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


# ---------------------------------------------------------------------------
# Tiện ích giờ
# ---------------------------------------------------------------------------


def parse_hhmm(s: str) -> time:
    h, m = s.split(":")
    hh, mm = int(h), int(m)
    if hh == 24 and mm == 0:
        return time(23, 59)
    return time(hh, mm)


def hhmm_to_min(s: str) -> int:
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def min_to_hhmm(m: float) -> str:
    mins = round(m)
    return f"{mins // 60:02d}:{mins % 60:02d}"


# ---------------------------------------------------------------------------
# Nguồn & metadata (field-level confidence + ràng buộc last_verified)
# ---------------------------------------------------------------------------


class SourceRef(StrictModel):
    url: str | None = None
    type: SourceType
    title: str | None = None
    accessed_at: Date
    note: str | None = None

    @model_validator(mode="after")
    def _url_required(self) -> SourceRef:
        if self.type not in (SourceType.field_survey, SourceType.phone, SourceType.derived) and not self.url:
            raise ValueError(f"source type {self.type.value} cần có url")
        return self


class Meta(StrictModel):
    collected_at: Date
    last_verified: Date | None = None
    confidence: Confidence
    needs_review: bool = True
    derived_fields: list[str] = Field(default_factory=list)
    review_notes: str | None = None
    status: Literal["active", "temporarily_closed", "closed", "unknown"] = "active"

    @model_validator(mode="after")
    def _check_confidence_rules(self) -> Meta:
        if self.confidence == "low" and not self.needs_review:
            raise ValueError("confidence=low bắt buộc needs_review=true")
        if self.confidence == "high" and self.last_verified is None:
            raise ValueError("confidence=high chỉ được đặt khi đã có last_verified")
        return self


class Provenanced(StrictModel):
    """Lớp cơ sở cho bản ghi có nguồn và độ tin cậy theo từng trường."""

    sources: dict[str, SourceRef] = Field(default_factory=dict)
    field_sources: dict[str, list[str]] = Field(default_factory=dict)
    field_confidence: dict[str, Confidence] = Field(default_factory=dict)
    meta: Meta

    @model_validator(mode="after")
    def _check_provenance(self) -> Provenanced:
        for field, keys in self.field_sources.items():
            for k in keys:
                if k not in self.sources:
                    raise ValueError(f"field_sources[{field}] tham chiếu nguồn không tồn tại: {k}")
        if self.meta.last_verified is None:
            bad = [f for f, c in self.field_confidence.items() if c == "high"]
            if bad:
                raise ValueError(
                    f"field_confidence không được đặt 'high' khi last_verified=null: {bad}"
                )
        return self

    @property
    def primary_source(self) -> SourceRef | None:
        return next(iter(self.sources.values()), None)


# ---------------------------------------------------------------------------
# Giờ mở cửa theo mùa & theo ngày trong tuần
# ---------------------------------------------------------------------------


class SeasonSchedule(StrictModel):
    """Lịch mở cửa theo mùa (hè / đông / quanh năm), tách ngày thường và cuối tuần."""

    name: str  # vd: all_year, summer, winter
    months: list[int]
    weekday: list[tuple[HHMM, HHMM]]
    weekend: list[tuple[HHMM, HHMM]] | None = None
    by_weekday: dict[Weekday, list[tuple[HHMM, HHMM]]] = Field(default_factory=dict)
    entry_close: HHMM | None = None  # giờ ngừng bán vé / ngừng nhận khách vào
    site_close: HHMM | None = None   # giờ đóng khu / giờ thuyền cuối phải về bến
    note: str | None = None

    @field_validator("months")
    @classmethod
    def _valid_months(cls, v: list[int]) -> list[int]:
        if not v or any(m < 1 or m > 12 for m in v):
            raise ValueError("months phải nằm trong 1..12")
        return v

    @model_validator(mode="after")
    def _check_intervals(self) -> SeasonSchedule:
        def chk(ivs: list[tuple[str, str]]) -> None:
            for a, b in ivs:
                if hhmm_to_min(a) >= hhmm_to_min(b):
                    raise ValueError(f"khoảng giờ không hợp lệ {a}-{b}")

        chk(self.weekday)
        if self.weekend:
            chk(self.weekend)
        for ivs in self.by_weekday.values():
            chk(ivs)
        if self.entry_close and self.site_close and hhmm_to_min(self.entry_close) > hhmm_to_min(self.site_close):
            raise ValueError(f"entry_close ({self.entry_close}) > site_close ({self.site_close})")
        return self

    def effective_site_close_min(self, is_weekend: bool = False) -> int:
        if self.site_close:
            return hhmm_to_min(self.site_close)
        ivs = self.weekend if (is_weekend and self.weekend) else self.weekday
        return max(hhmm_to_min(b) for _, b in ivs)

    def effective_entry_close_min(self, is_weekend: bool = False) -> int:
        if self.entry_close:
            return hhmm_to_min(self.entry_close)
        return self.effective_site_close_min(is_weekend)


class OpeningHours(StrictModel):
    """Giờ mở cửa đọc được bằng máy, hỗ trợ lịch theo mùa và theo ngày trong tuần."""

    always_open: bool = False
    unknown: bool = False
    seasons: list[SeasonSchedule] = Field(default_factory=list)
    closed_weekdays: list[Weekday] = Field(default_factory=list)
    closed_dates: list[Date] = Field(default_factory=list)
    note: str | None = None

    @model_validator(mode="after")
    def _check(self) -> OpeningHours:
        if not (self.always_open or self.unknown or self.seasons):
            raise ValueError("open_hours rỗng: khai báo seasons hoặc đặt always_open/unknown=true")
        if self.seasons:
            seen: set[int] = set()
            for s in self.seasons:
                overlap = seen & set(s.months)
                if overlap:
                    raise ValueError(f"các mùa trong open_hours bị trùng tháng: {sorted(overlap)}")
                seen.update(s.months)
        return self

    def season_for_month(self, month: int) -> SeasonSchedule | None:
        for s in self.seasons:
            if month in s.months:
                return s
        return self.seasons[0] if self.seasons else None

    def schedule_for(self, d: Date) -> tuple[list[tuple[int, int]], int | None, int | None]:
        """Trả về (khoảng mở cửa [phút], entry_close [phút], site_close [phút])."""
        wd = WEEKDAYS[d.weekday()]
        if d in self.closed_dates or wd in self.closed_weekdays:
            return [], None, None
        if self.always_open:
            return [(0, 24 * 60 - 1)], None, 24 * 60 - 1
        s = self.season_for_month(d.month)
        if not s:
            return [], None, None
        is_we = d.weekday() >= 5
        if wd in s.by_weekday:
            ivs = s.by_weekday[wd]
        elif is_we and s.weekend:
            ivs = s.weekend
        else:
            ivs = s.weekday
        parsed = [(hhmm_to_min(a), hhmm_to_min(b)) for a, b in ivs]
        return parsed, s.effective_entry_close_min(is_we), s.effective_site_close_min(is_we)


# ---------------------------------------------------------------------------
# Chính sách giá & chi phí theo nhóm / đối tượng
# ---------------------------------------------------------------------------


class PricingPolicy(StrictModel):
    """Quy tắc tính vé trẻ em / người cao tuổi có cấu trúc để code tính tự động."""

    child_free_below_cm: int | None = None
    child_range_cm: tuple[int, int] | None = None
    child_free_below_age: int | None = None
    child_range_age: tuple[int, int] | None = None
    senior_min_age: int | None = None
    senior_requires_id: bool | None = None
    student_discount: bool | None = None
    note: str | None = None

    @model_validator(mode="after")
    def _check_ranges(self) -> PricingPolicy:
        if self.child_range_cm and self.child_range_cm[0] >= self.child_range_cm[1]:
            raise ValueError("child_range_cm không hợp lệ")
        if self.child_range_age and self.child_range_age[0] >= self.child_range_age[1]:
            raise ValueError("child_range_age không hợp lệ")
        return self


class CostItem(StrictModel):
    """Một khoản chi phí chuẩn hoá (nạp vào bảng `poi_cost`).

    - `group_size`: số NGƯỜI tối đa trên 1 đơn vị tính phí (vd 4 người/thuyền, 2 người/xe máy, 5 người/ô tô).
    - `rounding_rule`: cách tính số đơn vị khi số khách lẻ (`ceil`, `floor`, `exact`, `shared_with_others`).
    - Nếu `billing_unit == 'per_person'`: khai báo `price_adult`, `price_child`, `price_senior`, `price_student`.
    - Nếu `billing_unit` là `per_boat`, `per_vehicle`, `per_group`, `per_room`...: khai báo `price_min`, `price_max`.
    """

    cost_type: str
    label_vi: str
    billing_unit: str
    group_size: int | None = Field(default=None, ge=1)
    rounding_rule: str = "exact"
    mandatory: bool = True

    # Giá theo nhóm đối tượng (khi billing_unit = per_person)
    price_adult: int | None = Field(default=None, ge=0)
    price_child: int | None = Field(default=None, ge=0)
    price_senior: int | None = Field(default=None, ge=0)
    price_student: int | None = Field(default=None, ge=0)

    # Khoảng giá trên 1 đơn vị (khi per_boat / per_vehicle / per_group hoặc khi giá dao động)
    price_min: int | None = Field(default=None, ge=0)
    price_max: int | None = Field(default=None, ge=0)
    note: str | None = None

    @field_validator("cost_type")
    @classmethod
    def _valid_cost_type(cls, v: str) -> str:
        if v not in allowed_set("cost_types"):
            raise ValueError(f"cost_type '{v}' không có trong config/vocab.yaml")
        return v

    @field_validator("billing_unit")
    @classmethod
    def _valid_billing_unit(cls, v: str) -> str:
        if v not in allowed_set("billing_units"):
            raise ValueError(f"billing_unit '{v}' không có trong config/vocab.yaml")
        return v

    @field_validator("rounding_rule")
    @classmethod
    def _valid_rounding_rule(cls, v: str) -> str:
        if v not in allowed_set("rounding_rules"):
            raise ValueError(f"rounding_rule '{v}' không có trong config/vocab.yaml")
        return v

    @model_validator(mode="after")
    def _check_prices(self) -> CostItem:
        if self.price_min is not None and self.price_max is not None and self.price_min > self.price_max:
            raise ValueError("price_min > price_max")
        if self.billing_unit in ("per_boat", "per_vehicle", "per_room") and self.group_size is None:
            raise ValueError(f"billing_unit={self.billing_unit} bắt buộc có group_size (số người tối đa / đơn vị)")
        if self.billing_unit == "per_person":
            if self.price_adult is None and self.price_min is None:
                raise ValueError("billing_unit=per_person cần price_adult hoặc price_min")
        else:
            if self.price_min is None and self.price_max is None:
                raise ValueError(f"billing_unit={self.billing_unit} cần price_min / price_max")
        return self

    def estimate_vnd(
        self,
        num_adults: int,
        num_children: int = 0,
        num_seniors: int = 0,
        use_max: bool = False,
    ) -> int:
        """Tính chi phí cho nhóm khách (đã xử lý khách lẻ theo `group_size` và `rounding_rule`)."""
        total_people = max(num_adults + num_children + num_seniors, 0)
        if total_people == 0:
            return 0
        if self.billing_unit == "per_person":
            adult_p = self.price_adult if self.price_adult is not None else (
                self.price_max if (use_max and self.price_max is not None) else (self.price_min or 0)
            )
            child_p = self.price_child if self.price_child is not None else adult_p
            senior_p = self.price_senior if self.price_senior is not None else adult_p
            return num_adults * adult_p + num_children * child_p + num_seniors * senior_p

        unit_p = (
            self.price_max
            if (use_max and self.price_max is not None)
            else (self.price_min if self.price_min is not None else (self.price_max or 0))
        )
        if self.billing_unit == "per_group":
            if self.group_size:
                units = math.ceil(total_people / self.group_size)
            else:
                units = 1
            return units * unit_p

        if self.billing_unit in ("per_boat", "per_vehicle", "per_room"):
            cap = self.group_size or 1
            if self.rounding_rule == "ceil":
                units = math.ceil(total_people / cap)
            elif self.rounding_rule == "floor":
                units = max(1, total_people // cap)
            elif self.rounding_rule == "shared_with_others":
                units = max(1, math.ceil(total_people / cap))
            else:
                units = math.ceil(total_people / cap)
            return units * unit_p

        return unit_p


# ---------------------------------------------------------------------------
# Thành phần cấu trúc bổ sung cho POI
# ---------------------------------------------------------------------------


class EntryPoint(StrictModel):
    id: str
    type: str
    name_vi: str
    lat: float
    lon: float
    is_primary: bool = False
    note: str | None = None

    @field_validator("type")
    @classmethod
    def _valid_type(cls, v: str) -> str:
        if v not in allowed_set("entry_point_types"):
            raise ValueError(f"entry_point.type '{v}' không có trong config/vocab.yaml")
        return v


class QueueWaitMin(StrictModel):
    weekday: int = Field(ge=0)
    weekend: int = Field(ge=0)
    holiday: int = Field(ge=0)
    note: str | None = None


class ClosureCondition(StrictModel):
    condition: str
    impact: str
    note: str | None = None

    @field_validator("condition")
    @classmethod
    def _valid_cond(cls, v: str) -> str:
        if v not in allowed_set("closure_conditions"):
            raise ValueError(f"closure condition '{v}' không có trong config/vocab.yaml")
        return v

    @field_validator("impact")
    @classmethod
    def _valid_impact(cls, v: str) -> str:
        if v not in allowed_set("closure_impacts"):
            raise ValueError(f"closure impact '{v}' không có trong config/vocab.yaml")
        return v


class Accessibility(StrictModel):
    wheelchair_accessible: bool | None = None
    elderly_friendly: bool | None = None
    stroller_friendly: bool | None = None
    step_count_approx: int | None = Field(default=None, ge=0)
    note: str | None = None


class CrowdPattern(StrictModel):
    """Mức đông theo khung giờ thống nhất từ `config/vocab.yaml` (1=vắng, 2=vừa, 3=đông)."""

    weekday: dict[str, int]
    weekend: dict[str, int]
    holiday: dict[str, int]
    note: str | None = None

    @model_validator(mode="after")
    def _check_slots_and_levels(self) -> CrowdPattern:
        valid_slots = allowed_set("time_slots")
        for label, mapping in (("weekday", self.weekday), ("weekend", self.weekend), ("holiday", self.holiday)):
            for slot, lvl in mapping.items():
                if slot not in valid_slots:
                    raise ValueError(f"crowd_pattern.{label} chứa khung giờ không hợp lệ: '{slot}'")
                if lvl not in (1, 2, 3):
                    raise ValueError(f"crowd_pattern.{label}.{slot} phải là 1, 2 hoặc 3")
        return self


# ---------------------------------------------------------------------------
# POI & PoiOption (một nguồn giá duy nhất ở option; kế thừa physical_level & rain_ok)
# ---------------------------------------------------------------------------


class PoiOption(StrictModel):
    """Biến thể tham quan trong một POI.

    Quy tắc kế thừa: `physical_level` và `rain_ok` nếu để `None` sẽ kế thừa từ `Poi`,
    nếu khai báo sẽ ghi đè giá trị mặc định của `Poi`.
    """

    id: str
    name_vi: str
    duration_min: int = Field(gt=0)
    duration_range: tuple[int, int] | None = None
    latest_start: HHMM | None = None
    latest_start_by_season: dict[str, HHMM] = Field(default_factory=dict)
    physical_level: int | None = Field(default=None, ge=1, le=5)
    rain_ok: bool | None = None
    costs: list[CostItem] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
    is_default: bool = False
    note: str | None = None

    def effective_latest_start_min(self, season_name: str | None) -> int | None:
        if season_name and season_name in self.latest_start_by_season:
            return hhmm_to_min(self.latest_start_by_season[season_name])
        if self.latest_start:
            return hhmm_to_min(self.latest_start)
        return None


class Poi(Provenanced):
    id: str
    name_vi: str
    name_en: str | None = None
    aliases: list[str] = Field(default_factory=list)
    region: Region = "ninh_binh_cu"
    zone_id: str | None = None
    parent_id: str | None = None
    category: str
    tags: list[str] = Field(default_factory=list)
    description_vi: str | None = None

    lat: float
    lon: float
    entry_points: list[EntryPoint] = Field(default_factory=list)
    address: str | None = None
    ward_new: str | None = None
    commune_old: str | None = None
    district_old: str | None = None

    phone: str | None = None
    website: str | None = None
    booking_url: str | None = None

    open_hours: OpeningHours
    pricing_policy: PricingPolicy = Field(default_factory=PricingPolicy)
    options: list[PoiOption] = Field(min_length=1)
    ancillary_costs: list[CostItem] = Field(default_factory=list)

    best_time_of_day: list[str] = Field(default_factory=list)
    month_scores: dict[int, int] = Field(default_factory=dict)
    crowd_pattern: CrowdPattern | None = None
    queue_wait_min: QueueWaitMin | None = None
    closure_conditions: list[ClosureCondition] = Field(default_factory=list)

    indoor_outdoor: Literal["indoor", "outdoor", "mixed"] | None = None
    physical_level: int = Field(ge=1, le=5)
    rain_ok: bool
    suitable_for: list[str] = Field(default_factory=list)
    not_suitable_for: list[str] = Field(default_factory=list)
    accessibility: Accessibility = Field(default_factory=Accessibility)
    popularity: int = Field(ge=1, le=5)

    parking_info: str | None = None
    dress_code: str | None = None
    notes: str | None = None
    tips: list[str] = Field(default_factory=list)

    osm_id: str | None = None
    wikidata_id: str | None = None
    google_place_id: str | None = None

    @field_validator("id")
    @classmethod
    def _slug(cls, v: str) -> str:
        if not re.fullmatch(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", v):
            raise ValueError(f"id phải là slug a-z0-9-_: {v}")
        return v

    @field_validator("category")
    @classmethod
    def _valid_category(cls, v: str) -> str:
        if v not in allowed_set("categories"):
            raise ValueError(f"category '{v}' không có trong config/vocab.yaml")
        return v

    @field_validator("tags")
    @classmethod
    def _valid_tags(cls, v: list[str]) -> list[str]:
        allowed = allowed_set("tags")
        bad = [t for t in v if t not in allowed]
        if bad:
            raise ValueError(f"tags không có trong config/vocab.yaml: {bad}")
        return v

    @field_validator("best_time_of_day")
    @classmethod
    def _valid_time_slots(cls, v: list[str]) -> list[str]:
        allowed = allowed_set("time_slots")
        bad = [t for t in v if t not in allowed]
        if bad:
            raise ValueError(f"best_time_of_day không có trong config/vocab.yaml: {bad}")
        return v

    @field_validator("suitable_for", "not_suitable_for")
    @classmethod
    def _valid_groups(cls, v: list[str]) -> list[str]:
        allowed = allowed_set("suitable_for")
        bad = [g for g in v if g not in allowed]
        if bad:
            raise ValueError(f"suitable_for/not_suitable_for không hợp lệ: {bad}")
        return v

    @field_validator("month_scores")
    @classmethod
    def _valid_month_scores(cls, v: dict[int, int]) -> dict[int, int]:
        if v:
            if set(v.keys()) != set(range(1, 13)):
                raise ValueError("month_scores phải có đủ 12 tháng (1..12)")
            for m, sc in v.items():
                if sc < 1 or sc > 5:
                    raise ValueError(f"month_scores[{m}]={sc} phải trong 1..5")
        return v

    @model_validator(mode="after")
    def _check_poi_consistency(self) -> Poi:
        # 1. Đúng 1 option mặc định
        defaults = [o for o in self.options if o.is_default]
        if len(defaults) != 1:
            raise ValueError(f"POI '{self.id}' phải có đúng 1 option với is_default=true (hiện có {len(defaults)})")
        # 2. Không lặp mã option
        opt_ids = [o.id for o in self.options]
        if len(opt_ids) != len(set(opt_ids)):
            raise ValueError(f"POI '{self.id}' có trùng option id")
        # 3. ancillary_costs không chứa vé vào cửa chính (để tránh trùng nguồn giá)
        for c in self.ancillary_costs:
            if c.cost_type in ("admission", "admission_boat_combo"):
                raise ValueError(
                    f"POI '{self.id}': cost_type={c.cost_type} phải đặt trong options[].costs, không đặt ở ancillary_costs"
                )
        # 4. Kiểm tra nhất quán giờ: latest_start + duration_min <= site_close theo từng mùa
        if not self.open_hours.always_open and not self.open_hours.unknown:
            for s in self.open_hours.seasons:
                site_close = s.effective_site_close_min(is_weekend=False)
                entry_close = s.effective_entry_close_min(is_weekend=False)
                for opt in self.options:
                    ls = opt.effective_latest_start_min(s.name)
                    if ls is not None:
                        if ls > entry_close:
                            raise ValueError(
                                f"POI '{self.id}' option '{opt.id}' mùa '{s.name}': "
                                f"latest_start ({min_to_hhmm(ls)}) > entry_close ({min_to_hhmm(entry_close)})"
                            )
                        if ls + opt.duration_min > site_close:
                            raise ValueError(
                                f"POI '{self.id}' option '{opt.id}' mùa '{s.name}': "
                                f"latest_start ({min_to_hhmm(ls)}) + duration ({opt.duration_min}p) "
                                f"= {min_to_hhmm(ls + opt.duration_min)} > site_close ({min_to_hhmm(site_close)})"
                            )
        # 5. entry_points tối đa 1 điểm primary
        primaries = [ep for ep in self.entry_points if ep.is_primary]
        if len(primaries) > 1:
            raise ValueError(f"POI '{self.id}' có nhiều hơn 1 entry_point is_primary=true")
        return self

    def default_option(self) -> PoiOption:
        return next(o for o in self.options if o.is_default)

    def effective_physical_level(self, option: PoiOption | None = None) -> int:
        opt = option or self.default_option()
        return opt.physical_level if opt.physical_level is not None else self.physical_level

    def effective_rain_ok(self, option: PoiOption | None = None) -> bool:
        opt = option or self.default_option()
        return opt.rain_ok if opt.rain_ok is not None else self.rain_ok

    def routing_coords(self) -> tuple[float, float]:
        """Tọa độ dùng cho ma trận di chuyển: ưu tiên entry_point chính (cổng/bến thuyền)."""
        for ep in self.entry_points:
            if ep.is_primary:
                return ep.lat, ep.lon
        if self.entry_points:
            return self.entry_points[0].lat, self.entry_points[0].lon
        return self.lat, self.lon


# ---------------------------------------------------------------------------
# Quán ăn & lưu trú
# ---------------------------------------------------------------------------


class Restaurant(Provenanced):
    id: str
    name: str
    region: Region = "ninh_binh_cu"
    zone_id: str | None = None
    lat: float
    lon: float
    address: str | None = None
    ward_new: str | None = None
    cuisine_tags: list[str] = Field(default_factory=list)
    signature_dishes: list[str] = Field(default_factory=list)
    price_per_person_min: int | None = None
    price_per_person_max: int | None = None
    open_hours: OpeningHours
    meal_types: list[str] = Field(default_factory=list)
    capacity_group: int | None = None
    reservation_needed: bool | None = None
    vegetarian_friendly: bool | None = None
    kid_friendly: bool | None = None
    rating: float | None = Field(default=None, ge=0, le=5)
    rating_count: int | None = None
    phone: str | None = None
    notes: str | None = None
    osm_id: str | None = None
    google_place_id: str | None = None

    @field_validator("meal_types")
    @classmethod
    def _valid_meals(cls, v: list[str]) -> list[str]:
        allowed = allowed_set("meal_types")
        bad = [m for m in v if m not in allowed]
        if bad:
            raise ValueError(f"meal_types không hợp lệ: {bad}")
        return v


class RoomType(StrictModel):
    name: str
    max_guests: int
    price_low: int | None = None
    price_high: int | None = None
    price_weekend: int | None = None


class Lodging(Provenanced):
    id: str
    name: str
    type: str
    region: Region = "ninh_binh_cu"
    zone_id: str | None = None
    lat: float
    lon: float
    address: str | None = None
    ward_new: str | None = None
    price_per_night_low: int | None = None
    price_per_night_high: int | None = None
    room_types: list[RoomType] = Field(default_factory=list)
    max_guests: int | None = None
    amenities: list[str] = Field(default_factory=list)
    breakfast_included: bool | None = None
    rating: float | None = Field(default=None, ge=0, le=10)
    rating_scale: Literal[5, 10] | None = None
    rating_count: int | None = None
    booking_url: str | None = None
    phone: str | None = None
    notes: str | None = None
    osm_id: str | None = None
    google_place_id: str | None = None

    @field_validator("type")
    @classmethod
    def _valid_type(cls, v: str) -> str:
        if v not in allowed_set("lodging_types"):
            raise ValueError(f"lodging.type '{v}' không có trong config/vocab.yaml")
        return v


# ---------------------------------------------------------------------------
# Dữ liệu phụ trợ
# ---------------------------------------------------------------------------


class CostModelItem(Provenanced):
    id: str
    category: Literal["van_chuyen_lien_tinh", "van_chuyen_noi_tinh", "thue_xe", "an_uong", "gui_xe", "khac"]
    label_vi: str
    billing_unit: str
    group_size: int | None = None
    rounding_rule: str = "ceil"
    price_min: int | None = None
    price_max: int | None = None
    conditions: str | None = None


class SeasonEvent(Provenanced):
    id: str
    name_vi: str
    kind: Literal["mua_vu", "le_hoi", "thoi_tiet", "ngay_le"]
    solar_months: list[int] = Field(default_factory=list)
    solar_range: tuple[str, str] | None = None
    lunar_range: tuple[str, str] | None = None
    poi_ids: list[str] = Field(default_factory=list)
    effect: list[Literal["dong_hon", "dep_hon", "dong_cua", "gia_tang", "han_che"]] = Field(default_factory=list)
    note: str | None = None


class Zone(StrictModel):
    id: str
    name_vi: str
    lat: float
    lon: float
    radius_km: float
    is_lodging_hub: bool = False
    note: str | None = None


class TravelEdge(StrictModel):
    from_id: str
    to_id: str
    mode: Literal["car", "motorbike", "walk"]
    duration_min: float
    distance_km: float
    engine: str
    computed_at: Date


# ---------------------------------------------------------------------------
# Yêu cầu chuyến đi & Lịch trình
# ---------------------------------------------------------------------------

TransportMode = Literal["motorbike", "car", "rental_car_driver", "bus_train"]
GroupType = Literal["gia_dinh_tre_nho", "nguoi_lon_tuoi", "cap_doi", "nhom_ban", "mot_minh", "gia_dinh"]


class TripRequest(StrictModel):
    budget_vnd: int | None = Field(default=None, ge=0)
    budget_scope: Literal["total", "per_person"] = "total"
    num_days: int | None = Field(default=None, ge=1, le=7)
    num_people: int | None = Field(default=None, ge=1, le=40)
    must_visit: list[str] = Field(default_factory=list)
    wish_visit: list[str] = Field(default_factory=list)
    avoid: list[str] = Field(default_factory=list)

    num_children: int = 0
    num_seniors: int = 0
    start_date: Date | None = None
    origin: str = "ha_noi"
    budget_includes_intercity: bool = True
    transport_mode: TransportMode | None = None
    group_type: GroupType | None = None
    interests: list[str] = Field(default_factory=list)
    activity_level: int | None = Field(default=None, ge=1, le=5)
    pace: Literal["thong_tha", "vua", "day"] = "vua"
    vegetarian: bool = False
    allergies: list[str] = Field(default_factory=list)
    lodging_pref: Literal["homestay", "resort", "khach_san", "any"] = "any"
    day_start: HHMM = "07:30"
    day_end: HHMM = "21:00"
    max_leg_min: int = 90
    language: Literal["vi", "en"] = "vi"

    missing_fields: list[str] = Field(default_factory=list)
    unmatched_places: list[str] = Field(default_factory=list)

    @field_validator("interests")
    @classmethod
    def _valid_interests(cls, v: list[str]) -> list[str]:
        allowed = allowed_set("interests")
        bad = [x for x in v if x not in allowed]
        if bad:
            raise ValueError(f"interests không có trong config/vocab.yaml: {bad}")
        return v

    def total_budget(self) -> int | None:
        if self.budget_vnd is None:
            return None
        if self.budget_scope == "per_person" and self.num_people:
            return self.budget_vnd * self.num_people
        return self.budget_vnd

    @property
    def num_adults(self) -> int:
        return max((self.num_people or 1) - self.num_children - self.num_seniors, 0)


ItemType = Literal["start", "poi", "meal", "travel", "lodging", "rest", "end", "intercity"]


class ItineraryItem(StrictModel):
    type: ItemType
    start: HHMM
    end: HHMM
    ref_id: str | None = None
    option_id: str | None = None
    name: str
    cost_vnd: int = 0
    cost_detail: dict[str, int] = Field(default_factory=dict)
    from_id: str | None = None
    to_id: str | None = None
    mode: str | None = None
    distance_km: float | None = None
    maps_url: str | None = None
    why: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    confidence: Confidence | None = None


class DayPlan(StrictModel):
    day_index: int
    date: Date | None = None
    items: list[ItineraryItem]
    lodging_id: str | None = None


class Warning(StrictModel):
    code: str
    severity: Literal["info", "warning", "critical"]
    message: str
    ref_id: str | None = None


class Alternative(StrictModel):
    kind: Literal["rain", "swap", "cheaper", "crowd"]
    for_ref_id: str | None = None
    candidates: list[str]
    note: str | None = None


class Itinerary(StrictModel):
    id: str
    status: Literal["ok", "infeasible", "partial"]
    request: TripRequest
    days: list[DayPlan] = Field(default_factory=list)
    cost_breakdown: dict[str, int] = Field(default_factory=dict)
    total_cost: int = 0
    budget: int | None = None
    warnings: list[Warning] = Field(default_factory=list)
    alternatives: list[Alternative] = Field(default_factory=list)
    infeasible_reasons: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    repair_log: list[str] = Field(default_factory=list)
    data_version: str | None = None
