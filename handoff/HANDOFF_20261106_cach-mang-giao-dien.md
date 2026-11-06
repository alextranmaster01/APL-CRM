# HANDOFF 06/11/2026 – Cách mạng giao diện & trải nghiệm (Streamlit, branch claude/cach-mang-giao-dien)
**Mục tiêu (anh Alex):** 7 điểm: 1 click = 1 hồ sơ; hàng đợi theo vai trò; trạng thái tổng chuẩn hoá; tìm toàn cục; hướng tách kiến trúc; báo cáo điều hành 5 chỉ số; thao tác nhanh điện thoại. GIỮ NGUYÊN THUẬT TOÁN.
**Quyết định anh Alex 06/11:** chỉ làm Streamlit, KHÔNG sửa web (phần web đã huỷ, không đẩy).

## Đã làm (streamlit_app.py, khối "CÁCH MẠNG GIAO DIỆN" trước `render_po_profile`)
- `PO_STAGES` 9 bước: Nháp → Đã xác nhận → Đang đặt NCC → Đang về → Đã về kho → Đã giao → Đã xuất HĐ → Đã thu tiền → Đóng.
  `po_master(g, steps)` TÍNH từ `po_timeline` + nhóm `cached_po_groups()` (không thêm cột DB). Trả (stage, idx, sub-status, việc tiếp theo+trang).
  Sub-status: trễ giao, hạn giao ≤7 ngày, QC treo / QC lỗi, thiếu biên bản, thiếu file HĐ, cần đối chiếu giao, trả NCC quá hạn + `g["alerts"]` cũ.
  `po_master_of(g)` = bản tự đọc outcomes/docs/trả NCC.
- `po_dossier(g, key)`: số PO, khách, giá trị (see_price), nút ➡️ việc tiếp theo (key `<key>_go`, chuyển trang qua `_pending_nav`), thanh 9 bước + chip, bảng item, expander "Chi tiết từng bước" (8 bước cũ) + "Lịch sử gần đây" (crm_audit có số PO, 8 dòng).
  `render_po_profile` giữ selectbox `today_po_pick`, thân thay bằng `po_dossier(..., "today_po")` (nút vẫn key `today_po_go`).
- Hộp thoại `po_dialog(q)` (st.dialog large) mở từ mọi nơi qua `po_open(q)` → `_po_open`; gọi ngay sau thanh đầu trang.
- Tìm toàn cục: ô `gsearch` trên thanh đầu trang (Enter, `_gsearch_go`). `global_search`: khớp đúng số PO → số HĐ (crm_payments.invoice_no) → PO NCC (db_supplier_orders.po_number → customer_po) → chứa trong số PO/khách/mã/tên hàng. Sales chỉ khách của mình. Nhiều kết quả → bảng bấm 1 dòng.
- Việc hôm nay = hàng đợi: radio `today_queue` (Sales / Mua hàng / Giao nhận / Kế toán / Tất cả; mặc định Sales→Sales, Kế toán→Kế toán, còn lại Tất cả). `WORK_QUEUES` lọc nhóm của `render_alerts` + follow BG + trả NCC. Nhóm mới `queue_extra`: PO cần chốt (chưa PO NCC, ≤90 ngày), QC treo, Đã giao thiếu chứng từ (`work_list`: bấm 1 dòng = mở hồ sơ).
  `render_alerts`: bảng cảnh báo bấm 1 dòng = mở hồ sơ (key `<prefix>_al_<nhóm>`). Ô metric giữ nguyên 6/7 (test đếm metric).
- 📱 Giao nhanh (hàng đợi Giao nhận): 1 nút to / PO khách hàng đã về hoặc quá hạn (key `qd_<id>`) → mở form Cập nhật tiến độ sẵn có (đã có upload ảnh bằng chứng, RPC crm_update_progress).
- Dashboard: `render_exec_panel()` đầu trang (chỉ khi see_price) – 5 thẻ HTML (KHÔNG dùng st.metric): Tiền kẹt công nợ (đã xuất HĐ chưa thu, quá hạn), Phải trả NCC (pay_supplier), Đơn trễ (overdue+late_ncc+not_ordered), Margin tháng này (crm_shared_history.profit_vnd / doanh số PO), Rủi ro tuần (PO có chip đỏ, xếp theo giá trị) + bảng Top rủi ro bấm mở hồ sơ + expander margin theo tháng/khách.
  Lưu ý: Dashboard chạy trước chỗ định nghĩa `receivable_aging` (dòng ~12500) nên tính công nợ inline cùng luật.

## Kiểm conflict / nối
- Trạng thái hàng vẫn từ `cust_po_state`/`placing_level` (memory po-status-logic); không đổi logic lưu/ghi nào. Nút việc tiếp theo chỉ chuyển trang có quyền (`NAV_PAGES`).
- Test cần `PYTHONPATH=<repo>` vì `po_quote_identity.py` (V4 của anh) nằm ở gốc repo.
- st.segmented_control làm AppTest lỗi → dùng st.radio.

## Test
- Smoke riêng (fake backend): 5 hàng đợi, tìm PO1/ABC, hồ sơ + nút, Dashboard 5 thẻ, Giao nhanh → form tiến độ: 0 exception.
- Hồi quy: xem dòng KẾT QUẢ dưới.

## Còn dở
- Đợt 3: SQL view `v_po_status` (trạng thái tổng ở DB) để báo cáo/ứng dụng khác dùng chung; cache theo entity.
- Hướng kiến trúc (khuyến nghị): tách dần các hàm thuần (po_master, cust_po_state, công thức giá) sang module `core/*.py` không phụ thuộc st → test nhanh, dùng lại cho API sau.

## KẾT QUẢ 06/11 (sau lệnh "làm tiếp")
- Anh Alex: không động main, làm trên **staging**. Đã chuyển commit sang nền staging (branch `claude/cach-mang-giao-dien-staging`), giữ nguyên header/“Trung tâm công việc” V4; bỏ ô tìm trong header (V4 cố ý không có) → ô tìm đặt ngay dưới header (key `gsearch`). Hồ sơ PO có nút 🔗 mở "Hồ sơ PO thống nhất" (hub V4 ở Kho hàng, `_pending_unified_po`).
- CI staging chạy local: py_compile OK; 2 bước AppTest (startup, THEME-R1) OK; `pytest tests-erp`: 101 lỗi GIỐNG HỆT staging gốc (test_sti_reference_visual_100 khoá AST hàm so SHA cũ + test_v4_concept_fidelity CSS header) – lỗi có sẵn, đã báo coordinator.
- Smoke đăng nhập Giám đốc (fake backend): 5 hàng đợi, tìm, hồ sơ, Dashboard 5 thẻ, Giao nhanh → form tiến độ: 0 exception.
- Bộ tests-shared cũ (auto login) không chạy được trên staging (staging bỏ insecure_auto_login_role) – cần cập nhật harness: seed crm_users + set session auth_user.
