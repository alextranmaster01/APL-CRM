# HANDOFF 13/11/2026 – Xong việc tự ẩn (mọi tab) – đích MAIN

## Mục tiêu (anh Alex)
Quản lý PO: đổi số PO xong, về danh sách mà bảng chi tiết PO vừa mở (item, chi phí, nút Lưu PO) vẫn hiện bên dưới → rối, dễ hiểu nhầm. Xong việc thì tự ẩn hẳn, áp dụng mọi tab.

## Gốc lỗi
Sau khi đổi số, code cố ý GIỮ bảng PO (đổi `_po_edit_identity` sang số mới) + giữ form đổi số; hồ sơ PO (hub) còn tự mở lại PO mới.

## Đã làm (streamlit_app.py)
- `close_done(*keys)`: hàm chung "xong việc → bỏ lựa chọn/form" (xoá cả `<key>__query` của ô tìm).
- `po_close_done(customer, old, new)`: gọi trong `rename_customer_po` (1 đường cho cả 3 nút đổi số: Quản lý PO, Hồ sơ PO, Kho). Ẩn bảng PO (`reset_po_workspace`) nếu bảng đang mở đúng PO đó và CHƯA sửa; bỏ dòng chọn danh sách, form đổi số, panel, `_workflow_focus` của số cũ.
- Bảo vệ dữ liệu nhập dở: `po_editor_sig`/`po_editor_dirty` – mốc `_po_clean_sig` ghi khi mở PO đã lưu và sau khi XÁC NHẬN PO / Chỉ lưu doanh số thành công. Bảng khác mốc → GIỮ bảng, đổi sang số mới + cảnh báo "đang sửa dở chưa lưu".
- Thu tiền KH (`sel_pay_row`), Trả NCC (`suppay_choose_row`, `suppay_q`), Xuất HĐ theo lô (`inv_cus`, số HĐ, file): lưu xong xoá lựa chọn/ô đã nhập.
- Đã có sẵn, không đổi: Xoá PO (recovery_invalidate xoá session), Chốt giao (pf_ver), Lưu trữ PO (reset_po_workspace), việc theo focus bar.

## Test
- e2e trình duyệt thật (Playwright + server DB giả): `tests-audit/e2e_tu_an_sau_xong_viec/` (cách chạy trong docstring).
  - Ca A đổi số khi bảng chưa sửa: bảng PO 0, form 0, lỗi 0 (bản cũ main ccb2282: bảng PO còn 1 → tái hiện lỗi anh gửi).
  - Ca B bảng đang sửa dở: giữ "SUA DO", số mới, có cảnh báo.
  - Trả NCC: ghi xong form ẩn, không trượt đợt khác (bản cũ cũng không trượt – sửa chỉ để xoá ô tìm cũ).
- pytest tests-audit + tests-erp + tests: 4120 đạt, 11 skip. Sửa `tests/test_po_rename_ui_flow.py` (bỏ kỳ vọng cũ "giữ bảng số mới"), đăng ký hàm đổi ở `tests-erp/test_sti_reference_visual_100.py`.
- Không test được trên trình duyệt: Thu tiền/Xuất HĐ cần Google Drive (máy test không có OAuth) – cùng cơ chế close_done đã chạy ở 2 tab trên.

## Backup
/mnt/project-files/backup/main_ccb2282_truoc-tu-an-sau-xong-viec/streamlit_app.py

## Lưu ý lần sau
Thêm form/lựa chọn mới: khi lưu xong gọi `close_done(<key>...)`; PO thì thêm key vào `PO_DONE_KEYS`. Không cần SQL.
