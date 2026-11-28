# HANDOFF 28/11 – Chi phí: lý do "Mua bù hàng thiếu/mất" gắn PO
**Mục tiêu (anh Alex):** thêm lý do chi phí mua bù hàng thiếu/mất, chọn PO để cộng chi phí vào PO đó.
**Đã làm:** erp_expenses.py: `CATEGORIES` + `MUA_BU`; `scope_rule` chặn Mua bù không có khách+PO; `_manual_entry`: chọn Mua bù → tự chuyển "Chi phí cho = Đơn hàng", ô nhập nhanh Khách/Chung không hiện Mua bù, gợi ý bước tiếp. Hạch toán mặc định Chi bổ sung.
SQL `sql/20261128_mua_bu_hang_thieu.sql` (mở CHECK category + CHECK `crm_company_expense_mua_bu_po`). Staging ĐÃ CHẠY 28/11; main: chạy TRƯỚC khi merge #496.
PR #495 (staging) / #496 (main). Backup: backup/main-truoc-mua-bu-20261128, backup/staging-truoc-mua-bu-20261128.
**Điểm nối / conflict:** đi đúng đường chi phí Đơn hàng sẵn có (`_extra_by`→`allocate_extra`→`cost_report`) → giá vốn/lãi PO, Net Profit, Dashboard tự cập nhật, không nhập 2 lần. Xoá PO: crm_recovery EDGES xoá chi phí theo khách+PO (#491/#492), không cần sửa. Trả NCC/công nợ: mua bù là Chi bổ sung (đã chi), không tạo công nợ NCC → không double. Excel mẫu tự có lý do mới.
**Test:** tests/test_expense_mua_bu.py; tests-audit/e2e_mua_bu_20261128/run.py (AppTest nhập tay: chọn Mua bù → Đơn hàng → khách+PO → Lưu ghi đúng PO); 40 test chi phí PASS; CI validate-streamlit PASS cả 2 PR; staging DB: insert có PO OK, không PO bị CHECK chặn (rollback).
**Còn dở:** merge #495/#496 + SQL main (auto mode chặn merge → anh bấm).
