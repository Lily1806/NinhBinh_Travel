# Kế hoạch thực hiện chi tiết — AI cá nhân hoá hành trình Ninh Bình

> **Thời gian:** 17 tuần, **07/12/2026 → 04/04/2027** (Tuần 1 bắt đầu thứ Hai 07/12/2026).
> **Giả định:** 1 người thực hiện chính, có AI agent hỗ trợ code/thu thập, có GVHD/người duyệt. Nếu có nhóm 2–3 người, các gói Dữ liệu và Web có thể chạy song song và rút ngắn khoảng 3 tuần.
> **Mốc đặc biệt:** Tết Nguyên Đán **04–10/02/2027** (tuần 9–10) đã được tính làm tuần đệm.

---

## 1. Ưu tiên phạm vi (MoSCoW)

| Mức | Nội dung |
|---|---|
| **Must** (bắt buộc cho bảo vệ) | DB ≥ 40 POI / 80 quán / 60 lưu trú; OSRM + ma trận; chấm điểm; OR-Tools nhiều ngày có khung giờ + bữa ăn; chi phí theo nhóm; validator; `/parse`, `/plan`; LLM diễn giải + kiểm tra bịa đặt; web: form + timeline + bản đồ + bảng chi phí; đánh giá tự động + baseline LLM thuần |
| **Should** | `/replan` (đổi điểm, trời mưa, giảm chi phí); phương án mưa; cảnh báo; thử nghiệm 10–20 người; chuyên gia chấm; ablation |
| **Could** | `/chat` RAG; xuất PDF / chia sẻ link; dự báo thời tiết thực (Open-Meteo forecast); deploy public |
| **Won't (lần này)** | Tiếng Anh đầy đủ; Hà Nam/Nam Định; Zalo/Telegram bot; đặt chỗ thật; ML từ dữ liệu người dùng |

---

## 2. Mốc & cổng chất lượng

```mermaid
flowchart LR
    M0["M0 - Tuần 2: 15 POI mẫu được duyệt"] --> M1["M1 - Tuần 5: Database v1 + baseline"]
    M1 --> M2["M2 - Tuần 9: MVP lõi CLI + API"]
    M2 --> M3["M3 - Tuần 13: Demo web đầy đủ"]
    M3 --> M4["M4 - Tuần 17: Bàn giao + báo cáo + video"]
```

| Mốc | Hạn | Điều kiện qua cổng (Definition of Done) |
|---|---|---|
| **M0** | 20/12/2026 | 15 POI mẫu đủ trường, có nguồn theo từng trường; người duyệt ký "OK mẫu"; schema v1 chốt |
| **M1** | 10/01/2027 | DB đạt mức tối thiểu; `quality_report.md` (≥ 25 POI high, 0 lỗi kiểm tra tự động); `gaps.md`; ma trận di chuyển đủ cặp; 30+ persona; baseline greedy chạy ra lịch trình cho mọi persona |
| **M2** | 07/02/2027 | `plan` qua CLI và API; 100% persona qua validator (hoặc trả "không khả thi" kèm giải thích); ≤ 15 giây/lịch trình; trích xuất TripRequest ≥ 85% |
| **M3** | 07/03/2027 | Web chạy được luồng đầy đủ; LLM diễn giải với tỉ lệ bịa = 0% trên persona; replan cơ bản; bản staging để người dùng thử |
| **M4** | 04/04/2027 | Toàn bộ chỉ số mục 11.1 đạt; báo cáo đánh giá; tài liệu cài đặt; video demo; bản thảo báo cáo đồ án hoàn chỉnh |

---

## 3. Kế hoạch theo tuần

### Giai đoạn 1 — Nền tảng & Dữ liệu (Tuần 1–5)

| Tuần | Ngày | Công việc | Sản phẩm | Xong khi |
|---|---|---|---|---|
| **1** | 07–13/12 | Chốt 5 câu hỏi mở; dựng repo, Docker Compose (Postgres 16 + PostGIS + pgvector); schema v1 (gồm phần bổ sung ở mục 5); Pydantic model cho POI/Restaurant/Lodging/TripRequest/Itinerary; tải OSM extract, cắt bbox Hà Nội–Ninh Bình; lấy polygon Ninh Bình cũ; bắt đầu đọc tài liệu TTDP/TOPTW | `docs/decisions.md`, `etl/schema.sql`, `engine/models.py`, `data/raw/osm/` | `docker compose up` chạy; `make db-init` tạo bảng |
| **2** | 14–20/12 | Collector Overpass + Wikipedia/Wikidata; mẫu nhập liệu thủ công (YAML) có nguồn theo từng trường; **thu thập 15 POI mẫu**; script kiểm tra dữ liệu tự động; dựng OSRM (car, foot) | `collectors/osm.py`, `data/staging/poi/*.yaml`, `etl/validate_data.py` | **🚦 M0:** người duyệt OK 15 POI mẫu |
| **3** | 21–27/12 | Sửa theo góp ý; mở rộng lên **45–50 POI**; `cost_model` ≥ 30 mục; `season_event` ≥ 15; `holiday_calendar` 2026–2028; khí hậu theo tháng (Open-Meteo historical); viết profile OSRM motorbike | DB có POI + phụ trợ | Kiểm tra tự động không lỗi |
| **4** | 28/12–03/01 | **Quán ăn ≥ 80** (OSM + lấy mẫu thủ công, trường lõi); **lưu trú ≥ 60** (đa dạng giá, theo vùng); định nghĩa `zone`; tính **ma trận di chuyển** (car, motorbike, walk); đo 30–50 cặp mẫu để hiệu chỉnh tốc độ | `travel_matrix` đầy đủ, `docs/osrm_calibration.md` | Sai số thời gian trung bình sau hiệu chỉnh ≤ 20% |
| **5** | 04–10/01 | **30–50 persona** + **15 lịch trình tham chiếu**; bộ 100 câu test trích xuất có nhãn; baseline greedy; `quality_report.md` + `gaps.md` tự sinh; **(tuỳ chọn) thực địa lần 1** cuối tuần 09–10/01 để xác minh giá/giờ | `eval/personas/*.json`, `eval/reference/`, `engine/baseline_greedy.py` | **🚦 M1** |

### Giai đoạn 2 — Engine lõi (Tuần 6–10)

| Tuần | Ngày | Công việc | Sản phẩm | Xong khi |
|---|---|---|---|---|
| **6** | 11–17/01 | Module chấm điểm (đặc trưng chuẩn hoá [0,1], `weights.yaml`); lọc POI khả dụng theo ngày/giờ/mùa/thời tiết/vận động; **cost engine theo quy mô nhóm** (đò, phòng, xe); validator ràng buộc cứng H1–H12 | `engine/scoring.py`, `engine/cost.py`, `engine/validator.py` + unit test | Test coverage engine ≥ 70% |
| **7** | 18–24/01 | **OR-Tools TOPTW nhiều ngày**: mỗi ngày = 1 xe, POI = node tuỳ chọn (disjunction với penalty = điểm), time dimension + giờ mở cửa, break ăn trưa/tối, cost dimension cho ngân sách, giờ bắt đầu/kết thúc riêng ngày 1 và ngày cuối; chọn vùng lưu trú (thử 2–3 vùng); fallback greedy + 2-opt | `engine/solver.py` | Ra lời giải cho 100% persona khả thi, ≤ 10 giây |
| **8** | 25–31/01 | Gán quán ăn cụ thể (gần, đang mở, đúng giá, chay/trẻ em) và cơ sở lưu trú cụ thể; **vòng sửa ngân sách** có ghi log lý do; giải thích khi không khả thi ("cần thêm tối thiểu X đồng hoặc bớt Y điểm"); phương án thay thế (mưa: ưu tiên `rain_ok`/indoor; đổi điểm: top-3 cùng vùng); cảnh báo; CLI `python -m engine.plan persona.json`; **eval harness v1** | `engine/meals.py`, `engine/lodging.py`, `engine/repair.py`, `eval/run_auto.py` | Báo cáo eval tự động đầu tiên |
| **9** | 01–07/02 *(tuần ngắn, Tết từ 04/02)* | LLM trích xuất TripRequest (structured output, quy đổi "3 củ", "2N1Đ"…), hỏi lại khi thiếu; FastAPI `/parse`, `/plan`, `/poi`, `/poi/{id}`; OpenAPI docs | `llm/parse.py`, `api/main.py` | **🚦 M2** |
| **10** | 08–14/02 *(nghỉ Tết)* | **Tuần đệm.** Việc nhẹ: viết Chương 1–2 báo cáo (tổng quan, cơ sở lý thuyết). Tuỳ chọn: quan sát mức đông tại Bái Đính dịp khai hội (từ 11/02) | Bản nháp Chương 1–2 | — |

### Giai đoạn 3 — Sản phẩm (Tuần 11–14)

| Tuần | Ngày | Công việc | Sản phẩm | Xong khi |
|---|---|---|---|---|
| **11** | 15–21/02 | Web Next.js: form (ngân sách, ngày, người, chọn địa điểm từ danh sách + bản đồ, sở thích, nhóm khách); màn kết quả: timeline theo ngày, bản đồ MapLibre với tuyến OSRM, thẻ chi tiết POI | `web/` | Chạy được luồng form → kết quả |
| **12** | 22–28/02 | LLM diễn giải ("vì sao chọn", lời mở/kết) + **bộ kiểm tra bịa đặt** (tên riêng, con số) + fallback template; `/replan` (đổi điểm, bỏ điểm, trời mưa, giảm chi phí; giữ phần đã chốt); ô chat gọi `/parse` | `llm/narrate.py`, `llm/guard.py`, `api/replan` | Tỉ lệ bịa = 0% trên persona |
| **13** | 01–07/03 | Bảng chi phí so với ngân sách, cảnh báo, deep link Google Maps từng chặng, nút "đổi điểm / trời mưa / giảm chi phí"; (Could) `/chat` RAG, chia sẻ link; deploy staging; kiểm thử nội bộ; chuẩn bị phiếu khảo sát (SUS + câu hỏi mở) | Bản staging | **🚦 M3** |
| **14** | 08–14/03 | **Thử nghiệm 10–20 người dùng**; **3–5 chuyên gia** chấm 20 lịch trình ngẫu nhiên (thang 1–5); so sánh mù A/B với lịch blogger/LLM thuần; sửa lỗi nóng | `eval/user_study/`, phản hồi thô | Thu đủ ≥ 10 phản hồi |

### Giai đoạn 4 — Đánh giá & Hoàn thiện (Tuần 15–17)

| Tuần | Ngày | Công việc | Sản phẩm | Xong khi |
|---|---|---|---|---|
| **15** | 15–21/03 | Đánh giá chính thức: chỉ số tự động trên toàn bộ persona; **baseline B0/B1/B2**; ablation; tinh chỉnh trọng số; sửa lỗi theo phản hồi | `eval/report.md` + biểu đồ | Đạt toàn bộ ngưỡng mục 11.1 |
| **16** | 22–28/03 | Bổ sung dữ liệu từ `gaps.md`, chạy lại eval; tài liệu cài đặt/vận hành/cập nhật dữ liệu theo quý; viết Chương 3–4 (thiết kế, cài đặt) | `docs/INSTALL.md`, `docs/OPERATIONS.md` | Chạy lại từ đầu thành công trên máy sạch |
| **17** | 29/03–04/04 | Viết Chương 5 (đánh giá) + kết luận; video demo 5–7 phút; deploy bản cuối; slide bảo vệ | Báo cáo, video, slide | **🚦 M4** |

---

## 4. Các gói công việc (Work Packages)

### WP1 — Dữ liệu (Tuần 1–5, bổ sung Tuần 16)

**Phân tầng dữ liệu:**

| Tầng | Áp dụng | Trường bắt buộc | Xác minh |
|---|---|---|---|
| **Tier A** | 15–20 POI trọng điểm | Tất cả trường | ≥ 2 nguồn, trong đó ≥ 1 nguồn chính thức; ưu tiên thực địa; 100% duyệt tay |
| **Tier B** | POI còn lại | Định danh, tọa độ, category, tags, open_hours, giá vé, avg_visit_min, physical_level, rain_ok, suitable_for | ≥ 1 nguồn + trường suy luận ghi `derived` |
| **Lõi quán ăn** | 80–150 quán | name, lat/lon, address, cuisine_tags, giá/người min–max, open_hours, meal_types, vegetarian/kid_friendly | 1 nguồn; duyệt 20% |
| **Lõi lưu trú** | 60–100 cơ sở | name, type, lat/lon, zone, giá/đêm thấp–cao điểm, max_guests/room_types, link | 1 nguồn; duyệt 20% |

**Quy trình:** `data/raw/` (nguyên bản + nguồn) → LLM trích xuất bản nháp → `data/staging/*.yaml` (người sửa) → `etl/validate_data.py` → `etl/load.py` → `data/final/` + DB → `etl/report.py` sinh `quality_report.md`, `gaps.md`.

**Kiểm tra tự động:** tọa độ trong polygon Ninh Bình cũ; giá ≥ 0 và nằm trong khoảng hợp lý theo loại; giờ mở < giờ đóng, `last_entry` ≤ giờ đóng; trùng lặp (tên gần giống + cách nhau < 100 m); đủ trường theo tầng; `confidence = low` ⇒ `needs_review = true`; mọi trường dữ liệu thực tế phải có nguồn.

### WP2 — Routing (Tuần 2–4)

- OSRM Docker, 3 profile: `car`, `motorbike` (tự viết: cấm `motorway`, giới hạn tốc độ thấp hơn), `foot`.
- Ma trận giữa: POI + điểm đầu mối (ga Ninh Bình, bến xe, Hà Nội) + tâm vùng lưu trú + quán ăn chọn lọc. Quán ăn và lưu trú chủ yếu tính "đến tâm vùng gần nhất" + khoảng cách đường chim bay để giảm số cặp cần tính.
- **Hiệu chỉnh:** đo 30–50 cặp mẫu → hệ số nhân theo profile → lưu `engine` và `computed_at`.

### WP3 — Engine (Tuần 6–8)

**Chấm điểm:**

$$
\text{score}(p) = \sum_i w_i f_i(p, u) - \sum_j w_j g_j(p, u)
$$

trong đó \(f_i\) là đặc trưng có lợi (khớp sở thích, khớp nhóm khách, độ nổi tiếng, mùa/thời tiết, khách chọn), \(g_j\) là phạt (chi phí vượt, vận động không hợp, đông đúc, trùng loại hình). Điểm `must_visit` → ràng buộc cứng (penalty rất lớn hoặc bắt buộc).

**Danh sách validator ràng buộc cứng:**

| Mã | Ràng buộc |
|---|---|
| H1 | Mỗi POI được thăm trong giờ mở cửa và vào trước `last_entry` |
| H2 | Mọi hoạt động trong khung giờ ngày của khách (mặc định 07:30–21:00) |
| H3 | Các item theo thứ tự thời gian, không chồng lấn; thời gian di chuyển khớp ma trận (± 10%) |
| H4 | Tổng chi phí ≤ ngân sách (hoặc trạng thái `infeasible` kèm đề xuất) |
| H5 | Không chặng nào vượt `max_leg_min` (mặc định 90 phút), trừ chặng từ/đến nơi xuất phát |
| H6 | Mỗi ngày có bữa trưa và bữa tối trong khung giờ; quán đang mở cửa |
| H7 | Mỗi đêm có lưu trú; sức chứa ≥ số người |
| H8 | Phương tiện phù hợp (xe máy không đi cao tốc; xe khách → không tự lái nội tỉnh) |
| H9 | Mọi `id` tồn tại trong DB |
| H10 | Mọi `must_visit` có mặt, hoặc có giải thích không khả thi |
| H11 | `physical_level` ≤ giới hạn của nhóm (người lớn tuổi, trẻ nhỏ) |
| H12 | Ràng buộc ăn uống (chay, dị ứng) được thoả với quán đã chọn |

### WP4 — LLM (Tuần 9, 12)

- `llm/provider.py`: giao diện chung (Gemini / OpenAI / model local), cache theo hash, timeout, retry.
- `llm/schemas/trip_request.json`: JSON Schema dùng chung cho LLM và API.
- `llm/guard.py`: trích tên riêng + con số → so với JSON đầu vào + DB → fail thì sinh lại 1 lần → fallback template.
- Bộ test: 100 câu trích xuất (đo accuracy theo từng trường) + kiểm tra guard trên 100% persona.

### WP5 — API (Tuần 9, 12)

`POST /parse`, `POST /plan`, `POST /replan`, `GET /poi`, `GET /poi/{id}`, (Could) `POST /chat`. Lưu itinerary theo `itinerary_id` để replan; `request_log` ẩn danh.

### WP6 — Web (Tuần 11–13)

Next.js + MapLibre GL (tile OpenFreeMap / MapTiler); các component: `TripForm`, `ChatBox`, `DayTimeline`, `RouteMap`, `PoiCard`, `CostTable`, `WarningList`, `AlternativesDrawer`. Responsive cho điện thoại.

### WP7 — Đánh giá (Tuần 5, 8, 14–15)

| Nhóm | Chỉ số | Ngưỡng |
|---|---|---|
| Ràng buộc | Qua validator; không đi lúc đóng cửa; không vượt ngân sách | 100% |
| Yêu cầu khách | Tỉ lệ `must_visit` có trong lịch | ≥ 95% |
| Hiệu năng | Thời gian sinh lịch trình (p95) | ≤ 15 giây |
| LLM | Tỉ lệ bịa tên/giá/giờ | 0% |
| LLM | Trích xuất TripRequest đúng | ≥ 90% |
| Chất lượng tuyến | Thời gian di chuyển / tổng thời gian; số lần đi ngược; độ đa dạng | So với B0/B1/B2 |
| **Cá nhân hoá** | Jaccard trung bình giữa lịch trình của các persona khác nhau | Thấp hơn rõ rệt so với ablation |
| Con người | Điểm chuyên gia (1–5) | ≥ 4.0 |
| Con người | SUS | ≥ 68 |

**Baseline:** B0 = lịch mẫu cố định theo số ngày · B1 = greedy theo độ nổi tiếng · B2 = LLM thuần (cùng yêu cầu, không có DB, kiểm tra thủ công bằng DB).
**Ablation:** bỏ cá nhân hoá · bỏ mùa/thời tiết · bỏ bữa ăn trong solver (chèn sau).

### WP8 — Báo cáo đồ án (song song từ Tuần 10)

| Chương | Nội dung | Viết vào tuần |
|---|---|---|
| 1. Tổng quan | Bối cảnh du lịch Ninh Bình, bài toán, mục tiêu, phạm vi | 10 |
| 2. Cơ sở lý thuyết | TTDP/TOPTW, recommender cold-start, LLM + structured output, RAG, hallucination | 10 |
| 3. Phân tích – thiết kế | Kiến trúc, schema, thuật toán, quy trình dữ liệu | 16 |
| 4. Cài đặt | Công nghệ, các module, giao diện | 16 |
| 5. Thực nghiệm – đánh giá | Chỉ số, baseline, ablation, người dùng, chuyên gia | 17 |
| Kết luận | Đóng góp, hạn chế, hướng phát triển (mở rộng 3 tỉnh, ML từ log) | 17 |

---

## 5. Phần bổ sung vào schema (so với bản đề xuất)

```sql
-- POI: hành chính cũ/mới, định danh ngoài, quan hệ cha-con, provenance theo trường
ALTER TABLE poi ADD COLUMN parent_id text REFERENCES poi(id);
ALTER TABLE poi ADD COLUMN ward_new text, ADD COLUMN commune_old text, ADD COLUMN district_old text;
ALTER TABLE poi ADD COLUMN osm_id text, ADD COLUMN wikidata_id text, ADD COLUMN google_place_id text;
ALTER TABLE poi ADD COLUMN zone_id text, ADD COLUMN derived_fields text[], ADD COLUMN field_sources jsonb;
-- open_hours: {"mon":[["07:00","17:00"]], ..., "last_entry":"16:00", "exceptions":[...], "seasonal":[...]}

CREATE TABLE poi_option (            -- tuyến thuyền, leo đỉnh/không leo, xe điện...
  id text PRIMARY KEY, poi_id text REFERENCES poi(id), name_vi text,
  duration_min int, physical_level int, rain_ok bool,
  cost_items jsonb,                  -- [{"item":"ve_thuyen","unit":"per_boat","capacity":4,"min":..,"max":..}]
  notes text, field_sources jsonb, confidence text, needs_review bool
);
CREATE TABLE zone (id text PRIMARY KEY, name_vi text, centroid geography(Point), area geography(Polygon));
CREATE TABLE holiday_calendar (date date PRIMARY KEY, name text, kind text, crowd_level int);
CREATE TABLE transport_schedule (id text PRIMARY KEY, mode text, operator text, from_hub text, to_hub text,
  depart time, duration_min int, price_min int, price_max int, source_url text, last_verified date);
CREATE TABLE request_log (id uuid PRIMARY KEY, created_at timestamptz, trip_request jsonb,
  itinerary jsonb, feedback jsonb);   -- ẩn danh, không lưu thông tin định danh
```

Đơn vị chi phí dùng chung: `per_person | per_child | per_boat | per_vehicle | per_room | per_group`, kèm `capacity`.

---

## 6. Công nghệ chốt

| Thành phần | Lựa chọn |
|---|---|
| Ngôn ngữ / quản lý gói | Python 3.12 + `uv`; Node 20 + pnpm |
| DB | PostgreSQL 16 + PostGIS + pgvector (Docker) |
| ORM / validate | SQLAlchemy 2 + GeoAlchemy2, Pydantic v2 |
| Routing | OSRM backend (Docker) — car / motorbike / foot |
| Solver | Google OR-Tools (Routing: disjunction, time dimension, break intervals) |
| LLM | Lớp trung lập; mặc định Gemini hoặc GPT có structured output (chốt theo ngân sách) |
| Embedding (Could) | bge-m3 hoặc multilingual-e5 |
| Âm lịch | Thư viện Python chuyển âm–dương (ví dụ `lunardate`) + bảng `holiday_calendar` |
| API | FastAPI + Uvicorn |
| Web | Next.js + MapLibre GL + Tailwind |
| Test / CI | pytest, ruff, GitHub Actions |
| Triển khai | Docker Compose (một máy chủ VPS hoặc chạy local) |

---

## 7. Cấu trúc repo

```
DATN/
├── data/{raw,staging,final}/  gaps.md  quality_report.md
├── collectors/        # osm.py, wikidata.py, open_meteo.py, manual_templates/
├── etl/               # schema.sql, validate_data.py, load.py, report.py
├── routing/           # osrm/ (profiles, docker), build_matrix.py, calibrate.py
├── engine/            # models.py, filter.py, scoring.py, solver.py, meals.py,
│                      # lodging.py, cost.py, repair.py, validator.py, baseline_greedy.py
├── llm/               # provider.py, parse.py, narrate.py, guard.py, prompts/, schemas/
├── api/               # main.py, routers/
├── web/               # Next.js app
├── eval/              # personas/, reference/, parse_testset/, run_auto.py, baselines/, user_study/
├── config/            # weights.yaml, defaults.yaml
├── docs/              # decisions.md, INSTALL.md, OPERATIONS.md, weekly/
├── docker-compose.yml  Makefile  README.md
```

`make all` = tạo DB → nạp dữ liệu → build OSRM → tính ma trận → chạy eval (tái lập từ đầu).

---

## 8. Rủi ro bổ sung

| Rủi ro | Xác suất | Ảnh hưởng | Cách xử lý |
|---|---|---|---|
| Thu thập dữ liệu chậm hơn dự kiến | Cao | Cao | Phân tầng; LLM viết nháp; cắt quán/lưu trú về mức tối thiểu; thực địa |
| OR-Tools khó mô hình hoá (break + nhiều depot) | Trung bình | Cao | Bắt đầu đơn giản (1 ngày, không break) rồi tăng dần; fallback greedy luôn sẵn |
| OSRM sai lệch thời gian ở đường nông thôn | Trung bình | Trung bình | Hiệu chỉnh hệ số; cộng thêm thời gian gửi xe/đi bộ vào cổng |
| Tết làm chậm tiến độ và khó tìm người thử | Cao | Trung bình | Tuần 10 làm đệm; tuyển người thử từ tuần 12 |
| Chi phí LLM / hết quota | Thấp | Trung bình | Cache; template fallback; model nhỏ cho bước trích xuất |
| Ranh giới/địa chỉ hành chính mới gây lệch dữ liệu | Trung bình | Thấp | Lưu cả cũ và mới; polygon cố định |

---

## 9. Mẫu báo cáo tuần (`docs/weekly/YYYY-Www.md`)

```markdown
# Tuần N (dd/mm – dd/mm)
## Đã làm
- ...
## Chỉ số
- POI: x/60 (high: y) · Quán: x/150 · Lưu trú: x/100 · Persona qua validator: x%
## Còn thiếu / trễ so với kế hoạch
- ...
## Cần con người quyết định
- ...
## Kế hoạch tuần tới
- ...
```

---

## 10. Việc làm ngay (Tuần 1)

- [ ] Bạn trả lời 5 câu hỏi ở file nhận xét
- [ ] Khởi tạo repo Git + cấu trúc thư mục + `docker-compose.yml`
- [ ] Viết `etl/schema.sql` v1 (bản đề xuất + phần bổ sung mục 5)
- [ ] Viết Pydantic model + JSON Schema cho `TripRequest` và `Itinerary`
- [ ] Tải OSM extract, cắt bbox, lấy polygon Ninh Bình cũ
- [ ] Mẫu YAML nhập liệu POI có `field_sources`
- [ ] Chọn 15 POI mẫu (gợi ý trong file danh sách địa điểm) và bắt đầu thu thập
