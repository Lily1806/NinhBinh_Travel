"""Bộ tính khoảng cách & thời gian di chuyển.

Hỗ trợ 2 backend:
- `osm_graph` (mặc định): đồ thị đường bộ OpenStreetMap cục bộ (`data/final/routing_graph_hn_nb.pkl`),
  tách riêng 3 chế độ `car`, `motorbike` (cấm cao tốc), `walk`.
- `osrm`: gọi OSRM HTTP server khi chạy với Docker (`ROUTING_ENGINE=osrm`).
"""

from __future__ import annotations

import heapq
import itertools
import math
import os
import pickle
from dataclasses import dataclass
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parent.parent
GRAPH_PATH = ROOT / "data" / "final" / "routing_graph_hn_nb.pkl"


@dataclass
class RouteResult:
    duration_min: float
    distance_km: float
    geometry: list[list[float]]  # [[lat, lon], ...] đã đơn giản hoá
    engine: str


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.asin(math.sqrt(a))


class OsmGraphRouter:
    """Router nội bộ trên đồ thị OSM với chỉ mục lưới (grid index) để tìm node gần nhất cực nhanh."""

    def __init__(self, graph_path: Path = GRAPH_PATH) -> None:
        if not graph_path.exists():
            raise FileNotFoundError(f"Chưa có đồ thị routing {graph_path}. Chạy `make osm-extract`.")
        with graph_path.open("rb") as f:
            self.g: nx.DiGraph = pickle.load(f)
        # Chỉ mục lưới ô ~0.01 độ (~1.1 km) theo từng mode
        self._grid: dict[str, dict[tuple[int, int], list[tuple[int, float, float]]]] = {
            "car": {},
            "motorbike": {},
            "walk": {},
        }
        self._build_grid()

    def _build_grid(self) -> None:
        # chỉ index những node có cạnh ra hợp lệ cho mode tương ứng
        mode_nodes: dict[str, set[int]] = {"car": set(), "motorbike": set(), "walk": set()}
        for u, _v, d in self.g.edges(data=True):
            if d.get("car_min") is not None:
                mode_nodes["car"].add(u)
            if d.get("moto_min") is not None:
                mode_nodes["motorbike"].add(u)
            if d.get("walk_min") is not None:
                mode_nodes["walk"].add(u)
        for mode, nset in mode_nodes.items():
            grid = self._grid[mode]
            for nid in nset:
                nd = self.g.nodes[nid]
                lat, lon = nd["lat"], nd["lon"]
                cell = (int(lat * 100), int(lon * 100))
                grid.setdefault(cell, []).append((nid, lat, lon))

    def nearest_node(self, lat: float, lon: float, mode: str) -> tuple[int, float]:
        grid = self._grid[mode]
        cx, cy = int(lat * 100), int(lon * 100)
        best_id = -1
        best_d = 1e9
        for radius in (1, 3, 6, 15):
            found = False
            for dx in range(-radius, radius + 1):
                for dy in range(-radius, radius + 1):
                    for nid, nlat, nlon in grid.get((cx + dx, cy + dy), ()):
                        found = True
                        d = _haversine_km(lat, lon, nlat, nlon)
                        if d < best_d:
                            best_d = d
                            best_id = nid
            if found:
                break
        return best_id, best_d

    def _weight_attr(self, mode: str) -> str:
        return {"car": "car_min", "motorbike": "moto_min", "walk": "walk_min"}[mode]

    def route(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
        mode: str = "car",
        with_geometry: bool = False,
    ) -> RouteResult:
        if _haversine_km(lat1, lon1, lat2, lon2) < 0.03:
            return RouteResult(duration_min=0.0, distance_km=0.0, geometry=[[lat1, lon1], [lat2, lon2]], engine="osm_graph")

        u, d_u = self.nearest_node(lat1, lon1, mode)
        v, d_v = self.nearest_node(lat2, lon2, mode)
        wkey = self._weight_attr(mode)

        def weight_fn(_a: int, _b: int, data: dict) -> float | None:
            return data.get(wkey)

        try:
            path = nx.shortest_path(self.g, u, v, weight=weight_fn)
            dur = 0.0
            dist = 0.0
            for a, b in itertools.pairwise(path):
                e = self.g[a][b]
                dur += float(e[wkey])
                dist += float(e["dist_km"])
            # cộng thêm đoạn nối tới đường chính nếu node cách xa (> 100m)
            access_km = d_u + d_v
            access_speed = {"car": 20.0, "motorbike": 18.0, "walk": 4.5}[mode]
            dist += access_km
            dur += access_km / access_speed * 60.0

            geom: list[list[float]] = []
            if with_geometry:
                # lấy mẫu tối đa ~80 điểm để geometry gọn nhẹ
                step = max(1, len(path) // 80)
                sampled = path[::step]
                if sampled[-1] != path[-1]:
                    sampled.append(path[-1])
                geom = [[round(self.g.nodes[n]["lat"], 5), round(self.g.nodes[n]["lon"], 5)] for n in sampled]

            return RouteResult(
                duration_min=round(dur, 1),
                distance_km=round(dist, 2),
                geometry=geom,
                engine="osm_graph",
            )
        except nx.NetworkXNoPath:
            # Fallback bảo toàn (không xảy ra nếu cùng thành phần liên thông)
            straight = _haversine_km(lat1, lon1, lat2, lon2)
            road_km = straight * 1.35
            spd = {"car": 35.0, "motorbike": 30.0, "walk": 4.5}[mode]
            return RouteResult(
                duration_min=round(road_km / spd * 60.0, 1),
                distance_km=round(road_km, 2),
                geometry=[[lat1, lon1], [lat2, lon2]] if with_geometry else [],
                engine="osm_graph_fallback",
            )


    def route_one_to_many(
        self,
        src_lat: float,
        src_lon: float,
        targets: list[tuple[str, float, float]],
        mode: str = "car",
        with_geometry: bool = False,
        cutoff_min: float | None = None,
    ) -> dict[str, RouteResult]:
        """Dijkstra 1-tới-nhiều có dừng sớm khi đã chạm đủ mọi đích (nhanh & tốn ít RAM hơn NetworkX)."""
        u, d_u = self.nearest_node(src_lat, src_lon, mode)
        wkey = self._weight_attr(mode)
        access_speed = {"car": 20.0, "motorbike": 18.0, "walk": 4.5}[mode]

        resolved: list[tuple[str, float, float, int, float]] = []
        remaining: set[int] = set()
        out: dict[str, RouteResult] = {}
        for tid, tlat, tlon in targets:
            if _haversine_km(src_lat, src_lon, tlat, tlon) < 0.03:
                out[tid] = RouteResult(0.0, 0.0, [[src_lat, src_lon], [tlat, tlon]] if with_geometry else [], "osm_graph")
                continue
            v, d_v = self.nearest_node(tlat, tlon, mode)
            resolved.append((tid, tlat, tlon, v, d_v))
            remaining.add(v)

        adj = self.g._adj  # truy cập trực tiếp dict kề để tối ưu tốc độ
        best_dur: dict[int, float] = {u: 0.0}
        best_km: dict[int, float] = {u: 0.0}
        pred: dict[int, int] = {}
        pq: list[tuple[float, int]] = [(0.0, u)]

        while pq and remaining:
            d, curr = heapq.heappop(pq)
            if d > best_dur.get(curr, 1e18):
                continue
            if cutoff_min is not None and d > cutoff_min:
                break
            if curr in remaining:
                remaining.discard(curr)
                if not remaining:
                    break
            curr_km = best_km[curr]
            for nxt, edata in adj[curr].items():
                w = edata.get(wkey)
                if w is None:
                    continue
                nd = d + w
                if cutoff_min is not None and nd > cutoff_min:
                    continue
                if nd < best_dur.get(nxt, 1e18):
                    best_dur[nxt] = nd
                    best_km[nxt] = curr_km + edata["dist_km"]
                    if with_geometry:
                        pred[nxt] = curr
                    heapq.heappush(pq, (nd, nxt))

        for tid, tlat, tlon, v, d_v in resolved:
            if v in best_dur:
                dur = best_dur[v]
                dist_km = best_km[v]
                access_km = d_u + d_v
                dist_km += access_km
                dur += access_km / access_speed * 60.0
                geom: list[list[float]] = []
                if with_geometry:
                    path: list[int] = [v]
                    cur_n = v
                    while cur_n in pred:
                        cur_n = pred[cur_n]
                        path.append(cur_n)
                    path.reverse()
                    step = max(1, len(path) // 80)
                    sampled = path[::step]
                    if sampled[-1] != path[-1]:
                        sampled.append(path[-1])
                    geom = [[round(self.g.nodes[n]["lat"], 5), round(self.g.nodes[n]["lon"], 5)] for n in sampled]
                out[tid] = RouteResult(round(dur, 1), round(dist_km, 2), geom, "osm_graph")
            else:
                straight = _haversine_km(src_lat, src_lon, tlat, tlon)
                road_km = straight * 1.35
                spd = {"car": 35.0, "motorbike": 30.0, "walk": 4.5}[mode]
                out[tid] = RouteResult(
                    round(road_km / spd * 60.0, 1),
                    round(road_km, 2),
                    [[src_lat, src_lon], [tlat, tlon]] if with_geometry else [],
                    "osm_graph_fallback",
                )
        return out


def get_router() -> OsmGraphRouter:
    engine = os.getenv("ROUTING_ENGINE", "osm_graph")
    if engine == "osm_graph":
        return OsmGraphRouter()
    raise NotImplementedError(f"Engine {engine} chưa kích hoạt trên máy cục bộ")
