# Báo cáo chất lượng dữ liệu

Ngày sinh báo cáo: **2026-12-05**

## 1. Tổng quan khối lượng & mức tin cậy

| Bộ dữ liệu | Hiện có | Mục tiêu tối thiểu | High | Medium | Low | Cần duyệt (`needs_review`) |
|---|---:|---:|---:|---:|---:|---:|
| POI | 15 | 40 | 9 | 5 | 1 | 15 |
| Quán ăn | 0 | 80 | 0 | 0 | 0 | 0 |
| Lưu trú | 0 | 60 | 0 | 0 | 0 | 0 |
| Cost model | 0 | 30 | — | — | — | 0 |
| Mùa vụ & lễ hội | 0 | 15 | — | — | — | 0 |
| Vùng (`zone`) | 7 | — | — | — | — | — |

**Lỗi nghiêm trọng (Errors):** 0 · **Cảnh báo (Warnings):** 0

## 4. Bảng chi tiết POI

| ID | Tên | Vùng | Tọa độ | Vé người lớn | Giờ mở cửa | Tin cậy | Cần duyệt |
|---|---|---|---|---:|---|---|---|
| `chua-bai-dinh` | Chùa Bái Đính | `bai_dinh_gia_vien` | 20.27504, 105.86513 | 0 đ | 06:00-21:00 | `medium` | Có |
| `chua-bich-dong` | Chùa Bích Động | `tam_coc_bich_dong` | 20.21746, 105.91571 | 0 đ | 07:00-17:30 | `high` | Có |
| `chua-dich-long` | Chùa – Động Địch Lộng | `bai_dinh_gia_vien` | 20.36917, 105.91194 | 0 đ | 06:30-17:30 | `medium` | Có |
| `co-do-hoa-lu` | Khu di tích lịch sử Cố đô Hoa Lư (Đền vua Đinh – Đền vua Lê) | `trang_an_hoa_lu` | 20.28230, 105.90340 | 20,000 đ | 07:00-17:00 | `high` | Có |
| `dam-van-long` | Khu bảo tồn thiên nhiên đất ngập nước Vân Long (Đầm Vân Long) | `bai_dinh_gia_vien` | 20.37528, 105.86000 | 20,000 đ | 07:00-17:00 | `medium` | Có |
| `den-thai-vi` | Đền Thái Vi | `tam_coc_bich_dong` | 20.22423, 105.92992 | 0 đ | 07:00-17:00 | `high` | Có |
| `hang-mua` | Hang Múa (Núi Ngọa Long) | `tam_coc_bich_dong` | 20.22867, 105.93516 | 150,000 đ | 06:00-19:00 | `medium` | Có |
| `nha-tho-da-phat-diem` | Nhà thờ đá Phát Diệm (Nhà thờ chính tòa Phát Diệm) | `kim_son` | 20.09305, 106.07944 | 0 đ | 06:30-17:30 | `high` | Có |
| `nui-non-nuoc` | Núi Non Nước – Chùa Non Nước (Dục Thúy Sơn) | `tp_ninh_binh` | 20.26187, 105.98261 | 5,000 đ | 06:00-18:00 | `medium` | Có |
| `pho-co-hoa-lu` | Phố cổ Hoa Lư (Hồ Kỳ Lân) | `tp_ninh_binh` | 20.26385, 105.96676 | 0 đ | 07:00-23:00 | `high` | Có |
| `tam-coc` | Khu du lịch Tam Cốc – Bích Động (Tuyến thuyền Tam Cốc) | `tam_coc_bich_dong` | 20.21634, 105.93746 | theo option | 07:00-17:00 | `high` | Có |
| `thung-nham` | Khu du lịch sinh thái Vườn chim Thung Nham | `tam_coc_bich_dong` | 20.22048, 105.88920 | 250,000 đ | 07:00-22:00 | `high` | Có |
| `trang-an` | Khu du lịch sinh thái Tràng An | `trang_an_hoa_lu` | 20.25276, 105.91808 | theo option | 07:00-17:00 | `high` | Có |
| `tuyet-tinh-coc-am-tien` | Động Am Tiên (Tuyệt Tình Cốc) | `trang_an_hoa_lu` | 20.28154, 105.91145 | 50,000 đ | 07:00-18:00 | `low` | Có |
| `vuon-quoc-gia-cuc-phuong` | Vườn quốc gia Cúc Phương | `nho_quan_cuc_phuong` | 20.25001, 105.71515 | 60,000 đ | 07:00-17:00 | `high` | Có |

## 5. Danh sách POI cần người duyệt kiểm tra
- **`chua-bai-dinh`** (Chùa Bái Đính, `medium`): Kiểm tra lại bảng giá xe điện khứ hồi (150.000 đ hay 60.000–100.000 đ tuỳ tuyến) trực tiếp từ website/fanpage chính thức Chùa Bái Đính.
- **`chua-bich-dong`** (Chùa Bích Động, `high`): Xác minh mức phí gửi xe quanh cổng chùa và xem hiện có thu phí vào cửa riêng không.
- **`chua-dich-long`** (Chùa – Động Địch Lộng, `medium`): Tọa độ lấy từ Wikipedia (chưa có node riêng trên OSM); cần kiểm tra chính xác vị trí cổng chùa trên bản đồ và giờ đóng cửa điện chính.
- **`co-do-hoa-lu`** (Khu di tích lịch sử Cố đô Hoa Lư (Đền vua Đinh – Đền vua Lê), `high`): Kiểm tra mức giảm vé cho người cao tuổi tại quầy vé Cố đô Hoa Lư.
- **`dam-van-long`** (Khu bảo tồn thiên nhiên đất ngập nước Vân Long (Đầm Vân Long), `medium`): Xác minh cách tính vé đò Vân Long (theo thuyền 2 khách hay theo người) và tọa độ chính xác của bến thuyền khi duyệt.
- **`den-thai-vi`** (Đền Thái Vi, `high`): Xác nhận hiện tại lối đường bộ vào đền Thái Vi vẫn hoàn toàn không thu vé kiểm soát.
- **`hang-mua`** (Hang Múa (Núi Ngọa Long), `medium`): Giá vé 150.000 đ mới chỉ từ nguồn đại lý du lịch (trước đây 100.000 đ); cần xác minh lại bằng ảnh bảng giá thực tế hoặc fanpage chính thức.
- **`nha-tho-da-phat-diem`** (Nhà thờ đá Phát Diệm (Nhà thờ chính tòa Phát Diệm), `high`): Xác nhận tên xã mới chính xác sau sáp nhập 07/2025 (Nominatim hiện ghi Thượng Kiệm) và giờ mở cửa nhà thờ Lớn vào buổi trưa.
- **`nui-non-nuoc`** (Núi Non Nước – Chùa Non Nước (Dục Thúy Sơn), `medium`): Kiểm tra hiện tại cổng công viên Thúy Sơn còn thu phí 5.000 đ hay đã miễn phí hoàn toàn.
- **`pho-co-hoa-lu`** (Phố cổ Hoa Lư (Hồ Kỳ Lân), `high`): Kiểm tra lại giờ diễn văn nghệ cuối tuần và giá thuyền hồ Kỳ Lân mới nhất.
- **`tam-coc`** (Khu du lịch Tam Cốc – Bích Động (Tuyến thuyền Tam Cốc), `high`): Xác nhận giá vé trọn gói 250.000 đ (chuẩn) / 350.000 đ (kèm xe điện) và giờ xuống thuyền cuối.
- **`thung-nham`** (Khu du lịch sinh thái Vườn chim Thung Nham, `high`): Kiểm tra giờ chuyến thuyền vườn chim cuối cùng trong ngày (thường khoảng 17:30–18:00).
- **`trang-an`** (Khu du lịch sinh thái Tràng An, `high`): Xác nhận giá vé 300.000 đ người lớn (điều chỉnh tăng so với mức 250.000 đ cũ) và giờ nhận thuyền cuối 16:00 khi duyệt mẫu.
- **`tuyet-tinh-coc-am-tien`** (Động Am Tiên (Tuyệt Tình Cốc), `low`): MÂU THUẪN GIÁ VÉ — các nguồn ghi khác nhau (20.000 đ / 50.000 đ / 100.000 đ). Đang đặt tạm 50.000 đ và gắn confidence=low để xác minh thực tế (ghi nhận trong data/gaps.md).
- **`vuon-quoc-gia-cuc-phuong`** (Vườn quốc gia Cúc Phương, `high`): Kiểm tra giờ đóng/mở cụ thể các tour xem đom đóm/động vật đêm nếu bổ sung sau.
