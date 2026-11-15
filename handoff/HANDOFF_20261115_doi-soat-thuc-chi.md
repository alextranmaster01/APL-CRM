# HANDOFF 15/11 – Đối soát chi phí thực tế hàng tháng (thực chi ↔ dự kiến)
Nhánh claude/doi-soat-thuc-chi (từ main 09c0458). Backup: /mnt/project-files/backup/main_09c0458_truoc-doi-soat-thuc-chi/

## Mục tiêu (anh Alex)
Biết mỗi tháng thực chi bao nhiêu, cho khoản gì, cho đơn nào; chi phí chỉ vào lãi khi khách trả tiền item đó; không tính trùng, không lệch thực tế; lệch thì chỉ ra đúng dòng và xử lý tại chỗ, không treo issue.

## Đã làm
- `erp_cost_match.py` (mới, hàm thuần): `cash_ledger` (trả NCC đã trả + tờ khai theo dòng/chia trị giá + sổ chi phí → mỗi đồng gắn khách/PO/NCC/PO NCC hoặc "Chưa gắn đơn", chia theo luật item_landed_cost, `split_int` chia đúng từng đồng), `source_totals` (kiểm Σ = bảng gốc), `collections` (phiếu thu + HĐ thu đủ), `po_items` (chi phí item = dự kiến + chênh thực + chi bổ sung PO, chia theo trị giá; thứ tự giao trước trả trước), `recognize` (luỹ kế ≤100%, tháng chốt giữ nguyên, tháng sau = luỹ kế − đã chốt), `compare_po`, `issues` (U chưa gắn đơn / V lệch dự kiến khi số thực đã chốt / N PO chưa có bảng chi phí / P sổ chi phí chờ đối soát; ngưỡng >1.000đ và >0,5%), `render` thẻ "💸 Thực chi & ghi nhận tháng".
- `streamlit_app.py`: `cost_match_data` (cached_query theo phiên bản 12 bảng → bấm không gọi DB), `_cost_match_compute`, `cost_match_ctx` (gắn đơn, chấp nhận chênh lệch, hạch toán, chốt/mở khoá tháng, mở Sửa PO), `cost_match_issues`; Việc của tôi thêm việc "Đối soát chi phí" (WORK_ACTIONS → Chi phí, thẻ Thực chi lên đầu, chọn sẵn việc); chuông khi việc treo >7 ngày; `report_data` "Đã thu" tính cả phiếu thu nhiều lần (conflict #1).
- `erp_expenses.render(match=...)`: thêm thẻ; sau xử lý ở lại đúng thẻ (`st.tabs(default=)`); help Net Profit = dự kiến theo PO.
- SQL `sql/20261115_doi_soat_thuc_chi.sql`: crm_cost_recognition + crm_cost_adjustments, trigger chặn xoá/sửa số (chỉ được voided + người + lý do). Chưa chạy: thẻ vẫn tính, chưa Chốt tháng/Chấp nhận được.

## Điểm nối / conflict đã kiểm
Trả NCC, tờ khai (dòng + phần còn lại chia trị giá như item_landed_cost), sổ chi phí (cost_level 3 cấp, INCLUDED không trừ lãi lần 2, PENDING thành việc), phiếu thu, Báo cáo quản trị, Việc của tôi, chuông. Net Profit tab Chi phí (theo ngày PO, dự kiến) giữ nguyên số – Dashboard không đổi. Danh sách: audit/doi_soat_thuc_chi_20261115/DIEM_NOI_CONFLICT.md.

## Test
- tests/test_cost_match.py 6 PASS; pytest tests tests-erp 3396 PASS; tests-audit test_i/test_a/test_h 64 PASS.
- E2E tests-audit/e2e_thuc_chi (serve.py cổng 8596, khởi động lại mỗi lần): 25/25 PASS. e2e_chi_phi + e2e_bang_cao PASS.
- Đo DB khi bấm (do_db.py, COUNT=file): mở Chi phí 1, thẻ Thực chi 0, rerun 0, Việc của tôi 0 – bằng main.
- Đăng ký hàm mới: test_sti_reference_visual_100 (DATA_CHANGES), report_data trong test_financial_immutability.

## Còn / lưu ý
- Anh chạy SQL trên main (CHAY_TREN_MAIN.md mục 10).
- Hoa hồng End user/Buyer chỉ so được khi ghi ở Sổ chi phí gắn PO (chưa có form riêng).
- Sổ chi phí gắn PO không tồn tại: hiện việc, xử lý = tạo PO hoặc nhập lại (chưa có nút sửa PO của khoản chi vì sổ chỉ ghi thêm).
