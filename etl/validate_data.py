"""Kiểm tra chất lượng dữ liệu tự động và sinh `data/quality_report.md`.

Kiểm tra:
1. Hợp lệ theo Pydantic schema (`engine/models.py`)
2. Tọa độ nằm trong ranh giới Ninh Bình cũ (`data/raw/boundary/ninh_binh_cu.geojson`, có đệm 1.5 km cho vùng ven)
3. Không trùng ID, cảnh báo trùng tên + tọa độ (< 100 m)
4. Đủ trường theo hạng mục và kiểm tra `field_sources`
5. Giá không âm, giờ mở cửa hợp lệ, `confidence == low` => `needs_review == true`
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError
from rapidfuzz import fuzz
from shapely.geometry import Point, shape
from shapely.ops import unary_union

from engine.models import (
    CostModelItem,
    Lodging,
    Poi,
    Restaurant,
    SeasonEvent,
    Zone,
)

ROOT = Path(__file__).resolve().parent.parent
STAGING = ROOT / "data" / "staging"
BOUNDARY_PATH = ROOT / "data" / "raw" / "boundary" / "ninh_binh_cu.geojson"
QUALITY_REPORT = ROOT / "data" / "quality_report.md"


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    pois: list[Poi] = field(default_factory=list)
    restaurants: list[Restaurant] = field(default_factory=list)
    lodgings: list[Lodging] = field(default_factory=list)
    zones: list[Zone] = field(default_factory=list)
    cost_items: list[CostModelItem] = field(default_factory=list)
    events: list[SeasonEvent] = field(default_factory=list)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.asin(math.sqrt(a))


def load_boundary():
    if not BOUNDARY_PATH.exists():
        return None
    gj = json.loads(BOUNDARY_PATH.read_text(encoding="utf-8"))
    geoms = [shape(f["geometry"]) for f in gj["features"]]
    # đệm ~0.015 độ (~1.5 km) để tránh loại điểm sát ranh giới (vd Cúc Phương, Cồn Nổi)
    return unary_union(geoms).buffer(0.015)


def load_yaml_items(folder: Path) -> list[tuple[Path, dict[str, Any]]]:
    if not folder.exists():
        return []
    out: list[tuple[Path, dict[str, Any]]] = []
    for p in sorted(folder.glob("*.yaml")):
        raw = yaml.safe_load(p.read_text(encoding="utf-8"))
        if raw is None:
            continue
        if isinstance(raw, list):
            for idx, item in enumerate(raw):
                out.append((p.with_name(f"{p.name}[{idx}]"), item))
        elif isinstance(raw, dict):
            if "items" in raw and isinstance(raw["items"], list):
                for idx, item in enumerate(raw["items"]):
                    out.append((p.with_name(f"{p.name}[{idx}]"), item))
            else:
                out.append((p, raw))
    return out


def validate_all(base_dir: Path = STAGING) -> ValidationReport:
    rep = ValidationReport()
    boundary = load_boundary()

    # 1. Zones
    zones_file = base_dir / "zones.yaml"
    zone_ids: set[str] = set()
    if zones_file.exists():
        raw_z = yaml.safe_load(zones_file.read_text(encoding="utf-8")) or []
        if isinstance(raw_z, dict) and "items" in raw_z:
            raw_z = raw_z["items"]
        for i, item in enumerate(raw_z):
            try:
                z = Zone.model_validate(item)
                rep.zones.append(z)
                zone_ids.add(z.id)
            except ValidationError as e:
                rep.errors.append(f"zones.yaml[{i}]: {e}")

    # 2. POIs
    seen_poi_ids: set[str] = set()
    for path, raw in load_yaml_items(base_dir / "poi"):
        try:
            p = Poi.model_validate(raw)
        except ValidationError as e:
            rep.errors.append(f"{path}: {e}")
            continue
        if p.id in seen_poi_ids:
            rep.errors.append(f"{path}: trùng poi id '{p.id}'")
        seen_poi_ids.add(p.id)

        if p.region == "ninh_binh_cu" and boundary is not None and not boundary.contains(Point(p.lon, p.lat)):
            rep.errors.append(
                f"{path} ({p.id}): tọa độ ({p.lat}, {p.lon}) nằm ngoài ranh giới Ninh Bình cũ"
            )
        if p.zone_id and zone_ids and p.zone_id not in zone_ids:
            rep.errors.append(f"{path} ({p.id}): zone_id '{p.zone_id}' không tồn tại trong zones.yaml")
        if not p.sources:
            rep.errors.append(f"{path} ({p.id}): thiếu sources")
        if "coordinates" not in p.field_sources and "lat" not in p.field_sources:
            rep.warnings.append(f"{path} ({p.id}): chưa ghi nguồn tọa độ trong field_sources")
        if p.open_hours.unknown:
            rep.warnings.append(f"{path} ({p.id}): open_hours đang unknown")
        if p.ticket.adult is None and not p.ticket.included_in_options and not p.options:
            rep.warnings.append(f"{path} ({p.id}): chưa có ticket.adult")
        # kiểm tra giá bất thường (> 5 triệu/vé)
        if p.ticket.adult is not None and p.ticket.adult > 5_000_000:
            rep.warnings.append(f"{path} ({p.id}): ticket.adult={p.ticket.adult:,} bất thường")
        rep.pois.append(p)

    # Kiểm tra trùng POI gần nhau (<100m & tên tương tự)
    for i in range(len(rep.pois)):
        for j in range(i + 1, len(rep.pois)):
            a, b = rep.pois[i], rep.pois[j]
            if a.parent_id == b.id or b.parent_id == a.id:
                continue
            d = haversine_m(a.lat, a.lon, b.lat, b.lon)
            if d < 100 and fuzz.ratio(a.name_vi.lower(), b.name_vi.lower()) >= 75:
                rep.warnings.append(f"Khả năng trùng POI: {a.id} và {b.id} (cách {d:.0f} m)")

    # 3. Restaurants
    seen_res: set[str] = set()
    for path, raw in load_yaml_items(base_dir / "restaurant"):
        try:
            r = Restaurant.model_validate(raw)
        except ValidationError as e:
            rep.errors.append(f"{path}: {e}")
            continue
        if r.id in seen_res:
            rep.errors.append(f"{path}: trùng restaurant id '{r.id}'")
        seen_res.add(r.id)
        if r.region == "ninh_binh_cu" and boundary is not None and not boundary.contains(Point(r.lon, r.lat)):
            rep.errors.append(f"{path} ({r.id}): tọa độ ngoài ranh giới Ninh Bình cũ")
        rep.restaurants.append(r)

    # 4. Lodgings
    seen_lod: set[str] = set()
    for path, raw in load_yaml_items(base_dir / "lodging"):
        try:
            l = Lodging.model_validate(raw)
        except ValidationError as e:
            rep.errors.append(f"{path}: {e}")
            continue
        if l.id in seen_lod:
            rep.errors.append(f"{path}: trùng lodging id '{l.id}'")
        seen_lod.add(l.id)
        if l.region == "ninh_binh_cu" and boundary is not None and not boundary.contains(Point(l.lon, l.lat)):
            rep.errors.append(f"{path} ({l.id}): tọa độ ngoài ranh giới Ninh Bình cũ")
        rep.lodgings.append(l)

    # 5. Cost model
    for path, raw in load_yaml_items(base_dir / "cost_model"):
        try:
            rep.cost_items.append(CostModelItem.model_validate(raw))
        except ValidationError as e:
            rep.errors.append(f"{path}: {e}")

    # 6. Season events
    for path, raw in load_yaml_items(base_dir / "season_event"):
        try:
            rep.events.append(SeasonEvent.model_validate(raw))
        except ValidationError as e:
            rep.errors.append(f"{path}: {e}")

    return rep


def write_quality_report(rep: ValidationReport, out_path: Path = QUALITY_REPORT) -> None:
    def conf_dist(items: list) -> dict[str, int]:
        d = {"high": 0, "medium": 0, "low": 0}
        for x in items:
            d[x.meta.confidence] = d.get(x.meta.confidence, 0) + 1
        return d

    poi_conf = conf_dist(rep.pois)
    res_conf = conf_dist(rep.restaurants)
    lod_conf = conf_dist(rep.lodgings)

    poi_review = [p for p in rep.pois if p.meta.needs_review]
    lines = [
        "# Báo cáo chất lượng dữ liệu",
        "",
        f"Ngày sinh báo cáo: **{date.today()}**",
        "",
        "## 1. Tổng quan khối lượng & mức tin cậy",
        "",
        "| Bộ dữ liệu | Hiện có | Mục tiêu tối thiểu | High | Medium | Low | Cần duyệt (`needs_review`) |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| POI | {len(rep.pois)} | 40 | {poi_conf['high']} | {poi_conf['medium']} | {poi_conf['low']} | {len(poi_review)} |",
        f"| Quán ăn | {len(rep.restaurants)} | 80 | {res_conf['high']} | {res_conf['medium']} | {res_conf['low']} | {sum(1 for x in rep.restaurants if x.meta.needs_review)} |",
        f"| Lưu trú | {len(rep.lodgings)} | 60 | {lod_conf['high']} | {lod_conf['medium']} | {lod_conf['low']} | {sum(1 for x in rep.lodgings if x.meta.needs_review)} |",
        f"| Cost model | {len(rep.cost_items)} | 30 | — | — | — | {sum(1 for x in rep.cost_items if x.meta.needs_review)} |",
        f"| Mùa vụ & lễ hội | {len(rep.events)} | 15 | — | — | — | {sum(1 for x in rep.events if x.meta.needs_review)} |",
        f"| Vùng (`zone`) | {len(rep.zones)} | — | — | — | — | — |",
        "",
        f"**Lỗi nghiêm trọng (Errors):** {len(rep.errors)} · **Cảnh báo (Warnings):** {len(rep.warnings)}",
        "",
    ]

    if rep.errors:
        lines.append("## 2. Lỗi cần sửa ngay")
        for e in rep.errors:
            lines.append(f"- ❌ {e}")
        lines.append("")

    if rep.warnings:
        lines.append("## 3. Cảnh báo")
        for w in rep.warnings:
            lines.append(f"- ⚠️ {w}")
        lines.append("")

    lines.append("## 4. Bảng chi tiết POI")
    lines.append("")
    lines.append("| ID | Tên | Vùng | Tọa độ | Vé người lớn | Giờ mở cửa | Tin cậy | Cần duyệt |")
    lines.append("|---|---|---|---|---:|---|---|---|")
    for p in rep.pois:
        ticket_str = (
            "theo option"
            if p.ticket.included_in_options
            else ("chưa rõ" if p.ticket.adult is None else f"{p.ticket.adult:,} đ")
        )
        oh_str = (
            "24/7"
            if p.open_hours.always_open
            else ("chưa rõ" if p.open_hours.unknown else ", ".join(f"{a}-{b}" for a, b in p.open_hours.default))
        )
        lines.append(
            f"| `{p.id}` | {p.name_vi} | `{p.zone_id or '-'}` | {p.lat:.5f}, {p.lon:.5f} | {ticket_str} | {oh_str} | `{p.meta.confidence}` | {'Có' if p.meta.needs_review else 'Không'} |"
        )
    lines.append("")

    if poi_review:
        lines.append("## 5. Danh sách POI cần người duyệt kiểm tra")
        for p in poi_review:
            note = p.meta.review_notes or "Cần xác minh lần cuối trước khi chuyển sang final."
            lines.append(f"- **`{p.id}`** ({p.name_vi}, `{p.meta.confidence}`): {note}")
        lines.append("")

    out_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write-report", action="store_true")
    args = parser.parse_args()

    rep = validate_all()
    print(
        f"Validated: {len(rep.pois)} POIs, {len(rep.restaurants)} restaurants, "
        f"{len(rep.lodgings)} lodgings, {len(rep.zones)} zones | "
        f"errors={len(rep.errors)}, warnings={len(rep.warnings)}"
    )
    for e in rep.errors:
        print("  ERROR:", e)
    for w in rep.warnings:
        print("  WARN:", w)
    if args.write_report:
        write_quality_report(rep)
        print(f"Wrote {QUALITY_REPORT}")
    if rep.errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
