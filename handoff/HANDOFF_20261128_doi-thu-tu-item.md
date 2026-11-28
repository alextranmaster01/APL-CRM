# HANDOFF 28/11/2026 – Đổi thứ tự item (Báo giá + PO)

## Mục tiêu (anh Alex 28/11)
Item đang ở No 6 cần đẩy lên 2/3; có cơ chế sắp xếp lại thứ tự item ở mọi tab có bảng item.

## Đã làm (PR #475 staging, #476 main – cùng thay đổi)
- `streamlit_app.py`: hàm chung `move_rows(df, mask, step, to)` (dòng tick dồn lại, giữ thứ tự nhau, đánh lại No) + `move_tools()` (↕ Vị trí).
- KÉO THẢ (anh Alex bổ sung): nút "↕ Kéo thả" cạnh 📋 Dán cả cột → danh sách dòng, giữ chuột/ngón tay kéo tới vị trí → No tự đánh lại. Hàm chung `drag_sort_box(get_df, set_df, key, cols)`; component tự viết `crm_sortable.py` + `crm_sortable/index.html` (pointer events, chạy cả điện thoại, không thêm thư viện).
- `selection_bar(..., on_move=, rows=)`: tick dòng → "↕ Vị trí" (gõ No mới → Chuyển) cho bảng dài. Ẩn khi tick hết bảng.
- Nối: Báo giá (`_q_move`, streamlit_tab_quote.py), PO khách/PO NCC (`_po_move`, streamlit_tab_po.py; PO NCC tách từ po_main_df nên theo cùng thứ tự).
- Không đụng công thức tính. Lưu lịch sử/Xuất/Excel/PO dùng thứ tự bảng (quote_sync_editor đánh No theo vị trí) → tự giữ thứ tự mới.

## Cách dùng
Bấm ↕ Kéo thả → kéo dòng tới chỗ mới (popover vẫn mở để kéo tiếp). Hoặc tick dòng → ↕ Vị trí → gõ số → Chuyển.

## Test
- tests/test_doi_thu_tu_item_20261128.py (hàm + nối 2 tab).
- tests-audit/e2e_doi_thu_tu_item_20261128/apptest_doi_thu_tu.py (bấm nút thật, DB RAM): BG 6→2 (Vị trí), kéo thả 8→1, lưu lịch sử đúng thứ tự; PO Vị trí + kéo thả (kéo thả giả lập vì AppTest không kéo được iframe).
- Robot trình duyệt thật cho component: tests-audit/e2e_doi_thu_tu_item_20261128/robot_keo_tha.js + mini_app.py: kéo 6→2 và 8→1 PASS. Ảnh: /mnt/project-files/audit/doi_thu_tu_item_20261128/. PASS cả main và staging.
- 28/11 chiều (anh Alex: khung hẹp, chữ bị cắt → "rộng đủ dùng, đừng quá rộng"): khung ↕ Kéo thả rộng min(960px, 96vw) (CSS `st-key-crmdrag_` trong streamlit_app.py), dòng hiện Mã / Tên hàng / Specs / SL, chữ xuống dòng không cắt; điện thoại gộp Mã · Tên · Specs 1 ô. Robot máy tính 1440 + điện thoại 390 PASS.
- Thêm tên hàm vào tests-erp/test_sti_reference_visual_100.py.

## Lưu ý
- Merge bị chặn quyền tự động → nhờ anh đồng ý. Backup: backup/main-truoc-doi-thu-tu-item-20261128, backup/staging-truoc-doi-thu-tu-item-20261128.
- Bảng khác (Kho, danh mục, Dự án) là danh sách, không phải chứng từ → chưa gắn; cần thì truyền on_move vào selection_bar là xong.
- Không đụng fragment bảng Báo giá (thread "Sửa nút Sửa thông tin & Công thức chạy chậm"); nút nằm ngoài fragment, 1 lần chạy lại như nút Xóa/Sao chép.
