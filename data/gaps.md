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

## 2. Trạng thái sau Mốc M1 (đã hoàn thành thu thập v1, chờ đối chiếu mẫu thực tế)

- **POI (49 điểm — 62 options, 97 dòng `poi_cost`):** đã đạt mục tiêu 40–60 POI. Cần đối chiếu trực tiếp/gọi điện các điểm `confidence = low` (`tuyet-tinh-coc-am-tien`, `thung-nang`, `hang-trau-buffalo-cave`, `bao-tang-tam-coc`, `lang-noi-kenh-ga`, `dong-van-trinh`, `rung-ngap-man-kim-son`) và nâng `last_verified` cho 25+ POI trọng điểm.
- **Quán ăn (140 quán từ OSM phủ đủ 7 vùng):** tọa độ & tên lấy từ OSM; khoảng giá (`price_per_person_min/max`) và giờ mở cửa chưa ghi trên OSM đang gắn `field_confidence = low`, cần kiểm tra mẫu 20% (~28 quán trọng điểm dê núi / cơm cháy / miến lươn / chay).
- **Lưu trú (100 cơ sở từ OSM phủ đủ 7 vùng):** tọa độ & tên lấy từ OSM; khoảng giá phòng thấp/cao điểm đang ước lượng theo phân khúc (`field_confidence = low`), cần đối chiếu mẫu 20% (~20 cơ sở tiêu biểu theo tầm giá).
- **Hiệu chỉnh tốc độ routing:** cần đo mẫu 30–50 cặp điểm so với thời gian di chuyển thực tế (Google Maps) để ghi nhận sai số trong `docs/osrm_calibration.md`.
