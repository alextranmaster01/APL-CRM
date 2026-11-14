# HANDOFF 14/11/2026 — Sửa tab Chi phí (3 lỗi anh Alex)

## Mục tiêu (anh Alex 14/11)
1. Nhập chi phí bằng tay / import Excel cho TỪNG KHÁCH, TỪNG KHOẢN được và đúng.
2. Bảng chi tiết chi phí từng khách ẩn/hiện được.
3. Mọi số tiền nhìn rõ tỉ/triệu/nghìn — ÁP DỤNG MỌI TAB.

## Nguyên nhân
- Nhập: lưới data_editor mẫu luôn có 1 dòng trống → "Dòng 1: Thiếu nội dung", nút Lưu bị ẩn; dòng thêm mới (None) lỗi số/ngày; khách/PO gõ tay; Excel lỗi dừng ở dòng đầu, không nhận "1.500.000", ngày dd/mm/yyyy. DB main: crm_company_expenses chưa từng nhận 1 dòng (log chỉ có snapshot).
- Chi tiết: bảng chi tiết sổ hiện 1 khối luôn mở; thẻ Theo PO bị `_wrap_rows` chèn thẻ "CHI PHÍ 1 khoản" thừa.
- Tiền: bảng hiện số liền (5815000); ô nhập số Streamlit không có dấu phân cách; KPI dạng "6 tr".

## Đã làm (PR xem dưới)
- `erp_expenses.py`: hàm mới `parse_money`, `parse_day`, `default_scope`, `money`, `money_short`, `prepare`, `_cus_pos`, `_by_customer`, `_save_batch`, `_manual_entry`, `_excel_entry`, `_template`; `render` thêm `customers`, `pos`; thẻ "Khoản phát sinh" → "Theo khách hàng".
  - Nhập tay: Ngày · Khách (Master data + PO + sổ) · PO khách (lọc theo khách) · Khoản chi · Nội dung · SL · Đơn giá · Hạch toán (mặc định Chi bổ sung; Vận chuyển gắn PO = Chờ đối soát) · bill → 💾 Lưu, form tự trống, báo "Đã lưu: …".
  - Excel: mẫu có sheet Danh mục + PO theo khách; khớp tên không phân biệt hoa thường; báo HẾT dòng lỗi (số dòng Excel); nút "Lưu N khoản · tổng"; file trùng bị chặn (batch_key).
  - Theo PO / Theo khách hàng: bảng tổng theo khách + mỗi khách 1 mục thu gọn, toggle "Mở chi tiết tất cả khách".
- `streamlit_app.py`: `money_column_format` (trong `_wrap_rows`) → mọi st.dataframe/data_editor cột tiền dạng số hiện 1,234,567 (ngoại tệ 2 số lẻ; bỏ qua %, SL, tỷ giá, ngày); `_money_input` bọc number_input mọi tab: hiện "= 1,250,000 VND · 1 triệu 250 nghìn"; `fmt_short`/KPI điều hành/`erp_v4_home._fmt` = `money_short` (1 tỉ 250 triệu); trang Chi phí bỏ thẻ CHI PHÍ thừa; truyền customers (crm_customers.short_name) + pos (db_customer_orders).
- Không đổi công thức Net Profit / cost_report (khớp Dashboard như #219/#222).

## Kiểm chéo
- `cost_report`, `profit_adjustment`, `normalize`, ràng buộc DB (scope_rule) giữ nguyên; lưu vẫn qua `validate_actual_shipping` + `db_insert`.
- `_wrap_rows` dùng ở mọi bảng: e2e Sửa PO (sửa End user 77,777, % cả PO, Lưu chi phí) vẫn PASS; 10 tab mở không lỗi.
- test_sti_reference_visual_100: đăng ký money_column_format, money_words, _money_input, fmt_short, render_exec_panel.

## Test
- `tests/test_expense_entry.py` (5), tests/ + tests-erp/ 3383 PASS.
- `tests-audit/apptest_chi_phi_rev2.py` 16/16 PASS.
- `tests-audit/e2e_chi_phi/` (serve.py = 5 PO THẬT của main + khoản mẫu): e2e_chi_phi.py 17/17 PASS (nhập tay → Net giảm đúng; Excel lỗi dòng + lưu; ẩn/hiện chi tiết).
- e2e_sua_po_chi_phi (sửa placeholder ô tìm sau #248) PASS.
- Ảnh trước/sau: project files audit/chi_phi_20261114/.

## Lưu ý
- Backup: project files backup/main_16bd187_truoc-sua-tab-chi-phi/.
- Cột tiền chỉ tự định dạng khi dữ liệu là SỐ; bảng nào đã đổi sang chữ thì giữ nguyên.

## Bổ sung 14/11 (coordinator): Dashboard đọc sổ chi phí 1 lần
- `streamlit_app.company_expenses()`: đọc `crm_company_expense_snapshot` 1 lần/lần chạy (_RUN_CACHE, xoá mỗi lần chạy + sau khi ghi) → không bao giờ cũ.
- Dùng ở `render_kpi_cards`, Dashboard (t1), `report_data` (Báo cáo quản trị trên Dashboard). Đo AppTest: Dashboard 2 → 1 lần gọi.
- `_cost_snapshot` giữ đọc thẳng (hàm tài chính có khoá, không thuộc Dashboard). `report_data`: cập nhật hash duyệt trong tests-erp/test_financial_immutability.py.
## Đợt 2 (anh Alex 14/11 tối, đã duyệt ảnh concept)
- Thẻ "Chi phí theo khách hàng" (`_cost_drill`): công tắc ẩn/hiện bảng; bảng 1 dòng/khách (Trị giá PO, Tổng chi phí, Lãi, Tiền mua NCC, End user, Buyer, Quản lý, GAP, Thuế NK, VAT NK, Vận chuyển, Chi phát sinh) → TICK khách hiện bảng PO của khách → TICK PO hiện item (`ITEM_COLS`). Bỏ tick = ẩn hết bảng con (xoá `expense_po_tbl_*`). Không còn danh sách dài.
- "Sổ chi phí phát sinh" (`_ledger_by_customer`): bảng tổng theo khách → tick khách xem từng khoản.
- `cost_report` thêm `_items` vào po_rows (không đổi số).
- RULE anh Alex (mọi tab): bảng chọn dòng: tick → hiện chi tiết; bỏ tick → ẩn mọi bảng liên quan. Đã rà các bảng ROW_PICK: Quản lý PO (choose_po → None), Tracking (_tracking_pending_grid_po="" xoá sel_po_act), Lịch sử báo giá (bỏ chọn làm trống), Việc của tôi/hàng đợi (chỉ điều hướng), Trả NCC (giữ tự mở khi lọc còn 1 đợt / từ việc – rule 07/11).
- e2e tests-audit/e2e_chi_phi/e2e_chi_phi.py 21 bước PASS.

## Đợt 3 (15/11): chưa tick thì không mở
Anh Alex: mọi item không động vào thì không mở; tick mới mở, xong tự ẩn.
- Trả NCC (`render_supplier_payments`): bỏ tự mở form khi tìm ra 1 đợt và khi chỉ còn 1 đợt. Đi từ Việc cần làm (anh đã bấm) vẫn mở đúng đợt.
- Quản lý PO (`render_po_register`): gõ đúng số PO chỉ lọc, tick dòng mới mở công cụ PO.
- Danh sách cảnh báo thu gọn mặc định: đợt trả NCC quá hạn (`render_today`), báo giá chờ duyệt (`render_quote_approvals`), giao gấp (`render_urgent_wait`).
- Giữ nguyên: QC tự mở sau khi bấm Nhận hàng (bước tiếp của thao tác anh vừa làm), focus từ Việc cần làm.
- Test: tests-audit/e2e_tu_an_sau_xong_viec/e2e_tick_moi_mo.py (7/7 PASS), e2e_quan_ly_po.py cập nhật bước tick; SP01 đổi theo rule mới.

## Đợt 4 (15/11): module phụ tự nạp bản mới sau deploy
Lỗi: merge #256 xong, app main vẫn hiện tab Chi phí bản #252. Streamlit Cloud không nạp lại `erp_expenses.py`, phải Reboot app mới thấy.
- `reload_changed_modules()` (đầu streamlit_app.py, trước mọi import erp_*): stat file các module cùng thư mục app. Có file đổi thì bỏ HẾT module cục bộ khỏi sys.modules, để import nạp bản mới đồng bộ. Mốc lưu trong `_module_stamps` (cache_resource).
- Chi phí: 0,06 ms mỗi lần chạy, 0 lần gọi DB.
- Test: tests/test_module_reload.py; e2e tests-audit/e2e_tu_nap_module/e2e_deploy_moi.py (server chạy `--server.fileWatcherType none` giả lập Cloud). Main cũ: FAIL (vẫn bản cũ). Bản sửa: PASS.
