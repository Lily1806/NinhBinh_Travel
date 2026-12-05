"""Bộ chấm điểm cá nhân hoá POI theo hồ sơ khách (`TripRequest`).

Đọc trọng số từ `config/weights.yaml` và ánh xạ sở thích từ `config/vocab.yaml`.
Mọi đặc trưng được chuẩn hoá về [0, 1] và trả về lý do có cấu trúc (`reasons`) phục vụ diễn giải & ablation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date as Date
from datetime import timedelta
from pathlib import Path
from typing import Any

import yaml

from engine.models import Poi, PoiOption, TripRequest
from engine.repo import KnowledgeBase, option_mandatory_cost, select_best_option
from engine.validator import max_allowed_physical
from engine.vocab import load_vocab

ROOT = Path(__file__).resolve().parent.parent
WEIGHTS_PATH = ROOT / "config" / "weights.yaml"


@dataclass
class ScoringConfig:
    weights: dict[str, float]
    must_visit_penalty_score: int = 10000
    disable_personalization: bool = False
    disable_season_weather: bool = False
    rain_mode: bool = False


@dataclass
class PoiScore:
    poi_id: str
    option_id: str
    score: float
    breakdown: dict[str, float] = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)


def load_scoring_config(
    disable_personalization: bool = False,
    disable_season_weather: bool = False,
    rain_mode: bool = False,
) -> ScoringConfig:
    raw = yaml.safe_load(WEIGHTS_PATH.read_text(encoding="utf-8"))
    return ScoringConfig(
        weights=dict(raw["weights"]),
        must_visit_penalty_score=int(raw.get("must_visit_penalty_score", 10000)),
        disable_personalization=disable_personalization,
        disable_season_weather=disable_season_weather,
        rain_mode=rain_mode,
    )


def _interest_match(poi: Poi, interests: list[str], vocab: dict[str, Any]) -> tuple[float, list[str]]:
    if not interests:
        return 0.5, []
    imap = vocab.get("interests", {})
    poi_tags = set(poi.tags)
    hits = 0
    matched_names: list[str] = []
    for it in interests:
        spec = imap.get(it, {})
        cats = set(spec.get("categories", []))
        tags = set(spec.get("tags", []))
        if poi.category in cats or bool(poi_tags & tags):
            hits += 1
            matched_names.append(it)
    return hits / len(interests), matched_names


def _group_match(poi: Poi, opt: PoiOption, req: TripRequest) -> tuple[float, list[str]]:
    reasons: list[str] = []
    score = 0.5
    wanted: list[str] = []
    if req.group_type == "gia_dinh_tre_nho":
        wanted.extend(["gia_dinh", "tre_nho"])
    elif req.group_type:
        wanted.append(req.group_type)
    if req.num_children > 0 and "tre_nho" not in wanted:
        wanted.append("tre_nho")
    if req.num_seniors > 0 and "nguoi_lon_tuoi" not in wanted:
        wanted.append("nguoi_lon_tuoi")
    if req.language == "en":
        wanted.append("khach_nuoc_ngoai")

    if not wanted:
        return score, reasons

    eff_phys = poi.effective_physical_level(opt)
    good = sum(1 for g in wanted if g in poi.suitable_for)
    bad = sum(1 for g in wanted if g in poi.not_suitable_for)
    # Nếu option đã hạ mức vận động (vd Hang Múa chân núi physical=1), không phạt not_suitable_for cũ
    if bad > 0 and eff_phys <= 2 and opt.physical_level is not None:
        bad = 0
        good = max(good, 1)

    score = max(0.0, min(1.0, 0.35 + 0.65 * (good / len(wanted)) - 0.5 * (bad / len(wanted))))
    if req.num_seniors > 0 and poi.accessibility.elderly_friendly:
        score = min(1.0, score + 0.15)
        reasons.append("Địa hình thân thiện với người lớn tuổi")
    elif req.num_children > 0 and ("tre_nho" in poi.suitable_for or "giao_duc" in poi.tags):
        reasons.append("Phù hợp gia đình có trẻ nhỏ")
    elif req.group_type == "cap_doi" and ("chup_anh" in poi.tags or "hoang_hon" in poi.tags):
        reasons.append("Không gian đẹp, hợp cặp đôi")
    return score, reasons


def _season_weather_score(
    poi: Poi,
    opt: PoiOption,
    req: TripRequest,
    kb: KnowledgeBase,
    rain_mode: bool,
) -> tuple[float, list[str]]:
    reasons: list[str] = []
    d0 = req.start_date or Date(2027, 3, 20)
    month = d0.month

    base = (poi.month_scores.get(month, 3) - 1) / 4.0 if poi.month_scores else 0.5
    if poi.month_scores.get(month, 3) == 5:
        reasons.append(f"Đúng mùa đẹp nhất trong năm (tháng {month})")

    # Kiểm tra sự kiện mùa vụ trong tháng
    for ev in kb.events:
        if poi.id in ev.poi_ids and month in ev.solar_months:
            if "dep_hon" in ev.effect:
                base = min(1.0, base + 0.2)
                reasons.append(ev.name_vi)
            if "han_che" in ev.effect and not poi.effective_rain_ok(opt):
                base = max(0.0, base - 0.2)

    # Thời tiết mưa (mùa mưa hoặc bật chế độ trời mưa)
    clim = kb.climate.get(month, {})
    rain_ok = poi.effective_rain_ok(opt)
    if rain_mode:
        if rain_ok or poi.indoor_outdoor == "indoor":
            base = min(1.0, base + 0.35)
            reasons.append("Phù hợp tham quan khi trời mưa (có mái che / trong nhà)")
        else:
            base = 0.0
    elif clim.get("rain_risk") == "high" and not rain_ok:
        base = max(0.0, base - 0.15)

    return base, reasons


def _crowd_penalty(poi: Poi, req: TripRequest, kb: KnowledgeBase) -> float:
    if not poi.crowd_pattern:
        return 0.2
    d0 = req.start_date or Date(2027, 3, 20)
    days = req.num_days or 1
    levels: list[int] = []
    for i in range(days):
        d = d0 + timedelta(days=i)
        if d in kb.holidays:
            m = poi.crowd_pattern.holiday
        elif d.weekday() >= 5:
            m = poi.crowd_pattern.weekend
        else:
            m = poi.crowd_pattern.weekday
        if m:
            levels.append(round(sum(m.values()) / len(m)))
    avg_lvl = sum(levels) / len(levels) if levels else 2.0
    return max(0.0, min(1.0, (avg_lvl - 1.0) / 2.0))


def score_poi(
    poi: Poi,
    req: TripRequest,
    kb: KnowledgeBase,
    cfg: ScoringConfig | None = None,
) -> PoiScore:
    cfg = cfg or load_scoring_config()
    vocab = load_vocab()
    max_phys = max_allowed_physical(req)
    opt = select_best_option(poi, max_phys, rain_mode=cfg.rain_mode)
    w = cfg.weights

    f_pop = (poi.popularity - 1) / 4.0
    f_wish = 1.0 if poi.id in req.wish_visit else 0.0

    # Chi phí tương đối so với ngân sách ngày
    p_cost = option_mandatory_cost(poi, opt, req.num_adults, req.num_children, req.num_seniors)
    total_budget = req.total_budget() or 4_000_000
    per_day_budget = max(total_budget / max(req.num_days or 1, 1), 300_000)
    p_cost_pen = min(1.0, p_cost / (per_day_budget * 0.6))

    eff_phys = poi.effective_physical_level(opt)
    phys_pen = 0.0
    if eff_phys > max_phys:
        phys_pen = 1.0
    elif eff_phys == max_phys and max_phys <= 2:
        phys_pen = 0.25

    reasons: list[str] = []
    if poi.id in req.must_visit:
        reasons.append("Địa điểm bắt buộc bạn đã chọn")
    elif poi.id in req.wish_visit:
        reasons.append("Nằm trong danh sách địa điểm bạn muốn ghé")

    if cfg.disable_personalization:
        f_int = 0.5
        f_grp = 0.5
        f_crowd = 0.2
    else:
        f_int, matched_i = _interest_match(poi, req.interests, vocab)
        if matched_i:
            reasons.append(f"Khớp sở thích: {', '.join(matched_i)}")
        f_grp, grp_r = _group_match(poi, opt, req)
        reasons.extend(grp_r)
        f_crowd = _crowd_penalty(poi, req, kb)

    if cfg.disable_season_weather:
        f_season = 0.5
    else:
        f_season, sea_r = _season_weather_score(poi, opt, req, kb, cfg.rain_mode)
        reasons.extend(sea_r)

    # Điểm chuẩn hoá (cộng offset 0.35 để điểm luôn dương với điểm hợp lệ)
    raw_score = (
        0.35
        + w["interest_match"] * f_int
        + w["group_match"] * f_grp
        + w["popularity"] * f_pop
        + w["season_weather"] * f_season
        + w["wish_visit_bonus"] * f_wish
        - w["cost_penalty"] * p_cost_pen
        - w["physical_mismatch_penalty"] * phys_pen
        - w["crowd_penalty"] * f_crowd
    )
    if opt.id != poi.default_option().id:
        reasons.append(f"Chọn phương án '{opt.name_vi}' phù hợp với đoàn")
    if not reasons:
        reasons.append(f"Điểm tiêu biểu của Ninh Bình (độ phổ biến {poi.popularity}/5)")

    return PoiScore(
        poi_id=poi.id,
        option_id=opt.id,
        score=round(max(0.05, raw_score), 4),
        breakdown={
            "interest_match": round(f_int, 3),
            "group_match": round(f_grp, 3),
            "popularity": round(f_pop, 3),
            "season_weather": round(f_season, 3),
            "wish_visit": f_wish,
            "cost_penalty": round(p_cost_pen, 3),
            "physical_penalty": round(phys_pen, 3),
            "crowd_penalty": round(f_crowd, 3),
        },
        reasons=reasons[:4],
    )


def score_all_pois(
    req: TripRequest,
    kb: KnowledgeBase,
    cfg: ScoringConfig | None = None,
) -> dict[str, PoiScore]:
    cfg = cfg or load_scoring_config()
    return {pid: score_poi(poi, req, kb, cfg) for pid, poi in kb.pois.items()}
