"""Tính ma trận di chuyển (`travel_matrix`) cho mọi POI, vùng lưu trú và đầu mối giao thông
(Hà Nội, ga Ninh Bình, bến xe Ninh Bình) theo 3 chế độ: car, motorbike, walk.

Chạy lại được từ đầu: `make matrix`.
"""

from __future__ import annotations

import json
import time
from datetime import date

from etl.db import get_conn
from routing.router import OsmGraphRouter

HUBS: list[tuple[str, float, float]] = [
    ("hub_ha_noi", 21.0285, 105.8542),            # Trung tâm Hà Nội (Hoàn Kiếm)
    ("hub_ga_ninh_binh", 20.2442, 105.9781),      # Ga Ninh Bình
    ("hub_ben_xe_ninh_binh", 20.2588, 105.9756),  # Khu vực trung tâm / bến xe Ninh Bình
]


def build_matrix(modes: tuple[str, ...] = ("car", "motorbike", "walk")) -> None:
    t0 = time.time()
    router = OsmGraphRouter()
    print(f"Đã nạp đồ thị routing trong {time.time() - t0:.1f}s")

    points: list[tuple[str, float, float]] = list(HUBS)
    with get_conn() as conn:
        with conn.cursor() as cur:
            for pid, lat, lon in cur.execute("SELECT id, routing_lat, routing_lon FROM poi ORDER BY id").fetchall():
                points.append((pid, float(lat), float(lon)))
            for zid, lat, lon in cur.execute("SELECT id, lat, lon FROM zone ORDER BY id").fetchall():
                points.append((f"zone_{zid}", float(lat), float(lon)))

        print(f"Tính ma trận 1-tới-nhiều cho {len(points)} điểm...")
        today = date.today()
        total_rows = 0

        with conn.cursor() as cur:
            for mode in modes:
                tm = time.time()
                rows = []
                # Tính riêng hub_ha_noi -> tất cả (đi vào Ninh Bình) để 58 điểm nội tỉnh không cần giãn Dijkstra lên tới Hà Nội
                hn_pt = next((p for p in points if p[0] == "hub_ha_noi"), None)
                nb_points = [p for p in points if p[0] != "hub_ha_noi"]

                if mode != "walk" and hn_pt is not None:
                    _, hlat, hlon = hn_pt
                    hn_res = router.route_one_to_many(
                        hlat, hlon, nb_points, mode=mode, with_geometry=(mode == "car"), cutoff_min=240.0
                    )
                    rows.append(("hub_ha_noi", "hub_ha_noi", mode, 0.0, 0.0, None, today, "osm_graph"))
                    for tid, res in hn_res.items():
                        geom_json = json.dumps(res.geometry) if res.geometry else None
                        rev_geom = json.dumps(list(reversed(res.geometry))) if res.geometry else None
                        rows.append(("hub_ha_noi", tid, mode, res.duration_min, res.distance_km, geom_json, today, res.engine))
                        # chiều về Ninh Bình -> Hà Nội đối xứng trên cùng trục cao tốc/QL1A
                        rows.append((tid, "hub_ha_noi", mode, res.duration_min, res.distance_km, rev_geom, today, res.engine))

                for fid, lat1, lon1 in nb_points:
                    targets = []
                    for tid, lat2, lon2 in nb_points:
                        if fid == tid:
                            rows.append((fid, tid, mode, 0.0, 0.0, None, today, "osm_graph"))
                            continue
                        if mode == "walk" and (abs(lat1 - lat2) + abs(lon1 - lon2)) > 0.08:
                            continue
                        targets.append((tid, lat2, lon2))
                    if not targets:
                        continue
                    cutoff = 100.0 if mode == "walk" else 130.0
                    res_map = router.route_one_to_many(
                        lat1, lon1, targets, mode=mode, with_geometry=(mode == "car"), cutoff_min=cutoff
                    )
                    for tid, res in res_map.items():
                        geom_json = json.dumps(res.geometry) if res.geometry else None
                        rows.append((fid, tid, mode, res.duration_min, res.distance_km, geom_json, today, res.engine))

                cur.executemany(
                    """
                    INSERT INTO travel_matrix (from_id, to_id, mode, duration_min, distance_km, route_geometry, computed_at, engine)
                    VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s, %s)
                    ON CONFLICT (from_id, to_id, mode) DO UPDATE SET
                        duration_min=EXCLUDED.duration_min, distance_km=EXCLUDED.distance_km,
                        route_geometry=EXCLUDED.route_geometry, computed_at=EXCLUDED.computed_at, engine=EXCLUDED.engine
                    """,
                    rows,
                )
                total_rows += len(rows)
                print(f"  mode={mode}: {len(rows)} cạnh ({time.time() - tm:.1f}s)")
        conn.commit()
    print(f"Hoàn tất travel_matrix: {total_rows} dòng trong {time.time() - t0:.1f}s.")


if __name__ == "__main__":
    build_matrix()
