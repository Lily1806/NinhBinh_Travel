"""Thu thập dữ liệu khí hậu trung bình theo tháng cho Ninh Bình từ Open-Meteo Historical Weather API (ERA5, 2015–2024).

Nguồn: Open-Meteo (https://archive-api.open-meteo.com/v1/archive), dữ liệu ERA5 (CC-BY 4.0).
Lưu nguyên bản vào `data/raw/weather/open_meteo_ninh_binh_2015_2024.json` và bảng tổng hợp vào `data/staging/weather_climate.yaml`.
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import date
from pathlib import Path

import httpx
import yaml

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "raw" / "weather" / "open_meteo_ninh_binh_2015_2024.json"
OUT_PATH = ROOT / "data" / "staging" / "weather_climate.yaml"

URL = "https://archive-api.open-meteo.com/v1/archive"
PARAMS = {
    "latitude": 20.2506,
    "longitude": 105.9745,
    "start_date": "2015-01-01",
    "end_date": "2024-12-31",
    "daily": "temperature_2m_max,temperature_2m_min,temperature_2m_mean,precipitation_sum,relative_humidity_2m_mean",
    "timezone": "Asia/Bangkok",
}


def main() -> None:
    RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not RAW_PATH.exists():
        print("Đang tải dữ liệu khí hậu ERA5 2015–2024 từ Open-Meteo...")
        r = httpx.get(URL, params=PARAMS, timeout=60)
        r.raise_for_status()
        RAW_PATH.write_text(r.text, encoding="utf-8")

    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    daily = raw["daily"]
    by_month: dict[int, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    rain_days_by_ym: dict[tuple[int, int], int] = defaultdict(int)
    rain_sum_by_ym: dict[tuple[int, int], float] = defaultdict(float)

    for i, dstr in enumerate(daily["time"]):
        y, m, _ = (int(x) for x in dstr.split("-"))
        for k in ("temperature_2m_max", "temperature_2m_min", "temperature_2m_mean", "relative_humidity_2m_mean"):
            v = daily[k][i]
            if v is not None:
                by_month[m][k].append(float(v))
        p = daily["precipitation_sum"][i]
        if p is not None:
            rain_sum_by_ym[(y, m)] += float(p)
            if float(p) >= 1.0:
                rain_days_by_ym[(y, m)] += 1

    items = []
    today = str(date.today())
    for m in range(1, 13):
        t_min = round(sum(by_month[m]["temperature_2m_min"]) / len(by_month[m]["temperature_2m_min"]), 1)
        t_max = round(sum(by_month[m]["temperature_2m_max"]) / len(by_month[m]["temperature_2m_max"]), 1)
        t_mean = round(sum(by_month[m]["temperature_2m_mean"]) / len(by_month[m]["temperature_2m_mean"]), 1)
        hum = round(sum(by_month[m]["relative_humidity_2m_mean"]) / len(by_month[m]["relative_humidity_2m_mean"]), 1)
        r_mm = round(sum(rain_sum_by_ym[(y, m)] for y in range(2015, 2025)) / 10.0, 1)
        r_days = round(sum(rain_days_by_ym[(y, m)] for y in range(2015, 2025)) / 10.0, 1)
        risk = "high" if r_mm >= 180 else ("medium" if r_mm >= 80 else "low")
        items.append(
            {
                "month": m,
                "region": "ninh_binh_cu",
                "temp_min_c": t_min,
                "temp_max_c": t_max,
                "temp_mean_c": t_mean,
                "rain_mm": r_mm,
                "rain_days": r_days,
                "humidity_pct": hum,
                "rain_risk": risk,
                "source_url": "https://archive-api.open-meteo.com/v1/archive",
                "collected_at": today,
            }
        )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(yaml.safe_dump({"items": items}, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"Đã tạo {OUT_PATH} ({len(items)} tháng)")


if __name__ == "__main__":
    main()
