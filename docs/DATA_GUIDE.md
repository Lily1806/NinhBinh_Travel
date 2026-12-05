# Hướng dẫn thu thập & nhập liệu (Schema v2)

Từ vựng chuẩn: `config/vocab.yaml` · Mô hình kiểm tra: `engine/models.py` · Chạy kiểm tra: `make report`.

## 1. Quy tắc bắt buộc

1. **Từ vựng duy nhất (`config/vocab.yaml`)**: mọi `category`, `tags`, `time_slots`, `suitable_for`, `cost_type`, `billing_unit`, `rounding_rule`, `entry_point.type`, `closure_conditions` phải nằm trong `config/vocab.yaml`. Không tự đặt mã mới.
2. **Một nguồn giá duy nhất**: không có trường `ticket` ở cấp POI. Giá tham quan/vé/thuyền/combo chỉ khai báo trong `options[].costs` (mọi POI có ít nhất 1 option mặc định). `ancillary_costs` chỉ chứa phụ phí cấp điểm (gửi xe máy, gửi ô tô, hướng dẫn viên, tip, phụ thu thuyền riêng).
3. **Chính sách giá có cấu trúc**: dùng `pricing_policy` (`child_free_below_cm`, `child_range_cm`, `senior_min_age`, `senior_requires_id`...) thay vì chỉ viết trong note.
4. **Chi phí theo nhóm / đối tượng**:
   - `per_person`: điền đủ `price_adult`, `price_child`, `price_senior`, `price_student` (`null` nếu chưa rõ).
   - `per_boat` / `per_vehicle` / `per_group` / `per_room`: bắt buộc có `group_size` (= **số người tối đa trên 1 đơn vị tính phí**, vd 4 người/thuyền, 2 người/xe máy, 5 người/ô tô) và `rounding_rule` (`ceil` | `floor` | `exact` | `shared_with_others`).
5. **Giờ mở cửa đọc được bằng máy**: khai báo `open_hours.seasons` (tách `summer`/`winter` hoặc `all_year`, `weekday`/`weekend`, `entry_close`, `site_close`) và `latest_start` / `latest_start_by_season` cho từng option. Validator tự kiểm tra `latest_start + duration_min <= site_close`.
6. **Độ tin cậy theo từng trường (`field_confidence`)**: quy ước **`high` CHỈ được đặt khi đã có `meta.last_verified`** (người duyệt đã xác minh). Trước khi duyệt: tối đa `medium`; trường suy luận (`crowd_pattern`, `queue_wait_min`...) hoặc mâu thuẫn để `low`.
7. **Kế thừa rõ ràng**: `options[].physical_level` và `options[].rain_ok` để `null` sẽ kế thừa từ `Poi`; khai báo giá trị sẽ ghi đè.
8. **Không lặp `interests`**: khớp sở thích khách qua bảng ánh xạ `interests -> categories + tags` trong `config/vocab.yaml`.

## 2. Quy ước điểm số & trường bổ sung

- `month_scores`: đủ 12 tháng `1..12`, thang `1` (kém/bão/quá bất lợi) → `5` (đẹp nhất, đúng mùa lúa/sen/bướm).
- `crowd_pattern`: dùng chung 6 khung giờ `vocab.yaml` (`sang_som`, `sang`, `trua`, `chieu`, `hoang_hon`, `toi`), mức `1` = vắng (chờ 0–5p), `2` = vừa (5–15p), `3` = đông (15–60p).
- `queue_wait_min`: thời gian chờ dự kiến (phút) theo `weekday / weekend / holiday`.
- `entry_points`: tọa độ cổng vào / bến thuyền / bãi xe; đặt `is_primary: true` cho điểm dùng tính ma trận di chuyển (`routing_lat`, `routing_lon`).
- `closure_conditions`: điều kiện đóng cửa / đổi tuyến có cấu trúc (`heavy_rain`, `storm`, `high_water`, `slippery_steps`...).
- `accessibility`: `wheelchair_accessible`, `elderly_friendly`, `stroller_friendly`, `step_count_approx`.

## 3. Quy trình lưu & ETL

YAML trong `data/staging/poi/*.yaml` là **nguồn gốc dữ liệu** (dễ duyệt, dễ diff trên Git) → `make report` kiểm tra → `make load` chuẩn hoá sang 3 bảng PostgreSQL (`poi`, `poi_option`, `poi_cost`) → `make matrix` tính ma trận tới `routing_lat, routing_lon`.
