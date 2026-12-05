# AI cá nhân hoá hành trình du lịch Ninh Bình (DATN)

Hệ thống gợi ý và cá nhân hoá lịch trình du lịch Ninh Bình (phạm vi MVP: **Ninh Bình cũ** trước 01/07/2025, có cột `region` để mở rộng sang Hà Nam cũ và Nam Định cũ) theo kiến trúc lai không cần dữ liệu lịch sử người dùng ban đầu:

> **Knowledge Base (PostgreSQL 16 + YAML có nguồn theo từng trường) → Bộ chấm điểm cá nhân hoá → Google OR-Tools TOPTW đa ngày → Đồ thị đường bộ OSM cục bộ (ô tô / xe máy không cao tốc / đi bộ) → Validator ràng buộc cứng H1–H12 → LLM Parser/Narrator + Hallucination Guard (0% bịa đặt) → FastAPI + Web Next.js & MapLibre GL.**

---

## Kết quả đánh giá tự động (40 persona + 100 câu parse tiếng Việt)

| Phương án | Qua Validator H1–H12 | Must-visit | Điểm cá nhân hoá TB | Jaccard (đa dạng persona) | p95 (ms) |
|---|---:|---:|---:|---:|---:|
| **OR-Tools Full (Đề xuất)** | **100.0%** | **100.0%** | **0.907** | **0.831** | **1,218** |
| Baseline B0 (Tour cố định) | 0.0% | 57.7% | 0.790 | 0.274 | < 1 |
| Baseline B1 (Greedy) | 100.0% | 100.0% | 0.812 | 0.800 | 4 |
| Ablation A1 (Bỏ cá nhân hoá) | 100.0% | 100.0% | 0.845 | 0.730 | 1,211 |
| Ablation A2 (Bỏ mùa/thời tiết) | 100.0% | 100.0% | 0.906 | 0.827 | 1,213 |

- **Tỉ lệ LLM/Narrator bịa địa điểm hoặc giá:** `0.0%` (mục tiêu `0%`) ✅
- **Độ chính xác trích xuất `/parse` trọn câu (100 câu tiếng Việt):** `100.0%` (mục tiêu `≥ 90%`) ✅
- **Quy mô dữ liệu:** `49 POI` (62 lựa chọn tham quan, 97 dòng chi phí), `140 quán ăn`, `100 cơ sở lưu trú`, `7,868 cạnh định tuyến OSM` (0 lỗi kiểm tra tự động).

Xem chi tiết tại [`eval/final_report.md`](eval/final_report.md) và báo cáo hiệu chỉnh đường đi tại [`docs/osrm_calibration.md`](docs/osrm_calibration.md).

---

## Cấu trúc thư mục

```text
DATN/
├── config/             # Từ vựng chuẩn vocab.yaml, weights.yaml, defaults.yaml, JSON Schema POI
├── data/
│   ├── raw/            # Ranh giới GADM Ninh Bình cũ, ứng viên OSM, khí hậu ERA5
│   ├── staging/        # Nguồn dữ liệu YAML có provenance theo từng trường (poi, restaurant, lodging...)
│   ├── gaps.md         # Các trường cần xác minh thêm (không bịa số)
│   └── quality_report.md
├── collectors/         # Script thu thập tái lập (OSM pyosmium, Open-Meteo ERA5)
├── etl/                # Schema 14 bảng chuẩn hoá (poi, poi_option, poi_cost...), validate & load DB
├── routing/            # Đồ thị đường bộ HN–NB (car/motorbike/walk), travel_matrix & calibrate.py
├── engine/             # Pydantic models v2, scoring, OR-Tools TOPTW solver, replan, validator H1–H12
├── llm/                # Provider trung lập, /parse, /narrate, Hallucination Guard, RAG có nguồn, JSON Schemas
├── api/                # FastAPI (/health, /zones, /poi, /parse, /plan, /replan, /chat)
├── web/                # Giao diện Next.js 15 + Tailwind + MapLibre GL (bản đồ + timeline + chi phí + RAG)
├── eval/               # 40 persona, 15 lịch tham chiếu, 100 câu parse, baselines B0/B1/B2, phiếu SUS
├── docs/               # INSTALL.md, OPERATIONS.md, osrm_calibration.md, decisions.md, báo cáo tuần
└── tests/              # 15 unit & integration tests (models, DB, validator, solver, LLM, API, baselines)
```

---

## Chạy nhanh ứng dụng

Hướng dẫn cài đặt chi tiết từ máy sạch xem tại [`docs/INSTALL.md`](docs/INSTALL.md).

```bash
# 1. Cài đặt & nạp dữ liệu vào PostgreSQL 16
uv sync
make db-init && make validate && make load

# 2. Khởi động Backend API (http://localhost:8000/docs)
make run-api

# 3. Khởi động Giao diện Web (http://localhost:3000) — ở terminal thứ hai
cd web && npm install && npm run dev
```

### Lệnh kiểm thử & đánh giá tái lập

```bash
make lint               # ruff check
make test               # 15 pytest tests
make eval-final         # đánh giá 5 phương án -> eval/final_report.md
uv run python -m routing.calibrate   # kiểm định routing -> docs/osrm_calibration.md
```

---

## Tài liệu chính cho đồ án

- Cài đặt từ đầu: [`docs/INSTALL.md`](docs/INSTALL.md)
- Quy trình cập nhật dữ liệu định kỳ & mở rộng 3 tỉnh: [`docs/OPERATIONS.md`](docs/OPERATIONS.md)
- Báo cáo đánh giá tổng hợp Chương 5: [`eval/final_report.md`](eval/final_report.md)
- Bộ phiếu khảo sát người dùng (SUS) & chấm điểm chuyên gia: [`eval/user_study/survey_and_expert_rubric.md`](eval/user_study/survey_and_expert_rubric.md)
- Báo cáo chất lượng dữ liệu & khoảng trống: [`data/quality_report.md`](data/quality_report.md), [`data/gaps.md`](data/gaps.md)

## Ghi nhận nguồn dữ liệu
- Mạng lưới đường bộ, quán ăn & lưu trú: © OpenStreetMap contributors (ODbL 1.0), tải từ Geofabrik.
- Ranh giới hành chính Ninh Bình cũ (trước 01/07/2025): GADM v4.1 (`VNM.42_1`).
- Khí hậu lịch sử 2015–2024: Open-Meteo Historical Weather API (ERA5, CC-BY 4.0).
- Giá vé, giờ mở cửa: tổng hợp từ các cổng thông tin chính thức (`disantrangan.vn`, `thungnham.com`, `dulichcucphuong.com.vn`, `visitninhbinh.com.vn`, `dulichninhbinh.com.vn`, `vietnamtourism.gov.vn`) kèm `source_url` và `field_confidence` trong từng bản ghi.
