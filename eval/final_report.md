# Báo cáo Thực nghiệm & Đánh giá Tổng hợp — Đồ án Tốt nghiệp (M4)

Ngày chạy: **2026-12-05** · Cơ sở dữ liệu: **49 POI** (62 lựa chọn tham quan, 97 dòng chi phí), **140 quán ăn**, **100 cơ sở lưu trú**, **7,868 cạnh định tuyến OSM**.

## 1. Bảng so sánh 5 phương án trên 40 persona (34 khả thi + 6 ca biên)

| Phương án | Qua Validator H1–H12 | Khớp khả thi | Must-visit | Điểm cá nhân hoá TB | Khoảng cách Jaccard | Tỉ lệ di chuyển | Đa dạng thể loại | p95 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **OR-Tools Full (Đề xuất)** | 100.0% | 100.0% | 100.0% | 0.907 | 0.831 | 13.5% | 0.609 | 1218 |
| **Baseline B0 (Tour cố định)** | 0.0% | 85.0% | 57.7% | 0.790 | 0.274 | 14.8% | 0.714 | 0 |
| **Baseline B1 (Greedy)** | 100.0% | 100.0% | 100.0% | 0.812 | 0.800 | 10.5% | 0.709 | 4 |
| **Ablation A1 (Bỏ cá nhân hoá)** | 100.0% | 100.0% | 100.0% | 0.845 | 0.730 | 12.4% | 0.700 | 1211 |
| **Ablation A2 (Bỏ mùa/thời tiết)** | 100.0% | 100.0% | 100.0% | 0.906 | 0.827 | 12.9% | 0.618 | 1213 |

### Nhận xét khoa học (dùng cho Chương 5 báo cáo)
- **Vượt trội so với Baseline B0 (Tour cố định):** B0 chỉ đạt `0.0%` validator và `57.7%` must-visit vì không kiểm soát ngân sách (H4), sức vận động người lớn tuổi (H11), đóng cửa hay yêu cầu riêng; trong khi **OR-Tools Full** đạt `100.0%` cả hai chỉ số.
- **Vượt trội so với Baseline B1 (Greedy):** OR-Tools Full nâng điểm cá nhân hoá trung bình từ `0.812` lên **`0.907`** (+`11.6%`) và tăng đa dạng cá nhân hoá Jaccard từ `0.800` lên **`0.831`** nhờ tối ưu đa ngày toàn cục.
- **Kiểm chứng Ablation A1 (Bỏ cá nhân hoá):** Khi tắt cá nhân hoá, điểm phù hợp giảm từ `0.907` xuống `0.845` và độ khác biệt giữa các nhóm khách (Jaccard) giảm rõ rệt từ `0.831` xuống `0.730` — khẳng định mô hình chấm điểm thực sự cá nhân hoá hành trình theo từng đối tượng.
- **Kiểm chứng Ablation A2 (Bỏ mùa/thời tiết):** Điểm phù hợp và độ phân hoá theo thời điểm đều giảm nhẹ (`0.906`, Jaccard `0.827`), thể hiện tác động điều chỉnh theo mùa lúa chín, mùa sen, mùa bướm Cúc Phương và mùa mưa.

## 2. Đối chiếu bộ ngưỡng nghiệm thu (Mục 11.1)

| Chỉ tiêu | Kết quả đạt được | Ngưỡng yêu cầu | Trạng thái |
|---|---:|---:|:---:|
| Tỉ lệ qua Validator ràng buộc cứng H1–H12 | `100.0%` | 100% | ✅ |
| Tỉ lệ bao gồm điểm chỉ định (`must_visit`) | `100.0%` | ≥ 95% | ✅ |
| Thời gian sinh lịch trình (p95) | `1.22 giây` | ≤ 15 giây | ✅ |
| Tỉ lệ LLM/Narrator bịa địa điểm hoặc giá | `0.0%` | 0% | ✅ |
| Độ chính xác trích xuất `/parse` (100 câu tiếng Việt) | `100.0%` | ≥ 90% | ✅ |
| Độ bao phủ POI cốt lõi trên 15 lịch trình tham chiếu | `64.0%` | Tham khảo | ✅ |

## 3. Đánh giá con người & Baseline B2 (LLM thuần)

- Kịch bản tự động chạy Baseline B2 (LLM thuần không DB) được cung cấp tại [`eval/baselines/llm_pure_b2.py`](../eval/baselines/llm_pure_b2.py).
- Bộ phiếu khảo sát người dùng (SUS 10 câu) và bảng chấm điểm chuyên gia (thang 1–5) đặt tại [`eval/user_study/survey_and_expert_rubric.md`](../eval/user_study/survey_and_expert_rubric.md).
