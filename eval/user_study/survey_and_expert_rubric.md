# Bộ công cụ đánh giá người dùng (SUS) & Chấm điểm chuyên gia (M4)

Tài liệu chuẩn bị sẵn cho phần **Đánh giá con người** (Mục 11.1 & Chương 5 đồ án tốt nghiệp):
- **Khảo sát người dùng:** 10–20 người dùng thử trên giao diện web (`http://localhost:3000`), đo điểm **SUS** (ngưỡng mục tiêu ≥ 68).
- **Chấm điểm chuyên gia:** 3–5 hướng dẫn viên / người am hiểu Ninh Bình chấm 20 lịch trình ngẫu nhiên (thang 1–5, ngưỡng mục tiêu ≥ 4.0).
- **So sánh mù A/B:** So sánh lịch trình từ hệ thống với Baseline B2 (LLM thuần không DB) sinh bởi `eval/baselines/llm_pure_b2.py`.

---

## Phần 1 — Kịch bản kiểm thử người dùng (3 tác vụ, ~10 phút/người)

1. **Tác vụ 1 (Nhập tự nhiên):** Gõ câu tiếng Việt tự do mô tả chuyến đi Ninh Bình (ngân sách, số ngày, số người, 1–2 điểm muốn đi) → nhấn **"Phân tích & Lập lịch"**.
2. **Tác vụ 2 (Điều chỉnh động):** Xem bản đồ tuyến đường, bảng chi phí và thử bấm **"Phương án trời mưa"** hoặc **"Đổi điểm này"** trên 1 điểm tham quan.
3. **Tác vụ 3 (Hỏi đáp có nguồn):** Mở khung **"Hỏi đáp có nguồn"** và hỏi về giá vé, giờ mở cửa hoặc chi phí chuyến đi hiện tại.

---

## Phần 2 — Phiếu khảo sát System Usability Scale (SUS — thang Likert 1 đến 5)

*(1 = Hoàn toàn không đồng ý · 5 = Hoàn toàn đồng ý)*

| STT | Nhận định | Điểm (1–5) |
|---|---|---|
| 1 | Tôi muốn sử dụng hệ thống này khi lên kế hoạch đi Ninh Bình. | |
| 2 | Tôi thấy hệ thống phức tạp không cần thiết. | |
| 3 | Tôi thấy hệ thống dễ sử dụng. | |
| 4 | Tôi nghĩ mình cần người có chuyên môn hỗ trợ mới dùng được hệ thống. | |
| 5 | Các chức năng (form, bản đồ, timeline, bảng chi phí, hỏi đáp) liên kết mạch lạc. | |
| 6 | Tôi thấy có nhiều điểm thiếu nhất quán trong hệ thống. | |
| 7 | Tôi nghĩ đa số mọi người sẽ học cách dùng hệ thống này rất nhanh. | |
| 8 | Tôi thấy thao tác trên hệ thống cồng kềnh, khó chịu. | |
| 9 | Tôi cảm thấy tự tin khi sử dụng lịch trình hệ thống gợi ý. | |
| 10 | Tôi phải tìm hiểu rất nhiều thứ trước khi dùng được hệ thống. | |

**Công thức tính điểm SUS (0–100):**
- Câu lẻ (1, 3, 5, 7, 9): `điểm_quy_đổi = điểm - 1`
- Câu chẵn (2, 4, 6, 8, 10): `điểm_quy_đổi = 5 - điểm`
- `SUS = (tổng 10 câu quy đổi) × 2.5` (ngưỡng đạt ≥ 68).

### Câu hỏi mở
1. Tính năng nào hữu ích nhất với bạn?
2. Có chi tiết nào trong lịch trình (thời gian, chi phí, thứ tự điểm) bạn thấy chưa hợp lý không?
3. Bạn muốn bổ sung thêm thông tin gì trước khi dùng thật cho chuyến đi?

---

## Phần 3 — Bảng chấm điểm chuyên gia (thang 1 đến 5, 20 lịch trình mẫu)

| Tiêu chí | Trọng số | Mô tả mức 5 (Xuất sắc) | Điểm (1–5) |
|---|---:|---|---|
| **1. Tính khả thi thời gian & đường đi** | 25% | Không đi ngược đường, không trùng giờ đóng cửa, đủ thời gian ăn nghỉ | |
| **2. Mức độ cá nhân hoá** | 25% | Phản ánh rõ nhóm khách (trẻ nhỏ/người già/cặp đôi), sở thích, nhịp độ | |
| **3. Hợp lý chi phí & ăn/ở** | 20% | Chi phí sát thực tế Ninh Bình, quán ăn và lưu trú thuận tuyến | |
| **4. Tính hữu ích của giải thích & dự phòng** | 15% | Lý do chọn rõ ràng, phương án trời mưa/đổi điểm sát thực tế | |
| **5. Trải nghiệm tổng thể** | 15% | Chuyên gia sẵn sàng giới thiệu lịch trình này cho du khách thật | |

---

## Phần 4 — Bảng so sánh mù A/B với Baseline B2 (LLM thuần)

Che nhãn nguồn (Hệ thống vs ChatGPT/Gemini thuần), đưa cặp lịch trình cho chuyên gia đánh dấu:
- **A tốt hơn** / **B tốt hơn** / **Tương đương**
- Ghi lại các lỗi phát hiện ở từng phương án: bịa giá vé, nhầm giờ mở cửa, xếp điểm ngoài tỉnh (Tam Chúc, Đền Trần), thiếu kiểm soát tổng ngân sách, bỏ qua sức vận động người lớn tuổi.
