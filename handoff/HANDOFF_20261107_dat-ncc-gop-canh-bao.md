# 07/11 – Đặt NCC: tìm PO mồ côi, gộp dòng chờ, cảnh báo biến mất (PR #187 #189 #190 + fix7)
- `close_ncc_placeholders(customer_po, new_pos)`: sau 🏭 gỡ dòng tracking NCC 'Chờ đặt hàng' chưa có item, dạng `<PO khách>-…` hoặc PO mồ côi người dùng đã chọn PO gốc (`_ncc_orphans`, `_focus_orphans`). Xoá qua `_raw_supabase` + 1 dòng audit "X → gộp vào Y" (không ghi trùng).
- Tìm kiếm Quản lý PO: cắt phần sau "·" (dán nhãn cảnh báo); PO NCC chỉ có ở Tracking → info 🔎 + `ncc_orphan_box(po)`.
- `render_focus_bar`: chỉ báo "xong" khi việc từng có trong hàng đợi (`_in_q`).
- Ô Khách hàng PO giữ khách ngoài danh mục.
- ETA: chuẩn app = dd/mm/yyyy (upsert_tracking, parse_date đọc cả 2); seed TEST-S đã đổi theo. Dòng TEST-S cũ dạng ISO hết khi nạp lại seed.
- Test thật staging: BACKUP\CHAY_TEST_STAGING.bat trên máy anh (tự dựng, chạy, dọn theo mốc id). Kết quả 07/11 21:49 VN: đạt 3/3, dọn sạch.
- Đã kiểm liên động: tests-erp + h_login_focus 3640 passed; cached_alerts theo table_versions (_bump).
- fix8: `reset_stale_selection(focus)` (gọi trong render_focus_bar) xoá FOCUS_RESET_KEYS khi việc (PO+loại) đổi → không còn hiện PO của việc trước. Khung 🏭 PO NCC khi đang làm việc Đặt NCC chỉ hiện đúng PO NCC đó; PO mồ côi → hướng dẫn, không mở danh sách mọi PO NCC. Robot: test-robot/sc_fix8.py (lỗi tái hiện trên code cũ, hết trên code mới).
- fix9 (07/11): popup Cập nhật tiến độ: hạn + số ngày trễ, 2 trường hợp cụ thể, nút đúng hành động theo loại việc (NCC nhận hàng / giao khách / thu tiền), Hạn mới gợi ý +7 ngày. Robot sc_fix9.py.
