# HANDOFF 01/12/2026 – Item name song ngữ ở Báo giá

**Mục tiêu (anh Alex):** dòng báo giá chỉ có Item name tiếng Việt + Item code + Specs -> tự điền tên tiếng Anh vào cùng ô Item name: tiếng Việt trên, tiếng Anh dưới.

**Đã làm (PR staging + main, xem cuối file):**
- `erp_item_en.py` (module mới, hàm thuần): `split_bi` (nhận 'VN. EN', 'VN/EN', 'EN - VN', 2 dòng, '(English)'), `translate` (từ điển GLOSSARY giữ dấu, 'đầu'≠'dầu'; 'Sửa chữa X' -> 'Repair service for X'; giữ model sau cụm dịch, vd 'Động cơ servo MR-J4 400W' -> 'Servo motor MR-J4 400W'), `index_names`, `bilingual_fill`.
- `streamlit_tab_quote.py` ngay sau `customs_fill(_qd)`: gọi `bilingual_fill`; memo `_app_memo("item_en")` theo phiên bản bảng crm_purchases / crm_quotations_log / crm_items (10 phút).
- `sim_line_key` bỏ dòng tiếng Anh (split_bi) để quyết định "giá cũ / hàng giống" đã chọn cho dòng vẫn khớp.
- Thứ tự nguồn tiếng Anh: (1) cùng mã đã có tên tiếng Anh ở Kho (crm_purchases) / Lịch sử BG / crm_items(sku) -> (2) English name for customs (crm_customs_names) -> (3) từ điển GLOSSARY -> (4) cụm học từ dữ liệu công ty. KHÔNG dùng dịch vụ trả phí.

**Quy tắc:** chỉ thêm khi có Item code, tên có dấu tiếng Việt, chưa có phần tiếng Anh; không ghi đè. Mỗi dòng (`__row_id`) chỉ xử lý 1 lần/phiên (`_q_bi_done`) -> người dùng xoá dòng tiếng Anh thì không tự thêm lại. Không dịch được -> để nguyên.

**Kiểm conflict/nối:** khoá item `quote_item_key` dùng mã khi có mã -> đổi tên không làm lệch Kho/Lịch sử/PO (vì vậy bắt buộc có mã). Xuất Excel (template + bảng mặc định) dùng `quote_autofit_sheet` đã wrap + tăng chiều cao dòng theo '\n'; PDF qua LibreOffice hiện 2 dòng. Không đổi logic tính giá.

**Test:** `tests/test_item_en_song_ngu_20261201.py`; app thật DB RAM `tests-audit/e2e_song_ngu_20261201/apptest_song_ngu.py` (9 PASS: điền từ điển, lấy Kho cùng mã, giữ dòng tiếng Anh, xoá không tự thêm lại, Excel 2 dòng + wrap + cao dòng, PDF VN trên/EN dưới; kết quả PDF: bao_gia_pdf.txt). `pytest tests tests-erp`: staging 3663 passed. Dữ liệu thật main (979 tên chỉ tiếng Việt có mã): dịch được ~77%, còn lại để nguyên.

**Lưu ý:** thêm thuật ngữ -> sửa `GLOSSARY` trong erp_item_en.py (giữ dấu, chữ thường). Backup: branch backup/{main,staging}-truoc-song-ngu-20261201.
