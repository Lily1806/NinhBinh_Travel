# Báo cáo chất lượng dữ liệu (Schema v2)

Ngày sinh báo cáo: **2026-12-05** · Quy ước: `high` chỉ được đặt sau khi người duyệt xác nhận (`last_verified` != null).

## 1. Tổng quan khối lượng & mức tin cậy

| Bộ dữ liệu | Hiện có | Mục tiêu tối thiểu | High | Medium | Low | Cần duyệt |
|---|---:|---:|---:|---:|---:|---:|
| POI | 15 (25 options, 58 dòng giá) | 40 | 0 | 14 | 1 | 15 |
| Quán ăn | 0 | 80 | 0 | 0 | 0 | 0 |
| Lưu trú | 0 | 60 | 0 | 0 | 0 | 0 |
| Cost model | 0 | 30 | — | — | — | 0 |
| Mùa vụ & lễ hội | 0 | 15 | — | — | — | 0 |
| Vùng (`zone`) | 7 | — | — | — | — | — |

**Lỗi nghiêm trọng (Errors):** 0 · **Cảnh báo (Warnings):** 0

## 4. Bảng chi tiết POI

| ID | Tên | Vùng | Options | Giá mặc định (1 NL) | Giờ mở cửa | Độ tin cậy trường (giá / giờ / đông) | Cần duyệt |
|---|---|---|---:|---:|---|---|---|
| `chua-bai-dinh` | Chùa Bái Đính | `bai_dinh_gia_vien` | 2 | 150,000 đ | 06:00-21:00 | `low / medium / low` | Có |
| `chua-bich-dong` | Chùa Bích Động | `tam_coc_bich_dong` | 2 | 0 đ | 07:00-17:30 | `medium / medium / low` | Có |
| `chua-dich-long` | Chùa – Động Địch Lộng | `bai_dinh_gia_vien` | 1 | 0 đ | 06:30-17:30 | `medium / low / low` | Có |
| `co-do-hoa-lu` | Khu di tích lịch sử Cố đô Hoa Lư (Đền vua Đinh – Đền vua Lê) | `trang_an_hoa_lu` | 1 | 20,000 đ | 07:00-17:00 | `medium / medium / low` | Có |
| `dam-van-long` | Khu bảo tồn thiên nhiên đất ngập nước Vân Long (Đầm Vân Long) | `bai_dinh_gia_vien` | 1 | 100,000 đ | summer: 07:00-17:00 / winter: 07:30-16:30 | `low / medium / low` | Có |
| `den-thai-vi` | Đền Thái Vi | `tam_coc_bich_dong` | 1 | 0 đ | 07:00-17:00 | `medium / medium / low` | Có |
| `hang-mua` | Hang Múa (Núi Ngọa Long) | `tam_coc_bich_dong` | 2 | 150,000 đ | 06:00-19:00 | `low / medium / low` | Có |
| `nha-tho-da-phat-diem` | Nhà thờ đá Phát Diệm (Nhà thờ chính tòa Phát Diệm) | `kim_son` | 1 | 0 đ | 06:30-17:30 | `medium / medium / low` | Có |
| `nui-non-nuoc` | Núi Non Nước – Chùa Non Nước (Dục Thúy Sơn) | `tp_ninh_binh` | 1 | 5,000 đ | 06:00-18:00 | `low / medium / low` | Có |
| `pho-co-hoa-lu` | Phố cổ Hoa Lư (Hồ Kỳ Lân) | `tp_ninh_binh` | 2 | 0 đ | 07:00-23:00 | `medium / medium / low` | Có |
| `tam-coc` | Khu du lịch Tam Cốc – Bích Động (Tuyến thuyền Tam Cốc) | `tam_coc_bich_dong` | 2 | 250,000 đ | summer: 07:00-17:00 / winter: 07:30-16:30 | `medium / medium / low` | Có |
| `thung-nham` | Khu du lịch sinh thái Vườn chim Thung Nham | `tam_coc_bich_dong` | 1 | 250,000 đ | summer: 06:30-22:00 / winter: 07:00-22:00 | `medium / medium / low` | Có |
| `trang-an` | Khu du lịch sinh thái Tràng An | `trang_an_hoa_lu` | 3 | 300,000 đ | summer: 06:30-17:00 / winter: 07:00-16:30 | `medium / medium / low` | Có |
| `tuyet-tinh-coc-am-tien` | Động Am Tiên (Tuyệt Tình Cốc) | `trang_an_hoa_lu` | 2 | 50,000 đ | 07:00-18:00 | `low / medium / low` | Có |
| `vuon-quoc-gia-cuc-phuong` | Vườn quốc gia Cúc Phương | `nho_quan_cuc_phuong` | 3 | 60,000 đ | 07:00-17:00 | `medium / medium / low` | Có |

## 5. Danh sách POI chờ người duyệt xác minh
- **`chua-bai-dinh`** (`medium`): Kiểm tra bảng giá xe điện (150k cơ bản / 300k combo), giờ xe điện cuối buổi tối và số hotline chính thức của Chùa Bái Đính.
- **`chua-bich-dong`** (`medium`): Xác nhận mức phí gửi xe quanh cổng chùa (thường tự phát) và kiểm tra không thu phí vào cửa.
- **`chua-dich-long`** (`medium`): Tọa độ lấy từ Wikipedia (chưa có node riêng trên OSM); cần kiểm tra chính xác cổng chùa và giờ đóng cửa điện chính.
- **`co-do-hoa-lu`** (`medium`): Xác minh mức giảm vé người cao tuổi và phí gửi xe ô tô tại quảng trường Cố đô.
- **`dam-van-long`** (`medium`): Xác minh bảng giá đò tại bến Tập Ninh (80k hay 100k/đò, tối đa 2 hay 4 khách) và tọa độ chính xác của quầy vé bến thuyền.
- **`den-thai-vi`** (`medium`): Xác nhận hiện tại lối đường bộ vào đền Thái Vi vẫn không thu vé kiểm soát.
- **`hang-mua`** (`medium`): Giá vé 150.000 đ mới lấy từ nguồn đại lý (trước đây 100.000 đ) nên để field_confidence.costs=low; cần xác minh trực tiếp qua hotline 0378 699 330.
- **`nha-tho-da-phat-diem`** (`medium`): Xác nhận tên xã mới chính xác sau 07/2025 (Thượng Kiệm / Phát Diệm) và khung giờ đóng cửa nghỉ trưa của Nhà thờ Lớn nếu có.
- **`nui-non-nuoc`** (`medium`): Kiểm tra hiện tại cổng công viên Thúy Sơn còn thu phí 5.000 đ hay đã miễn phí hoàn toàn.
- **`pho-co-hoa-lu`** (`medium`): Kiểm tra lịch biểu diễn nghệ thuật cuối tuần và giá thuyền hồ Kỳ Lân mới nhất.
- **`tam-coc`** (`medium`): Xác minh chính sách giá người cao tuổi, phụ thu nếu khách đi lẻ 1–2 người không ghép đò, và phí đỗ xe Đồng Gừng.
- **`thung-nham`** (`medium`): Kiểm tra giờ chuyến thuyền vườn chim cuối cùng mùa hè/đông và phí gửi xe ô tô tại cổng.
- **`trang-an`** (`medium`): Xác nhận giá vé 300k/150k, giờ ngừng bán vé mùa hè/đông và phí bãi gửi ô tô/xe máy để gắn last_verified và nâng lên high.
- **`tuyet-tinh-coc-am-tien`** (`low`): MÂU THUẪN GIÁ VÉ (20k / 50k / 100k tùy nguồn); bắt buộc xác minh thực tế trước khi nâng confidence.
- **`vuon-quoc-gia-cuc-phuong`** (`medium`): Xác nhận giờ cụ thể các khung hướng dẫn vào Trung tâm Cứu hộ Linh trưởng (EPRC) và chính sách vé người cao tuổi.
