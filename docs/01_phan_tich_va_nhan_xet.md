# Phân tích cách làm & Nhận xét bản Đề xuất v1.0

> Dự án: **AI cá nhân hoá hành trình du lịch Ninh Bình** — 4 tháng (dự kiến 07/12/2026 → 04/04/2027).

---

## 1. Đánh giá tổng quan

**Kết luận ngắn:** Bản đề xuất **rất tốt**, hướng đi đúng, nhiều chỗ chuyên nghiệp hơn mức đồ án thông thường. Mình chỉ thấy 4 vấn đề lớn cần xử lý:

| # | Vấn đề lớn | Mức độ | Đề xuất xử lý |
|---|---|---|---|
| 1 | **Khối lượng quá lớn** so với 4 tháng (nhất là nếu chỉ có 1–2 người): ~300 bản ghi dữ liệu xác minh 2 nguồn + OSRM + OR-Tools + LLM + RAG + Web + đánh giá với người dùng | 🔴 Cao | Chia dữ liệu theo tầng (Tier A/B/C), xếp ưu tiên tính năng theo MoSCoW (xem kế hoạch) |
| 2 | **Dữ liệu là nút thắt cổ chai** — chiếm khoảng 30–40% công sức nhưng tháng 1 đang bị dồn thêm OSRM, baseline, persona | 🔴 Cao | Ước lượng giờ công cụ thể, có 1–2 chuyến thực địa, giảm số trường bắt buộc với quán ăn/lưu trú |
| 3 | **Thiếu phần "tính khoa học"** để bảo vệ đồ án: chưa có baseline so sánh, chưa có thí nghiệm loại bỏ thành phần (ablation), chưa chứng minh được "cá nhân hoá" | 🟠 Trung bình | Thêm 3 baseline (đặc biệt **LLM thuần như ChatGPT/Gemini**) và chỉ số đo độ cá nhân hoá |
| 4 | **Thực tế hành chính sau 1/7/2025** chưa được phản ánh đủ: không chỉ gộp tỉnh mà **còn bỏ cấp huyện**, địa chỉ xã/phường đổi | 🟠 Trung bình | Schema lưu cả địa chỉ cũ và mới; lưu cứng ranh giới "Ninh Bình cũ" |

---

## 2. Phân tích cách làm (góc nhìn kỹ thuật)

### 2.1. Bản chất bài toán

Trong nghiên cứu, bài toán này có tên là **Tourist Trip Design Problem (TTDP)**. Phần lõi tối ưu được mô hình hoá thành **Team Orienteering Problem with Time Windows (TOPTW)**:

- Mỗi **ngày** = một "xe" (vehicle) trong bài toán định tuyến.
- Mỗi **POI** = một node *không bắt buộc* có **điểm thưởng** (= điểm phù hợp với khách) và **khung giờ** (giờ mở cửa).
- Mục tiêu: chọn tập POI và thứ tự để **tối đa tổng điểm**, thoả mãn thời gian mỗi ngày, ngân sách, giờ mở cửa.

👉 Nên dùng đúng thuật ngữ này trong báo cáo và trích dẫn các tài liệu nền: *Vansteenwegen et al. (2011) – The orienteering problem: A survey*, *Gavalas et al. (2014) – A survey on algorithmic approaches for solving tourist trip design problems*. Hội đồng sẽ đánh giá cao.

### 2.2. Vì sao kiến trúc lai (hybrid) là đúng

| Phương án | Ưu | Nhược | Kết luận |
|---|---|---|---|
| Chỉ dùng LLM (hỏi ChatGPT) | Nhanh, văn phong hay | Bịa giá/giờ, sai đường, không đảm bảo ngân sách | ❌ Chính là thứ cần **so sánh để chứng minh hệ thống tốt hơn** |
| Học máy / Recommender | Cá nhân hoá sâu | Cần dữ liệu người dùng — **không có** | ❌ Để giai đoạn sau |
| **Knowledge base + luật + solver + LLM** | Đúng sự thật, kiểm chứng được, giải thích được | Tốn công làm dữ liệu | ✅ Đúng lựa chọn |

### 2.3. Luồng xử lý đề xuất (đã chỉnh sửa)

```mermaid
flowchart TD
    A["Người dùng: form hoặc chat"] --> B["LLM trích xuất TripRequest (JSON schema)"]
    B --> C{"Đủ trường bắt buộc?"}
    C -- "Không" --> C1["Hỏi lại tối đa 2 câu"] --> B
    C -- "Có" --> D["Lọc POI khả dụng: ngày, giờ, mùa, thời tiết, vận động"]
    D --> E["Chấm điểm POI theo hồ sơ khách"]
    E --> F["Chọn 2-3 vùng lưu trú ứng viên"]
    F --> G["OR-Tools TOPTW nhiều ngày + khung ăn trưa/tối"]
    G --> H["Gán quán ăn cụ thể + cơ sở lưu trú cụ thể"]
    H --> I["Tính chi phí theo quy mô nhóm"]
    I --> J{"Vượt ngân sách?"}
    J -- "Có" --> J1["Vòng sửa: đổi quán/lưu trú rẻ hơn, bỏ POI điểm thấp"] --> G
    J -- "Không" --> K["Validator ràng buộc cứng"]
    K -- "Fail" --> J1
    K -- "Pass" --> L["LLM diễn giải + kiểm tra bịa đặt"]
    L --> M["Trả JSON + văn bản + bản đồ"]
```

**Khác biệt so với bản gốc:** (1) chọn *vùng lưu trú* trước khi giải solver, (2) bữa ăn được đưa vào solver chứ không chèn sau, (3) có vòng lặp sửa khi vượt ngân sách/validator fail, (4) có bước kiểm tra bịa đặt sau LLM.

---

## 3. Nhận xét chi tiết theo từng mục

### 3.1. Phạm vi & thực tế hành chính (Mục 1)

- ✅ Khoá MVP ở Ninh Bình cũ + cột `region` là quyết định đúng.
- ⚠️ Từ 1/7/2025, ngoài việc gộp Hà Nam – Nam Định – Ninh Bình (tỉnh mới có 129 xã/phường), **cấp huyện đã bị bỏ**. Các địa chỉ kiểu "xã Trường Yên, huyện Hoa Lư" trên blog/website cũ sẽ không còn khớp với địa chỉ hiện hành. **Đề xuất:**
  - Thêm các trường `ward_new` (xã/phường mới), `commune_old`, `district_old` để vừa hiển thị đúng địa chỉ mới, vừa khớp được với nguồn cũ.
  - **Lưu cứng polygon ranh giới "Ninh Bình cũ"** (lấy từ snapshot OSM trước 7/2025, GADM hoặc HDX). OSM hiện tại có thể đã cập nhật ranh giới mới nên không dùng trực tiếp được cho bước kiểm tra "tọa độ nằm trong tỉnh".

### 3.2. Input/Output (Mục 2)

- ✅ Đầy đủ, hợp lý.
- **Bổ sung input:** `must_visit` vs `nice_to_visit` (phân biệt rõ điểm "bắt buộc" và điểm "muốn đến"), `budget_includes_transport_from_origin` (ngân sách có tính tiền đi từ Hà Nội không — chỗ này rất dễ gây hiểu nhầm), `pace` (thong thả / vừa / dày), `max_daily_travel_min`.
- **Output "chỉ đường":** không nên tự làm chỉ đường từng ngã rẽ. Đủ dùng: vẽ tuyến (geometry OSRM) trên bản đồ + **deep link mở Google Maps** cho từng chặng.
- **Output bổ sung:** "điểm cần đặt trước" (resort, quán đông, xe), "đồ cần mang" (giày leo Hang Múa, áo mưa đi thuyền, trang phục lịch sự ở chùa).

### 3.3. Nguyên tắc cho agent (Mục 3)

- ✅ Rất tốt, đặc biệt nguyên tắc 1, 2, 5, 6.
- **Bổ sung:**
  - **Nguồn theo từng trường (field-level provenance):** giá vé lấy từ fanpage, giờ mở cửa lấy từ website, tọa độ lấy từ OSM… mỗi trường một nguồn. Chỉ có 1 `source_url` cho cả bản ghi là chưa đủ. Đề xuất dùng `field_sources jsonb` hoặc bảng `record_source`.
  - **Google Places:** điều khoản Google Maps Platform **không cho lưu lâu dài** tên, địa chỉ, rating, review; chỉ được lưu `place_id` vô thời hạn, lat/lng tối đa 30 ngày. → **Không dùng Google Places để nạp dữ liệu vào DB.** Chỉ lưu `google_place_id` để tạo link hoặc lấy thông tin trực tiếp lúc hiển thị (nếu có ngân sách).
  - **Booking/Agoda:** API đối tác cần được duyệt, sinh viên khó xin được. → Lấy mẫu thủ công khoảng giá + lưu link.
  - **Tile bản đồ:** máy chủ tile.openstreetmap.org có chính sách hạn chế sử dụng. Nên dùng OpenFreeMap, MapTiler (gói free) hoặc Protomaps.

### 3.4. Kiến trúc (Mục 4)

- ✅ Lựa chọn công nghệ hợp lý.
- **Đề xuất:** dùng **PostgreSQL + PostGIS (Docker) ngay từ đầu**, bỏ bước SQLite để khỏi phải migrate. Thêm **pgvector** cho RAG để khỏi phải thêm vector DB riêng.
- **LLM:** cần chốt model cụ thể (Gemini / GPT / mô hình mở như Qwen) và ngân sách. Viết lớp `llm/provider.py` trung lập để đổi model dễ dàng; cache theo hash prompt.
- **OSRM:** chỉ cần cắt extract OSM vùng bao Hà Nội – Ninh Bình (không cần cả Việt Nam), tiền xử lý nhanh, máy Mac chạy tốt. **Lưu ý quan trọng:** profile `car` mặc định của OSRM thường ước lượng tốc độ **cao hơn thực tế** ở Việt Nam. → Hiệu chỉnh bằng 30–50 cặp điểm đo mẫu (so với Google Maps thủ công), tính hệ số nhân theo loại đường. Profile `motorbike` cần tự viết (cấm cao tốc, tốc độ tối đa thấp hơn).

### 3.5. Schema dữ liệu (Mục 5) — phần cần bổ sung nhiều nhất

| Thiếu sót | Ví dụ thực tế | Đề xuất |
|---|---|---|
| **Biến thể hoạt động** trong một POI | Tràng An có 3 tuyến thuyền thời lượng khác nhau; Bái Đính có chùa cổ/chùa mới + xe điện; Hang Múa leo đỉnh hay chỉ dạo dưới chân; Cúc Phương có nhiều điểm cách xa nhau | Bảng **`poi_option`** (id, poi_id, tên, thời lượng, chi phí, mức vận động, rain_ok) + trường `parent_id` cho POI con |
| **Chi phí phụ thuộc quy mô nhóm** | Thuyền tính theo đò (vài khách/đò), phòng theo sức chứa, xe theo số chỗ | Mỗi khoản chi phí có `unit` ∈ {per_person, per_boat, per_vehicle, per_room, per_group} + `capacity`. Hàm tính chi phí làm tròn lên theo nhóm |
| **Giờ vào cửa cuối / chuyến cuối** | Khu thuyền có giờ xuất bến cuối, sớm hơn giờ đóng cửa | Thêm `last_entry` vào `open_hours`; thêm `exceptions` (ngày lễ, mùa) |
| **Lịch âm & ngày lễ** | Lễ hội tính theo âm lịch; Tết 2027 = 06/02/2027 | Bảng `holiday_calendar` (dương lịch 2026–2028) + thư viện chuyển âm–dương |
| **Vùng lưu trú** | Tam Cốc, trung tâm Hoa Lư, Tràng An, Gia Viễn, Cúc Phương | Bảng `zone` (tâm, polygon) dùng cho solver |
| **Lịch xe khách/tàu** HN–NB | Giờ tàu, xe limousine | Bảng tĩnh `transport_schedule` |
| **Định danh ngoài** | | `osm_id`, `wikidata_id`, `google_place_id` (chỉ ID) |
| **Log yêu cầu** (ẩn danh) | Để sau này huấn luyện ML | Bảng `request_log`, `feedback` — tuân thủ Luật Bảo vệ dữ liệu cá nhân (hiệu lực 1/1/2026) |
| `crowd_pattern` quá chi tiết | Không có nguồn đo theo giờ | Đơn giản hoá: 3 mức × (ngày thường / cuối tuần / lễ) × (sáng / trưa / chiều) |

### 3.6. Thu thập dữ liệu (Mục 6)

**Danh sách POI hạt giống — một số điểm cần điều chỉnh** (đã kiểm tra nhanh, vẫn cần xác minh lại):

- **Động Thiên Hà:** theo vietnamtourism.gov.vn nằm ở **xã Sơn Hà, Nho Quan cũ** → không thuộc cụm Tam Điệp – Yên Mô.
- **Hồ Đồng Chương:** thuộc **Nho Quan cũ** (khu vực Phú Long/Phú Lộc) → chuyển sang cụm Nho Quan.
- **Động Vân Trình:** một số nguồn ghi ở Nho Quan cũ (Thạch Bình) → cần xác minh lại cụm.
- **Suối nước nóng Kênh Gà:** đã được đầu tư lại thành **Minawa Kenhga Resort & Spa** → vừa là `lodging`, vừa là POI trả phí; khác hẳn mô tả cũ.
- **"Am Tiên"** chính là **Tuyệt Tình Cốc (động Am Tiên)** → tránh tạo 2 bản ghi trùng.
- **"Biển Kim Sơn", "Cồn Nổi":** chủ yếu là bãi bồi, rừng ngập mặn, hạ tầng du lịch hạn chế → `popularity` thấp, phải xác minh có dịch vụ đón khách hay không trước khi đưa vào lịch trình.
- **Thiếu một số điểm quan trọng:** **Phố cổ Hoa Lư** (hoạt động buổi tối — rất cần vì lịch trình có khung 18h–21h), **chùa Bàn Long**, **núi/chùa Non Nước**, **đền Quang Trung** (Tam Điệp), **Hành cung Vũ Lâm**, **chợ Rồng**, khu "phố Tây" Tam Cốc, các quán cà phê view lúa/núi. Chi tiết xem file danh sách địa điểm.

**Về khối lượng:** ước tính sơ bộ giờ công (1 người):

| Hạng mục | Số lượng | Phút/bản ghi | Tổng |
|---|---|---|---|
| POI Tier A (trọng điểm, đủ trường, 2 nguồn) | 20 | 90 | ~30 giờ |
| POI Tier B | 30 | 40 | ~20 giờ |
| Quán ăn (trường lõi) | 80 | 15 | ~20 giờ |
| Lưu trú (trường lõi) | 60 | 15 | ~15 giờ |
| cost_model + season_event + climate | 60 | 10 | ~10 giờ |
| Persona + lịch tham chiếu | 50 + 15 | — | ~15 giờ |
| Duyệt thủ công, sửa lỗi | — | — | ~15 giờ |
| **Tổng** | | | **~125 giờ ≈ 3–4 tuần toàn thời gian** |

→ Khả thi **nếu** dùng LLM để trích xuất bản nháp (staging) và chỉ xác minh có trọng tâm. **Rất nên có 1–2 chuyến thực địa** (chụp bảng giá, hỏi giờ thuyền, gọi điện homestay) — đây là cách nhanh nhất để có `confidence = high`.

### 3.7. Thuật toán (Mục 7)

1. **Bỏ bước "gom cụm" cứng.** Với ≤ 60 POI, OR-Tools xử lý tốt bài toán nhiều xe (mỗi ngày = 1 xe). Gom cụm cứng dễ làm mất phương án tốt (ví dụ Bái Đính nằm giữa Tràng An và Gia Viễn). Thay bằng **vùng do chuyên gia định nghĩa** làm ràng buộc mềm (phạt khi một ngày đi qua quá nhiều vùng).
2. **Bài toán "con gà – quả trứng" giữa lưu trú và lộ trình:** lộ trình phụ thuộc điểm xuất phát mỗi sáng (lưu trú), mà lưu trú lại chọn theo lộ trình. → Chọn trước 2–3 **vùng lưu trú ứng viên**, giải solver với mỗi vùng làm depot, lấy phương án tốt nhất, sau đó mới chọn cơ sở cụ thể trong vùng đó.
3. **Bữa ăn phải nằm trong solver**, không chèn sau. Chèn sau dễ làm vỡ khung giờ (ví dụ thuyền Tràng An 3 tiếng kéo dài qua giờ trưa). Dùng **break intervals** của OR-Tools (trưa 11:00–13:30, tối 18:00–20:30, 45–75 phút) hoặc node "bữa ăn" ảo đặt tại cụm quán gần nhất.
4. **Ngân sách:** tách *chi phí cố định* (lưu trú, phương tiện, đi từ Hà Nội) và *chi phí biến đổi* (vé, thuyền, ăn). Chi phí biến đổi đưa vào solver dưới dạng **cost dimension**, giới hạn = ngân sách − chi phí cố định.
5. **Chặng đầu / chặng cuối:** đi từ Hà Nội mất khoảng 1,5–2 giờ → ngày 1 bắt đầu muộn hơn, ngày cuối phải kết thúc sớm hơn. Mô hình hoá bằng thời gian bắt đầu/kết thúc riêng cho từng xe (ngày).
6. **Trọng số chấm điểm:** chuẩn hoá các đặc trưng về [0,1]; thêm phạt đa dạng (tránh 3 chùa liền nhau); ghi trọng số vào `config/weights.yaml` để tinh chỉnh và làm ablation.
7. **Phương án dự phòng:** nếu OR-Tools không ra lời giải trong khoảng 5 giây → dùng heuristic tham lam (greedy) + 2-opt. Luôn có kết quả trong ≤ 15 giây.
8. **Replan "đã trễ giờ":** cần thêm `current_time` và `current_location` trong request.

### 3.8. LLM (Mục 8)

- ✅ Prompt mẫu tốt, đúng nguyên tắc.
- **Kiểm tra bịa đặt bằng code (bắt buộc):**
  1. Trích mọi tên riêng trong văn bản → so khớp mờ (fuzzy match) với DB và JSON lịch trình.
  2. Trích mọi con số (giá, giờ, km) → phải xuất hiện trong JSON đầu vào.
  3. Nếu fail → sinh lại 1 lần → vẫn fail thì dùng **văn bản theo template** (không dùng LLM).
- **Giảm rủi ro:** phần lớn nội dung (giờ, giá, bảng chi phí) hiển thị bằng template/UI. LLM chỉ viết đoạn "vì sao chọn" và lời mở đầu/kết.
- **RAG:** dữ liệu nhỏ (~300 bản ghi) nên **truy vấn có cấu trúc + full-text search là đủ** cho phần lớn câu hỏi. Embedding (bge-m3 / multilingual-e5, hỗ trợ tiếng Việt) chỉ là bổ sung.
- **Bộ test trích xuất:** cần khoảng 100 câu tiếng Việt đa dạng (teencode, "3 củ", "2N1Đ", "nhà 4 người có 2 bé") có nhãn để đo ngưỡng ≥ 90%.

### 3.9. Đánh giá (Mục 11) — bổ sung để bảo vệ đồ án

| Bổ sung | Mục đích |
|---|---|
| **Baseline B0:** lịch trình mẫu cố định theo số ngày (như tour) | Chứng minh cá nhân hoá có giá trị |
| **Baseline B1:** greedy theo điểm phổ biến | Chứng minh solver có giá trị |
| **Baseline B2: LLM thuần** (ChatGPT/Gemini với cùng yêu cầu, không có DB) | **Điểm nhấn của đồ án:** đo tỉ lệ bịa địa điểm, sai giờ, vượt ngân sách, đường đi phi lý |
| **Ablation:** bỏ cá nhân hoá (chỉ dùng popularity), bỏ ràng buộc mùa/thời tiết | Đo đóng góp của từng thành phần |
| **Chỉ số cá nhân hoá:** độ khác biệt (Jaccard) giữa lịch trình của các persona khác nhau | Nếu mọi persona nhận cùng lịch trình → hệ thống *không* cá nhân hoá |
| **Chỉ số chất lượng tuyến:** tỉ lệ thời gian di chuyển / tổng thời gian, số lần đi ngược (backtracking), mức sử dụng ngân sách, độ đa dạng loại hình | Định lượng "hợp lý" |
| **SUS (System Usability Scale)** cho thử nghiệm người dùng | Thang chuẩn, dễ báo cáo |
| Chuyên gia: **3–5 người** (HDV, người địa phương, giảng viên du lịch) là thực tế hơn 5–10 | Khả thi |

### 3.10. Kế hoạch (Mục 12)

- ⚠️ **Tháng 1 quá tải:** dữ liệu + OSRM + baseline + persona cùng lúc → nguy cơ trễ dây chuyền.
- ⚠️ **Tết Nguyên Đán 2027: nghỉ 04–10/02/2027** — rơi vào tuần 9–10, ảnh hưởng tháng 3 (thử nghiệm người dùng). Cần đệm thời gian.
- ⚠️ **Thiếu mốc viết báo cáo đồ án** — phải viết song song từ tháng 2, không dồn vào tháng 4.
- ⚠️ **Thiếu chuyến thực địa.** Lưu ý: mùa lễ hội đầu năm (Bái Đính khai hội từ mùng 6 Tết ≈ 11/02/2027) là dịp tốt để quan sát mức đông.
- 💡 Mục 15 bước 3 (duyệt 15 POI mẫu trước khi mở rộng) là **cổng chất lượng rất hay** — giữ nguyên.

---

## 4. Câu hỏi cần bạn chốt (tối đa 5)

1. **Nhân sự:** bạn làm một mình hay theo nhóm? "Agent" trong tài liệu là AI coding agent (như mình) thực hiện, còn bạn là người duyệt — đúng không?
2. **Ngân sách & LLM:** có ngân sách cho API LLM/hosting không (khoảng bao nhiêu/tháng)? Trường/GVHD có yêu cầu dùng mô hình mã nguồn mở hoặc chạy local không?
3. **Trọng tâm chấm đồ án:** GVHD nhấn vào *thuật toán & đánh giá* hay *sản phẩm hoàn chỉnh*? Hạn nộp và mẫu báo cáo?
4. **Thực địa & chuyên gia:** bạn có thể đi Ninh Bình 1–2 lần không? Có quen hướng dẫn viên/người địa phương để làm chuyên gia chấm không?
5. **Triển khai:** cần deploy public (có domain) hay chỉ cần demo local + video?
