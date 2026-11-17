# HANDOFF 17/11 – 1 nút 🗑 Reset data dùng chung

**Mục tiêu (anh Alex 17/11, mục 4):** thay nút Reset riêng từng tab bằng 1 nút chung. Chọn tab + mật khẩu của mình; "Reset all" xoá sạch mọi tab, đòi MẬT KHẨU TỐI THƯỢNG riêng.

## Đã làm
- `crm_recovery.py`: `TAB_SCOPES`; `plan_delete(scope='multi', identity={'scopes':[...]})` gom nhiều tab vào 1 bản chụp (logic PO/master cũ giữ nguyên, tab lẻ vẫn chạy như cũ).
- `crm_recovery_ui.py`: tách `_plan_delete_flow` (dùng chung với `render_box`), thêm `render_reset_center`. Báo "đã xoá/khôi phục" qua `_quick_delete_msg` (trước đây mất do rerun).
- `streamlit_app.py`: `RESET_TABS`, `verify_master_password` (Secrets `reset_all_password`, so bằng hmac), `reset_center(_nav)`. Nút hiện ở **cuối menu trái › Quản trị dữ liệu › 🗑 Reset data** trên MỌI tab (Giám đốc/Admin). Bỏ `_recovery_scopes` và nút "Reset toàn bộ Master data" riêng ở sidebar (đã nằm trong nút chung, chọn "Master data").
- Giữ: nút reset con trong Master data (SKU, giá cũ, MISA, template, import), 🗑 Xoá PO bằng tick.

## Phạm vi xoá
- Chọn tab: Kho hàng, Báo giá, Quản lý PO, Tracking, Hóa đơn & Chứng từ, Dự án, Giao nhận & sửa chữa, Master data (ROOTS trong crm_recovery.py + liên đới EDGES).
- Reset all: 7 tab nghiệp vụ; Master data chỉ khi tick "Xoá cả Master data" (mặc định giữ).
- KHÔNG BAO GIỜ xoá: crm_users, phân quyền, crm_settings, crm_sessions, crm_data_backups, nhật ký audit.
- CHƯA nằm trong phạm vi (RPC `crm_recover_data` chỉ cho phép danh sách bảng cố định): Chi phí (crm_company_expenses, crm_cost_adjustments, crm_cost_recognition), crm_fx_ledger, crm_receipts, crm_returns, crm_stock_moves/counts, crm_issues, crm_customs_names, crm_quote_approvals. Muốn thêm → sửa `allowed` trong sql/recoverable_delete.sql + ROOTS, chạy SQL main/staging.

## Anh cần làm
Streamlit Cloud › Settings › Secrets thêm 1 dòng ở ĐẦU file (trước mọi [mục]):
`reset_all_password = "mật-khẩu-tối-thượng-của-anh"`
Chưa thêm thì Reset all bị khoá và báo thiếu key.

## Test
- tests/test_reset_center.py (8 test planner multi).
- tests-audit/e2e_reset_data/e2e_reset_data.py (Playwright, DB giả serve e2e_xoa_po_tick, secrets test có reset_all_password): 10/10 đạt – mặc định chọn tab đang mở, sai mk chưa xoá, xoá tab, khôi phục, Reset all đòi mk tối thượng (mk thường bị từ chối), giữ Master mặc định.
- Toàn bộ pytest CI: 4207 passed. RPC không đổi; chưa chạy xoá thật trên staging (máy anh không kết nối để lấy key staging).

## Điểm nối / conflict đã kiểm
Cùng planner + RPC + bản chụp với Reset tab (#211) và Xoá PO tick (#249); khôi phục ngay trong nút (mọi phạm vi + 'multi'). Theo QUY_TAC_BO_CUC: nút nguy hiểm ở `sb_danger_tools` cuối menu trái.

Backup: branch `backup/truoc-reset-data-chung-20261117` (main 7cdfbe4) + /mnt/project-files/backup/20261117_reset-data-chung/.
