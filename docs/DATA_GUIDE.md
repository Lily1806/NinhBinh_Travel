# Hướng dẫn thu thập & nhập liệu (DATA GUIDE)

Áp dụng cho mọi người/agent nhập dữ liệu. Mô hình kiểm tra: `engine/models.py`. Chạy kiểm tra: `make validate`.

## 1. Quy tắc vàng

1. **Không bịa.** Không tìm được → để `null` (hoặc `open_hours.unknown: true`) và ghi vào `data/gaps.md`. `null` = chưa biết; `0` = miễn phí thật (phải có nguồn).
2. **Nguồn theo từng trường.** Mỗi trường dữ kiện (giá, giờ, tọa độ, địa chỉ, thời lượng…) liệt kê khoá nguồn trong `field_sources`.
3. **Giá & giờ: ≥ 2 nguồn** độc lập để đạt `high`; ít nhất 1 nguồn là `official`/`government`/`field_survey`/`phone`. Nguồn mâu thuẫn → lấy nguồn chính thức mới nhất, ghi mâu thuẫn vào `meta.review_notes`.
4. **Trường suy luận** (`avg_visit_min`, `physical_level`, `crowd_pattern`, `best_time_of_day`, `suitable_for`, `rain_ok`, `popularity`, `interests`): tổng hợp từ ≥ 3 nguồn review/blog, liệt kê trong `meta.derived_fields`, nguồn loại `derived` có `note` giải thích cách suy luận.
5. **Không sao chép nguyên văn** mô tả. `description_vi` tự viết, 1–3 câu.
6. **Tọa độ**: ưu tiên OSM (ghi `osm_id`), đối chiếu trên bản đồ. Phải nằm trong ranh giới Ninh Bình cũ.
7. **Tôn trọng điều khoản**: không crawl hàng loạt Google Maps/TripAdvisor/Booking/Foody/Agoda. Chỉ lấy mẫu thủ công, ghi URL. Không lưu nội dung review.
8. **Ngày giá**: giá thay đổi theo năm → ghi rõ năm áp dụng trong `note` của nguồn (vd "bảng giá 2025").

## 2. Mức tin cậy (`meta.confidence`)

| Mức | Điều kiện |
|---|---|
| `high` | Tọa độ OSM khớp + giá & giờ có ≥ 2 nguồn, trong đó ≥ 1 chính thức, cập nhật ≤ 24 tháng |
| `medium` | Có nguồn cho giá & giờ nhưng chỉ 1 nguồn chính thức, hoặc ≥ 2 nguồn không chính thức nhất quán |
| `low` | Thiếu giá/giờ, nguồn cũ > 24 tháng, hoặc mâu thuẫn chưa giải quyết → bắt buộc `needs_review: true` |

`needs_review` chỉ được đặt `false` sau khi **người duyệt** xác nhận (ghi `last_verified`).

## 3. Quy ước giá trị

- `physical_level`: 1 = đi bộ phẳng < 500 m · 2 = đi bộ ~1 km hoặc < 100 bậc · 3 = 100–300 bậc / đi bộ 2–3 km · 4 = 300–600 bậc / leo dốc · 5 = trekking đường rừng dài, leo khó.
- `popularity`: 5 = biểu tượng (Tràng An, Tam Cốc, Bái Đính, Hang Múa) · 4 = rất phổ biến · 3 = phổ biến · 2 = ít người biết · 1 = ngách.
- `crowd_pattern`: 1 = vắng, 2 = vừa, 3 = đông.
- `best_time_of_day`: `sang_som` (5–7h), `sang` (7–11h), `trua` (11–14h), `chieu` (14–17h), `hoang_hon` (17–18h30), `toi` (> 18h30).
- `tags` tự do (snake_case không dấu): `thuyen`, `hang_dong`, `leo_nui`, `chup_anh`, `hoang_hon`, `binh_minh`, `xe_dien`, `xe_dap`, `di_bo`, `dem`, `di_san_unesco`, `lua_chin`, `sen`, `chim`, ...
- Địa chỉ: `address` ghi theo địa chỉ **mới** nếu xác định được; `commune_old`/`district_old` ghi tên trước 1/7/2025.

## 4. Chi phí (`extra_costs`, `options[].cost_items`)

| unit | Khi nào | capacity |
|---|---|---|
| `per_adult` / `per_child` / `per_person` | vé theo người | – |
| `per_boat` | thuyền tính theo đò | số khách tối đa / đò |
| `per_vehicle` | xe điện thuê nguyên xe, xe đưa đón | số chỗ |
| `per_group` | phí cố định cả nhóm | – |

`mandatory: true` nếu không thể tham quan mà không trả (vd vé thuyền Tam Cốc); `false` nếu tuỳ chọn (xe điện, tip).

## 5. Quy trình

`data/raw/` (bản chụp nguồn, kết quả Overpass) → `data/staging/<loại>/<id>.yaml` (bản nháp có nguồn) → `make validate` → người duyệt → `data/final/` → `make load` → `make report`.
