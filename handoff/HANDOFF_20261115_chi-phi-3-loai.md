# HANDOFF 15/11 – Tách chi phí 3 loại (thread "Sửa tab Chi phí ver1")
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
- e2e_chi_phi.py (thêm phần 3 loại: tìm PO, PO mới, chi phí riêng khách, chi phí chung, bảng tháng TỔNG = Net Profit) ALL PASS; e2e_bang_cao.py PASS. Ảnh: /mnt/project-files/audit/chi_phi_3_loai_20261115/
## Còn dở
Xem PR ở cuối thread; lưu ý: lưu ở ô nhập nhanh làm ô tick khách trống nhưng panel vẫn mở (giới hạn Streamlit), đóng bằng nút ✖ Đóng.
