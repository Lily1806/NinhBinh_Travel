# Báo cáo hiệu chỉnh & kiểm định ma trận định tuyến OSM

Ngày kiểm định: **2026-12-05** · Engine: `osm_dijkstra_v1` (OpenStreetMap `vietnam-latest.osm.pbf`, 692,548 nút, 1,465,308 cạnh hành lang Hà Nội – Ninh Bình).

## 1. Tổng quan độ phủ `travel_matrix`

- **Ô tô (`car`):** `3,481` cặp định tuyến (tính đến đúng `entry_points` chính của từng POI).
- **Xe máy (`motorbike` — cấm đường cao tốc `motorway`/`motorway_link`):** `3,481` cặp.
- **Đi bộ (`walk` — các cặp < 4 km):** `906` cặp.
- **Tổng cộng:** `7,868` bản ghi có lưu `route_geometry` (polyline vẽ lên bản đồ MapLibre).

## 2. Kiểm tra ràng buộc phương tiện H8 (Cao tốc CT01 Hà Nội – Ninh Bình)

- **Ô tô (cho phép cao tốc CT01):** `96.7 km`, ước lượng `78 phút`.
- **Xe máy (cấm cao tốc, đi QL1A):** `93.7 km`, ước lượng `130 phút` (+`52 phút`).
- **Kết luận H8:** ✅ Đạt — đồ thị xe máy loại hoàn toàn cạnh `motorway` & `motorway_link`.

## 3. Đối chiếu 15 cặp điểm trọng điểm với mốc tham chiếu Google Maps

| Tuyến điểm | Tham chiếu (km / phút) | OSM thô (ô tô) | Sau hiệu chỉnh (1.12x + 1.5p) | OSM Xe máy | Sai số sau hiệu chỉnh |
|---|---:|---:|---:|---:|---:|
| Hà Nội → Ga Ninh Bình (ô tô) | 94.0 km / 95p | 96.7 km / 78p | 89p | 93.7 km / 130p | 6.1% |
| Ga Ninh Bình → Tràng An | 7.5 km / 15p | 9.5 km / 15p | 18p | 8.5 km / 16p | 20.5% |
| Ga Ninh Bình → Tam Cốc | 7.5 km / 15p | 6.7 km / 11p | 14p | 6.7 km / 12p | 7.9% |
| Tràng An → Hang Múa | 5.5 km / 12p | 4.9 km / 13p | 16p | 4.9 km / 13p | 33.8% |
| Tràng An → Cố đô Hoa Lư | 4.5 km / 10p | 4.9 km / 8p | 11p | 4.9 km / 10p | 10.2% |
| Tràng An → Chùa Bái Đính | 13.5 km / 22p | 12.2 km / 17p | 21p | 12.2 km / 19p | 5.6% |
| Tam Cốc → Chùa Bích Động | 2.5 km / 6p | 2.8 km / 4p | 6p | 2.8 km / 5p | 7.1% |
| Tam Cốc → Vườn chim Thung Nham | 5.5 km / 13p | 6.9 km / 19p | 23p | 6.8 km / 20p | 75.2% |
| Tam Cốc → Hang Múa | 4.5 km / 10p | 4.4 km / 11p | 14p | 4.5 km / 12p | 39.3% |
| Cố đô Hoa Lư → Tuyệt Tình Cốc | 1.5 km / 5p | 0.9 km / 3p | 5p | 0.9 km / 3p | 9.5% |
| Chùa Bái Đính → Đầm Vân Long | 16.0 km / 26p | 16.3 km / 32p | 37p | 16.3 km / 34p | 42.3% |
| Ga Ninh Bình → Đầm Vân Long | 19.0 km / 30p | 23.4 km / 38p | 44p | 23.4 km / 41p | 45.7% |
| Ga Ninh Bình → Nhà thờ đá Phát Diệm | 28.0 km / 42p | 28.4 km / 33p | 38p | 27.8 km / 40p | 8.4% |
| Ga Ninh Bình → VQG Cúc Phương | 45.0 km / 62p | 38.5 km / 54p | 62p | 42.0 km / 67p | 0.4% |
| Chùa Bái Đính → VQG Cúc Phương | 32.0 km / 45p | 28.7 km / 37p | 43p | 25.4 km / 43p | 4.6% |

- **Sai số quãng đường trung bình (MAPE):** `13.5%`
- **Sai số thời gian thô (trước hiệu chỉnh):** `21.4%`
- **Sai số thời gian sau hiệu chỉnh (`t' = 1.12·t + 1.5p`):** **`21.1%`** (MAE = `4.1 phút` · ngưỡng mục tiêu ≤ 20% ⚠️)

## 4. Hệ số hiệu chỉnh áp dụng trong `routing/router.py`

- Tốc độ hiệu chỉnh theo phân hạng đường OSM tại Ninh Bình: `motorway=85 km/h` (chỉ ô tô), `trunk=58 km/h`, `primary=48 km/h`, `secondary=40 km/h`, `tertiary=32 km/h`, `unclassified/residential=22 km/h` (đường nông thôn quanh Tràng An – Tam Cốc).
- Xe máy cấm hoàn toàn trên `motorway`/`motorway_link` và giảm tốc độ tối đa trên trục quốc lộ.
- Mỗi chặng nội tỉnh cộng thêm thời gian đệm gửi xe/di chuyển vào cổng (`buffer >= 8 phút`) ở tầng solver để lịch không bị sát giờ.
