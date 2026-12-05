"""Kiểm tra chất lượng dữ liệu tự động (v2) và sinh `data/quality_report.md`.

Kiểm tra:
1. Hợp lệ theo Pydantic schema v2 & từ vựng `config/vocab.yaml`
2. Tọa độ POI & mọi `entry_points` nằm trong ranh giới Ninh Bình cũ (`ninh_binh_cu.geojson`)
3. Nhất quán giờ mở cửa & `latest_start + duration_min <= site_close`
4. Nhất quán độ tin cậy (`high` chỉ được phép khi có `last_verified`)
5. Không trùng ID, cảnh báo trùng tên + tọa độ (< 100 m)
6. Nguồn theo từng trường (`field_sources`) & độ tin cậy theo từng trường (`field_confidence`)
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

        if p.region == "ninh_binh_cu" and boundary is not None:
            if not boundary.contains(Point(p.lon, p.lat)):
                rep.errors.append(f"{path} ({p.id}): tọa độ ({p.lat}, {p.lon}) ngoài ranh giới Ninh Bình cũ")
            for ep in p.entry_points:
                if not boundary.contains(Point(ep.lon, ep.lat)):
                    rep.errors.append(f"{path} ({p.id}): entry_point '{ep.id}' ngoài ranh giới Ninh Bình cũ")

        if p.zone_id and zone_ids and p.zone_id not in zone_ids:
            rep.errors.append(f"{path} ({p.id}): zone_id '{p.zone_id}' không tồn tại trong zones.yaml")
        if not p.sources:
            rep.errors.append(f"{path} ({p.id}): thiếu sources")
        if "coordinates" not in p.field_sources:
            rep.warnings.append(f"{path} ({p.id}): chưa ghi nguồn tọa độ trong field_sources")
        if not p.field_confidence:
            rep.warnings.append(f"{path} ({p.id}): thiếu field_confidence theo từng trường")
        if p.open_hours.unknown:
            rep.warnings.append(f"{path} ({p.id}): open_hours đang unknown")
        for opt in p.options:
            for c in opt.costs:
                for val in (c.price_adult, c.price_child, c.price_senior, c.price_min, c.price_max):
                    if val is not None and val > 5_000_000:
                        rep.warnings.append(f"{path} ({p.id}/{opt.id}): giá {val:,} bất thường")
        rep.pois.append(p)

    # Trùng POI gần nhau (< 100 m & tên tương tự)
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

    # 5. Cost model & Season events
    for path, raw in load_yaml_items(base_dir / "cost_model"):
        try:
            rep.cost_items.append(CostModelItem.model_validate(raw))
        except ValidationError as e:
            rep.errors.append(f"{path}: {e}")
    for path, raw in load_yaml_items(base_dir / "season_event"):
        try:
            rep.events.append(SeasonEvent.model_validate(raw))
        except ValidationError as e:
            rep.errors.append(f"{path}: {e}")

    return rep


def _summarize_default_cost(p: Poi) -> str:
    opt = p.default_option()
    mand = [c for c in opt.costs if c.mandatory]
    if not mand:
        return "0 đ"
    total_adult = sum(c.estimate_vnd(num_adults=1) for c in mand)
    return f"{total_adult:,} đ"


def _summarize_hours(p: Poi) -> str:
    if p.open_hours.always_open:
        return "24/7"
    if p.open_hours.unknown:
        return "chưa rõ"
    parts = []
    for s in p.open_hours.seasons:
        iv = ",".join(f"{a}-{b}" for a, b in s.weekday)
        tag = f"{s.name}: " if len(p.open_hours.seasons) > 1 else ""
        parts.append(f"{tag}{iv}")
    return " / ".join(parts)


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
    total_opts = sum(len(p.options) for p in rep.pois)
    total_costs = sum(len(p.ancillary_costs) + sum(len(o.costs) for o in p.options) for p in rep.pois)

    lines = [
        "# Báo cáo chất lượng dữ liệu (Schema v2)",
        "",
        f"Ngày sinh báo cáo: **{date.today()}** · Quy ước: `high` chỉ được đặt sau khi người duyệt xác nhận (`last_verified` != null).",
        "",
        "## 1. Tổng quan khối lượng & mức tin cậy",
        "",
        "| Bộ dữ liệu | Hiện có | Mục tiêu tối thiểu | High | Medium | Low | Cần duyệt |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| POI | {len(rep.pois)} ({total_opts} options, {total_costs} dòng giá) | 40 | {poi_conf['high']} | {poi_conf['medium']} | {poi_conf['low']} | {len(poi_review)} |",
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
    lines.append("| ID | Tên | Vùng | Options | Giá mặc định (1 NL) | Giờ mở cửa | Độ tin cậy trường (giá / giờ / đông) | Cần duyệt |")
    lines.append("|---|---|---|---:|---:|---|---|---|")
    for p in rep.pois:
        fc = p.field_confidence
        fc_str = f"{fc.get('costs', '-')} / {fc.get('open_hours', '-')} / {fc.get('crowd_pattern', '-')}"
        lines.append(
            f"| `{p.id}` | {p.name_vi} | `{p.zone_id or '-'}` | {len(p.options)} | {_summarize_default_cost(p)} | {_summarize_hours(p)} | `{fc_str}` | {'Có' if p.meta.needs_review else 'Không'} |"
        )
    lines.append("")

    if poi_review:
        lines.append("## 5. Danh sách POI chờ người duyệt xác minh")
        for p in poi_review:
            note = p.meta.review_notes or "Cần xác minh lần cuối trước khi gắn last_verified."
            lines.append(f"- **`{p.id}`** (`{p.meta.confidence}`): {note}")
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
