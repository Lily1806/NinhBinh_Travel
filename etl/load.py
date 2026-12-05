"""Nạp toàn bộ dữ liệu v2 từ YAML (`data/staging/`) vào PostgreSQL `ninhbinh_trip`."""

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

        # 3. Restaurants
        for r in rep.restaurants:
            ps = r.primary_source
            cur.execute(
                """
                INSERT INTO restaurant (
                    id, name, region, zone_id, lat, lon, address, ward_new,
                    cuisine_tags, signature_dishes, price_per_person_min, price_per_person_max,
                    open_hours, meal_types, capacity_group, reservation_needed,
                    vegetarian_friendly, kid_friendly, rating, rating_count, phone, notes,
                    osm_id, google_place_id,
                    source_url, source_type, sources, field_sources, field_confidence, derived_fields,
                    collected_at, last_verified, confidence, needs_review, review_notes, status
                ) VALUES (
                    %s,%s,%s,%s,%s,%s,%s,%s,
                    %s,%s,%s,%s,
                    %s::jsonb,%s,%s,%s,
                    %s,%s,%s,%s,%s,%s,
                    %s,%s,
                    %s,%s,%s::jsonb,%s::jsonb,%s::jsonb,%s,
                    %s,%s,%s,%s,%s,%s
                )
                ON CONFLICT (id) DO UPDATE SET
                    name=EXCLUDED.name, zone_id=EXCLUDED.zone_id, lat=EXCLUDED.lat, lon=EXCLUDED.lon,
                    cuisine_tags=EXCLUDED.cuisine_tags, signature_dishes=EXCLUDED.signature_dishes,
                    price_per_person_min=EXCLUDED.price_per_person_min,
                    price_per_person_max=EXCLUDED.price_per_person_max,
                    open_hours=EXCLUDED.open_hours, meal_types=EXCLUDED.meal_types,
                    vegetarian_friendly=EXCLUDED.vegetarian_friendly, kid_friendly=EXCLUDED.kid_friendly,
                    confidence=EXCLUDED.confidence, needs_review=EXCLUDED.needs_review
                """,
                (
                    r.id, r.name, r.region, r.zone_id, r.lat, r.lon, r.address, r.ward_new,
                    r.cuisine_tags, r.signature_dishes, r.price_per_person_min, r.price_per_person_max,
                    _json(r.open_hours.model_dump(mode="json")), r.meal_types,
                    r.capacity_group, r.reservation_needed, r.vegetarian_friendly, r.kid_friendly,
                    r.rating, r.rating_count, r.phone, r.notes, r.osm_id, r.google_place_id,
                    ps.url if ps else None, ps.type.value if ps else None,
                    _json({k: v.model_dump(mode="json") for k, v in r.sources.items()}),
                    _json(r.field_sources), _json(r.field_confidence), r.meta.derived_fields,
                    r.meta.collected_at, r.meta.last_verified, r.meta.confidence,
                    r.meta.needs_review, r.meta.review_notes, r.meta.status,
                ),
            )

        # 4. Lodgings
        for l in rep.lodgings:
            ps = l.primary_source
            cur.execute(
                """
                INSERT INTO lodging (
                    id, name, type, region, zone_id, lat, lon, address, ward_new,
                    price_per_night_low, price_per_night_high, room_types, max_guests,
                    amenities, breakfast_included, rating, rating_scale, rating_count,
                    booking_url, phone, notes, osm_id, google_place_id,
                    source_url, source_type, sources, field_sources, field_confidence, derived_fields,
                    collected_at, last_verified, confidence, needs_review, review_notes, status
                ) VALUES (
                    %s,%s,%s,%s,%s,%s,%s,%s,%s,
                    %s,%s,%s::jsonb,%s,
                    %s,%s,%s,%s,%s,
                    %s,%s,%s,%s,%s,
                    %s,%s,%s::jsonb,%s::jsonb,%s::jsonb,%s,
                    %s,%s,%s,%s,%s,%s
                )
                ON CONFLICT (id) DO UPDATE SET
                    name=EXCLUDED.name, type=EXCLUDED.type, zone_id=EXCLUDED.zone_id,
                    lat=EXCLUDED.lat, lon=EXCLUDED.lon,
                    price_per_night_low=EXCLUDED.price_per_night_low,
                    price_per_night_high=EXCLUDED.price_per_night_high,
                    room_types=EXCLUDED.room_types, amenities=EXCLUDED.amenities,
                    confidence=EXCLUDED.confidence, needs_review=EXCLUDED.needs_review
                """,
                (
                    l.id, l.name, l.type, l.region, l.zone_id, l.lat, l.lon, l.address, l.ward_new,
                    l.price_per_night_low, l.price_per_night_high,
                    _json([rt.model_dump(mode="json") for rt in l.room_types]),
                    l.max_guests, l.amenities, l.breakfast_included, l.rating, l.rating_scale,
                    l.rating_count, l.booking_url, l.phone, l.notes, l.osm_id, l.google_place_id,
                    ps.url if ps else None, ps.type.value if ps else None,
                    _json({k: v.model_dump(mode="json") for k, v in l.sources.items()}),
                    _json(l.field_sources), _json(l.field_confidence), l.meta.derived_fields,
                    l.meta.collected_at, l.meta.last_verified, l.meta.confidence,
                    l.meta.needs_review, l.meta.review_notes, l.meta.status,
                ),
            )

        # 5. Cost model
        for cm in rep.cost_items:
            ps = cm.primary_source
            cur.execute(
                """
                INSERT INTO cost_model (
                    id, category, label_vi, billing_unit, group_size, rounding_rule,
                    price_min, price_max, conditions,
                    source_url, source_type, sources, field_sources, field_confidence,
                    collected_at, last_verified, confidence, needs_review
                ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb,%s::jsonb,%s,%s,%s,%s)
                ON CONFLICT (id) DO UPDATE SET
                    label_vi=EXCLUDED.label_vi, price_min=EXCLUDED.price_min, price_max=EXCLUDED.price_max,
                    confidence=EXCLUDED.confidence, needs_review=EXCLUDED.needs_review
                """,
                (
                    cm.id, cm.category, cm.label_vi, cm.billing_unit, cm.group_size, cm.rounding_rule,
                    cm.price_min, cm.price_max, cm.conditions,
                    ps.url if ps else None, ps.type.value if ps else None,
                    _json({k: v.model_dump(mode="json") for k, v in cm.sources.items()}),
                    _json(cm.field_sources), _json(cm.field_confidence),
                    cm.meta.collected_at, cm.meta.last_verified, cm.meta.confidence, cm.meta.needs_review,
                ),
            )

        # 6. Season events
        for ev in rep.events:
            ps = ev.primary_source
            cur.execute(
                """
                INSERT INTO season_event (
                    id, name_vi, kind, solar_months, solar_range, lunar_range, poi_ids, effect, note,
                    source_url, source_type, sources, field_sources, field_confidence,
                    collected_at, last_verified, confidence, needs_review
                ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb,%s::jsonb,%s,%s,%s,%s)
                ON CONFLICT (id) DO UPDATE SET
                    name_vi=EXCLUDED.name_vi, poi_ids=EXCLUDED.poi_ids, effect=EXCLUDED.effect,
                    note=EXCLUDED.note, confidence=EXCLUDED.confidence
                """,
                (
                    ev.id, ev.name_vi, ev.kind, ev.solar_months,
                    list(ev.solar_range) if ev.solar_range else None,
                    list(ev.lunar_range) if ev.lunar_range else None,
                    ev.poi_ids, ev.effect, ev.note,
                    ps.url if ps else None, ps.type.value if ps else None,
                    _json({k: v.model_dump(mode="json") for k, v in ev.sources.items()}),
                    _json(ev.field_sources), _json(ev.field_confidence),
                    ev.meta.collected_at, ev.meta.last_verified, ev.meta.confidence, ev.meta.needs_review,
                ),
            )

        # 7. Weather climate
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

        # 8. Holiday calendar
        hc_path = Path(STAGING) / "holiday_calendar.yaml"
        hc_count = 0
        if hc_path.exists():
            for h in (yaml.safe_load(hc_path.read_text(encoding="utf-8")) or {}).get("items", []):
                cur.execute(
                    """
                    INSERT INTO holiday_calendar (date, name, kind, crowd_level, note)
                    VALUES (%s,%s,%s,%s,%s)
                    ON CONFLICT (date) DO UPDATE SET
                        name=EXCLUDED.name, kind=EXCLUDED.kind, crowd_level=EXCLUDED.crowd_level, note=EXCLUDED.note
                    """,
                    (h["date"], h["name"], h["kind"], h["crowd_level"], h.get("note")),
                )
                hc_count += 1

        # 9. Transport schedule
        ts_path = Path(STAGING) / "transport_schedule.yaml"
        ts_count = 0
        if ts_path.exists():
            for t in (yaml.safe_load(ts_path.read_text(encoding="utf-8")) or {}).get("items", []):
                cur.execute(
                    """
                    INSERT INTO transport_schedule (
                        id, mode, operator, from_hub, to_hub, depart_time, duration_min,
                        price_min, price_max, source_url, last_verified
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (id) DO UPDATE SET
                        operator=EXCLUDED.operator, depart_time=EXCLUDED.depart_time,
                        duration_min=EXCLUDED.duration_min, price_min=EXCLUDED.price_min, price_max=EXCLUDED.price_max
                    """,
                    (
                        t["id"], t["mode"], t.get("operator"), t["from_hub"], t["to_hub"],
                        t.get("depart_time"), t.get("duration_min"), t.get("price_min"),
                        t.get("price_max"), t.get("source_url"), t.get("last_verified"),
                    ),
                )
                ts_count += 1

        conn.commit()
    print(
        f"Loaded DB v1: {len(rep.zones)} zones, {len(rep.pois)} POIs ({total_opts} opts, {total_costs} costs), "
        f"{len(rep.restaurants)} restaurants, {len(rep.lodgings)} lodgings, "
        f"{len(rep.cost_items)} cost_model, {len(rep.events)} events, "
        f"{wc_count} climate, {hc_count} holidays, {ts_count} transport."
    )


if __name__ == "__main__":
    load_all()
