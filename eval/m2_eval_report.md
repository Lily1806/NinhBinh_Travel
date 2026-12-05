# Báo cáo đánh giá tự động — Mốc M2

Ngày chạy: **2026-12-05** · Tập dữ liệu: **49 POI, 140 quán ăn, 100 lưu trú** · **40 personas** · **100 câu parse test**.

## 1. So sánh thuật toán & Ablation trên 40 persona

| Phương án | Qua Validator | Khớp khả thi | Must-visit | Điểm cá nhân hoá TB | Jaccard (đa dạng persona) | Tỉ lệ di chuyển | Đa dạng thể loại | p95 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **OR-Tools Full** | 100.0% | 100.0% | 100.0% | 0.907 | 0.831 | 13.5% | 0.609 | 1225 |
| **Baseline B1 (Greedy)** | 100.0% | 100.0% | 100.0% | 0.812 | 0.800 | 10.5% | 0.709 | 6 |
| **Ablation A1 (No Personalization)** | 100.0% | 100.0% | 100.0% | 0.845 | 0.730 | 12.4% | 0.700 | 1211 |
| **Ablation A2 (No Season/Weather)** | 100.0% | 100.0% | 100.0% | 0.906 | 0.823 | 13.0% | 0.618 | 1223 |

## 2. Kiểm tra mục tiêu nghiệm thu (Mục 11.1)

- **Qua validator ràng buộc cứng H1–H12:** `100.0%` (ngưỡng 100%) ✅
- **Tỉ lệ địa điểm khách chỉ định (`must_visit`):** `100.0%` (ngưỡng ≥ 95%) ✅
- **Thời gian sinh lịch trình (p95):** `1.23 giây` (ngưỡng ≤ 15 giây) ✅
- **Tỉ lệ LLM/Narrator bịa địa điểm hoặc giá:** `0.0%` (ngưỡng 0%) ✅
- **Trích xuất `TripRequest` chính xác trọn câu (100 câu):** `100.0%` (ngưỡng ≥ 90%) ✅

## 3. Chi tiết độ chính xác trích xuất `/parse` theo từng trường

| Trường | Độ chính xác |
|---|---:|
| `avoid` | 100.0% |
| `budget_scope` | 100.0% |
| `budget_vnd` | 100.0% |
| `group_type` | 100.0% |
| `lodging_pref` | 100.0% |
| `missing_fields` | 100.0% |
| `must_visit` | 100.0% |
| `num_children` | 100.0% |
| `num_days` | 100.0% |
| `num_people` | 100.0% |
| `pace` | 100.0% |
| `transport_mode` | 100.0% |
| `unmatched_places` | 100.0% |
| `vegetarian` | 100.0% |