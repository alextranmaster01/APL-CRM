# HANDOFF 28/11/2026 – Đổi thứ tự item (Báo giá + PO)

## Mục tiêu (anh Alex 28/11)
Item đang ở No 6 cần đẩy lên 2/3; có cơ chế sắp xếp lại thứ tự item ở mọi tab có bảng item.

## Đã làm (PR staging + main, cùng 1 thay đổi)
- `streamlit_app.py`: hàm chung `move_rows(df, mask, step, to)` (dòng tick dồn lại, giữ thứ tự nhau, đánh lại No) + `move_tools()` (⬆ ⬇ ↕ Vị trí).
- `selection_bar(..., on_move=, rows=)`: tick dòng → thanh chọn có thêm ⬆ ⬇ ↕ Vị trí (gõ No mới → Chuyển). Ẩn khi tick hết bảng.
- Nối: Báo giá (`_q_move`, streamlit_tab_quote.py), PO khách/PO NCC (`_po_move`, streamlit_tab_po.py; PO NCC tách từ po_main_df nên theo cùng thứ tự).
- Không đụng công thức tính. Lưu lịch sử/Xuất/Excel/PO dùng thứ tự bảng (quote_sync_editor đánh No theo vị trí) → tự giữ thứ tự mới.

## Cách dùng
Tick dòng → ⬆/⬇ (1 bậc) hoặc ↕ Vị trí → gõ số → Chuyển. Dòng vẫn tick để bấm tiếp; Esc bỏ chọn.

## Test
- tests/test_doi_thu_tu_item_20261128.py (hàm + nối 2 tab).
- tests-audit/e2e_doi_thu_tu_item_20261128/apptest_doi_thu_tu.py (bấm nút thật, DB RAM): BG 6→2, ⬆, ⬇, lưu lịch sử đúng thứ tự; PO ⬆ và ↕ 1. PASS cả main và staging.
- Thêm tên hàm vào tests-erp/test_sti_reference_visual_100.py.

## Lưu ý
- Backup: backup/main-truoc-doi-thu-tu-item-20261128, backup/staging-truoc-doi-thu-tu-item-20261128.
- Bảng khác (Kho, danh mục, Dự án) là danh sách, không phải chứng từ → chưa gắn; cần thì truyền on_move vào selection_bar là xong.
- Không đụng fragment bảng Báo giá (thread "Sửa nút Sửa thông tin & Công thức chạy chậm"); nút nằm ngoài fragment, 1 lần chạy lại như nút Xóa/Sao chép.
