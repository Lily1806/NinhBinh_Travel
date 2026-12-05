# Danh sách địa điểm du lịch Ninh Bình (danh sách hạt giống)

> [!IMPORTANT]
> Đây là **danh sách hạt giống để thu thập dữ liệu**, chưa phải dữ liệu đã xác minh. Theo đúng nguyên tắc dự án, mình **cố ý không ghi giá vé / giờ mở cửa**. Mọi điểm đều phải được xác minh (còn hoạt động, tọa độ, địa chỉ xã/phường mới) trước khi nạp DB.
> Địa danh hành chính ghi theo **tên cũ (trước 1/7/2025)** để dễ khớp với tài liệu; DB sẽ lưu thêm tên xã/phường mới.

**Mức ưu tiên:** **A** = trọng điểm (thu thập đủ trường, nằm trong 15–20 POI mẫu) · **B** = phổ biến, nên có trong MVP · **C** = ngách / bổ sung / cần kiểm tra thêm.

---

## 1. Cụm Tràng An – Hoa Lư – Tam Cốc (lõi, ~80% lịch trình sẽ nằm ở đây)

| # | Địa điểm | Loại | Đặc điểm chính / ghi chú cho dữ liệu | Ưu tiên |
|---|---|---|---|---|
| 1 | **Khu du lịch sinh thái Tràng An** (Quần thể danh thắng Tràng An – Di sản thế giới UNESCO 2014) | thien_nhien, hang_dong | Đi thuyền qua hang; **nhiều tuyến thuyền khác thời lượng** → mô hình bằng `poi_option`. Mưa vẫn đi được (có áo mưa), nắng gắt khá vất vả | A |
| 2 | **Cố đô Hoa Lư** – Đền vua Đinh Tiên Hoàng, Đền vua Lê Đại Hành | lich_su, tam_linh | Kinh đô thế kỷ X; đi bộ nhẹ, hợp người lớn tuổi | A |
| 3 | **Tam Cốc** (thuyền trên sông Ngô Đồng) | thien_nhien, hang_dong | Qua 3 hang; **mùa lúa chín** là cao điểm chụp ảnh; vé thuyền thường tính theo đò → chi phí theo nhóm | A |
| 4 | **Hang Múa** (núi Ngọa Long) | check_in, leo_nui | Leo khoảng 500 bậc lên đỉnh; view Tam Cốc; hoàng hôn/bình minh đẹp; **không hợp trẻ nhỏ/người lớn tuổi** nếu leo đỉnh; có đầm sen mùa hè | A |
| 5 | **Chùa Bái Đính** (chùa mới + chùa Bái Đính cổ) | tam_linh | Quần thể rất rộng, có xe điện; mùa lễ hội đầu năm rất đông; thực tế thuộc Gia Viễn cũ nhưng gần Tràng An | A |
| 6 | **Chùa Bích Động** | tam_linh, hang_dong | Chùa 3 tầng trên núi, gần Tam Cốc; leo bậc vừa phải | A |
| 7 | **Tuyệt Tình Cốc – Động Am Tiên** | thien_nhien, lich_su | ⚠️ "Am Tiên" và "Tuyệt Tình Cốc" là **một điểm** → tránh trùng bản ghi; hồ nước trong, leo khoảng 200 bậc lên chùa | B |
| 8 | **Thung Nham** (vườn chim, hang động) | thien_nhien | Khu sinh thái; xem chim về tổ buổi chiều → `best_time_of_day = chieu` | B |
| 9 | **Đền Thái Vi** | lich_su, tam_linh | Thờ các vua Trần, gần Tam Cốc; ít đông | B |
| 10 | **Chùa Bàn Long** | tam_linh, hang_dong | Chùa trong hang, núi Đại Tượng (Ninh Xuân); yên tĩnh, ít khách | B |
| 11 | **Hành cung Vũ Lâm** | lich_su | Gắn với nhà Trần; cần xác minh cách tiếp cận (đường thuyền/đường bộ) | C |
| 12 | **Thung Nắng** | check_in, thien_nhien | Điểm chụp ảnh/thuyền ít đông; cần xác minh dịch vụ hiện nay | C |
| 13 | **Hang Bụt** | thien_nhien, hang_dong | Cần xác minh còn đón khách và cách vào | C |
| 14 | **Chùa Nhất Trụ** | tam_linh, lich_su | Trong khu Cố đô; ghép chung lịch với #2 | C |
| 15 | **Làng thêu ren Văn Lâm** | lang_nghe | Gần Tam Cốc; trải nghiệm làng nghề | B |
| 16 | **Làng đá mỹ nghệ Ninh Vân** | lang_nghe | Xem chế tác đá; thường ghép với tuyến Hoa Lư | C |
| 17 | **Cánh đồng lúa Tam Cốc** (theo mùa) | check_in, theo_mua | Nên lưu dạng POI theo mùa hoặc gắn `season_event` với #3 | B |
| 18 | **Phim trường Kong: Skull Island** (trong tuyến Tràng An) | check_in | Thường là một điểm dừng trên một tuyến thuyền → lưu dạng thuộc tính của `poi_option` | C |

## 2. Thành phố Ninh Bình cũ – điểm buổi tối & đô thị

| # | Địa điểm | Loại | Ghi chú | Ưu tiên |
|---|---|---|---|---|
| 19 | **Phố cổ Hoa Lư** (khu hồ Kỳ Lân) | giai_tri, am_thuc, dem | Hoạt động về đêm: đèn lồng, ẩm thực, biểu diễn → **rất cần để lấp khung 18h–21h** | A |
| 20 | **Núi Non Nước – chùa Non Nước** | lich_su, check_in | Ngay trung tâm, bên sông Đáy; nhiều bút tích thơ | B |
| 21 | **Chợ Rồng** | am_thuc, mua_sam | Chợ trung tâm, đặc sản mang về | C |
| 22 | **"Phố Tây" Tam Cốc** (khu Văn Lâm) | am_thuc, dem | Quán ăn/bar/cà phê cho khách nước ngoài | B |
| 23 | Quán cà phê view lúa / núi (nhóm) | check_in | Thu thập theo nhóm, ghép vào bảng `restaurant` với tag `cafe_view` | B |

## 3. Cụm Gia Viễn

| # | Địa điểm | Loại | Ghi chú | Ưu tiên |
|---|---|---|---|---|
| 24 | **Đầm Vân Long** (khu bảo tồn đất ngập nước) | thien_nhien | Thuyền nan, ngắm núi đá & chim; ảnh đẹp mùa đông có sương | A |
| 25 | **Chùa Địch Lộng** | tam_linh, hang_dong | Chùa – hang động trên núi; leo bậc vừa | B |
| 26 | **Làng nổi Kênh Gà** | thien_nhien, van_hoa | Làng sống trên sông Hoàng Long | C |
| 27 | **Minawa Kenhga Resort & Spa** (suối khoáng nóng Kênh Gà cũ) | nghi_duong | ⚠️ Đã được đầu tư lại thành resort → nhập vào **cả `lodging` lẫn `poi`** (tắm khoáng trong ngày, nếu có bán vé) | B |
| 28 | **Động Vân Trình** | hang_dong, tam_linh | ⚠️ Đề xuất gốc xếp vào Gia Viễn; một số nguồn ghi Thạch Bình, **Nho Quan cũ** → xác minh | C |

## 4. Cụm Nho Quan

| # | Địa điểm | Loại | Ghi chú | Ưu tiên |
|---|---|---|---|---|
| 29 | **Vườn quốc gia Cúc Phương** (POI cha) | thien_nhien | Vườn quốc gia đầu tiên của Việt Nam; rộng, các điểm con cách nhau khá xa → **thường cần cả ngày**; có lưu trú trong vườn | A |
| 29a | ↳ Cây chò ngàn năm | thien_nhien, leo_nui | Đi bộ đường rừng; `physical_level` cao | (con) |
| 29b | ↳ Trung tâm cứu hộ linh trưởng (EPRC) | giao_duc | Hợp gia đình có trẻ nhỏ; kiểm tra lịch mở cửa | (con) |
| 29c | ↳ Động Người Xưa | hang_dong, lich_su | Di chỉ khảo cổ | (con) |
| 29d | ↳ Trung tâm du khách / bảo tàng, bản Mường (homestay) | van_hoa | Xác minh dịch vụ | (con) |
| 30 | **Hồ Đồng Chương** | thien_nhien, check_in | ⚠️ Đề xuất gốc xếp Tam Điệp/Yên Mô → thực tế **Nho Quan cũ** (khu Phú Long/Phú Lộc); đồi thông, cắm trại | B |
| 31 | **Động Thiên Hà** | hang_dong | ⚠️ Theo vietnamtourism.gov.vn: **xã Sơn Hà, Nho Quan cũ** → chuyển cụm | C |

## 5. Cụm Tam Điệp – Yên Mô

| # | Địa điểm | Loại | Ghi chú | Ưu tiên |
|---|---|---|---|---|
| 32 | **Hồ Yên Thắng** | nghi_duong, thien_nhien | Có resort lớn ven hồ → kiểm tra phí vào cho khách không lưu trú | B |
| 33 | **Hồ Yên Đồng** | thien_nhien | Cần xác minh dịch vụ cho khách | C |
| 34 | **Đền Quang Trung** (đèo Tam Điệp) | lich_su | Gắn với cuộc hành quân năm 1789 | C |
| 35 | Nông trường dứa Đồng Giao / trải nghiệm nông nghiệp | trai_nghiem | Cần xác minh có dịch vụ tham quan hay không | C |

## 6. Cụm Kim Sơn (cách trung tâm khoảng 30–40 km)

| # | Địa điểm | Loại | Ghi chú | Ưu tiên |
|---|---|---|---|---|
| 36 | **Nhà thờ đá Phát Diệm** | lich_su, kien_truc | Kiến trúc đá – gỗ độc đáo; mùa Giáng sinh rất đông; hợp mọi nhóm; `rain_ok = true` một phần | A |
| 37 | **Làng nghề chiếu cói Kim Sơn** | lang_nghe | Ghép với #36 | C |
| 38 | **Đền thờ Nguyễn Công Trứ** (Doanh điền sứ khai lập Kim Sơn) | lich_su | Ghép với #36 | C |
| 39 | **Cồn Nổi / rừng ngập mặn, bãi bồi ven biển Kim Sơn** | thien_nhien | ⚠️ "Biển Kim Sơn" chủ yếu là bãi bồi, hạ tầng hạn chế → `popularity` thấp, xác minh có đón khách không | C |

> **Tổng:** khoảng **39 điểm chính + 4 điểm con** ở Ninh Bình cũ. Cộng thêm nhóm cà phê/điểm hoàng hôn/điểm trải nghiệm (xe đạp quanh Tam Cốc, chèo SUP, lớp nấu ăn…) sẽ dễ đạt mục tiêu 40–60 POI.
>
> **Gợi ý 15–20 POI mẫu (Tier A):** #1, #2, #3, #4, #5, #6, #7, #8, #10, #15, #19, #20, #24, #25, #29 (+ 29a–c), #30, #36.

---

## 7. Mở rộng giai đoạn sau

**Hà Nam cũ:** Chùa Tam Chúc · Chùa Long Đọi Sơn · Ngũ Động Thi Sơn · Đền Trúc – Ngũ Động Sơn · Làng Vũ Đại (Lý Nhân) · Chùa Bà Đanh · Đền Lảnh Giang · Kẽm Trống.

**Nam Định cũ:** Đền Trần · Chùa Phổ Minh (tháp Phổ Minh) · Phủ Dày (Phủ Giày) · Vườn quốc gia Xuân Thủy · Biển Quất Lâm · Biển Thịnh Long · Nhà thờ đổ Hải Lý · Chùa Keo Hành Thiện · Nhà thờ Phú Nhai.

---

## 8. Dữ liệu hạt giống phụ trợ

### 8.1. Đặc sản (dùng làm `cuisine_tags` / `signature_dishes`)

| Vùng | Món |
|---|---|
| Ninh Bình cũ | Dê núi (tái chanh, nướng, hấp), cơm cháy, ốc núi, miến lươn, cá rô Tổng Trường, gỏi cá nhệch Kim Sơn, mắm tép Gia Viễn, rau sắn muối chua, nem Yên Mạc, rượu Kim Sơn, cơm chay (quanh khu chùa) |
| Hà Nam cũ (sau này) | Cá kho làng Vũ Đại, bánh cuốn Phủ Lý |
| Nam Định cũ (sau này) | Phở bò Nam Định, bánh cuốn làng Kênh, nem nắm Giao Thủy |

### 8.2. Mùa vụ & lễ hội (bảng `season_event`, cần xác minh ngày chính xác)

| Sự kiện | Thời gian (tham khảo) | Ảnh hưởng |
|---|---|---|
| Lúa chín Tam Cốc | khoảng cuối tháng 5 – đầu tháng 6 (vụ chiêm) | Đẹp hơn, đông hơn |
| Mùa sen (Hang Múa, Tràng An…) | khoảng tháng 6–7 | Đẹp hơn |
| Khai hội chùa Bái Đính | từ mùng 6 tháng Giêng âm lịch, kéo dài nhiều tuần | Rất đông |
| Lễ hội Tràng An | khoảng tháng 3 âm lịch | Đông |
| Lễ hội Cố đô Hoa Lư | khoảng tháng 3 âm lịch | Đông, có rước kiệu |
| Giáng sinh – Nhà thờ Phát Diệm | 24–25/12 | Rất đông buổi tối |
| Tết Nguyên Đán 2027 | 06/02/2027 (nghỉ 04–10/02) | Một số dịch vụ nghỉ; sau Tết rất đông |
| Lễ 30/4–1/5, 2/9 | Dương lịch | Đông, giá lưu trú tăng |
| Mùa mưa bão | khoảng tháng 7–9 | Thuyền có thể tạm dừng khi mưa lớn |
| Mùa đông lạnh, sương | khoảng tháng 12–2 | Vân Long có sương đẹp; hang lạnh |

### 8.3. Nguồn ưu tiên để xác minh

- **OSM (Overpass)** – tọa độ, `osm_id`; Wikipedia/Wikidata – mô tả, `wikidata_id`.
- **Cổng thông tin du lịch chính thức của tỉnh**, vietnamtourism.gov.vn, website/fanpage của từng ban quản lý khu du lịch – giá vé, giờ mở cửa.
- Báo chính thống (VnExpress, Báo Ninh Bình, Lao Động…) – lễ hội, thay đổi dịch vụ.
- **Thực địa / gọi điện** – giá thuyền, giờ chuyến cuối, homestay.
