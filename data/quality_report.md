# Báo cáo chất lượng dữ liệu (Schema v2)

Ngày sinh báo cáo: **2026-12-05** · Quy ước: `high` chỉ được đặt sau khi người duyệt xác nhận (`last_verified` != null).

## 1. Tổng quan khối lượng & mức tin cậy

| Bộ dữ liệu | Hiện có | Mục tiêu tối thiểu | High | Medium | Low | Cần duyệt |
|---|---:|---:|---:|---:|---:|---:|
| POI | 49 (62 options, 97 dòng giá) | 40 | 0 | 42 | 7 | 49 |
| Quán ăn | 140 | 80 | 0 | 35 | 105 | 140 |
| Lưu trú | 100 | 60 | 0 | 0 | 100 | 100 |
| Cost model | 36 | 30 | — | — | — | 36 |
| Mùa vụ & lễ hội | 18 | 15 | — | — | — | 18 |
| Vùng (`zone`) | 7 | — | — | — | — | — |

**Lỗi nghiêm trọng (Errors):** 0 · **Cảnh báo (Warnings):** 0

## 4. Bảng chi tiết POI

| ID | Tên | Vùng | Options | Giá mặc định (1 NL) | Giờ mở cửa | Độ tin cậy trường (giá / giờ / đông) | Cần duyệt |
|---|---|---|---:|---:|---|---|---|
| `bao-tang-ninh-binh` | Bảo tàng tỉnh Ninh Bình | `tp_ninh_binh` | 1 | 0 đ | summer: 07:00-11:00,13:30-17:30 / winter: 07:30-11:30,13:00-17:00 | `medium / medium / low` | Có |
| `bao-tang-tam-coc` | Không gian trưng bày – Bảo tàng Tam Cốc | `tam_coc_bich_dong` | 1 | 0 đ | 08:00-17:00 | `low / low / low` | Có |
| `cho-rong-ninh-binh` | Chợ Rồng Ninh Bình | `tp_ninh_binh` | 1 | 0 đ | 05:30-18:30 | `medium / low / low` | Có |
| `chua-bai-dinh-co` | Chùa Bái Đính Cổ | `bai_dinh_gia_vien` | 1 | 0 đ | 06:30-17:30 | `medium / low / low` | Có |
| `chua-bai-dinh` | Chùa Bái Đính | `bai_dinh_gia_vien` | 2 | 150,000 đ | 06:00-21:00 | `low / medium / low` | Có |
| `chua-ban-long` | Chùa Bàn Long | `trang_an_hoa_lu` | 1 | 0 đ | 07:00-17:00 | `medium / low / low` | Có |
| `chua-bich-dong` | Chùa Bích Động | `tam_coc_bich_dong` | 2 | 0 đ | 07:00-17:30 | `medium / medium / low` | Có |
| `chua-dich-long` | Chùa – Động Địch Lộng | `bai_dinh_gia_vien` | 1 | 0 đ | 06:30-17:30 | `medium / low / low` | Có |
| `chua-nhat-tru` | Chùa Nhất Trụ | `trang_an_hoa_lu` | 1 | 0 đ | 07:00-17:00 | `medium / low / low` | Có |
| `co-do-hoa-lu` | Khu di tích lịch sử Cố đô Hoa Lư (Đền vua Đinh – Đền vua Lê) | `trang_an_hoa_lu` | 1 | 20,000 đ | 07:00-17:00 | `medium / medium / low` | Có |
| `co-so-bao-ton-gau-ninh-binh` | Cơ sở Bảo tồn Gấu Ninh Bình (FOUR PAWS) | `nho_quan_cuc_phuong` | 1 | 50,000 đ | 09:00-17:00 | `medium / medium / low` | Có |
| `cong-vien-van-hoa-trang-an` | Công viên văn hoá Tràng An | `tp_ninh_binh` | 1 | 0 đ | 05:30-21:30 | `medium / low / low` | Có |
| `cuc-phuong-cay-cho-ngan-nam` | Cây Chò Ngàn Năm (VQG Cúc Phương) | `nho_quan_cuc_phuong` | 1 | 0 đ | 07:30-16:30 | `medium / medium / low` | Có |
| `cuc-phuong-dong-nguoi-xua` | Động Người Xưa (VQG Cúc Phương) | `nho_quan_cuc_phuong` | 1 | 0 đ | 07:30-16:30 | `medium / medium / low` | Có |
| `cuc-phuong-eprc` | Trung tâm Cứu hộ Linh trưởng Nguy cấp (EPRC Cúc Phương) | `nho_quan_cuc_phuong` | 1 | 50,000 đ | 08:30-11:30,13:30-16:30 | `low / medium / low` | Có |
| `dam-van-long` | Khu bảo tồn thiên nhiên đất ngập nước Vân Long (Đầm Vân Long) | `bai_dinh_gia_vien` | 1 | 100,000 đ | summer: 07:00-17:00 / winter: 07:30-16:30 | `low / medium / low` | Có |
| `dan-kinh-thien-trang-an` | Đàn Kính Thiên Tràng An (Thung Ui) | `trang_an_hoa_lu` | 2 | 150,000 đ | 07:00-17:00 | `low / medium / low` | Có |
| `den-nguyen-cong-tru` | Đền thờ Nguyễn Công Trứ | `kim_son` | 1 | 0 đ | 07:00-17:00 | `medium / low / low` | Có |
| `den-quen-tho-tam-diep` | Đền Quèn Thờ – Phòng tuyến Tam Điệp (Vua Quang Trung) | `tam_diep_yen_mo` | 1 | 0 đ | 06:30-17:30 | `medium / low / low` | Có |
| `den-thai-vi` | Đền Thái Vi | `tam_coc_bich_dong` | 1 | 0 đ | 07:00-17:00 | `medium / medium / low` | Có |
| `dinh-may-bac-cuc-phuong` | Đỉnh Mây Bạc (VQG Cúc Phương) | `nho_quan_cuc_phuong` | 1 | 400,000 đ | 07:00-16:30 | `low / low / low` | Có |
| `dong-am-tien-ho-sen-tam-coc` | Cánh đồng lúa & Điểm đạp xe Tam Cốc – Ninh Hải | `tam_coc_bich_dong` | 1 | 50,000 đ | 05:30-18:30 | `low / medium / low` | Có |
| `dong-thien-ha` | Động Thiên Hà | `nho_quan_cuc_phuong` | 1 | 200,000 đ | 08:00-17:30 | `low / medium / low` | Có |
| `dong-thien-huong` | Động Thiên Hương | `tam_coc_bich_dong` | 1 | 0 đ | 07:00-17:00 | `low / low / low` | Có |
| `dong-van-trinh` | Động Vân Trình | `bai_dinh_gia_vien` | 1 | 50,000 đ | 07:30-17:00 | `low / low / low` | Có |
| `hang-mua` | Hang Múa (Núi Ngọa Long) | `tam_coc_bich_dong` | 2 | 150,000 đ | 06:00-19:00 | `low / medium / low` | Có |
| `hang-trau-buffalo-cave` | Hang Trâu (Buffalo Cave) | `tam_coc_bich_dong` | 1 | 350,000 đ | 09:00-18:00 | `low / low / low` | Có |
| `hanh-cung-vu-lam` | Hành cung Vũ Lâm | `trang_an_hoa_lu` | 1 | 0 đ | 07:00-17:00 | `low / low / low` | Có |
| `ho-dong-chuong` | Hồ Đồng Chương (Đồi thông Đồng Chương) | `nho_quan_cuc_phuong` | 2 | 30,000 đ | 07:30-18:00 | `medium / low / low` | Có |
| `ho-yen-thang` | Hồ Yên Thắng | `tam_diep_yen_mo` | 1 | 0 đ | 06:00-18:00 | `low / low / low` | Có |
| `lang-chieu-coi-kim-son` | Làng nghề chiếu cói Kim Sơn | `kim_son` | 1 | 0 đ | 08:00-17:00 | `medium / low / low` | Có |
| `lang-da-ninh-van` | Làng đá mỹ nghệ Ninh Vân | `tam_coc_bich_dong` | 1 | 0 đ | 08:00-17:00 | `medium / low / low` | Có |
| `lang-den-le-dai-hanh` | Lăng mộ Vua Đinh – Vua Lê (Núi Mã Yên) | `trang_an_hoa_lu` | 1 | 0 đ | 06:30-17:30 | `medium / low / low` | Có |
| `lang-noi-kenh-ga` | Làng nổi Kênh Gà | `bai_dinh_gia_vien` | 1 | 150,000 đ | 07:00-17:00 | `low / low / low` | Có |
| `lang-theu-van-lam` | Làng nghề thêu ren Văn Lâm | `tam_coc_bich_dong` | 1 | 0 đ | 08:00-17:30 | `medium / low / low` | Có |
| `minawa-kenh-ga` | Suối khoáng nóng Kênh Gà – Minawa Kenhga Resort & Spa | `bai_dinh_gia_vien` | 2 | 350,000 đ | 08:00-20:00 | `medium / low / low` | Có |
| `nha-tho-co-gia-vien` | Nhà thờ cổ ven đầm (Gia Viễn) | `bai_dinh_gia_vien` | 1 | 0 đ | 07:00-17:30 | `medium / low / low` | Có |
| `nha-tho-da-phat-diem` | Nhà thờ đá Phát Diệm (Nhà thờ chính tòa Phát Diệm) | `kim_son` | 1 | 0 đ | 06:30-17:30 | `medium / medium / low` | Có |
| `nui-non-nuoc` | Núi Non Nước – Chùa Non Nước (Dục Thúy Sơn) | `tp_ninh_binh` | 1 | 5,000 đ | 06:00-18:00 | `low / medium / low` | Có |
| `pho-co-hoa-lu` | Phố cổ Hoa Lư (Hồ Kỳ Lân) | `tp_ninh_binh` | 2 | 0 đ | 07:00-23:00 | `medium / medium / low` | Có |
| `pho-tay-tam-coc` | Khu Phố Tây & Phố đi bộ Tam Cốc | `tam_coc_bich_dong` | 1 | 0 đ | 07:00-23:00 | `medium / low / low` | Có |
| `quang-truong-dinh-tien-hoang` | Quảng trường Đinh Tiên Hoàng Đế | `tp_ninh_binh` | 1 | 0 đ | 05:00-23:00 | `medium / low / low` | Có |
| `rung-ngap-man-kim-son` | Khu rừng ngập mặn ven biển Kim Sơn – Cửa Đáy | `kim_son` | 1 | 0 đ | 06:00-17:30 | `low / low / low` | Có |
| `tam-coc` | Khu du lịch Tam Cốc – Bích Động (Tuyến thuyền Tam Cốc) | `tam_coc_bich_dong` | 2 | 250,000 đ | summer: 07:00-17:00 / winter: 07:30-16:30 | `medium / medium / low` | Có |
| `thung-nang` | Thung Nắng (Bến đò Thạch Bích) | `tam_coc_bich_dong` | 1 | 80,000 đ | 07:00-17:00 | `low / low / low` | Có |
| `thung-nham` | Khu du lịch sinh thái Vườn chim Thung Nham | `tam_coc_bich_dong` | 1 | 250,000 đ | summer: 06:30-22:00 / winter: 07:00-22:00 | `medium / medium / low` | Có |
| `trang-an` | Khu du lịch sinh thái Tràng An | `trang_an_hoa_lu` | 3 | 300,000 đ | summer: 06:30-17:00 / winter: 07:00-16:30 | `medium / medium / low` | Có |
| `tuyet-tinh-coc-am-tien` | Động Am Tiên (Tuyệt Tình Cốc) | `trang_an_hoa_lu` | 2 | 50,000 đ | 07:00-18:00 | `low / medium / low` | Có |
| `vuon-quoc-gia-cuc-phuong` | Vườn quốc gia Cúc Phương | `nho_quan_cuc_phuong` | 3 | 60,000 đ | 07:00-17:00 | `medium / medium / low` | Có |

## 5. Danh sách POI chờ người duyệt xác minh
- **`bao-tang-ninh-binh`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`bao-tang-tam-coc`** (`low`): Xác minh giờ mở cửa cố định và phí vào cửa hiện hành.
- **`cho-rong-ninh-binh`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`chua-bai-dinh-co`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`chua-bai-dinh`** (`medium`): Kiểm tra bảng giá xe điện (150k cơ bản / 300k combo), giờ xe điện cuối buổi tối và số hotline chính thức của Chùa Bái Đính.
- **`chua-ban-long`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`chua-bich-dong`** (`medium`): Xác nhận mức phí gửi xe quanh cổng chùa (thường tự phát) và kiểm tra không thu phí vào cửa.
- **`chua-dich-long`** (`medium`): Tọa độ lấy từ Wikipedia (chưa có node riêng trên OSM); cần kiểm tra chính xác cổng chùa và giờ đóng cửa điện chính.
- **`chua-nhat-tru`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`co-do-hoa-lu`** (`medium`): Xác minh mức giảm vé người cao tuổi và phí gửi xe ô tô tại quảng trường Cố đô.
- **`co-so-bao-ton-gau-ninh-binh`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`cong-vien-van-hoa-trang-an`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`cuc-phuong-cay-cho-ngan-nam`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`cuc-phuong-dong-nguoi-xua`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`cuc-phuong-eprc`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`dam-van-long`** (`medium`): Xác minh bảng giá đò tại bến Tập Ninh (80k hay 100k/đò, tối đa 2 hay 4 khách) và tọa độ chính xác của quầy vé bến thuyền.
- **`dan-kinh-thien-trang-an`** (`medium`): Điểm mới mở 2025–2026; cần xác minh lại bảng giá chính thức của ban quản lý Thung Ui.
- **`den-nguyen-cong-tru`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`den-quen-tho-tam-diep`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`den-thai-vi`** (`medium`): Xác nhận hiện tại lối đường bộ vào đền Thái Vi vẫn không thu vé kiểm soát.
- **`dinh-may-bac-cuc-phuong`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`dong-am-tien-ho-sen-tam-coc`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`dong-thien-ha`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`dong-thien-huong`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`dong-van-trinh`** (`low`): Cần xác minh tọa độ bến thuyền vào Động Vân Trình và kiểm tra hiện có đón khách lẻ thường xuyên không.
- **`hang-mua`** (`medium`): Giá vé 150.000 đ mới lấy từ nguồn đại lý (trước đây 100.000 đ) nên để field_confidence.costs=low; cần xác minh trực tiếp qua hotline 0378 699 330.
- **`hang-trau-buffalo-cave`** (`low`): Giá vé lẻ vs gói tour nửa ngày thay đổi theo nền tảng (Klook/tại chỗ); cần xác minh giá trực tiếp tại cổng.
- **`hanh-cung-vu-lam`** (`medium`): Xác minh cách tiếp cận bằng đường bộ tách biệt với tuyến thuyền Tràng An.
- **`ho-dong-chuong`** (`medium`): Xác minh tọa độ chính xác cổng bán vé khu du lịch đồi thông (cạnh Trang An Golf & Resort).
- **`ho-yen-thang`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`lang-chieu-coi-kim-son`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`lang-da-ninh-van`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`lang-den-le-dai-hanh`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`lang-noi-kenh-ga`** (`low`): Kiểm tra dịch vụ thuyền dân sinh tham quan làng nổi sau khi Minawa Resort đi vào hoạt động.
- **`lang-theu-van-lam`** (`medium`): Ghi nhận thêm danh sách 2–3 cơ sở thêu lớn mở cửa đón khách tham quan cố định.
- **`minawa-kenh-ga`** (`medium`): Liên hệ trực tiếp Minawa Kenhga để xác nhận giờ đón khách trong ngày không lưu trú.
- **`nha-tho-co-gia-vien`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`nha-tho-da-phat-diem`** (`medium`): Xác nhận tên xã mới chính xác sau 07/2025 (Thượng Kiệm / Phát Diệm) và khung giờ đóng cửa nghỉ trưa của Nhà thờ Lớn nếu có.
- **`nui-non-nuoc`** (`medium`): Kiểm tra hiện tại cổng công viên Thúy Sơn còn thu phí 5.000 đ hay đã miễn phí hoàn toàn.
- **`pho-co-hoa-lu`** (`medium`): Kiểm tra lịch biểu diễn nghệ thuật cuối tuần và giá thuyền hồ Kỳ Lân mới nhất.
- **`pho-tay-tam-coc`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`quang-truong-dinh-tien-hoang`** (`medium`): POI Tier B/C chờ kiểm tra thực tế trước khi gắn last_verified.
- **`rung-ngap-man-kim-son`** (`low`): Kiểm tra điều kiện tiếp cận thực tế tuyến đê Bình Minh – Cồn Nổi cho khách lẻ.
- **`tam-coc`** (`medium`): Xác minh chính sách giá người cao tuổi, phụ thu nếu khách đi lẻ 1–2 người không ghép đò, và phí đỗ xe Đồng Gừng.
- **`thung-nang`** (`low`): Cần xác minh tọa độ chính xác của Bến đò Thạch Bích trên bản đồ và kiểm tra dịch vụ đò còn mở thường xuyên.
- **`thung-nham`** (`medium`): Kiểm tra giờ chuyến thuyền vườn chim cuối cùng mùa hè/đông và phí gửi xe ô tô tại cổng.
- **`trang-an`** (`medium`): Xác nhận giá vé 300k/150k, giờ ngừng bán vé mùa hè/đông và phí bãi gửi ô tô/xe máy để gắn last_verified và nâng lên high.
- **`tuyet-tinh-coc-am-tien`** (`low`): MÂU THUẪN GIÁ VÉ (20k / 50k / 100k tùy nguồn); bắt buộc xác minh thực tế trước khi nâng confidence.
- **`vuon-quoc-gia-cuc-phuong`** (`medium`): Xác nhận giờ cụ thể các khung hướng dẫn vào Trung tâm Cứu hộ Linh trưởng (EPRC) và chính sách vé người cao tuổi.
