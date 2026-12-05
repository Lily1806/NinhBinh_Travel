"""Kiểm thử tích hợp PostgreSQL (poi / poi_option / poi_cost) và ma trận di chuyển."""

from __future__ import annotations

from etl.db import get_conn


def test_db_has_normalized_poi_option_cost_tables() -> None:
    with get_conn() as conn, conn.cursor() as cur:
        poi_cnt = cur.execute("SELECT count(*) FROM poi").fetchone()[0]
        opt_cnt = cur.execute("SELECT count(*) FROM poi_option").fetchone()[0]
        cost_cnt = cur.execute("SELECT count(*) FROM poi_cost").fetchone()[0]
        zone_cnt = cur.execute("SELECT count(*) FROM zone").fetchone()[0]
        clim_cnt = cur.execute("SELECT count(*) FROM weather_climate").fetchone()[0]
    assert poi_cnt == 15
    assert opt_cnt >= 20
    assert cost_cnt >= 40
    assert zone_cnt >= 7
    assert clim_cnt == 12


def test_travel_matrix_car_and_motorbike_sanity() -> None:
    with get_conn() as conn, conn.cursor() as cur:
        car_cnt = cur.execute("SELECT count(*) FROM travel_matrix WHERE mode='car'").fetchone()[0]
        moto_cnt = cur.execute("SELECT count(*) FROM travel_matrix WHERE mode='motorbike'").fetchone()[0]
        hn_ta_car = cur.execute(
            "SELECT distance_km, duration_min FROM travel_matrix "
            "WHERE from_id='hub_ha_noi' AND to_id='trang-an' AND mode='car'"
        ).fetchone()
        hn_ta_moto = cur.execute(
            "SELECT distance_km, duration_min FROM travel_matrix "
            "WHERE from_id='hub_ha_noi' AND to_id='trang-an' AND mode='motorbike'"
        ).fetchone()
    assert car_cnt >= 225
    assert moto_cnt >= 225
    assert hn_ta_car is not None and hn_ta_moto is not None
    assert 80 <= hn_ta_car[0] <= 125
    assert hn_ta_moto[1] > hn_ta_car[1]
