# HANDOFF 14/11/2026 – Sửa PO khách: thấy & sửa End user, Buyer… (đích MAIN)

## Mục tiêu (anh Alex)
Quản lý PO › ✏️ Sửa PO khách: mở lên không thấy các số End user, Buyer… nên không sửa được.

## Gốc lỗi
`_wrap_rows` (bọc mọi st.data_editor/dataframe) GIẤU các cột chi phí (End user, Buyer, Thuế NK, VAT, Vận chuyển, Quản lý, Payback, GAP)
khỏi lưới và dồn vào thẻ "CHI PHÍ" thu gọn → expander "8 khoản chi phí" → popover "Chi phí từng dòng". Bảng sửa PO cũng bị giấu.
Dữ liệu không mất (DB main kiểm chỉ đọc: full_data PO đã lưu có đủ End user/Buyer).

## Đã làm (streamlit_app.py, `_wrap_rows`)
- Bảng gọi với `_crm_edit_costs=True` (chỉ bảng sửa PO) → cột chi phí HIỆN NGAY trong lưới, sửa trực tiếp (đồng bộ cũ: cột sửa tay vào `_manual`, lãi/TOTAL tính lại).
- Thẻ CHI PHÍ (tổng + Tài chính) vẫn giữ, popover từng dòng chỉ xem (tránh 2 chỗ sửa).
- Bảng khác (Báo giá, Kho, Hồ sơ…) không đổi.

## Kiểm chéo
- `_crm_edit_costs` chỉ dùng ở bảng PO (grep). `cost_overview_data`/`render_cost_overview` không đổi (hash test_financial_immutability đạt).
- Lưu PO (XÁC NHẬN / Chỉ lưu doanh số / Đặt NCC) đọc `po_main_df` như cũ.

## Test
- e2e trình duyệt (Playwright + DB giả): `tests-audit/e2e_sua_po_chi_phi/` (cách chạy trong docstring). Bản mới: lưới có cột End User/Buyer/Quản lý (Tiền) đúng số đã lưu, gõ End user 77,777 → giữ, TOTAL cập nhật. Bản cũ main 1c3732c: không có cột (tái hiện lỗi).
- pytest tests-audit + tests-erp + tests: 4284 đạt, 11 skip; 1 lỗi `test_backup_reference_is_an_ancestor...` do clone nông (không liên quan).

## Backup
- `/mnt/project-files/backup/main_1c3732c_truoc-hien-chi-phi-sua-po/streamlit_app.py`, branch `backup/main-1c3732c-truoc-hien-chi-phi-sua-po`.

## Lưu ý
- Cột chi phí nằm sau GAP (thứ tự cũ của bảng PO), phải cuộn ngang. Nếu anh muốn đưa lên gần Item name thì đổi `cols_show`.
- % End user/Buyer từng dòng vẫn nằm trong `_hidden_cfg` (theo báo giá nguồn); sửa số tiền là ghi đè tay.
