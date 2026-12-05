"""Nạp dữ liệu đã qua kiểm tra từ `data/staging/` vào PostgreSQL `ninhbinh_trip` (idempotent UPSERT)."""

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

    with get_conn() as conn:
        with conn.cursor() as cur:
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

            # 2. POIs (nạp cha trước, con sau)
            pois_sorted = sorted(rep.pois, key=lambda p: (p.parent_id is not None, p.id))
            for p in pois_sorted:
                ps = p.primary_source
                cur.execute(
                    """
                    INSERT INTO poi (
                        id, parent_id, name_vi, name_en, aliases, region, zone_id, category, tags, description_vi,
                        lat, lon, address, ward_new, commune_old, district_old,
                        open_hours, ticket_adult, ticket_child, ticket_senior, ticket_meta, extra_costs,
                        avg_visit_min, visit_min_range, best_time_of_day, best_months, crowd_pattern,
                        indoor_outdoor, physical_level, suitable_for, not_suitable_for, interests,
                        rain_ok, popularity, parking_info, dress_code, notes, tips,
                        osm_id, wikidata_id, google_place_id,
                        source_url, source_type, sources, field_sources, derived_fields,
                        collected_at, last_verified, confidence, needs_review, review_notes, status
                    ) VALUES (
                        %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                        %s,%s,%s,%s,%s,%s,
                        %s::jsonb,%s,%s,%s,%s::jsonb,%s::jsonb,
                        %s,%s,%s,%s,%s::jsonb,
                        %s,%s,%s,%s,%s,
                        %s,%s,%s,%s,%s,%s,
                        %s,%s,%s,
                        %s,%s,%s::jsonb,%s::jsonb,%s,
                        %s,%s,%s,%s,%s,%s
                    )
                    ON CONFLICT (id) DO UPDATE SET
                        parent_id=EXCLUDED.parent_id, name_vi=EXCLUDED.name_vi, name_en=EXCLUDED.name_en,
                        aliases=EXCLUDED.aliases, region=EXCLUDED.region, zone_id=EXCLUDED.zone_id,
                        category=EXCLUDED.category, tags=EXCLUDED.tags, description_vi=EXCLUDED.description_vi,
                        lat=EXCLUDED.lat, lon=EXCLUDED.lon, address=EXCLUDED.address, ward_new=EXCLUDED.ward_new,
                        commune_old=EXCLUDED.commune_old, district_old=EXCLUDED.district_old,
                        open_hours=EXCLUDED.open_hours, ticket_adult=EXCLUDED.ticket_adult,
                        ticket_child=EXCLUDED.ticket_child, ticket_senior=EXCLUDED.ticket_senior,
                        ticket_meta=EXCLUDED.ticket_meta, extra_costs=EXCLUDED.extra_costs,
                        avg_visit_min=EXCLUDED.avg_visit_min, visit_min_range=EXCLUDED.visit_min_range,
                        best_time_of_day=EXCLUDED.best_time_of_day, best_months=EXCLUDED.best_months,
                        crowd_pattern=EXCLUDED.crowd_pattern, indoor_outdoor=EXCLUDED.indoor_outdoor,
                        physical_level=EXCLUDED.physical_level, suitable_for=EXCLUDED.suitable_for,
                        not_suitable_for=EXCLUDED.not_suitable_for, interests=EXCLUDED.interests,
                        rain_ok=EXCLUDED.rain_ok, popularity=EXCLUDED.popularity,
                        parking_info=EXCLUDED.parking_info, dress_code=EXCLUDED.dress_code,
                        notes=EXCLUDED.notes, tips=EXCLUDED.tips,
                        osm_id=EXCLUDED.osm_id, wikidata_id=EXCLUDED.wikidata_id,
                        google_place_id=EXCLUDED.google_place_id,
                        source_url=EXCLUDED.source_url, source_type=EXCLUDED.source_type,
                        sources=EXCLUDED.sources, field_sources=EXCLUDED.field_sources,
                        derived_fields=EXCLUDED.derived_fields, collected_at=EXCLUDED.collected_at,
                        last_verified=EXCLUDED.last_verified, confidence=EXCLUDED.confidence,
                        needs_review=EXCLUDED.needs_review, review_notes=EXCLUDED.review_notes,
                        status=EXCLUDED.status
                    """,
                    (
                        p.id, p.parent_id, p.name_vi, p.name_en, p.aliases, p.region, p.zone_id,
                        p.category, p.tags, p.description_vi,
                        p.lat, p.lon, p.address, p.ward_new, p.commune_old, p.district_old,
                        _json(p.open_hours.model_dump(mode="json")),
                        p.ticket.adult, p.ticket.child, p.ticket.senior,
                        _json(p.ticket.model_dump(mode="json")),
                        _json([c.model_dump(mode="json") for c in p.extra_costs]),
                        p.avg_visit_min, list(p.visit_min_range) if p.visit_min_range else None,
                        p.best_time_of_day, p.best_months,
                        _json(p.crowd_pattern.model_dump(mode="json")) if p.crowd_pattern else None,
                        p.indoor_outdoor, p.physical_level, p.suitable_for, p.not_suitable_for, p.interests,
                        p.rain_ok, p.popularity, p.parking_info, p.dress_code, p.notes, p.tips,
                        p.osm_id, p.wikidata_id, p.google_place_id,
                        ps.url if ps else None, ps.type.value if ps else None,
                        _json({k: v.model_dump(mode="json") for k, v in p.sources.items()}),
                        _json(p.field_sources), p.meta.derived_fields,
                        p.meta.collected_at, p.meta.last_verified, p.meta.confidence,
                        p.meta.needs_review, p.meta.review_notes, p.meta.status,
                    ),
                )
                # Options
                cur.execute("DELETE FROM poi_option WHERE poi_id = %s", (p.id,))
                for opt in p.options:
                    cur.execute(
                        """
                        INSERT INTO poi_option (
                            id, poi_id, name_vi, duration_min, duration_range, physical_level,
                            rain_ok, cost_items, highlights, is_default, note
                        ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s)
                        """,
                        (
                            opt.id, p.id, opt.name_vi, opt.duration_min,
                            list(opt.duration_range) if opt.duration_range else None,
                            opt.physical_level, opt.rain_ok,
                            _json([c.model_dump(mode="json") for c in opt.cost_items]),
                            opt.highlights, opt.is_default, opt.note,
                        ),
                    )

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
                        source_url, source_type, sources, field_sources, derived_fields,
                        collected_at, last_verified, confidence, needs_review, review_notes, status
                    ) VALUES (
                        %s,%s,%s,%s,%s,%s,%s,%s,
                        %s,%s,%s,%s,
                        %s::jsonb,%s,%s,%s,
                        %s,%s,%s,%s,%s,%s,
                        %s,%s,
                        %s,%s,%s::jsonb,%s::jsonb,%s,
                        %s,%s,%s,%s,%s,%s
                    )
                    ON CONFLICT (id) DO UPDATE SET
                        name=EXCLUDED.name, zone_id=EXCLUDED.zone_id, lat=EXCLUDED.lat, lon=EXCLUDED.lon,
                        address=EXCLUDED.address, cuisine_tags=EXCLUDED.cuisine_tags,
                        signature_dishes=EXCLUDED.signature_dishes,
                        price_per_person_min=EXCLUDED.price_per_person_min,
                        price_per_person_max=EXCLUDED.price_per_person_max,
                        open_hours=EXCLUDED.open_hours, meal_types=EXCLUDED.meal_types,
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
                        _json(r.field_sources), r.meta.derived_fields,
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
                        source_url, source_type, sources, field_sources, derived_fields,
                        collected_at, last_verified, confidence, needs_review, review_notes, status
                    ) VALUES (
                        %s,%s,%s,%s,%s,%s,%s,%s,%s,
                        %s,%s,%s::jsonb,%s,
                        %s,%s,%s,%s,%s,
                        %s,%s,%s,%s,%s,
                        %s,%s,%s::jsonb,%s::jsonb,%s,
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
                        _json(l.field_sources), l.meta.derived_fields,
                        l.meta.collected_at, l.meta.last_verified, l.meta.confidence,
                        l.meta.needs_review, l.meta.review_notes, l.meta.status,
                    ),
                )

            # 5. Cost model & Season events
            for cm in rep.cost_items:
                ps = cm.primary_source
                cur.execute(
                    """
                    INSERT INTO cost_model (
                        id, category, label_vi, unit, capacity, price_min, price_max, conditions,
                        source_url, source_type, sources, field_sources, collected_at, last_verified, confidence, needs_review
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb,%s,%s,%s,%s)
                    ON CONFLICT (id) DO UPDATE SET
                        label_vi=EXCLUDED.label_vi, price_min=EXCLUDED.price_min, price_max=EXCLUDED.price_max,
                        confidence=EXCLUDED.confidence, needs_review=EXCLUDED.needs_review
                    """,
                    (
                        cm.id, cm.category, cm.label_vi, cm.unit.value, cm.capacity,
                        cm.price_min, cm.price_max, cm.conditions,
                        ps.url if ps else None, ps.type.value if ps else None,
                        _json({k: v.model_dump(mode="json") for k, v in cm.sources.items()}),
                        _json(cm.field_sources), cm.meta.collected_at, cm.meta.last_verified,
                        cm.meta.confidence, cm.meta.needs_review,
                    ),
                )

            for ev in rep.events:
                ps = ev.primary_source
                cur.execute(
                    """
                    INSERT INTO season_event (
                        id, name_vi, kind, solar_months, solar_range, lunar_range, poi_ids, effect, note,
                        source_url, source_type, sources, field_sources, collected_at, last_verified, confidence, needs_review
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb,%s,%s,%s,%s)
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
                        _json(ev.field_sources), ev.meta.collected_at, ev.meta.last_verified,
                        ev.meta.confidence, ev.meta.needs_review,
                    ),
                )

            # 6. Weather climate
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
        f"Loaded into DB: {len(rep.zones)} zones, {len(rep.pois)} POIs, "
        f"{len(rep.restaurants)} restaurants, {len(rep.lodgings)} lodgings, "
        f"{len(rep.cost_items)} cost_items, {len(rep.events)} events, {wc_count} climate months."
    )


if __name__ == "__main__":
    load_all()
