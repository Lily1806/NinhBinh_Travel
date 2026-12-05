# AI cá nhân hoá hành trình du lịch Ninh Bình (DATN)

Hệ thống gợi ý và cá nhân hoá lịch trình du lịch Ninh Bình (phạm vi MVP: Ninh Bình cũ trước 01/07/2025, có cột `region` để mở rộng sang Hà Nam cũ và Nam Định cũ) theo kiến trúc lai:

**Knowledge Base (PostgreSQL 16) + Luật chấm điểm + Solver tối ưu (OR-Tools TOPTW) + Đồ thị đường bộ OSM cục bộ + Validator ràng buộc cứng + LLM (structured output & diễn giải có kiểm tra bịa đặt).**

## Cấu trúc thư mục

```
DATN/
├── data/
│   ├── raw/            # Dữ liệu nguyên bản (OSM, GADM ranh giới, Open-Meteo)
│   ├── staging/        # Dữ liệu YAML có nguồn theo từng trường (đang duyệt)
│   ├── final/          # Dữ liệu đã chốt & đồ thị routing
│   ├── gaps.md         # Các điểm còn thiếu / mâu thuẫn cần xác minh
│   └── quality_report.md
├── collectors/         # Script thu thập tái lập (OSM, Open-Meteo...)
├── etl/                # Schema SQL, kiểm tra chất lượng, nạp DB
├── routing/            # Đồ thị đường bộ cục bộ (car/motorbike/walk) & travel_matrix
├── engine/             # Pydantic models, chấm điểm, OR-Tools solver, chi phí, validator
├── llm/                # Trích xuất TripRequest, diễn giải, kiểm tra bịa đặt, RAG
├── api/                # FastAPI (/parse, /plan, /replan, /poi, /chat)
├── web/                # Giao diện Next.js + MapLibre GL
├── eval/               # Persona, lịch tham chiếu, test trích xuất, baseline & ablation
├── config/             # weights.yaml, defaults.yaml
├── docs/               # Phân tích, danh sách điểm, kế hoạch, ADR, DATA_GUIDE, báo cáo tuần
└── tests/              # Unit & integration tests
```

## Chạy nhanh (tái lập từ đầu)

```bash
# 1. Cài đặt gói Python
uv sync

# 2. Tạo DB & nạp schema PostgreSQL 16
make db-init

# 3. Trích xuất ứng viên OSM & đồ thị đường bộ HN–NB (từ vietnam-latest.osm.pbf)
make osm-extract

# 4. Kiểm tra chất lượng dữ liệu & sinh data/quality_report.md
make report

# 5. Nạp dữ liệu vào PostgreSQL
make load

# 6. Tính ma trận di chuyển (car, motorbike, walk)
make matrix

# 7. Kiểm thử & lint
make test
make lint
```

## Ghi nhận nguồn dữ liệu
- Dữ liệu bản đồ và mạng lưới đường bộ: © OpenStreetMap contributors (ODbL 1.0), tải từ Geofabrik.
- Ranh giới hành chính Ninh Bình cũ (trước 01/07/2025): GADM v4.1 (`VNM.42_1`).
- Dữ liệu khí hậu lịch sử 2015–2024: Open-Meteo Historical Weather API (ERA5, CC-BY 4.0).
- Giá vé, giờ mở cửa: tổng hợp từ các cổng thông tin du lịch chính thức (`disantrangan.vn`, `thungnham.com`, `dulichcucphuong.com.vn`, `visitninhbinh.com.vn`, `dulichninhbinh.com.vn`, `vietnamtourism.gov.vn`) và các nguồn tham khảo có ghi chú rõ trong từng bản ghi.
