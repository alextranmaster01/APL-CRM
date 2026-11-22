# Handoff 21/11 – Sửa 13 test đỏ staging sau PR tăng tốc #376/#377

- Mục tiêu: staging 08e5173 đỏ 13 test (tests/test_po_rename_ui_flow.py 11, tests/test_global_search_wiring.py 2) – NameError fetch_rows.
- Nguyên nhân: #376 (Codex) thêm `fetch_rows(table, cols, filters)` (đọc theo cột/lọc) thay `fetch_all_rows` ở global_search, gsearch_hits, đổi số PO, PO NCC, Chi phí, BBGH. 2 file test chỉ nạp vài hàm bằng ast và giả lập `fetch_all_rows` → thiếu `fetch_rows`. App KHÔNG lỗi.
- Sửa: thêm giả lập `fetch_rows` vào 2 test; robot tests-audit/e2e_giao_dien_moi/serve.py thêm cột `invoice_no` vào crm_payments giả (DB giả kiểm cột theo dòng đầu). Giữ nguyên tăng tốc.
- Kiểm cột thật: staging + main đều có crm_payments.invoice_no/po_no, crm_tracking.ordered_at/ordered_by/order_type, db_supplier_orders/db_customer_orders đủ cột.
- Test: full CI local `pytest tests-erp tests tests-audit` 4256 pass. Robot người dùng (serve.py, audit_gd): ô tìm S-KH-AN / PO-KH-BINH-1 ra kết quả, PO NCC hiện; Quản lý PO › chọn PO › 🔢 Đổi số PO hiện form, 🏭 PO NCC hiện ①②③ – không lỗi. (Xem trước đổi số gọi RPC v8 – bản giả không có, không liên quan.)
- Main: #376/#377 chưa vào main → main không dính. Khi đưa perf lên main nhớ mang kèm sửa test này.
- Lưu ý: test mới nạp hàm bằng ast phải giả lập cả `fetch_rows` nếu hàm dùng nó.
