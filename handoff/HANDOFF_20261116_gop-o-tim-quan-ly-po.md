# HANDOFF 16/11 – Gộp ô tìm Quản lý PO (tab Đã xoá + thao tác PO)

## Yêu cầu anh Alex
"Phần quản lý PO quá rối, chỉ cần 1 ô search, sau đó thêm các chức năng đi kèm sau khi search." Tab 🗑 Đã xoá có 3 ô tìm (Tìm khách hàng quản lý PO / Tìm PO để sửa-lưu trữ / Tìm PO đã lưu trữ) + ô mật khẩu + nhiều dòng chữ.

## Đã làm
- `render_po_manager(keyword, customer, year, month)` (streamlit_app.py) viết lại: KHÔNG ô tìm riêng; lọc bằng 🔍 chung (`po_search_kw`) + ⏷ Lọc (Khách/Năm/Tháng). 1 bảng PO đã xoá (`deleted_po_rows`: bản chụp xoá PO trong crm_data_backups scope customer_po/supplier_po + lưu trữ cũ crm_po_archive). Tick 1 PO (pick_view, chỉ còn dòng đó, Esc bỏ chọn) → ô mật khẩu + ↩ Khôi phục PO (Giám đốc/Admin). Bỏ "Mở PO để sửa" (trùng ✏️ Sửa PO khách) và ô chọn bản chụp.
- `crm_recovery_ui.list_backups_raw`: select thêm `identity:plan->identity` (chỉ khoá JSON nhỏ, không kéo cả plan) để biết số PO/khách của bản chụp. Câu báo xoá: "khôi phục ở Quản lý PO › 🗑 Đã xoá".
- Học 1 biết 10 – `render_po_workflow_actions` (PO khách / PO NCC / Hoàn tất): chưa tick PO → không hiện thao tác nào; tick rồi → 1 hàng nút: ✏️ Sửa PO khách · 🔗 Hồ sơ PO liên quan · 🚚 Xem giao hàng · 🏭 PO NCC · 🔢 Đổi số PO. Bỏ ô "Tìm PO nhà cung cấp" (dùng đúng PO NCC của PO đang chọn; nhiều PO NCC thì radio chọn) và ô "Tìm PO khách cần cập nhật" (dùng `_po_ctx_pair`). Bỏ nút "🗂 Lưu trữ/khôi phục PO" + expander "⋯ Công cụ hồ sơ PO" (mở lại đúng 3 ô tìm cũ).
- docs/HUONG_DAN_SU_DUNG.md: Đổi số PO / khôi phục PO theo nút mới.

## Kiểm chéo
- Không thêm lần gọi DB: danh sách bản chụp qua `_list_backups` (cached_query, bump khi recovery_invalidate); crm_po_archive qua fetch_all_rows cache.
- Giữ: xoá = tick → 🗑 Xoá PO → mật khẩu (#257/#262), quyền khôi phục chỉ danger (apptest_restore_quyen), luồng đổi số PO (tests/test_po_rename_ui_flow.py – đổi mốc END), việc "Đặt NCC" từ Việc của tôi vẫn mở 🏭 đúng PO NCC (_po_focus_panel).

## Test
- tests-audit/e2e_xoa_po_tick/e2e_xoa_po.py (Playwright, server serve.py cổng 8598): 15/15 ĐẠT – xoá AN-1 → Đã xoá không ô tìm riêng, chưa tick không có Khôi phục, tick → mật khẩu → khôi phục → AN-1 về lại.
- tests-audit/apptest_restore_quyen.py: PASS hết (Sales/KT không thấy khôi phục; GĐ thấy sau khi tick).
- _ramdb hiểu cú pháp PostgREST `alias:col->key`; e2e_gfind.py đổi placeholder ô 🔍 mới ("PO, khách").
- pytest tests tests-erp tests-audit: xem PR.

## Lưu ý
- Bản chụp do "Reset tab" (scope khác) không hiện ở Đã xoá – khôi phục ở popover Reset của tab đó như cũ.
- Hàm top-level mới `deleted_po_rows` đã thêm vào tests-erp/test_sti_reference_visual_100.py.
