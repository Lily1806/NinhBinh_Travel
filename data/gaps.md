# Danh sách dữ liệu còn thiếu / cần xác minh thực tế (`data/gaps.md`)

Cập nhật: 2026-12-05 (Giai đoạn M0 — 15 POI mẫu đầu tiên)

## 1. Mâu thuẫn / cần xác minh gấp trong 15 POI mẫu

| ID | Vấn đề cụ thể | Trạng thái hiện tại | Cách đề xuất xác minh |
|---|---|---|---|
| `tuyet-tinh-coc-am-tien` | **Mâu thuẫn giá vé người lớn:** nguồn cũ ghi 20.000 đ, nguồn mới ghi 50.000–100.000 đ | Tạm để `50000`, `confidence = low`, `needs_review = true` | Gọi ban quản lý / kiểm tra bảng giá thực tế tại cổng Am Tiên |
| `hang-mua` | Giá vé người lớn tăng từ 100.000 đ lên **150.000 đ** mới thấy ở nguồn đại lý, chưa đối chiếu được nguồn chính thức từ chủ đầu tư | `confidence = medium`, `needs_review = true` | Kiểm tra fanpage chính thức Hang Múa Ecolodge hoặc thực địa |
| `chua-bai-dinh` | Vé xe điện khứ hồi có nhiều gói (60k–100k cũ vs 150k cơ bản vs 300k combo mới) | `confidence = medium`, `needs_review = true` | Đối chiếu bảng giá niêm yết tại quầy xe điện Bái Đính |
| `dam-van-long` | Cách tính vé đò (80–100k/thuyền 2 khách hay theo người) & tọa độ chính xác bến thuyền (trên OSM mới có polygon khu bảo tồn) | `confidence = medium`, `needs_review = true` | Xác nhận bảng giá tại bến đò Tập Ninh, Gia Vân |
| `chua-dich-long` | Chưa có node riêng trên OSM (đang lấy tọa độ Wikipedia); giờ đóng cửa điện chính chưa có nguồn chính thức | `confidence = medium`, `needs_review = true` | Kiểm tra tọa độ thực tế và giờ mở cửa |
| `nui-non-nuoc` | Xác nhận còn thu phí vệ sinh 5.000 đ tại cổng công viên Thúy Sơn hay đã miễn phí | `confidence = medium`, `needs_review = true` | Kiểm tra tại cổng công viên Thúy Sơn |
| `nha-tho-da-phat-diem` | Tên đơn vị hành chính cấp xã mới sau 01/07/2025 (Nominatim ghi Thượng Kiệm) và lịch nghỉ trưa nhà thờ Lớn | `confidence = medium`, `needs_review = true` | Đối chiếu Nghị quyết sắp xếp xã/phường tỉnh Ninh Bình 2025 |
| Chung (nhiều POI) | Giá vé ưu đãi người cao tuổi (`price_senior`) ở Tam Cốc, Hang Múa, Cố đô Hoa Lư, Cúc Phương, Thung Nham chưa có thông báo công khai rõ | Để `null` (không điền đoán) | Xác minh trực tiếp khi gọi điện / đi thực địa |

## 2. Dữ liệu chưa thu thập (dành cho M1 — sau khi 15 POI mẫu được duyệt)

- **POI mở rộng (25–45 điểm còn lại):** các điểm Tier B/C trong `docs/02_danh_sach_dia_diem_ninh_binh.md` (chùa Bàn Long, làng thêu Văn Lâm, làng đá Ninh Vân, hồ Đồng Chương, động Thiên Hà, Minawa Kenhga Resort, hồ Yên Thắng, đền Quang Trung, đền Nguyễn Công Trứ, làng chiếu cói Kim Sơn, các điểm con trong VQG Cúc Phương, điểm cà phê view lúa/núi...).
- **Quán ăn (mục tiêu 80–150):** đã trích xuất sẵn **359 ứng viên OSM** trong `data/raw/osm/ninh_binh_osm_candidates.json`; cần làm sạch, phân loại món đặc sản (dê núi, cơm cháy, miến lươn, ốc núi, cá rô, chay...) và bổ sung khoảng giá + giờ mở cửa.
- **Lưu trú (mục tiêu 60–100):** đã trích xuất sẵn **307 ứng viên OSM** trong `data/raw/osm/ninh_binh_osm_candidates.json`; cần làm sạch và bổ sung giá thấp/cao điểm, loại phòng, tiện ích theo từng vùng (`zone_id`).
- **Bảng phụ trợ:** `cost_model` (30–50 mục), `season_event` (15–30 sự kiện), `holiday_calendar` (2026–2028), `transport_schedule` (xe khách/limousine/tàu HN–NB).
- **Hiệu chỉnh routing:** đo mẫu 30–50 cặp điểm so với thời gian di chuyển thực tế để hiệu chỉnh `routing_speeds_kmh`.
- **Bộ đánh giá:** 30–50 persona, 15–20 lịch trình tham chiếu, 100 câu test trích xuất `TripRequest`.
