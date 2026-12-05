# Hướng dẫn cài đặt & chạy từ đầu (INSTALL)

Hệ thống được thiết kế để **tái lập hoàn toàn từ đầu** trên máy cục bộ (macOS / Linux / Windows WSL2) mà không cần API trả phí để chạy chế độ lõi.

---

## 1. Yêu cầu môi trường

- **Python 3.12+** và trình quản lý gói [`uv`](https://docs.astral.sh/uv/)
- **PostgreSQL 16+** (chạy native hoặc qua `docker-compose.yml`)
- **Node.js 20+** và `npm 10+` (cho giao diện Web Next.js)
- Dung lượng đĩa trống tối thiểu ~1.5 GB (nếu xây lại đồ thị OSM từ `vietnam-latest.osm.pbf`)

---

## 2. Cài đặt Backend & Database

### Bước 1: Clone repo & cài phụ thuộc Python
```bash
git clone git@github.com:Lily1806/NinhBinh_Travel.git
cd NinhBinh_Travel
cp .env.example .env
uv sync
```

Chỉnh `DATABASE_URL` trong `.env` nếu tên user PostgreSQL khác mặc định, ví dụ:
```env
DATABASE_URL=postgresql://tranly@localhost:5432/ninhbinh_trip
LLM_PROVIDER=mock
```
*(Nếu muốn bật LLM live cho `/parse` và `/narrate`, đặt `LLM_PROVIDER=gemini` hoặc `openai` và điền khóa API tương ứng trong `.env`.)*

### Bước 2: Khởi tạo PostgreSQL & nạp cơ sở dữ liệu
```bash
createdb ninhbinh_trip        # bỏ qua nếu database đã tồn tại
make db-init                  # tạo 14 bảng chuẩn hoá + hàm haversine_km
make validate                 # kiểm tra 0 lỗi trên 49 POI, 140 quán ăn, 100 lưu trú
make load                     # nạp toàn bộ dữ liệu staging + 40 persona vào Postgres
```

### Bước 3: Dựng ma trận định tuyến OSM (`travel_matrix`)
- Tải `vietnam-latest.osm.pbf` từ Geofabrik vào `data/raw/osm/vietnam-latest.osm.pbf` (khoảng 320 MB).
- Chạy trích xuất đồ thị hành lang Hà Nội – Ninh Bình và tính ma trận 3 chế độ (`car`, `motorbike`, `walk`):
```bash
make osm-extract              # ~35 giây -> data/final/routing_graph_hn_nb.pkl
make matrix                   # ~2 phút -> nạp 7,868 cạnh có polyline vào travel_matrix
```

### Bước 4: Kiểm thử & đánh giá tự động
```bash
make lint                     # ruff check
make test                     # 13 test đơn vị & tích hợp (engine, validator, LLM, API)
make eval-final               # chạy so sánh 5 phương án (OR-Tools, B0, B1, A1, A2) -> eval/final_report.md
```

---

## 3. Chạy API & Giao diện Web

### Khởi động FastAPI (cổng 8000)
```bash
make run-api
# Kiểm tra: http://localhost:8000/health và Swagger UI: http://localhost:8000/docs
```

### Cài đặt & khởi động Web Next.js (cổng 3000)
```bash
cd web
npm install
npm run dev
# Truy cập: http://localhost:3000
```

*(Tuỳ chọn: đặt `NEXT_PUBLIC_API_URL=http://localhost:8000` trong `web/.env.local` nếu API chạy ở cổng/host khác.)*

---

## 4. Chạy CLI sinh lịch trình nhanh (không cần giao diện web)
```bash
uv run python -m engine.plan --text "2 người đi Ninh Bình 2N1Đ ngân sách 3 củ bằng xe máy, muốn đi Tràng An và Hang Múa"
```
