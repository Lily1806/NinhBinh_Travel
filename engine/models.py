"""Mô hình dữ liệu (Pydantic v2) dùng chung cho toàn hệ thống.

Nguyên tắc:
- `None` nghĩa là CHƯA BIẾT (không được tự điền số đoán). `0` nghĩa là miễn phí / bằng không thật.
- Mọi bản ghi dữ liệu thực tế có khối `sources` + `field_sources` (nguồn theo từng trường) và `meta`.
- Tiền tệ: VND, số nguyên.
"""

from __future__ import annotations

from datetime import date as Date
from datetime import time
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# ---------------------------------------------------------------------------
# Kiểu liệt kê
# ---------------------------------------------------------------------------

Confidence = Literal["high", "medium", "low"]
Region = Literal["ninh_binh_cu", "ha_nam_cu", "nam_dinh_cu"]
Weekday = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
WEEKDAYS: tuple[str, ...] = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")

TimeOfDay = Literal["sang_som", "sang", "trua", "chieu", "hoang_hon", "toi"]
GroupTag = Literal["tre_nho", "nguoi_lon_tuoi", "cap_doi", "nhom_ban", "mot_minh", "gia_dinh", "khach_nuoc_ngoai"]
Interest = Literal[
    "tam_linh", "thien_nhien", "chup_anh", "am_thuc", "nghi_duong", "lang_nghe",
    "lich_su", "phieu_luu", "giai_tri_dem", "van_hoa",
]
PoiCategory = Literal[
    "thien_nhien", "tam_linh", "lich_su", "lang_nghe", "giai_tri", "nghi_duong", "check_in",
    "am_thuc", "mua_sam", "van_hoa",
]


class SourceType(str, Enum):
    official = "official"          # website / fanpage của ban quản lý, đơn vị vận hành
    government = "government"      # cổng thông tin nhà nước, Sở VHTTDL, vietnamtourism.gov.vn
    osm = "osm"                    # OpenStreetMap (ODbL)
    wiki = "wiki"                  # Wikipedia / Wikivoyage / Wikidata
    news = "news"                  # báo chính thống
    blog = "blog"                  # blog / trang du lịch tư nhân
    ota = "ota"                    # Booking, Agoda, Traveloka... (lấy mẫu thủ công)
    review = "review"              # Google Maps / TripAdvisor / Foody (lấy mẫu thủ công)
    field_survey = "field_survey"  # khảo sát thực địa
    phone = "phone"                # gọi điện / nhắn tin
    derived = "derived"            # suy luận có kiểm soát từ các nguồn khác
    other = "other"


class CostUnit(str, Enum):
    per_person = "per_person"
    per_adult = "per_adult"
    per_child = "per_child"
    per_senior = "per_senior"
    per_boat = "per_boat"
    per_vehicle = "per_vehicle"
    per_room = "per_room"
    per_group = "per_group"
    per_hour = "per_hour"
    per_day = "per_day"
    per_km = "per_km"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


# ---------------------------------------------------------------------------
# Nguồn & metadata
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
    def _low_needs_review(self) -> Meta:
        if self.confidence == "low" and not self.needs_review:
            raise ValueError("confidence=low bắt buộc needs_review=true")
        return self


class Provenanced(StrictModel):
    """Lớp cơ sở cho bản ghi có nguồn."""

    sources: dict[str, SourceRef] = Field(default_factory=dict)
    field_sources: dict[str, list[str]] = Field(default_factory=dict)
    meta: Meta

    @model_validator(mode="after")
    def _check_source_keys(self) -> Provenanced:
        for field, keys in self.field_sources.items():
            for k in keys:
                if k not in self.sources:
                    raise ValueError(f"field_sources[{field}] tham chiếu nguồn không tồn tại: {k}")
        return self

    # metadata cấp bản ghi theo yêu cầu đề xuất (source_url, source_type)
    @property
    def primary_source(self) -> SourceRef | None:
        return next(iter(self.sources.values()), None)


# ---------------------------------------------------------------------------
# Giờ mở cửa
# ---------------------------------------------------------------------------

HHMM = str  # "07:30"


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


class SeasonalHours(StrictModel):
    months: list[int]
    intervals: list[tuple[HHMM, HHMM]]
    last_entry: HHMM | None = None
    note: str | None = None


class OpeningHours(StrictModel):
    """Giờ mở cửa. `unknown=True` khi chưa xác minh được — engine sẽ coi là rủi ro và cảnh báo."""

    always_open: bool = False
    unknown: bool = False
    default: list[tuple[HHMM, HHMM]] = Field(default_factory=list)
    by_weekday: dict[Weekday, list[tuple[HHMM, HHMM]]] = Field(default_factory=dict)
    last_entry: HHMM | None = None
    seasonal: list[SeasonalHours] = Field(default_factory=list)
    closed_weekdays: list[Weekday] = Field(default_factory=list)
    closed_dates: list[Date] = Field(default_factory=list)
    note: str | None = None

    @model_validator(mode="after")
    def _check(self) -> OpeningHours:
        def chk(iv: list[tuple[str, str]]) -> None:
            for a, b in iv:
                if hhmm_to_min(a) >= hhmm_to_min(b):
                    raise ValueError(f"khoảng giờ không hợp lệ {a}-{b}")
        chk(self.default)
        for v in self.by_weekday.values():
            chk(v)
        for s in self.seasonal:
            chk(s.intervals)
        if not (self.always_open or self.unknown or self.default or self.by_weekday or self.seasonal):
            raise ValueError("open_hours rỗng: đặt unknown=true nếu chưa biết")
        return self

    def intervals_for(self, d: Date) -> tuple[list[tuple[int, int]], int | None]:
        """Trả về (danh sách khoảng mở cửa theo phút trong ngày, giờ vào cuối theo phút)."""
        wd = WEEKDAYS[d.weekday()]
        if d in self.closed_dates or wd in self.closed_weekdays:
            return [], None
        if self.always_open:
            return [(0, 24 * 60 - 1)], None
        last = self.last_entry
        iv: list[tuple[str, str]] = self.default
        for s in self.seasonal:
            if d.month in s.months:
                iv = s.intervals
                last = s.last_entry or last
                break
        if wd in self.by_weekday:
            iv = self.by_weekday[wd]
        out = [(hhmm_to_min(a), hhmm_to_min(b)) for a, b in iv]
        return out, (hhmm_to_min(last) if last else None)


# ---------------------------------------------------------------------------
# Chi phí
# ---------------------------------------------------------------------------


class CostItem(StrictModel):
    item: str                       # mã: ve_thuyen, xe_dien, gui_xe_may, ...
    label_vi: str
    unit: CostUnit
    capacity: int | None = None     # số người tối đa / đơn vị (đò, xe, phòng)
    price_min: int | None = None
    price_max: int | None = None
    mandatory: bool = True          # bắt buộc phải trả khi tham quan (vd vé thuyền) hay tuỳ chọn
    note: str | None = None

    @model_validator(mode="after")
    def _check(self) -> CostItem:
        for v in (self.price_min, self.price_max):
            if v is not None and v < 0:
                raise ValueError("giá âm")
        if self.price_min is not None and self.price_max is not None and self.price_min > self.price_max:
            raise ValueError("price_min > price_max")
        if self.unit in (CostUnit.per_boat, CostUnit.per_vehicle, CostUnit.per_room) and not self.capacity:
            raise ValueError(f"unit {self.unit.value} cần capacity")
        return self


class Ticket(StrictModel):
    adult: int | None = None
    child: int | None = None
    senior: int | None = None
    child_policy: str | None = None   # vd "Trẻ dưới 1m miễn phí"
    included_in_options: bool = False  # vé đã gồm trong option (vd vé thuyền Tràng An gồm vé tham quan)
    note: str | None = None


class CrowdLevels(StrictModel):
    sang: int = Field(ge=1, le=3)
    trua: int = Field(ge=1, le=3)
    chieu: int = Field(ge=1, le=3)


class CrowdPattern(StrictModel):
    weekday: CrowdLevels
    weekend: CrowdLevels
    holiday: CrowdLevels
    note: str | None = None


# ---------------------------------------------------------------------------
# POI
# ---------------------------------------------------------------------------


class PoiOption(StrictModel):
    """Biến thể hoạt động trong một POI (tuyến thuyền, leo đỉnh hay không, có xe điện...)."""

    id: str
    name_vi: str
    duration_min: int | None = None
    duration_range: tuple[int, int] | None = None
    physical_level: int | None = Field(default=None, ge=1, le=5)
    rain_ok: bool | None = None
    cost_items: list[CostItem] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
    is_default: bool = False
    note: str | None = None


class Poi(Provenanced):
    id: str
    name_vi: str
    name_en: str | None = None
    aliases: list[str] = Field(default_factory=list)
    region: Region = "ninh_binh_cu"
    zone_id: str | None = None
    parent_id: str | None = None
    category: PoiCategory
    tags: list[str] = Field(default_factory=list)
    description_vi: str | None = None   # tự viết, ngắn, không sao chép nguyên văn

    lat: float
    lon: float
    address: str | None = None
    ward_new: str | None = None
    commune_old: str | None = None
    district_old: str | None = None

    open_hours: OpeningHours
    ticket: Ticket = Field(default_factory=Ticket)
    extra_costs: list[CostItem] = Field(default_factory=list)
    options: list[PoiOption] = Field(default_factory=list)

    avg_visit_min: int | None = None
    visit_min_range: tuple[int, int] | None = None
    best_time_of_day: list[TimeOfDay] = Field(default_factory=list)
    best_months: list[int] = Field(default_factory=list)
    crowd_pattern: CrowdPattern | None = None
    indoor_outdoor: Literal["indoor", "outdoor", "mixed"] | None = None
    physical_level: int | None = Field(default=None, ge=1, le=5)
    suitable_for: list[GroupTag] = Field(default_factory=list)
    not_suitable_for: list[GroupTag] = Field(default_factory=list)
    interests: list[Interest] = Field(default_factory=list)
    rain_ok: bool | None = None
    popularity: int | None = Field(default=None, ge=1, le=5)
    parking_info: str | None = None
    dress_code: str | None = None
    notes: str | None = None
    tips: list[str] = Field(default_factory=list)

    osm_id: str | None = None
    wikidata_id: str | None = None
    google_place_id: str | None = None

    @field_validator("best_months")
    @classmethod
    def _months(cls, v: list[int]) -> list[int]:
        if any(m < 1 or m > 12 for m in v):
            raise ValueError("tháng phải trong 1..12")
        return v

    @field_validator("id")
    @classmethod
    def _slug(cls, v: str) -> str:
        import re
        if not re.fullmatch(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", v):
            raise ValueError(f"id phải là slug a-z0-9-_: {v}")
        return v

    def default_option(self) -> PoiOption | None:
        if not self.options:
            return None
        return next((o for o in self.options if o.is_default), self.options[0])


# ---------------------------------------------------------------------------
# Quán ăn & lưu trú
# ---------------------------------------------------------------------------

MealType = Literal["sang", "trua", "toi", "cafe"]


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
    meal_types: list[MealType] = Field(default_factory=list)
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


class RoomType(StrictModel):
    name: str
    max_guests: int
    price_low: int | None = None       # thấp điểm, ngày thường
    price_high: int | None = None      # cao điểm / lễ
    price_weekend: int | None = None


class Lodging(Provenanced):
    id: str
    name: str
    type: Literal["homestay", "resort", "khach_san", "nha_nghi", "farmstay", "bungalow", "hostel"]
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


# ---------------------------------------------------------------------------
# Dữ liệu phụ trợ
# ---------------------------------------------------------------------------


class CostModelItem(Provenanced):
    id: str
    category: Literal["van_chuyen_lien_tinh", "van_chuyen_noi_tinh", "thue_xe", "an_uong", "gui_xe", "khac"]
    label_vi: str
    unit: CostUnit
    capacity: int | None = None
    price_min: int | None = None
    price_max: int | None = None
    conditions: str | None = None


class SeasonEvent(Provenanced):
    id: str
    name_vi: str
    kind: Literal["mua_vu", "le_hoi", "thoi_tiet", "ngay_le"]
    solar_months: list[int] = Field(default_factory=list)
    solar_range: tuple[str, str] | None = None     # "MM-DD"
    lunar_range: tuple[str, str] | None = None     # "MM-DD" âm lịch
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
# Yêu cầu chuyến đi
# ---------------------------------------------------------------------------

TransportMode = Literal["motorbike", "car", "rental_car_driver", "bus_train"]
GroupType = Literal["gia_dinh_tre_nho", "nguoi_lon_tuoi", "cap_doi", "nhom_ban", "mot_minh", "gia_dinh"]


class TripRequest(StrictModel):
    # bắt buộc (có thể None khi vừa parse xong, sẽ nằm trong missing_fields)
    budget_vnd: int | None = Field(default=None, ge=0)
    budget_scope: Literal["total", "per_person"] = "total"
    num_days: int | None = Field(default=None, ge=1, le=7)
    num_people: int | None = Field(default=None, ge=1, le=40)
    must_visit: list[str] = Field(default_factory=list)   # poi id
    wish_visit: list[str] = Field(default_factory=list)
    avoid: list[str] = Field(default_factory=list)

    # tuỳ chọn
    num_children: int = 0
    num_seniors: int = 0
    start_date: Date | None = None
    origin: str = "ha_noi"
    budget_includes_intercity: bool = True
    transport_mode: TransportMode | None = None
    group_type: GroupType | None = None
    interests: list[Interest] = Field(default_factory=list)
    activity_level: int | None = Field(default=None, ge=1, le=5)
    pace: Literal["thong_tha", "vua", "day"] = "vua"
    vegetarian: bool = False
    allergies: list[str] = Field(default_factory=list)
    lodging_pref: Literal["homestay", "resort", "khach_san", "any"] = "any"
    day_start: HHMM = "07:30"
    day_end: HHMM = "21:00"
    max_leg_min: int = 90
    language: Literal["vi", "en"] = "vi"

    # dùng cho /parse
    missing_fields: list[str] = Field(default_factory=list)
    unmatched_places: list[str] = Field(default_factory=list)

    def total_budget(self) -> int | None:
        if self.budget_vnd is None:
            return None
        if self.budget_scope == "per_person" and self.num_people:
            return self.budget_vnd * self.num_people
        return self.budget_vnd

    @property
    def num_adults(self) -> int:
        return max((self.num_people or 1) - self.num_children, 0)


# ---------------------------------------------------------------------------
# Lịch trình
# ---------------------------------------------------------------------------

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
    # travel
    from_id: str | None = None
    to_id: str | None = None
    mode: str | None = None
    distance_km: float | None = None
    maps_url: str | None = None
    why: list[str] = Field(default_factory=list)   # lý do chọn (cấu trúc, dùng cho LLM diễn giải)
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
