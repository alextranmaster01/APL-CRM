# HANDOFF 15/11 – Tách chi phí 3 loại (thread "Sửa tab Chi phí ver1") – WIP, CHƯA MERGE
Nhánh: claude/chi-phi-3-loai (từ main c222387).
## Quyết định anh Alex
Chi phí cho: Đơn hàng (khách+PO, chia xuống item theo trị giá, trừ lãi PO) / Khách hàng (khách, không PO, trừ lãi khách) / Chung công ty (trừ Net Profit tháng).
Không thêm tab: bảng khách thêm cột "Chi phí riêng khách"; tick khách → 2 mục xổ xuống "📦 Chi phí PO" (tìm PO, gõ PO mới, tick PO ra item) + "👤 Chi phí khách hàng"; cuối tab "🏢 Chi phí chung công ty" + bảng Net Profit tháng.
## Đã làm (erp_expenses.py)
- Không đổi DB: loại suy từ customer/customer_po (`cost_level`), `check_level`, `split_additional`, `_extra_by`, `allocate_extra`, `TEMPLATE_COLS` (Excel thêm cột "Chi phí cho"; PO mới trong Excel chỉ nhận khi ghi Đơn hàng).
- `_cost_drill` viết lại + `_customer_panel`, `_po_items`, `_company_panel`; `_manual_entry(level, fixed_cus, prefix)` dùng chung cho tab Nhập + ô nhập nhanh trong từng mục.
- Lưu ở ô nhập nhanh làm Streamlit bỏ tick khách → giữ khách mở bằng `_exp_keep_cus` + nút ✖ Đóng.
- Net Profit tổng KHÔNG đổi (Σ 3 cấp = Chi bổ sung) → Dashboard khớp, không sửa Dashboard.
## Test
- tests/test_expense_levels.py (5 PASS); pytest tests tests-erp tests-audit: 3994 PASS.
- e2e tests-audit/e2e_chi_phi/e2e_chi_phi.py (đã thêm phần 3 loại): còn 3 FAIL – kịch bản chưa khớp (bảng PO thứ tự grid, bỏ tick khi đang giữ `_exp_keep_cus`, grid bảng tháng là nth khác). Chạy: bash restart server 8597 rồi chạy e2e (server RAM, phải khởi động lại mỗi lần).
## Còn dở
1. Sửa 3 FAIL e2e. 2. Chụp ảnh, PR, CI, merge. 3. Ghi memory.
