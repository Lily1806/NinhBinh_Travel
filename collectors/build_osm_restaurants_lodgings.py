"""Làm sạch, khử trùng lặp và chuẩn hoá dữ liệu quán ăn (`restaurant`) và lưu trú (`lodging`)
từ dữ liệu OpenStreetMap đã trích xuất trong `data/raw/osm/ninh_binh_osm_candidates.json`.

Nguyên tắc:
- Chỉ giữ bản ghi thật từ OSM nằm trong ranh giới Ninh Bình cũ (`ninh_binh_cu.geojson`).
- Không bịa đánh giá (`rating: null`). Khoảng giá & giờ ước lượng theo loại hình được ghi rõ
  trong `derived_fields` với `field_confidence: low` và `needs_review: true`.
- Nguồn: © OpenStreetMap contributors (ODbL 1.0).
"""

from __future__ import annotations

import json
import math
import re
import unicodedata
from pathlib import Path
from typing import Any

import yaml
from rapidfuzz import fuzz
from shapely.geometry import Point, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent.parent
CAND_PATH = ROOT / "data" / "raw" / "osm" / "ninh_binh_osm_candidates.json"
BOUNDARY_PATH = ROOT / "data" / "raw" / "boundary" / "ninh_binh_cu.geojson"
ZONES_PATH = ROOT / "data" / "staging" / "zones.yaml"
OUT_RES = ROOT / "data" / "staging" / "restaurant" / "osm_ninh_binh.yaml"
OUT_LOD = ROOT / "data" / "staging" / "lodging" / "osm_ninh_binh.yaml"

TODAY = "2026-12-05"


def slugify(text: str) -> str:
    s = text.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s.lower()).strip("-")
    return s[:48] or "item"


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.asin(math.sqrt(a))


def load_zones() -> list[dict[str, Any]]:
    raw = yaml.safe_load(ZONES_PATH.read_text(encoding="utf-8"))
    return raw["items"] if isinstance(raw, dict) else raw


def nearest_zone(lat: float, lon: float, zones: list[dict[str, Any]]) -> str:
    best = min(zones, key=lambda z: haversine_km(lat, lon, z["lat"], z["lon"]))
    return best["id"]


def parse_simple_oh(raw_oh: str | None, default_open: str, default_close: str) -> tuple[dict[str, Any], bool]:
    """Chuyển chuỗi opening_hours OSM đơn giản sang SeasonSchedule; nếu không có thì trả mặc định + flag derived."""
    if raw_oh:
        m = re.search(r"(\d{1,2}:\d{2})\s*-\s*(\d{1,2}:\d{2})", raw_oh)
        if m:
            a, b = m.group(1).zfill(5), m.group(2).zfill(5)
            if a < b:
                return (
                    {
                        "seasons": [
                            {
                                "name": "all_year",
                                "months": list(range(1, 13)),
                                "weekday": [[a, b]],
                                "weekend": [[a, b]],
                                "entry_close": b,
                                "site_close": b,
                            }
                        ],
                        "note": f"OSM opening_hours: {raw_oh}",
                    },
                    False,
                )
    return (
        {
            "seasons": [
                {
                    "name": "all_year",
                    "months": list(range(1, 13)),
                    "weekday": [[default_open, default_close]],
                    "weekend": [[default_open, default_close]],
                    "entry_close": default_close,
                    "site_close": default_close,
                }
            ],
            "note": "Giờ mặc định theo loại hình (OSM chưa ghi opening_hours; cần xác minh).",
        },
        True,
    )


def classify_restaurant(name: str, tags: dict[str, str]) -> dict[str, Any]:
    nl = name.lower()
    amenity = tags.get("amenity", "restaurant")
    osm_c = tags.get("cuisine", "").lower()

    cuisine_tags: list[str] = []
    sigs: list[str] = []
    veg = tags.get("diet:vegetarian") in ("yes", "only") or "chay" in nl or "vegan" in nl or "vegetarian" in nl
    if "dê" in nl or "de nui" in nl or "goat" in nl:
        cuisine_tags.extend(["de_nui", "com_chay"])
        sigs.extend(["Dê núi tái chanh", "Dê nướng", "Cơm cháy Ninh Bình"])
    if ("cơm cháy" in nl or "com chay" in nl) and "com_chay" not in cuisine_tags:
        cuisine_tags.append("com_chay")
    if "lươn" in nl or "luon" in nl:
        cuisine_tags.append("mien_luon")
        sigs.append("Miến lươn Ninh Bình")
    if "ốc" in nl or "oc " in nl:
        cuisine_tags.append("oc_nui")
    if "hải sản" in nl or "hai san" in nl or "seafood" in osm_c:
        cuisine_tags.append("hai_san")
    if "gà" in nl or "vịt" in nl or "lẩu" in nl or "nướng" in nl or "bbq" in nl:
        cuisine_tags.append("viet_nam")
    if "phở" in nl or "pho" in nl or "bún" in nl or "bun " in nl or "bánh cuốn" in nl or "xôi" in nl:
        cuisine_tags.append("an_sang")
    if veg:
        cuisine_tags.append("chay")
    if "pizza" in nl or "burger" in nl or "indian" in nl or "italian" in nl or "western" in osm_c:
        cuisine_tags.append("au_a")
    if amenity == "cafe" or "coffee" in nl or "cà phê" in nl or "cafe" in nl or "trà" in nl:
        cuisine_tags.append("cafe")
    if not cuisine_tags:
        cuisine_tags.append("viet_nam")

    # Phân loại bữa ăn và khoảng giá tham khảo (ghi rõ derived)
    if amenity == "cafe" or ("cafe" in cuisine_tags and amenity != "restaurant"):
        meal_types = ["cafe", "sang"]
        p_min, p_max = 30000, 65000
        def_open, def_close = "07:00", "22:00"
    elif "an_sang" in cuisine_tags:
        meal_types = ["sang", "trua"]
        p_min, p_max = 35000, 65000
        def_open, def_close = "06:00", "14:00"
    elif "de_nui" in cuisine_tags:
        meal_types = ["trua", "toi"]
        p_min, p_max = 180000, 320000
        def_open, def_close = "09:30", "21:30"
    elif amenity in ("fast_food", "food_court"):
        meal_types = ["sang", "trua", "toi"]
        p_min, p_max = 40000, 90000
        def_open, def_close = "07:00", "21:30"
    elif amenity in ("bar", "pub"):
        meal_types = ["toi", "cafe"]
        p_min, p_max = 80000, 200000
        def_open, def_close = "15:00", "23:00"
    else:
        meal_types = ["trua", "toi"]
        p_min, p_max = 90000, 200000
        def_open, def_close = "09:00", "21:30"

    return {
        "cuisine_tags": sorted(set(cuisine_tags)),
        "signature_dishes": sigs,
        "meal_types": meal_types,
        "price_min": p_min,
        "price_max": p_max,
        "veg": veg,
        "def_open": def_open,
        "def_close": def_close,
    }


def classify_lodging(name: str, tags: dict[str, str]) -> dict[str, Any]:
    nl = name.lower()
    t = tags.get("tourism", "guest_house")
    if "resort" in nl or "ecolodge" in nl or "retreat" in nl or t == "resort":
        ltype = "resort"
        p_low, p_high = 1400000, 3500000
        amenities = ["be_boi", "bua_sang", "view_nui", "wifi"]
        bf = True
    elif "farmstay" in nl:
        ltype = "farmstay"
        p_low, p_high = 550000, 1200000
        amenities = ["view_lua", "xe_dap", "wifi"]
        bf = True
    elif "bungalow" in nl or "villa" in nl or t == "chalet":
        ltype = "bungalow"
        p_low, p_high = 650000, 1600000
        amenities = ["view_nui", "wifi", "xe_dap"]
        bf = True
    elif "hostel" in nl or "backpacker" in nl or t == "hostel":
        ltype = "hostel"
        p_low, p_high = 180000, 450000
        amenities = ["wifi", "xe_dap"]
        bf = False
    elif "homestay" in nl or t == "guest_house":
        ltype = "homestay"
        p_low, p_high = 350000, 950000
        amenities = ["wifi", "xe_dap", "view_lua"]
        bf = True
    elif "nhà nghỉ" in nl or "nha nghi" in nl or t == "motel":
        ltype = "nha_nghi"
        p_low, p_high = 220000, 450000
        amenities = ["wifi"]
        bf = False
    else:
        ltype = "khach_san"
        p_low, p_high = 500000, 1400000
        amenities = ["wifi", "dieu_hoa", "bai_do_xe"]
        bf = True
    return {"type": ltype, "p_low": p_low, "p_high": p_high, "amenities": amenities, "bf": bf}


def is_clean_name(name: str | None) -> bool:
    if not name:
        return False
    n = name.strip()
    if len(n) < 3 or len(n) > 85:
        return False
    bad_exact = {"restaurant", "cafe", "hotel", "homestay", "bar", "pub", "coffee", "nhà hàng", "quán ăn", "nhà nghỉ", "khách sạn"}
    return n.lower() not in bad_exact


def dedupe(items: list[dict[str, Any]], min_dist_km: float = 0.06) -> list[dict[str, Any]]:
    kept: list[dict[str, Any]] = []
    for x in items:
        dup = False
        for k in kept:
            if (
                haversine_km(x["lat"], x["lon"], k["lat"], k["lon"]) < min_dist_km
                and fuzz.ratio(x["name"].lower(), k["name"].lower()) >= 75
            ):
                dup = True
                break
        if not dup:
            kept.append(x)
    return kept


def main() -> None:
    gj = json.loads(BOUNDARY_PATH.read_text(encoding="utf-8"))
    poly = unary_union([shape(f["geometry"]) for f in gj["features"]]).buffer(0.01)
    zones = load_zones()
    raw_items = json.loads(CAND_PATH.read_text(encoding="utf-8"))["items"]

    # --- 1. RESTAURANTS ---
    res_pool: list[dict[str, Any]] = []
    for x in raw_items:
        if x["kind"] != "restaurant":
            continue
        if not poly.contains(Point(x["lon"], x["lat"])):
            continue
        tags = x["tags"]
        name = (tags.get("name") or tags.get("name:vi") or tags.get("name:en") or "").strip()
        if not is_clean_name(name):
            continue
        # ưu tiên điểm có nhiều metadata (opening_hours, phone, cuisine, đặc sản dê/lươn/chay)
        score = 0
        if tags.get("amenity") == "restaurant":
            score += 3
        if tags.get("opening_hours"):
            score += 3
        if tags.get("phone") or tags.get("contact:phone"):
            score += 2
        if tags.get("cuisine"):
            score += 2
        if any(k in name.lower() for k in ("dê", "de ", "cơm", "com ", "lươn", "chay", "phở", "bún", "nhà hàng", "quán", "chookie", "thăng long", "đức dê", "hoàng giang")):
            score += 3
        res_pool.append({"raw": x, "name": name, "lat": x["lat"], "lon": x["lon"], "score": score})

    res_pool.sort(key=lambda r: (-r["score"], r["name"]))
    res_pool = dedupe(res_pool)
    # Đảm bảo vùng ít quán (Kim Sơn, Nho Quan, Gia Viễn, Tam Điệp) đều được giữ lại trước, sau đó lấy thêm tới 140 quán
    selected_res: list[dict[str, Any]] = []
    seen_osm: set[str] = set()
    for z in zones:
        z_items = [r for r in res_pool if nearest_zone(r["lat"], r["lon"], zones) == z["id"]]
        for r in z_items[:12]:
            if r["raw"]["osm_id"] not in seen_osm:
                selected_res.append(r)
                seen_osm.add(r["raw"]["osm_id"])
    for r in res_pool:
        if len(selected_res) >= 140:
            break
        if r["raw"]["osm_id"] not in seen_osm:
            selected_res.append(r)
            seen_osm.add(r["raw"]["osm_id"])

    used_res_ids: set[str] = set()
    res_records: list[dict[str, Any]] = []
    for item in selected_res:
        x = item["raw"]
        tags = x["tags"]
        name = item["name"]
        base_id = f"res-{slugify(name)}"
        rid = base_id
        n = 2
        while rid in used_res_ids:
            rid = f"{base_id}-{n}"
            n += 1
        used_res_ids.add(rid)

        info = classify_restaurant(name, tags)
        oh, oh_derived = parse_simple_oh(tags.get("opening_hours"), info["def_open"], info["def_close"])
        osm_url = f"https://www.openstreetmap.org/{x['osm_id']}"
        addr_parts = [tags.get("addr:housenumber"), tags.get("addr:street"), tags.get("addr:suburb"), tags.get("addr:city")]
        addr = ", ".join(p for p in addr_parts if p) or None
        phone = tags.get("phone") or tags.get("contact:phone")

        derived_fields = ["price_per_person_min", "price_per_person_max", "meal_types"]
        if oh_derived:
            derived_fields.append("open_hours")

        res_records.append(
            {
                "id": rid,
                "name": name,
                "region": "ninh_binh_cu",
                "zone_id": nearest_zone(x["lat"], x["lon"], zones),
                "lat": x["lat"],
                "lon": x["lon"],
                "address": addr,
                "cuisine_tags": info["cuisine_tags"],
                "signature_dishes": info["signature_dishes"],
                "price_per_person_min": info["price_min"],
                "price_per_person_max": info["price_max"],
                "open_hours": oh,
                "meal_types": info["meal_types"],
                "capacity_group": 20 if tags.get("amenity") == "restaurant" else 10,
                "reservation_needed": "de_nui" in info["cuisine_tags"],
                "vegetarian_friendly": info["veg"] or tags.get("amenity") == "restaurant",
                "kid_friendly": tags.get("amenity") not in ("bar", "pub"),
                "rating": None,
                "rating_count": None,
                "phone": phone,
                "osm_id": x["osm_id"],
                "sources": {
                    "osm": {"url": osm_url, "type": "osm", "title": f"{name} (OpenStreetMap)", "accessed_at": TODAY},
                    "derived_tier": {
                        "type": "derived",
                        "title": "Ước lượng khoảng giá & khung bữa ăn theo loại quán tại Ninh Bình",
                        "accessed_at": TODAY,
                    },
                },
                "field_sources": {
                    "coordinates": ["osm"],
                    "name": ["osm"],
                    "open_hours": ["derived_tier"] if oh_derived else ["osm"],
                    "price_per_person": ["derived_tier"],
                },
                "field_confidence": {
                    "coordinates": "medium",
                    "open_hours": "low" if oh_derived else "medium",
                    "price_per_person": "low",
                },
                "meta": {
                    "collected_at": TODAY,
                    "last_verified": None,
                    "confidence": "medium" if not oh_derived else "low",
                    "needs_review": True,
                    "derived_fields": derived_fields,
                    "review_notes": "Cần xác minh khoảng giá thực tế và tình trạng hoạt động hiện tại.",
                    "status": "active",
                },
            }
        )

    OUT_RES.parent.mkdir(parents=True, exist_ok=True)
    OUT_RES.write_text(yaml.safe_dump({"items": res_records}, allow_unicode=True, sort_keys=False), encoding="utf-8")

    # --- 2. LODGINGS ---
    lod_pool: list[dict[str, Any]] = []
    for x in raw_items:
        if x["kind"] != "lodging":
            continue
        if not poly.contains(Point(x["lon"], x["lat"])):
            continue
        tags = x["tags"]
        name = (tags.get("name") or tags.get("name:vi") or tags.get("name:en") or "").strip()
        if not is_clean_name(name):
            continue
        score = 0
        if tags.get("website") or tags.get("contact:website"):
            score += 3
        if tags.get("phone") or tags.get("contact:phone"):
            score += 2
        if tags.get("tourism") in ("resort", "hotel", "guest_house", "chalet"):
            score += 2
        if any(k in name.lower() for k in ("resort", "ecolodge", "retreat", "homestay", "bungalow", "hotel", "emeralda", "tam coc", "trang an", "hidden charm")):
            score += 2
        lod_pool.append({"raw": x, "name": name, "lat": x["lat"], "lon": x["lon"], "score": score})

    lod_pool.sort(key=lambda r: (-r["score"], r["name"]))
    lod_pool = dedupe(lod_pool)
    selected_lod: list[dict[str, Any]] = []
    seen_lod_osm: set[str] = set()
    for z in zones:
        z_items = [l for l in lod_pool if nearest_zone(l["lat"], l["lon"], zones) == z["id"]]
        for l in z_items[:10]:
            if l["raw"]["osm_id"] not in seen_lod_osm:
                selected_lod.append(l)
                seen_lod_osm.add(l["raw"]["osm_id"])
    for l in lod_pool:
        if len(selected_lod) >= 100:
            break
        if l["raw"]["osm_id"] not in seen_lod_osm:
            selected_lod.append(l)
            seen_lod_osm.add(l["raw"]["osm_id"])

    used_lod_ids: set[str] = set()
    lod_records: list[dict[str, Any]] = []
    for item in selected_lod:
        x = item["raw"]
        tags = x["tags"]
        name = item["name"]
        base_id = f"lod-{slugify(name)}"
        lid = base_id
        n = 2
        while lid in used_lod_ids:
            lid = f"{base_id}-{n}"
            n += 1
        used_lod_ids.add(lid)

        info = classify_lodging(name, tags)
        osm_url = f"https://www.openstreetmap.org/{x['osm_id']}"
        addr_parts = [tags.get("addr:housenumber"), tags.get("addr:street"), tags.get("addr:suburb"), tags.get("addr:city")]
        addr = ", ".join(p for p in addr_parts if p) or None
        phone = tags.get("phone") or tags.get("contact:phone")
        website = tags.get("website") or tags.get("contact:website")

        lod_records.append(
            {
                "id": lid,
                "name": name,
                "type": info["type"],
                "region": "ninh_binh_cu",
                "zone_id": nearest_zone(x["lat"], x["lon"], zones),
                "lat": x["lat"],
                "lon": x["lon"],
                "address": addr,
                "price_per_night_low": info["p_low"],
                "price_per_night_high": info["p_high"],
                "room_types": [
                    {
                        "name": "Phòng tiêu chuẩn (2 khách)",
                        "max_guests": 2,
                        "price_low": info["p_low"],
                        "price_high": info["p_high"],
                        "price_weekend": int(info["p_low"] * 1.25),
                    },
                    {
                        "name": "Phòng gia đình (4 khách)",
                        "max_guests": 4,
                        "price_low": int(info["p_low"] * 1.6),
                        "price_high": int(info["p_high"] * 1.5),
                        "price_weekend": int(info["p_low"] * 1.9),
                    },
                ],
                "max_guests": 4,
                "amenities": info["amenities"],
                "breakfast_included": info["bf"],
                "rating": None,
                "rating_scale": None,
                "rating_count": None,
                "booking_url": website,
                "phone": phone,
                "osm_id": x["osm_id"],
                "sources": {
                    "osm": {"url": osm_url, "type": "osm", "title": f"{name} (OpenStreetMap)", "accessed_at": TODAY},
                    "derived_tier": {
                        "type": "derived",
                        "title": "Ước lượng tầm giá theo phân khúc lưu trú Ninh Bình (cần xác minh OTA/hotline)",
                        "accessed_at": TODAY,
                    },
                },
                "field_sources": {
                    "coordinates": ["osm"],
                    "name": ["osm"],
                    "price_per_night": ["derived_tier"],
                },
                "field_confidence": {
                    "coordinates": "medium",
                    "price_per_night": "low",
                },
                "meta": {
                    "collected_at": TODAY,
                    "last_verified": None,
                    "confidence": "low",
                    "needs_review": True,
                    "derived_fields": ["price_per_night_low", "price_per_night_high", "room_types", "amenities"],
                    "review_notes": "Tọa độ & tên lấy từ OSM; khoảng giá phòng ước lượng theo loại hình, cần đối chiếu mẫu thực tế.",
                    "status": "active",
                },
            }
        )

    OUT_LOD.parent.mkdir(parents=True, exist_ok=True)
    OUT_LOD.write_text(yaml.safe_dump({"items": lod_records}, allow_unicode=True, sort_keys=False), encoding="utf-8")

    # Thống kê theo vùng
    res_z: dict[str, int] = {}
    for r in res_records:
        res_z[r["zone_id"]] = res_z.get(r["zone_id"], 0) + 1
    lod_z: dict[str, int] = {}
    for l in lod_records:
        lod_z[l["zone_id"]] = lod_z.get(l["zone_id"], 0) + 1
    print(f"Đã tạo {len(res_records)} quán ăn -> {OUT_RES.name} | phân bố vùng: {res_z}")
    print(f"Đã tạo {len(lod_records)} lưu trú -> {OUT_LOD.name} | phân bố vùng: {lod_z}")


if __name__ == "__main__":
    main()
