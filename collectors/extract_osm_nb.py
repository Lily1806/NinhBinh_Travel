"""Trích xuất POI, quán ăn, lưu trú và đồ thị đường bộ khu vực Ninh Bình / Hà Nội–Ninh Bình
từ file OpenStreetMap `data/raw/osm/vietnam-latest.osm.pbf`.

Dùng `osmium.FileProcessor` với bộ lọc C++ (`EmptyTagFilter`, `KeyFilter`) để chạy nhanh (~15-30 giây)
và tiết kiệm RAM trên máy 8 GB.

Dữ liệu nguồn: © OpenStreetMap contributors (ODbL).
Chạy lại được từ đầu: `make osm-extract`.
"""

from __future__ import annotations

import json
import math
import pickle
import time
from datetime import date
from pathlib import Path

import networkx as nx
import osmium
import yaml

ROOT = Path(__file__).resolve().parent.parent
PBF_PATH = ROOT / "data" / "raw" / "osm" / "vietnam-latest.osm.pbf"
OUT_POIS = ROOT / "data" / "raw" / "osm" / "ninh_binh_osm_candidates.json"
OUT_GRAPH = ROOT / "data" / "final" / "routing_graph_hn_nb.pkl"
DEFAULTS_PATH = ROOT / "config" / "defaults.yaml"

# Bounding box Ninh Bình cũ (có đệm nhỏ)
NB_BBOX = (105.50, 19.88, 106.25, 20.50)  # min_lon, min_lat, max_lon, max_lat
# Bounding box Hà Nội - Ninh Bình cho routing liên tỉnh + nội tỉnh
ROUTE_BBOX = (105.48, 19.88, 106.25, 21.08)

INTERESTING_AMENITIES = {
    "restaurant", "cafe", "fast_food", "food_court", "bar", "pub",
    "place_of_worship", "marketplace", "bus_station", "ferry_terminal",
}
INTERESTING_TOURISM = {
    "attraction", "viewpoint", "museum", "theme_park", "zoo", "artwork", "gallery",
    "hotel", "guest_house", "hostel", "motel", "resort", "chalet", "camp_site",
    "information", "picnic_site",
}
INTERESTING_NATURAL = {"cave_entrance", "peak", "hot_spring", "wetland", "water", "beach"}
INTERESTING_LEISURE = {"park", "nature_reserve", "garden", "resort", "swimming_pool"}

DRIVABLE_HIGHWAYS = {
    "motorway", "motorway_link", "trunk", "trunk_link",
    "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "unclassified", "residential",
    "service", "living_street", "track", "footway", "path", "pedestrian", "steps",
}
# Ngoài Ninh Bình (hành lang Hà Nội – Ninh Bình) chỉ giữ trục đường chính để đồ thị gọn nhẹ và nhanh gấp 10x
CORRIDOR_HIGHWAYS = {
    "motorway", "motorway_link", "trunk", "trunk_link",
    "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link",
}


def in_bbox(lon: float, lat: float, bbox: tuple[float, float, float, float]) -> bool:
    return bbox[0] <= lon <= bbox[2] and bbox[1] <= lat <= bbox[3]


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.asin(math.sqrt(a))


def is_interesting_poi(tags: dict[str, str]) -> str | None:
    if not (tags.get("name") or tags.get("name:vi") or tags.get("name:en")):
        return None
    t = tags.get("tourism")
    if t in INTERESTING_TOURISM:
        if t in {"hotel", "guest_house", "hostel", "motel", "resort", "chalet", "camp_site"}:
            return "lodging"
        return "poi"
    a = tags.get("amenity")
    if a in INTERESTING_AMENITIES:
        if a in {"restaurant", "cafe", "fast_food", "food_court", "bar", "pub"}:
            return "restaurant"
        return "poi"
    if "historic" in tags:
        return "poi"
    if tags.get("natural") in INTERESTING_NATURAL:
        return "poi"
    if tags.get("leisure") in INTERESTING_LEISURE:
        return "poi"
    if "craft" in tags:
        return "poi"
    return None


def main() -> None:
    if not PBF_PATH.exists():
        raise SystemExit(f"Không tìm thấy {PBF_PATH}")

    cfg = yaml.safe_load(DEFAULTS_PATH.read_text(encoding="utf-8"))
    car_spd = cfg["routing_speeds_kmh"]["car"]
    moto_spd = cfg["routing_speeds_kmh"]["motorbike"]
    walk_spd = cfg["routing_speeds_kmh"]["walk"]["default"]
    walk_only_hw = {"footway", "path", "pedestrian", "steps"}
    motorway_hw = {"motorway", "motorway_link"}

    candidates: list[dict] = []
    g = nx.DiGraph()

    t0 = time.time()
    print(f"Đang trích xuất POI & đường từ {PBF_PATH.name} (lọc C++ bằng pyosmium)...")

    # Pass 1: Nodes có tag nằm trong Ninh Bình cũ
    fp_nodes = (
        osmium.FileProcessor(str(PBF_PATH))
        .with_filter(osmium.filter.EntityFilter(osmium.osm.NODE))
        .with_filter(osmium.filter.EmptyTagFilter())
    )
    for n in fp_nodes:
        if not n.location.valid():
            continue
        lon, lat = n.location.lon, n.location.lat
        if not in_bbox(lon, lat, NB_BBOX):
            continue
        tags = {t.k: t.v for t in n.tags}
        kind = is_interesting_poi(tags)
        if kind:
            candidates.append(
                {
                    "osm_id": f"node/{n.id}",
                    "kind": kind,
                    "lat": round(lat, 6),
                    "lon": round(lon, 6),
                    "tags": tags,
                }
            )
    print(f"  Pass 1 (tagged nodes): {len(candidates)} ứng viên ({time.time() - t0:.1f}s)")

    # Pass 2: Ways (đường + POI dạng polygon/way) với tọa độ node giải bằng C++
    t1 = time.time()
    fp_ways = (
        osmium.FileProcessor(str(PBF_PATH))
        .with_locations("flex_mem")
        .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
        .with_filter(
            osmium.filter.KeyFilter(
                "highway", "tourism", "historic", "amenity", "natural", "leisure", "craft"
            )
        )
    )
    way_poi_kept = 0
    way_roads_kept = 0
    for w in fp_ways:
        if len(w.nodes) < 2:
            continue
        n0 = w.nodes[0]
        if not n0.location.valid():
            continue
        n_last = w.nodes[-1]
        if (
            not in_bbox(n0.location.lon, n0.location.lat, ROUTE_BBOX)
            and (not n_last.location.valid() or not in_bbox(n_last.location.lon, n_last.location.lat, ROUTE_BBOX))
        ):
            continue

        tags = {t.k: t.v for t in w.tags}
        hw = tags.get("highway")
        if hw in DRIVABLE_HIGHWAYS:
            in_nb = in_bbox(n0.location.lon, n0.location.lat, NB_BBOX) or (
                n_last.location.valid() and in_bbox(n_last.location.lon, n_last.location.lat, NB_BBOX)
            )
            if not in_nb and hw not in CORRIDOR_HIGHWAYS:
                continue
            pts: list[tuple[int, float, float]] = []
            for nd in w.nodes:
                if nd.location.valid() and in_bbox(nd.location.lon, nd.location.lat, ROUTE_BBOX):
                    pts.append((nd.ref, nd.location.lat, nd.location.lon))
            if len(pts) < 2:
                continue
            way_roads_kept += 1
            oneway = tags.get("oneway", "no")
            if hw in motorway_hw and "oneway" not in tags:
                oneway = "yes"
            c_speed = None if hw in walk_only_hw else car_spd.get(hw, car_spd["default"])
            m_speed = None if hw in (walk_only_hw | motorway_hw) else moto_spd.get(hw, moto_spd["default"])
            w_speed = None if hw in motorway_hw else walk_spd

            for nid, lat, lon in pts:
                if nid not in g:
                    g.add_node(nid, lat=lat, lon=lon)

            for i in range(len(pts) - 1):
                u, lat1, lon1 = pts[i]
                v, lat2, lon2 = pts[i + 1]
                if u == v:
                    continue
                dist_m = haversine_m(lat1, lon1, lat2, lon2)
                if dist_m <= 0:
                    continue
                dist_km = dist_m / 1000.0
                cm = (dist_km / c_speed * 60.0) if c_speed else None
                mm = (dist_km / m_speed * 60.0) if m_speed else None
                wm = (dist_km / w_speed * 60.0) if w_speed else None

                def add_e(
                    a: int, b: int, d_km: float, c_v: float | None, m_v: float | None, w_v: float | None
                ) -> None:
                    if g.has_edge(a, b):
                        prev = g[a][b]
                        if c_v is not None and (prev["car_min"] is None or c_v < prev["car_min"]):
                            prev["car_min"] = c_v
                            prev["dist_km"] = d_km
                        if m_v is not None and (prev["moto_min"] is None or m_v < prev["moto_min"]):
                            prev["moto_min"] = m_v
                        if w_v is not None and (prev["walk_min"] is None or w_v < prev["walk_min"]):
                            prev["walk_min"] = w_v
                    else:
                        g.add_edge(a, b, dist_km=d_km, car_min=c_v, moto_min=m_v, walk_min=w_v)

                if oneway == "-1":
                    add_e(v, u, dist_km, cm, mm, wm)
                    if wm is not None:
                        add_e(u, v, dist_km, None, None, wm)
                elif oneway in ("yes", "true", "1"):
                    add_e(u, v, dist_km, cm, mm, wm)
                    if wm is not None:
                        add_e(v, u, dist_km, None, None, wm)
                else:
                    add_e(u, v, dist_km, cm, mm, wm)
                    add_e(v, u, dist_km, cm, mm, wm)
            continue

        kind = is_interesting_poi(tags)
        if kind:
            valid_pts = [(nd.location.lat, nd.location.lon) for nd in w.nodes if nd.location.valid()]
            if not valid_pts:
                continue
            lat = sum(p[0] for p in valid_pts) / len(valid_pts)
            lon = sum(p[1] for p in valid_pts) / len(valid_pts)
            if in_bbox(lon, lat, NB_BBOX):
                candidates.append(
                    {
                        "osm_id": f"way/{w.id}",
                        "kind": kind,
                        "lat": round(lat, 6),
                        "lon": round(lon, 6),
                        "tags": tags,
                    }
                )
                way_poi_kept += 1

    print(
        f"  Pass 2 (ways): {way_poi_kept} POI ways, {way_roads_kept:,} đường HN–NB ({time.time() - t1:.1f}s)"
    )

    OUT_POIS.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "source": "OpenStreetMap (Geofabrik vietnam-latest.osm.pbf)",
        "license": "ODbL 1.0",
        "extracted_at": str(date.today()),
        "bbox": NB_BBOX,
        "count": len(candidates),
        "items": candidates,
    }
    OUT_POIS.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    by_kind: dict[str, int] = {}
    for c in candidates:
        by_kind[c["kind"]] = by_kind.get(c["kind"], 0) + 1
    print(f"Đã lưu {len(candidates)} mục OSM -> {OUT_POIS.name}: {by_kind}")

    if g.number_of_nodes() > 0:
        largest = max(nx.weakly_connected_components(g), key=len)
        g = g.subgraph(largest).copy()
    OUT_GRAPH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_GRAPH.open("wb") as f:
        pickle.dump(g, f, protocol=pickle.HIGHEST_PROTOCOL)
    size_mb = OUT_GRAPH.stat().st_size / (1024 * 1024)
    print(
        f"Đồ thị routing: {g.number_of_nodes():,} nodes, {g.number_of_edges():,} edges "
        f"({size_mb:.1f} MB, tổng {time.time() - t0:.1f}s) -> {OUT_GRAPH.name}"
    )


if __name__ == "__main__":
    main()
