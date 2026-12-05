-- Schema PostgreSQL 16 (v2) cho hệ thống AI cá nhân hoá hành trình du lịch Ninh Bình
-- Chuẩn hoá rõ 3 bảng: `poi`, `poi_option`, `poi_cost` (một nguồn giá duy nhất).

CREATE OR REPLACE FUNCTION haversine_km(
    lat1 double precision,
    lon1 double precision,
    lat2 double precision,
    lon2 double precision
) RETURNS double precision
LANGUAGE sql IMMUTABLE STRICT AS $$
    SELECT 6371.0088 * 2.0 * ASIN(SQRT(
        POWER(SIN(RADIANS(lat2 - lat1) / 2.0), 2) +
        COS(RADIANS(lat1)) * COS(RADIANS(lat2)) *
        POWER(SIN(RADIANS(lon2 - lon1) / 2.0), 2)
    ));
$$;

-- 1. Vùng địa lý / vùng lưu trú
CREATE TABLE IF NOT EXISTS zone (
    id              text PRIMARY KEY,
    name_vi         text NOT NULL,
    region          text NOT NULL DEFAULT 'ninh_binh_cu',
    lat             double precision NOT NULL,
    lon             double precision NOT NULL,
    radius_km       double precision NOT NULL DEFAULT 5.0,
    is_lodging_hub  boolean NOT NULL DEFAULT false,
    note            text
);

-- 2. Điểm tham quan (POI) — không lặp cột giá vé (giá nằm ở bảng `poi_cost`)
CREATE TABLE IF NOT EXISTS poi (
    id                  text PRIMARY KEY,
    parent_id           text REFERENCES poi(id) ON DELETE SET NULL,
    name_vi             text NOT NULL,
    name_en             text,
    aliases             text[] NOT NULL DEFAULT '{}',
    region              text NOT NULL DEFAULT 'ninh_binh_cu',
    zone_id             text REFERENCES zone(id) ON DELETE SET NULL,
    category            text NOT NULL,
    tags                text[] NOT NULL DEFAULT '{}',
    description_vi      text,

    lat                 double precision NOT NULL,
    lon                 double precision NOT NULL,
    routing_lat         double precision NOT NULL,
    routing_lon         double precision NOT NULL,
    entry_points        jsonb NOT NULL DEFAULT '[]'::jsonb,
    address             text,
    ward_new            text,
    commune_old         text,
    district_old        text,

    phone               text,
    website             text,
    booking_url         text,

    open_hours          jsonb NOT NULL,
    pricing_policy      jsonb NOT NULL DEFAULT '{}'::jsonb,
    best_time_of_day    text[] NOT NULL DEFAULT '{}',
    month_scores        jsonb NOT NULL DEFAULT '{}'::jsonb,
    crowd_pattern       jsonb,
    queue_wait_min      jsonb,
    closure_conditions  jsonb NOT NULL DEFAULT '[]'::jsonb,

    indoor_outdoor      text,
    physical_level      integer NOT NULL CHECK (physical_level BETWEEN 1 AND 5),
    rain_ok             boolean NOT NULL,
    suitable_for        text[] NOT NULL DEFAULT '{}',
    not_suitable_for    text[] NOT NULL DEFAULT '{}',
    accessibility       jsonb NOT NULL DEFAULT '{}'::jsonb,
    popularity          integer NOT NULL CHECK (popularity BETWEEN 1 AND 5),
    parking_info        text,
    dress_code          text,
    notes               text,
    tips                text[] NOT NULL DEFAULT '{}',

    osm_id              text,
    wikidata_id         text,
    google_place_id     text,

    -- Provenance & field-level confidence
    source_url          text,
    source_type         text,
    sources             jsonb NOT NULL DEFAULT '{}'::jsonb,
    field_sources       jsonb NOT NULL DEFAULT '{}'::jsonb,
    field_confidence    jsonb NOT NULL DEFAULT '{}'::jsonb,
    derived_fields      text[] NOT NULL DEFAULT '{}',
    collected_at        date NOT NULL,
    last_verified       date,
    confidence          text NOT NULL CHECK (confidence IN ('high', 'medium', 'low')),
    needs_review        boolean NOT NULL DEFAULT true,
    review_notes        text,
    status              text NOT NULL DEFAULT 'active',

    CHECK (confidence <> 'high' OR last_verified IS NOT NULL),
    CHECK (confidence <> 'low' OR needs_review = true)
);

CREATE INDEX IF NOT EXISTS idx_poi_region ON poi(region);
CREATE INDEX IF NOT EXISTS idx_poi_zone ON poi(zone_id);
CREATE INDEX IF NOT EXISTS idx_poi_category ON poi(category);

-- 3. Biến thể tham quan của POI (kế thừa physical_level và rain_ok từ poi nếu NULL)
CREATE TABLE IF NOT EXISTS poi_option (
    poi_id                  text NOT NULL REFERENCES poi(id) ON DELETE CASCADE,
    id                      text NOT NULL,
    name_vi                 text NOT NULL,
    duration_min            integer NOT NULL CHECK (duration_min > 0),
    duration_range          integer[],
    latest_start            text,
    latest_start_by_season  jsonb NOT NULL DEFAULT '{}'::jsonb,
    physical_level          integer CHECK (physical_level IS NULL OR (physical_level BETWEEN 1 AND 5)),
    rain_ok                 boolean,
    highlights              text[] NOT NULL DEFAULT '{}',
    is_default              boolean NOT NULL DEFAULT false,
    note                    text,
    PRIMARY KEY (poi_id, id)
);

-- 4. Bảng chi phí chuẩn hoá (option_id NULL = phụ phí cấp POI như gửi xe/HDV; có option_id = giá của option)
CREATE TABLE IF NOT EXISTS poi_cost (
    id              serial PRIMARY KEY,
    poi_id          text NOT NULL REFERENCES poi(id) ON DELETE CASCADE,
    option_id       text,
    cost_type       text NOT NULL,
    label_vi        text NOT NULL,
    billing_unit    text NOT NULL,
    group_size      integer CHECK (group_size IS NULL OR group_size >= 1),
    rounding_rule   text NOT NULL DEFAULT 'exact',
    mandatory       boolean NOT NULL DEFAULT true,
    price_adult     integer CHECK (price_adult IS NULL OR price_adult >= 0),
    price_child     integer CHECK (price_child IS NULL OR price_child >= 0),
    price_senior    integer CHECK (price_senior IS NULL OR price_senior >= 0),
    price_student   integer CHECK (price_student IS NULL OR price_student >= 0),
    price_min       integer CHECK (price_min IS NULL OR price_min >= 0),
    price_max       integer CHECK (price_max IS NULL OR price_max >= 0),
    note            text,
    FOREIGN KEY (poi_id, option_id) REFERENCES poi_option(poi_id, id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_poi_cost_poi ON poi_cost(poi_id);
CREATE INDEX IF NOT EXISTS idx_poi_cost_opt ON poi_cost(poi_id, option_id);

-- 5. Nhà hàng / quán ăn
CREATE TABLE IF NOT EXISTS restaurant (
    id                    text PRIMARY KEY,
    name                  text NOT NULL,
    region                text NOT NULL DEFAULT 'ninh_binh_cu',
    zone_id               text REFERENCES zone(id) ON DELETE SET NULL,
    lat                   double precision NOT NULL,
    lon                   double precision NOT NULL,
    address               text,
    ward_new              text,
    cuisine_tags          text[] NOT NULL DEFAULT '{}',
    signature_dishes      text[] NOT NULL DEFAULT '{}',
    price_per_person_min  integer,
    price_per_person_max  integer,
    open_hours            jsonb NOT NULL,
    meal_types            text[] NOT NULL DEFAULT '{}',
    capacity_group        integer,
    reservation_needed    boolean,
    vegetarian_friendly   boolean,
    kid_friendly          boolean,
    rating                double precision,
    rating_count          integer,
    phone                 text,
    notes                 text,
    osm_id                text,
    google_place_id       text,

    source_url            text,
    source_type           text,
    sources               jsonb NOT NULL DEFAULT '{}'::jsonb,
    field_sources         jsonb NOT NULL DEFAULT '{}'::jsonb,
    field_confidence      jsonb NOT NULL DEFAULT '{}'::jsonb,
    derived_fields        text[] NOT NULL DEFAULT '{}',
    collected_at          date NOT NULL,
    last_verified         date,
    confidence            text NOT NULL CHECK (confidence IN ('high', 'medium', 'low')),
    needs_review          boolean NOT NULL DEFAULT true,
    review_notes          text,
    status                text NOT NULL DEFAULT 'active'
);

CREATE INDEX IF NOT EXISTS idx_restaurant_zone ON restaurant(zone_id);

-- 6. Cơ sở lưu trú
CREATE TABLE IF NOT EXISTS lodging (
    id                    text PRIMARY KEY,
    name                  text NOT NULL,
    type                  text NOT NULL,
    region                text NOT NULL DEFAULT 'ninh_binh_cu',
    zone_id               text REFERENCES zone(id) ON DELETE SET NULL,
    lat                   double precision NOT NULL,
    lon                   double precision NOT NULL,
    address               text,
    ward_new              text,
    price_per_night_low   integer,
    price_per_night_high  integer,
    room_types            jsonb NOT NULL DEFAULT '[]'::jsonb,
    max_guests            integer,
    amenities             text[] NOT NULL DEFAULT '{}',
    breakfast_included    boolean,
    rating                double precision,
    rating_scale          integer,
    rating_count          integer,
    booking_url           text,
    phone                 text,
    notes                 text,
    osm_id                text,
    google_place_id       text,

    source_url            text,
    source_type           text,
    sources               jsonb NOT NULL DEFAULT '{}'::jsonb,
    field_sources         jsonb NOT NULL DEFAULT '{}'::jsonb,
    field_confidence      jsonb NOT NULL DEFAULT '{}'::jsonb,
    derived_fields        text[] NOT NULL DEFAULT '{}',
    collected_at          date NOT NULL,
    last_verified         date,
    confidence            text NOT NULL CHECK (confidence IN ('high', 'medium', 'low')),
    needs_review          boolean NOT NULL DEFAULT true,
    review_notes          text,
    status                text NOT NULL DEFAULT 'active'
);

CREATE INDEX IF NOT EXISTS idx_lodging_zone ON lodging(zone_id);

-- 7. Ma trận di chuyển
CREATE TABLE IF NOT EXISTS travel_matrix (
    from_id         text NOT NULL,
    to_id           text NOT NULL,
    mode            text NOT NULL CHECK (mode IN ('car', 'motorbike', 'walk')),
    duration_min    double precision NOT NULL,
    distance_km     double precision NOT NULL,
    route_geometry  jsonb,
    computed_at     date NOT NULL,
    engine          text NOT NULL,
    PRIMARY KEY (from_id, to_id, mode)
);

-- 8. Mô hình chi phí chung
CREATE TABLE IF NOT EXISTS cost_model (
    id              text PRIMARY KEY,
    category        text NOT NULL,
    label_vi        text NOT NULL,
    billing_unit    text NOT NULL,
    group_size      integer,
    rounding_rule   text NOT NULL DEFAULT 'ceil',
    price_min       integer,
    price_max       integer,
    conditions      text,
    source_url      text,
    source_type     text,
    sources         jsonb NOT NULL DEFAULT '{}'::jsonb,
    field_sources   jsonb NOT NULL DEFAULT '{}'::jsonb,
    field_confidence jsonb NOT NULL DEFAULT '{}'::jsonb,
    collected_at    date NOT NULL,
    last_verified   date,
    confidence      text NOT NULL CHECK (confidence IN ('high', 'medium', 'low')),
    needs_review    boolean NOT NULL DEFAULT true
);

-- 9. Mùa vụ & lễ hội
CREATE TABLE IF NOT EXISTS season_event (
    id              text PRIMARY KEY,
    name_vi         text NOT NULL,
    kind            text NOT NULL,
    solar_months    integer[] NOT NULL DEFAULT '{}',
    solar_range     text[],
    lunar_range     text[],
    poi_ids         text[] NOT NULL DEFAULT '{}',
    effect          text[] NOT NULL DEFAULT '{}',
    note            text,
    source_url      text,
    source_type     text,
    sources         jsonb NOT NULL DEFAULT '{}'::jsonb,
    field_sources   jsonb NOT NULL DEFAULT '{}'::jsonb,
    field_confidence jsonb NOT NULL DEFAULT '{}'::jsonb,
    collected_at    date NOT NULL,
    last_verified   date,
    confidence      text NOT NULL CHECK (confidence IN ('high', 'medium', 'low')),
    needs_review    boolean NOT NULL DEFAULT true
);

-- 10. Khí hậu trung bình theo tháng
CREATE TABLE IF NOT EXISTS weather_climate (
    month           integer PRIMARY KEY CHECK (month BETWEEN 1 AND 12),
    region          text NOT NULL DEFAULT 'ninh_binh_cu',
    temp_min_c      double precision,
    temp_max_c      double precision,
    temp_mean_c     double precision,
    rain_mm         double precision,
    rain_days       double precision,
    humidity_pct    double precision,
    rain_risk       text CHECK (rain_risk IN ('low', 'medium', 'high')),
    note            text,
    source_url      text,
    collected_at    date NOT NULL
);

-- 11. Lịch ngày lễ dương lịch (2026-2028)
CREATE TABLE IF NOT EXISTS holiday_calendar (
    date            date PRIMARY KEY,
    name            text NOT NULL,
    kind            text NOT NULL,
    crowd_level     integer NOT NULL DEFAULT 3 CHECK (crowd_level BETWEEN 1 AND 3),
    note            text
);

-- 12. Lịch xe khách / tàu Hà Nội - Ninh Bình
CREATE TABLE IF NOT EXISTS transport_schedule (
    id              text PRIMARY KEY,
    mode            text NOT NULL,
    operator        text,
    from_hub        text NOT NULL,
    to_hub          text NOT NULL,
    depart_time     time,
    duration_min    integer,
    price_min       integer,
    price_max       integer,
    source_url      text,
    last_verified   date
);

-- 13. Hồ sơ persona & lịch trình tham chiếu
CREATE TABLE IF NOT EXISTS persona_test_case (
    id                  text PRIMARY KEY,
    title               text NOT NULL,
    category            text NOT NULL,
    trip_request        jsonb NOT NULL,
    expect_feasible     boolean NOT NULL DEFAULT true,
    reference_itinerary jsonb,
    reference_source    text,
    notes               text
);

-- 14. Log yêu cầu & phản hồi (ẩn danh)
CREATE TABLE IF NOT EXISTS request_log (
    id              uuid PRIMARY KEY,
    created_at      timestamptz NOT NULL DEFAULT now(),
    trip_request    jsonb NOT NULL,
    itinerary       jsonb,
    feedback        jsonb
);
