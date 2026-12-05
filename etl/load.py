"""Nạp dữ liệu v2 từ YAML (`data/staging/`) vào PostgreSQL (`poi`, `poi_option`, `poi_cost` tách riêng)."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from etl.db import get_conn
from etl.validate_data import STAGING, validate_all


def _json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)


def load_all() -> None:
    rep = validate_all()
    if rep.errors:
        raise SystemExit(f"Không nạp DB vì còn {len(rep.errors)} lỗi. Chạy `make validate` để xem.")

    with get_conn() as conn, conn.cursor() as cur:
        # 1. Zones
        for z in rep.zones:
            cur.execute(
                """
                INSERT INTO zone (id, name_vi, lat, lon, radius_km, is_lodging_hub, note)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    name_vi=EXCLUDED.name_vi, lat=EXCLUDED.lat, lon=EXCLUDED.lon,
                    radius_km=EXCLUDED.radius_km, is_lodging_hub=EXCLUDED.is_lodging_hub, note=EXCLUDED.note
                """,
                (z.id, z.name_vi, z.lat, z.lon, z.radius_km, z.is_lodging_hub, z.note),
            )

        # 2. POIs + poi_option + poi_cost
        pois_sorted = sorted(rep.pois, key=lambda p: (p.parent_id is not None, p.id))
        total_opts = 0
        total_costs = 0
        for p in pois_sorted:
            ps = p.primary_source
            r_lat, r_lon = p.routing_coords()
            cur.execute(
                """
                INSERT INTO poi (
                    id, parent_id, name_vi, name_en, aliases, region, zone_id, category, tags, description_vi,
                    lat, lon, routing_lat, routing_lon, entry_points, address, ward_new, commune_old, district_old,
                    phone, website, booking_url,
                    open_hours, pricing_policy, best_time_of_day, month_scores, crowd_pattern, queue_wait_min,
                    closure_conditions, indoor_outdoor, physical_level, rain_ok, suitable_for, not_suitable_for,
                    accessibility, popularity, parking_info, dress_code, notes, tips,
                    osm_id, wikidata_id, google_place_id,
                    source_url, source_type, sources, field_sources, field_confidence, derived_fields,
                    collected_at, last_verified, confidence, needs_review, review_notes, status
                ) VALUES (
                    %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                    %s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,
                    %s,%s,%s,
                    %s::jsonb,%s::jsonb,%s,%s::jsonb,%s::jsonb,%s::jsonb,
                    %s::jsonb,%s,%s,%s,%s,%s,
                    %s::jsonb,%s,%s,%s,%s,%s,
                    %s,%s,%s,
                    %s,%s,%s::jsonb,%s::jsonb,%s::jsonb,%s,
                    %s,%s,%s,%s,%s,%s
                )
                ON CONFLICT (id) DO UPDATE SET
                    parent_id=EXCLUDED.parent_id, name_vi=EXCLUDED.name_vi, name_en=EXCLUDED.name_en,
                    aliases=EXCLUDED.aliases, region=EXCLUDED.region, zone_id=EXCLUDED.zone_id,
                    category=EXCLUDED.category, tags=EXCLUDED.tags, description_vi=EXCLUDED.description_vi,
                    lat=EXCLUDED.lat, lon=EXCLUDED.lon, routing_lat=EXCLUDED.routing_lat,
                    routing_lon=EXCLUDED.routing_lon, entry_points=EXCLUDED.entry_points,
                    address=EXCLUDED.address, ward_new=EXCLUDED.ward_new, commune_old=EXCLUDED.commune_old,
                    district_old=EXCLUDED.district_old, phone=EXCLUDED.phone, website=EXCLUDED.website,
                    booking_url=EXCLUDED.booking_url, open_hours=EXCLUDED.open_hours,
                    pricing_policy=EXCLUDED.pricing_policy, best_time_of_day=EXCLUDED.best_time_of_day,
                    month_scores=EXCLUDED.month_scores, crowd_pattern=EXCLUDED.crowd_pattern,
                    queue_wait_min=EXCLUDED.queue_wait_min, closure_conditions=EXCLUDED.closure_conditions,
                    indoor_outdoor=EXCLUDED.indoor_outdoor, physical_level=EXCLUDED.physical_level,
                    rain_ok=EXCLUDED.rain_ok, suitable_for=EXCLUDED.suitable_for,
                    not_suitable_for=EXCLUDED.not_suitable_for, accessibility=EXCLUDED.accessibility,
                    popularity=EXCLUDED.popularity, parking_info=EXCLUDED.parking_info,
                    dress_code=EXCLUDED.dress_code, notes=EXCLUDED.notes, tips=EXCLUDED.tips,
                    osm_id=EXCLUDED.osm_id, wikidata_id=EXCLUDED.wikidata_id,
                    google_place_id=EXCLUDED.google_place_id, source_url=EXCLUDED.source_url,
                    source_type=EXCLUDED.source_type, sources=EXCLUDED.sources,
                    field_sources=EXCLUDED.field_sources, field_confidence=EXCLUDED.field_confidence,
                    derived_fields=EXCLUDED.derived_fields, collected_at=EXCLUDED.collected_at,
                    last_verified=EXCLUDED.last_verified, confidence=EXCLUDED.confidence,
                    needs_review=EXCLUDED.needs_review, review_notes=EXCLUDED.review_notes,
                    status=EXCLUDED.status
                """,
                (
                    p.id, p.parent_id, p.name_vi, p.name_en, p.aliases, p.region, p.zone_id,
                    p.category, p.tags, p.description_vi,
                    p.lat, p.lon, r_lat, r_lon,
                    _json([ep.model_dump(mode="json") for ep in p.entry_points]),
                    p.address, p.ward_new, p.commune_old, p.district_old,
                    p.phone, p.website, p.booking_url,
                    _json(p.open_hours.model_dump(mode="json")),
                    _json(p.pricing_policy.model_dump(mode="json")),
                    p.best_time_of_day,
                    _json({str(k): v for k, v in p.month_scores.items()}),
                    _json(p.crowd_pattern.model_dump(mode="json")) if p.crowd_pattern else None,
                    _json(p.queue_wait_min.model_dump(mode="json")) if p.queue_wait_min else None,
                    _json([cc.model_dump(mode="json") for cc in p.closure_conditions]),
                    p.indoor_outdoor, p.physical_level, p.rain_ok, p.suitable_for, p.not_suitable_for,
                    _json(p.accessibility.model_dump(mode="json")),
                    p.popularity, p.parking_info, p.dress_code, p.notes, p.tips,
                    p.osm_id, p.wikidata_id, p.google_place_id,
                    ps.url if ps else None, ps.type.value if ps else None,
                    _json({k: v.model_dump(mode="json") for k, v in p.sources.items()}),
                    _json(p.field_sources), _json(p.field_confidence), p.meta.derived_fields,
                    p.meta.collected_at, p.meta.last_verified, p.meta.confidence,
                    p.meta.needs_review, p.meta.review_notes, p.meta.status,
                ),
            )

            # Xoá cũ và nạp lại poi_cost + poi_option sạch
            cur.execute("DELETE FROM poi_cost WHERE poi_id = %s", (p.id,))
            cur.execute("DELETE FROM poi_option WHERE poi_id = %s", (p.id,))

            for opt in p.options:
                cur.execute(
                    """
                    INSERT INTO poi_option (
                        poi_id, id, name_vi, duration_min, duration_range, latest_start,
                        latest_start_by_season, physical_level, rain_ok, highlights, is_default, note
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s)
                    """,
                    (
                        p.id, opt.id, opt.name_vi, opt.duration_min,
                        list(opt.duration_range) if opt.duration_range else None,
                        opt.latest_start, _json(opt.latest_start_by_season),
                        opt.physical_level, opt.rain_ok, opt.highlights, opt.is_default, opt.note,
                    ),
                )
                total_opts += 1
                for c in opt.costs:
                    cur.execute(
                        """
                        INSERT INTO poi_cost (
                            poi_id, option_id, cost_type, label_vi, billing_unit, group_size,
                            rounding_rule, mandatory, price_adult, price_child, price_senior,
                            price_student, price_min, price_max, note
                        ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                        """,
                        (
                            p.id, opt.id, c.cost_type, c.label_vi, c.billing_unit, c.group_size,
                            c.rounding_rule, c.mandatory, c.price_adult, c.price_child,
                            c.price_senior, c.price_student, c.price_min, c.price_max, c.note,
                        ),
                    )
                    total_costs += 1

            for c in p.ancillary_costs:
                cur.execute(
                    """
                    INSERT INTO poi_cost (
                        poi_id, option_id, cost_type, label_vi, billing_unit, group_size,
                        rounding_rule, mandatory, price_adult, price_child, price_senior,
                        price_student, price_min, price_max, note
                    ) VALUES (%s,NULL,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """,
                    (
                        p.id, c.cost_type, c.label_vi, c.billing_unit, c.group_size,
                        c.rounding_rule, c.mandatory, c.price_adult, c.price_child,
                        c.price_senior, c.price_student, c.price_min, c.price_max, c.note,
                    ),
                )
                total_costs += 1

        # 3. Weather climate
        wc_path = Path(STAGING) / "weather_climate.yaml"
        wc_count = 0
        if wc_path.exists():
            wc_items = (yaml.safe_load(wc_path.read_text(encoding="utf-8")) or {}).get("items", [])
            for w in wc_items:
                cur.execute(
                    """
                    INSERT INTO weather_climate (
                        month, region, temp_min_c, temp_max_c, temp_mean_c,
                        rain_mm, rain_days, humidity_pct, rain_risk, source_url, collected_at
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (month) DO UPDATE SET
                        temp_min_c=EXCLUDED.temp_min_c, temp_max_c=EXCLUDED.temp_max_c,
                        temp_mean_c=EXCLUDED.temp_mean_c, rain_mm=EXCLUDED.rain_mm,
                        rain_days=EXCLUDED.rain_days, humidity_pct=EXCLUDED.humidity_pct,
                        rain_risk=EXCLUDED.rain_risk, collected_at=EXCLUDED.collected_at
                    """,
                    (
                        w["month"], w.get("region", "ninh_binh_cu"), w["temp_min_c"], w["temp_max_c"],
                        w["temp_mean_c"], w["rain_mm"], w["rain_days"], w["humidity_pct"],
                        w["rain_risk"], w["source_url"], w["collected_at"],
                    ),
                )
                wc_count += 1

        conn.commit()
    print(
        f"Loaded into DB: {len(rep.zones)} zones, {len(rep.pois)} POIs "
        f"({total_opts} options, {total_costs} cost rows), {wc_count} climate months."
    )


if __name__ == "__main__":
    load_all()
