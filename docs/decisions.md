# Các quyết định kiến trúc & phạm vi (ADR)

Cập nhật: 2026-12-05

## 1. Tổ chức thực hiện
- Thực hiện bởi 1 sinh viên làm Đồ án tốt nghiệp (ưu tiên chất lượng, độ chính xác dữ liệu, tính khoa học khi bảo vệ) + AI coding agent hỗ trợ triển khai; sinh viên đóng vai trò người duyệt (review) và người kiểm thử (tester).
- Tiến độ linh hoạt: hoàn thành các mốc càng sớm càng tốt nhưng **không cắt giảm chất lượng dữ liệu và kiểm thử**.

## 2. Môi trường & hạ tầng cục bộ (macOS Apple M1, 8 GB RAM, không cài Docker)
- **Database:** Dùng **PostgreSQL 16** chạy trực tiếp qua Homebrew (`ninhbinh_trip`). Schema viết bằng SQL chuẩn + hàm `haversine_km` (tương thích 100% khi sau này chuyển sang Docker PostGIS + pgvector nếu deploy VPS). Giữ sẵn `docker-compose.yml` cho môi trường triển khai có Docker.
- **Routing / Ma trận di chuyển:** Dùng **đồ thị đường bộ OpenStreetMap cục bộ** trích trực tiếp từ `vietnam-latest.osm.pbf` bằng `pyosmium` + `networkx` (với 3 profile tốc độ `car`, `motorbike` cấm cao tốc, `walk`, có hệ số hiệu chỉnh cho đường Việt Nam). Kiến trúc `routing/` tách giao diện backend để có thể trỏ sang OSRM HTTP server khi chạy trên máy có Docker mà không sửa code engine.
- **LLM:** Lớp trừu tượng `llm/provider.py` hỗ trợ OpenAI-compatible API / Gemini API / Ollama local + cơ chế cache kết quả theo hash prompt + template fallback khi không có API key hoặc guard phát hiện bịa thông tin.
- **Triển khai:** Chạy đầy đủ cục bộ (FastAPI + Next.js) kèm kịch bản `make` tái lập từ đầu; sẵn sàng cấu hình deploy khi cần.

## 3. Hành chính sau sáp nhập 01/07/2025
- Phạm vi MVP: **Ninh Bình cũ** (trước sáp nhập Hà Nam – Nam Định – Ninh Bình ngày 01/07/2025).
- DB giữ cột `region` (`ninh_binh_cu`, `ha_nam_cu`, `nam_dinh_cu`) và lưu song song địa chỉ mới (`ward_new`) cùng địa danh cũ (`commune_old`, `district_old`) để khớp các nguồn tài liệu trước 07/2025.
- Ranh giới kiểm tra tọa độ dùng **polygon cố định** của Ninh Bình cũ (lưu trong `data/raw/boundary/ninh_binh_cu.geojson`).

## 4. Nguồn dữ liệu & tuân thủ
- Ưu tiên nguồn mở (OSM ODbL, Wikipedia/Wikidata, Open-Meteo) và nguồn chính thức (Sở Du lịch / Sở VHTTDL, cổng thông tin tỉnh, website/fanpage ban quản lý khu du lịch, vietnamtourism.gov.vn).
- Không crawl hàng loạt các trang cấm bot (Google Maps, TripAdvisor, Booking, Agoda, Foody). Không lưu cache dài hạn nội dung từ Google Places API (chỉ lưu `google_place_id` nếu cần tạo liên kết).
- Mọi bản ghi có nguồn theo từng trường (`field_sources`), mọi điểm chưa xác minh gắn `needs_review = true` và ghi vào `data/gaps.md`.
