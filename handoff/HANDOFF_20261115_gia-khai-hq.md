# HANDOFF 15/11 – Giá khai hải quan 95% + 2 mức lãi (thread "Sửa tab Hải quan")

## Mục tiêu (anh Alex)
Chọn/tìm PO → tự tính giá mua khai HQ = 95% giá mua PO. 2 mức lãi: lý thuyết (công thức thường) và theo HQ. Net Profit = theo giá mua khai HQ, áp mọi tab liên động cho khớp số.

## Đã làm
- `erp_customs_profit.py` (mới, hàm gốc, chỉ đọc): `HQ_RATE=0.95`, `gap`, `hq_item`, `with_hq(hist)` (profit_vnd = lãi HQ, profit_theory_vnd = lý thuyết; phần chênh cả PO cộng vào dòng có full_data), `po_view`, `render_po`.
- Tracking › Giao nhận: mục đầu "🧮 Giá khai hải quan & 2 mức lãi theo PO" (chỉ hiện khi có quyền see_cost + see_price): gõ số PO/khách → 4 KPI + bảng item (Giá mua PO, Giá mua khai HQ, Lãi lý thuyết, Lãi theo HQ).
- `erp_expenses.cost_report`: sau khi kiểm công thức (vẫn kiểm theo số gốc), Tiền mua NCC = giá khai HQ, Lãi PO = lãi HQ, thêm `Lãi lý thuyết` + `net_theory`. KPI "Net Profit (giá khai HQ)" kèm "Lý thuyết …"; bảng Cách tính có 2 dòng Net.
- `streamlit_app._hq_hist` bọc crm_shared_history ở: Quản lý PO (`_po_groups_compute`), lãi theo tháng/khách (`exec_summary`), KPI Lợi nhuận gộp (`render_kpi_cards`), Dashboard (db_hist), Trang chủ v4 (_v4_history).

## KHÔNG đổi (cố ý)
- `po_profit_actual` / Đối soát thực chi (erp_cost_match): là tiền thực trả NCC + tờ khai thật, không phải giá khai giả định.
- Thuế NK/VAT NK giữ nguyên số trong bảng chi phí PO (không tự giảm 5%). Nếu anh muốn thuế tính theo trị giá khai → sửa `hq_item` + cost_report.
- Sửa PO / báo giá vẫn hiện lãi lý thuyết (đó là công thức gốc). Bảng giá khai nhập khẩu (lô, Formula Bar) giữ nguyên.

## Test
- tests/test_customs_profit.py (95%, Hải quan = Chi phí = Dashboard cùng 1 số, NaN, AppTest panel). tests/test_expense_cost_report.py cập nhật theo HQ.
- `pytest tests-erp tests tests-audit`: 4003 PASS (test ancestor BACKUP_SHA bỏ qua vì clone shallow).
- Hiệu năng: không thêm lần gọi DB mới ngoài mục Hải quan khi mở (1 fetch_all_rows có cache).
- tests-erp/test_sti_reference_visual_100.py: thêm _hq_hist, _po_groups_compute, exec_summary, render_kpi_cards.

## Lần sau
- Đổi tỉ lệ: sửa `HQ_RATE` 1 chỗ. Muốn % riêng từng PO → cần cột lưu, chưa làm.

## Đợt 2 (15/11 18:45) – Bảng giá khai nhập khẩu
- Anh Alex: ấn PO → tự ra item; gõ % → giá khai tự hiện; xuất Excel gửi bộ phận.
- `erp_customs_valuation.quick_rows` + `render_quick`: chọn PO NCC (gõ được cả PO khách/tên khách), ô % (mặc định 95), bảng giá mua/giá khai RMB + VND, ⬇ Xuất Excel (`spreadsheet_bytes`, thêm cột Buying unit price + Declaration unit VND). Không ghi DB.
- Lô đã lưu (Formula Bar, duyệt, phiên bản) giữ nguyên, ẩn sau công tắc "Lô đã lưu".
- Test: tests/test_customs_quick.py (AppTest chọn PO, đổi % 95→80, đọc lại file Excel). Lỗi 404 anh gặp = Streamlit Cloud khởi động lại sau deploy, không phải lỗi code.

## Đợt 3 (15/11 19:30) – Lưu giá khai → Net Profit (end-to-end)
Luồng: Tracking › Bảng giá khai nhập khẩu → chọn PO → chỉnh % → **💾 Lưu giá khai** → Net Profit mọi tab dùng số đã lưu → **⬇ Xuất Excel** gửi khai HQ.
- Bỏ giá khai RMB. Bảng nội bộ: giá mua unit/total RMB, unit/total VND, giá khai HQ unit/total VND.
- Excel (`customs_sheet_bytes`): chỉ thông tin khai HQ (mô tả, part/model/brand, specs, xuất xứ, HS, SL, ĐVT, đơn giá + thành tiền khai VND, invoice, kiện, kg). Không có giá mua.
- `save_quick`: lô `HQ-<PO NCC>` (APPROVED, version tăng mỗi lần lưu), dòng ghi đè theo dòng PO NCC, `declaration_unit` = giá khai VND, `reference_unit` = giá mua VND, `formula` = `=BUY_VND*x%`; audit trước/sau ở crm_customs_valuation_audit. Không cần SQL mới (bảng có từ 20261108).
- `erp_customs_profit.saved_rates(lines)` = Σ khai / Σ mua VND theo PO khách; `with_hq(..., rates)`, `cost_report(..., hq_rates)`, `render_po(..., rates)`; streamlit `_hq_rates()` đọc qua fetch_all_rows (cache). PO chưa lưu: tạm tính 95% và ghi rõ "Chưa lưu".
- Test: tests/test_customs_quick.py (lưu 90% rồi 80% không nhân đôi, audit before, Net Chi phí = Dashboard = 80%, AppTest nút Lưu, Excel không có giá mua). 4007 PASS.
- Còn mở: thuế NK/VAT NK chưa tính lại theo trị giá khai; khi có tờ khai ECUS thật, lãi thực vẫn theo po_profit_actual.

## Đợt 4 (15/11 19:45) – Gộp 1 mục
Anh Alex: "giá khai HQ theo 2 mức lãi" và "điền giá khai" phải là 1. Bỏ mục riêng 🧮 2 mức lãi; mục duy nhất "🧮 Giá khai hải quan · chọn PO → % → 2 mức lãi → Lưu → Excel": chọn PO → nhập % → bảng giá + 4 thẻ lãi (Doanh thu, Giá mua khai HQ, Lãi lý thuyết, Lãi theo HQ) theo đúng % đang gõ (`_profit_preview`, chỉ người có quyền giá vốn+giá bán) → 💾 Lưu → ⬇ Excel. `render(..., show_profit)`. `erp_customs_profit.render_po` không còn gọi (giữ cho test).

## Đợt 5 (16/11) – Giá khai theo GIÁ BÁN (anh Alex chốt công thức)
Giá nhập khai = giá bán − (% profit + thuế NK%) = bán × (1 − p − t). p mặc định 5% (ô "% profit" sửa được), t = thuế NK / giá mua của item (bảng chi phí PO khách). Thuế NK theo khai = khai × t.
Lãi HQ = lãi lý thuyết + (giá mua + thuế NK theo PO) − (giá khai + thuế khai). `erp_customs_profit.declared/gap(item, rate)` (rate = 1 − p); cost_report thay Tiền mua NCC + Thuế NK bằng số theo khai.
Lưu: formula `=SALE*(1-p%-T)`; `saved_rates` đọc p. Bản lưu cũ (`=BUY_VND*…`) bỏ qua → tạm tính 5%, cần Lưu lại.
`quick_rows(..., hist)` lấy giá bán + thuế theo (khách, PO khách, mã hàng); thiếu bảng chi phí → không tính, cảnh báo, khoá Lưu.
Ví dụ test: bán 100tr, mua 80tr, thuế 8tr (10%), 5% profit → khai 85tr, thuế 8,5tr, lãi HQ = lý thuyết − 5,5tr.

## Đợt 7 (16/11 9:05) – CHỐT theo file Excel anh Alex
Giá khai = đơn giá PO (giá bán) × ((100 − %profit)% − thuế NK%). Ví dụ Excel: 333.000 × (95% − 3%) = 306.360. Quay lại công thức đợt 5 (PR #280), bỏ /(1+t) của PR #281 (revert). Test: tests/test_customs_profit.py::test_excel_example_333000_3pct.

## Đợt 8 (16/11 9:40) – % profit + thuế NK % sửa được
- Ô "% profit" (mặc định 5) + bảng nhỏ "✎ Thuế NK % từng dòng" (data_editor dữ liệu cố định theo base để Streamlit không xoá số sửa khi bảng giá tính lại; key `cv_quick_ed_<po>`).
- Mặc định thuế = thuế NK/giá mua (bảng chi phí PO) hoặc số đã lưu lần trước. Lưu formula `=SALE*(1-p%-t%)` từng dòng.
- `saved_rates` trả thêm key (khách, PO khách, mã hàng) -> t; `tax_for`; declared/gap/hq_item/po_view/cost_report/with_hq nhận t → Net Profit mọi tab theo thuế đã sửa.
- Test: tests/test_customs_quick.py::EditTax (550.000 × (95% − 3%), lưu, Chi phí = Dashboard).
