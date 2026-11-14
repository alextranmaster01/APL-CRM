# HANDOFF 14/11/2026 · Tối ưu lại layout (tab con, 1 ô tìm)

**Mục tiêu (anh Alex):** "Tab con cho mọi tab lớn"; Quản lý PO có 2 ô tìm, radio PO khách/PO NCC to, nhìn không ra gì → layout lại đơn giản; tự rà tab khác như người dùng thật.

## Đã làm (streamlit_app.py, base main 8a752aa sau PR 247)
- `subtabs(label, options, key, **kw)` (cạnh render_po_register): radio ngang bọc `st-key-subtab_<key>`, CSS vẽ thành thanh tab gọn (tab chọn màu xanh). Giữ st.radio nên AppTest `at.radio(key=...)` vẫn chạy.
  Áp cho: po_register_mode, today_queue (Việc của tôi), rep_kind (Báo cáo), dash_chart, wr_by (Dashboard), ph_src (Master data giá cũ).
- `PAGES_OWN_SEARCH`: trang có ô tìm riêng (Chi phí, Quản lý PO, Kho hàng, Dự án, Master data, Giao nhận & sửa chữa) thì ẨN ô tìm chung `gsearch` ở thanh đầu → mỗi màn 1 ô tìm. Tracking, Hóa đơn giữ ô tìm chung (ô tìm riêng chỉ ở 1 tab con).
- "⚠️ Reset tab này" (reset_box) dời từ đầu mọi trang xuống cuối menu trái (`sb_danger_tools`). render_po_delete tạm ở khối riêng `sb_danger_tools_po` – thread "Xoá PO bằng tick" sẽ thay bằng nút xoá cạnh PO đang chọn (đã thống nhất).
- Quản lý PO: tiêu đề 1 hàng (☰ Nhập PO mới · ↺ Làm mới). `render_po_register()` KHÔNG còn tham số: tự vẽ 1 hàng tab con + ô tìm `po_search_kw` + 1 popover "⏷ Lọc" gộp Khách/Năm/Tháng + Nguồn/Sale/Tình trạng/Việc (trước có 2 nút lọc). Bỏ chữ "Tất cả PO". `_po_kw_next`, `_po_filters_reset_next` xử lý trong hàm này. Multiselect lọc placeholder "Tất cả".
- Kho hàng: 4 công tắc (toàn bộ lịch sử/Vừa màn hình/Đủ cột/Xuống dòng) gom 1 hàng `inv_view_bar`; "Hồ sơ PO thống nhất" dời xuống cuối trang (chỉ lên đầu khi có `_pending_unified_po`/`_pending_hub_search_po`); thanh công cụ ratio [1,2], ô tìm 240px.
- Báo giá: bỏ khung "LỊCH SỬ & TRA CỨU BÁO GIÁ ▾" luôn hiện (trùng nút 🗂 trên thanh công cụ); mở bằng nút 🗂, đóng bằng "✕ Đóng".
- Xoá email cá nhân trong 1 comment (dòng 236).

## Kiểm chéo / conflict
- PR 247 (thread Hiển thị đủ chữ) đã sửa thanh đầu <1190px mất 🔔/👤 → không sửa erp_v4_style.py.
- erp_v4_home.py set po_search_kw/po_f_* trực tiếp: vẫn đúng key. test_h_login_focus (po_register_mode="PO NCC"), apptest_restore_quyen (radio Lưu trữ), staging_e2e_one_job (po_search_kw) đều PASS.

## Test
- pytest tests-audit/test_*.py: 604 pass. apptest_restore_quyen: PASS. staging_e2e_one_job (PYTHONPATH=.): 17/17.
- Playwright 1100px (anh zoom): Quản lý PO 8 bước + 13 tab 17 bước PASS (Hóa đơn có lỗi Drive TEST sẵn trên staging). Script: /tmp không giữ – mẫu ở test-robot/pw.

## Lưu ý lần sau
- Trang mới có ô tìm riêng → thêm vào PAGES_OWN_SEARCH. Radio chọn chế độ → dùng subtabs().
- Không lồng popover: công cụ nguy hiểm để ở sidebar.
