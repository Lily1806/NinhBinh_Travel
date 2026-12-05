# Quy trình vận hành & cập nhật dữ liệu định kỳ (OPERATIONS)

Hệ thống áp dụng nguyên tắc **YAML là nguồn gốc duy nhất để con người duyệt (`data/staging/`) → ETL kiểm tra tự động → PostgreSQL phục vụ sản phẩm**.

---

## 1. Lịch cập nhật dữ liệu theo quý (khuyến nghị)

| Chu kỳ | Hạng mục cần kiểm tra | Tệp cần sửa |
|---|---|---|
| **Hàng quý (3 tháng/lần)** | Giá vé, phí thuyền, xe điện 15 POI Tier A (Tràng An, Tam Cốc, Hang Múa, Bái Đính, Thung Nham, Cúc Phương...) | `data/staging/poi/*.yaml` |
| **Theo mùa (Tháng 4 & Tháng 10)** | Chuyển khung giờ mùa hè / mùa đông (`open_hours.seasons`), sự kiện mùa lúa chín / mùa sen / lễ hội | `data/staging/poi/*.yaml`, `data/staging/season_event/ninh_binh_events.yaml` |
| **Hàng năm (Tháng 12)** | Lịch nghỉ lễ & Tết âm lịch năm kế tiếp (`holiday_calendar`), giá xe limousine / tàu hoả | `data/staging/holiday_calendar/`, `data/staging/transport_schedule/`, `data/staging/cost_model/` |
| **6 tháng/lần** | Làm mới danh sách quán ăn, lưu trú & mạng đường từ OpenStreetMap | `collectors/extract_osm_nb.py`, `collectors/build_osm_restaurants_lodgings.py` |

---

## 2. Quy trình chuẩn khi sửa hoặc bổ sung dữ liệu

1. **Chỉnh sửa tệp YAML** trong `data/staging/` tuân thủ từ vựng `config/vocab.yaml`:
   - Mọi bản ghi có độ tin cậy `high` **bắt buộc** cập nhật `last_verified` (ngày `YYYY-MM-DD`) và có nguồn trong `sources` / `field_sources`.
   - Nếu giá/giờ chưa xác minh được, giữ `confidence: low` và `needs_review: true`, đồng thời ghi rõ vào `data/gaps.md`.
   - Không tự ý thêm nhãn ngoài `config/vocab.yaml` (nếu cần nhãn mới, khai báo vào `config/vocab.yaml` trước).
2. **Kiểm tra tự động & sinh báo cáo chất lượng:**
   ```bash
   make validate
   make report                 # cập nhật data/quality_report.md và data/gaps.md
   ```
3. **Nạp lại vào PostgreSQL & kiểm thử hồi quy:**
   ```bash
   make load
   make test
   make eval-final             # xác nhận vẫn đạt 5/5 ngưỡng §11.1
   ```
4. **Cập nhật ma trận định tuyến** (chỉ khi thêm POI mới hoặc đổi `entry_points`):
   ```bash
   make matrix
   uv run python -m routing.calibrate
   ```

---

## 3. Mở rộng phạm vi địa lý (sau MVP Ninh Bình cũ)

Database đã thiết kế sẵn cột `region` (`ninh_binh_cu`, `ha_nam_cu`, `nam_dinh_cu`) và cặp địa chỉ hành chính cũ/mới (`ward_new`, `commune_old`, `district_old`):
1. Bổ sung polygon hành chính mới vào `data/raw/boundary/`.
2. Thêm `zone` mới cho khu vực Tam Chúc (Hà Nam cũ), Phủ Dày / Đền Trần / biển Quất Lâm (Nam Định cũ).
3. Thêm tệp POI với `region: ha_nam_cu` hoặc `nam_dinh_cu`, gỡ các địa danh tương ứng khỏi danh sách `OUT_OF_SCOPE_PLACES` trong `llm/parse.py`.
4. Chạy lại `make osm-extract matrix load validate test`.

---

## 4. Giám sát vận hành & quyền riêng tư

- Bảng `request_log` chỉ lưu `trip_request` và `itinerary` ở dạng **ẩn danh** (không lưu tên, số điện thoại, email, IP).
- Khi cấu hình LLM live (`LLM_PROVIDER=gemini|openai`), các truy vấn được cache theo SHA-256 tại `data/final/llm_cache.json` để tiết kiệm chi phí; luôn giữ `llm/guard.py` bật để bảo đảm **0% hallucination** (tự động fallback về template có căn cứ khi LLM vượt rào).
