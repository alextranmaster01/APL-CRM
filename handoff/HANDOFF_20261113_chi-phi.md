# HANDOFF 13/11/2026 — Tab Chi phí gọn + Net Profit (PR #219 → staging)

## Mục tiêu (anh Alex 13/11)
Tab Chi phí đơn giản 1 màn; lọc khách ẩn/hiện, bấm ra danh sách khách; bỏ ô tìm PO/NCC/mã ở tab này;
Tiền mua NCC + GAP + End user + Buyer + Quản lý là chi phí chuẩn lấy từ từng PO, cộng chi phát sinh → Tổng chi phí phải trả → Net Profit.

## Đã làm (branch feature/chi-phi-gon-net-profit-20261113, tách từ main 1082239)
- `erp_expenses.py`: `cost_report(hist, expenses, customers, year)` (PO_PARTS, STANDARD, `_items`, `_money`); `render()` mới: Năm + toggle "Lọc khách hàng" → multiselect; 3 metric (Doanh thu / Tổng chi phí phải trả / Net Profit); bảng "Cách tính"; thẻ Theo PO · Khoản phát sinh · Nhập chi phí. `_entry_panel`, `_saved_panel` (bill/lịch sử/phân loại/đối soát gom vào 1 expander). `profit_adjustment` dùng `_items`.
- `streamlit_app.py`: trang Chi phí truyền `hist=crm_shared_history` + `can_profit=see_cost&see_price`; ẩn ô `gsearch` khi `_nav == "Chi phí"`.
- Test: `tests/test_expense_cost_report.py`, `tests-audit/apptest_chi_phi_rev2.py` (REAL_HIST=1 đọc staging).

## Công thức / chống trừ trùng
Các khoản PO (mua NCC, GAP, EU, Buyer, QL, thuế, VAT, cước tạm tính, payback) ĐÃ nằm trong `profit_vnd` (quote_calculate). Net = Doanh thu − Tổng chi phí = Σ lãi PO − Chi bổ sung ± (cước thực − tạm tính) = đúng KPI Dashboard. "Đã trong giá vốn PO" và "Chờ đối soát" không trừ; chờ đối soát → Net chưa chốt. PO thiếu cột/thiếu bảng chi phí/lãi lưu lệch → "Chưa đủ", không cộng 0.

## Kiểm chéo
- Dashboard (profit_total + profit_adjustment): cùng công thức, staging 56 PO lệch 0 VND; main thật 5 PO đủ cột, công thức khớp 0.
- Báo cáo quản trị `po_profit_actual`/`item_landed_cost`: không đổi (vẫn dùng actual_shipping/allocate_shipping).
- Quyền: Kế toán chỉ thấy sổ chi phí (đúng PERMS see_cost).
- tests-erp: 102 lỗi có sẵn trên main đã SỬA trong commit riêng (coordinator yêu cầu), không skip/nới test:
  - test_sti_reference_visual_100: chỉ cho phép đúng trang đã duyệt "Chi phí" (APPROVED_NEW_PAGES) khác mốc; đăng ký các hàm main đổi ở #211–#218 vào danh sách sửa có chủ đích.
  - test ancestor BACKUP_SHA: không sửa; fail chỉ do clone shallow, fetch đủ lịch sử thì PASS.
  - test_erp_workflow: #211 bỏ reset hàng loạt chỉ-staging → kiểm chốt chặn hiện tại (environment staging phải trỏ đúng Supabase staging, không còn enable_legacy_bulk_reset).
  - Kết quả: tests/ + tests-erp/ 3648 PASS, 0 FAIL.

## Còn dở / lưu ý
- PR #219 vào staging kéo theo 14 commit main (staging chưa có #214); GitHub báo mergeable, cần anh bấm Merge (tự merge bị chặn quyền).
- Net Profit ở tab này theo chi phí PO dự kiến + sổ Chi phí (giống Dashboard); chênh giá mua/tờ khai thực tế xem ở Báo cáo quản trị "Lãi thực".
- Không test được trình duyệt staging bằng phiên đăng nhập (tạo phiên test bị chặn quyền); đã test app thật bằng AppTest + dữ liệu staging chỉ đọc.

## Cập nhật 13/11 (sau merge #219 vào staging)
- Anh Alex duyệt lên main: PR #220 (chỉ 3 commit #219 trên main 1082239, không kéo đổi số PO/V7). DB main đã đủ bảng + 3 RPC sổ chi phí, không cần SQL. Backup: branch backup/main-1082239-truoc-chi-phi-20261113. Tự merge bị chặn quyền → chờ anh bấm.
- Staging 396c67e: app thật 13/13 PASS. 100 lỗi test tham chiếu trên staging do 2 hàm đổi số PO chưa đăng ký → PR #221 vào staging (3663 PASS).
