# HANDOFF 15/11 – Gộp ô tìm chung mọi tab + gọn chữ hướng dẫn (PR #261)

## Quyết định anh Alex
- 1 ô tìm chung cho mọi tab: icon 🔍 thanh đầu cạnh chuông, bấm mới bung, KHÔNG tooltip/dòng hướng dẫn.
- Gộp cả 3 nhóm: Xuất Excel, Làm mới (1 nút ↻ thanh đầu), lọc năm.
- Bỏ chữ thừa kiểu "STI CRM DASHBOARD".
- Chữ hướng dẫn: việc cần làm/cách làm LUÔN hiện 1 dòng; giải thích cố định → "ⓘ Giải thích" bấm mới mở; màn trống có "Bắt đầu bằng: …"; báo đã lưu = toast.
- Vị trí cố định mọi tab: tìm = 🔍 thanh đầu; ô "gõ: có thì mở, chưa có thì tạo" = hàng đầu dưới tiêu đề, căn trái, rộng 420 (OPEN_NEW_W).

## Đã làm (streamlit_app.py)
- `search_box(key)`: không vẽ ô nhập; nhận chữ từ 🔍 (`_gsearch_go` đổ vào mọi key tab đang mở đã đăng ký ở `_page_search_keys`), hiện chip `🔍 chữ ✕` (`search_clear`). Đổi thêm sang search_box: suppay_q, pt_q, qh_qno, q_sku, search_import_master, aud_q, erp_find_task (erp_control_center nhận `search=`).
- `render_gsearch` + `gsearch_hits` (chỉ đọc bảng cache): nhóm PO khách / PO NCC / Hóa đơn / Khách / Mã hàng / Serial; `_gs_pick` → po_open (hồ sơ PO) hoặc `GS_TARGET` (Quản lý PO / Kho / Giao nhận lọc sẵn). Sales chỉ thấy PO khách của mình (`_gs_groups`). Bỏ `PAGES_OWN_SEARCH`; đổi tab thì 🔍 trống.
- `refresh_all` (↻) thay nút làm mới Dashboard, Tracking, Tải lại tiến độ, Tải lại kiện hàng. "↺ Làm mới" Báo giá/Nhập PO → "🗑 Xoá bảng đang làm".
- `open_or_new(key, placeholder)`: prj_q (Dự án), repair_search (Giao nhận).
- `note(text, box=)`: 47 caption/info giải thích → `<details class=crm-note>`; `sec()` dòng phụ >40 ký tự → vào ⓘ. 19 `st.success("Đã …")` → `st.toast`. 8 màn trống thêm "Bắt đầu bằng".
- Nhãn Excel "⬇️ Xuất Excel…", sao lưu "⬇️ Tải sao lưu…". Năm ở Quản lý PO chỉ năm có PO.

## Kiểm chéo
- Không thêm lần gọi DB (đếm truy vấn trước/sau trong apptest). Giữ tick mới mở (#257), xổ xuống (#260), PO rename flow (2 caption cảnh báo giữ nguyên vì test tests/test_po_rename_ui_flow.py).
- e2e cũ dùng ô tìm riêng đổi sang `tests-audit/e2e_gfind.py` (gfind).

## Test
- tests-audit/e2e_o_tim_chung/apptest_o_tim_chung.py (13 tab, nhóm kết quả, ✕, ↻, đếm DB) ĐẠT.
- tests-audit/e2e_o_tim_chung/e2e_vi_tri_o_tim.py (Playwright, đo toạ độ 🔍/↻ 13 tab ±2px + ô có thì mở) ĐẠT, ảnh ghép audit/o_tim_chung_20261115/vi_tri_truoc_sau.png.
- e2e_xo_xuong 15/15, e2e_tick_moi_mo PASS, pytest tests tests-erp tests-audit 3993 pass.

## Còn / lưu ý
- Tab Chi phí: ô "Tìm số PO" trong bảng con khách (expense_po_q) giữ, là lọc trong mục xổ xuống.
- Muốn thêm ô "có thì mở, chưa có thì tạo" ở tab khác: dùng open_or_new, không tự đặt text_input.
- Hàm top-level mới → thêm tên vào tests-erp/test_sti_reference_visual_100.py.
