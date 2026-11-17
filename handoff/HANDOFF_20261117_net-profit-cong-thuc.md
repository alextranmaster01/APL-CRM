# HANDOFF 17/11 – Net Profit theo công thức anh Alex (thread "Tính Net Profit theo công thức mới")

## Mục tiêu (anh Alex)
Công thức profit thực tế, mọi biến sửa được, liên động tới kết quả cuối (1 hệ thống khép kín):
D = P(1−M)/(1+T) · Duty = D·T · VAT = (D+Duty)·V · VAT_Cost = VAT(1−R) · Customer_Cost = P·K
Total_Cost = C + Duty + VAT_Cost + Customer_Cost + E · Profit = P − Total_Cost · Margin = Profit/P×100.
Ví dụ (mua 10.000, bán 20.000, T 10%, M 5%, K 10%, R 0, E 0): VAT 8% → 4.752,73 (23,76%); VAT 10% → 4.372,73 (21,86%). Đã kiểm khớp.
Lưu ý: D + Duty = P(1−M). Công thức này THAY đợt 7–8 ngày 16/11 (giá khai = P×(95% − T), không chia 1+T).

## Đã làm (nhánh net-profit-cong-thuc-moi)
- `erp_customs_profit.py` (hàm gốc): `import_cost(P,T,M,V,R)`, `net_profit(P,C,T,M,K,V,R,E, customer_cost, D, duty, vat)` (D/duty/vat = số trên tờ khai thật nếu có),
  `item_net` (Net 1 dòng full_data), `declared` = D theo công thức mới, `gap/hq_item/with_hq/po_view` = Net Profit mới; `tax_rate/vat_rate` đọc cột 'Thuế NK %'/'VAT %' (dữ liệu cũ: thuế/giá mua).
  Cột mới lưu từng dòng: `M_COL`='Lãi khai HQ %', `R_COL`='VAT khấu trừ %'. `saved_rates` đọc formula mới `=SALE*(1-p%)/(1+t%)` + bản cũ.
- `streamlit_app.py`: `quote_import_cost(total,row)`; `quote_calculate` thuế NK/VAT = Duty/VAT_Cost theo giá khai (P = giá sau Nego) → Báo giá + PO (po_line_calc) cùng 1 công thức;
  Cấu hình chi phí ① thêm 2 ô "Lãi khai HQ %" (M, mặc định 5) + "VAT khấu trừ %" (R, mặc định 0) ở ô trống hàng 3 (không thêm hàng); ✓ Apply ghi M/R vào từng dòng;
  nút 🎯 % lợi nhuận mục tiêu + sửa PO (đổi SL/giá) tính thuế/VAT theo công thức mới; nạp lại M/R khi mở báo giá cũ.
- `erp_expenses.cost_report`: Net = Σ item_net (giữ đủ chi phí GAP/End user/Buyer/Quản lý/vận chuyển; bỏ "lãi sổ sách" 16/11), Thuế NK/VAT NK theo giá khai. KPI đổi tên "Net Profit".
- `erp_customs_valuation`: lưu formula mới, help/caption công thức mới, cảnh báo khi giá khai < giá mua (dễ bị HQ hỏi), thẻ "Net Profit".

## Ánh xạ biến (quyết định khi làm – báo anh)
P = Total price (sau Nego) · C = Total buying price · T = Thuế NK % dòng · V = VAT % dòng · M, R = 2 ô mới (từng dòng) hoặc % đã lưu ở Bảng giá khai HQ
K = các cột chi phí khách đã có (End user, Buyer, GAP, Quản lý, trừ Payback) – không thêm 10% riêng để không trừ 2 lần · E = Vận chuyển + chi phí phát sinh sổ Chi phí.
Tờ khai thật: `po_profit_actual` (Đối soát thực chi) đã thay thuế/VAT dự kiến bằng số trên tờ khai – giữ nguyên.

## Điểm nối / conflict đã kiểm
Báo giá → PO (po_line_calc gọi quote_calculate) → crm_shared_history.full_data → with_hq (_hq_hist: Quản lý PO, Dashboard, Báo cáo tháng, Trang chủ) → cost_report (Chi phí) → po_profit_actual (thực).
PO cũ (thuế/VAT theo giá mua) được tính lại Net tự động (không sửa DB). Không SQL mới. Không thêm truy vấn DB (app không nặng thêm).

## Test
- Mới: tests/test_net_profit_cong_thuc.py (ví dụ anh Alex VAT 8/10, R=100, sửa M, Nego, Báo giá→Chi phí→Dashboard cùng số, PO cũ, tờ khai thật).
- Mới: tests-audit/e2e_net_profit/apptest_net_profit.py (app thật, DB RAM: Báo giá gõ số → 4.752,73 / 4.372,73; tab Chi phí Net 4,373, Tổng chi phí 15,627).
- Cập nhật kỳ vọng theo công thức mới: tests/test_customs_profit.py, test_customs_quick.py, test_expense_cost_report.py, test_hq_dedupe_full_data.py, tests-audit/test_a_quote_formula.py (oracle);
  tests-erp/test_financial_immutability.py (duyệt quote_calculate, quote_restore_costs), test_sti_reference_visual_100.py (+quote_import_cost).
- tests + tests-erp + tests-audit: PASS hết (trừ test ancestor BACKUP_SHA do clone shallow).
- Có sẵn trước (main cũng lỗi): tests-audit/apptest_chi_phi_rev2.py chạy thiếu RPC/nhãn cũ → đã báo coordinator.
- tests-parity (web) sẽ lệch vì web còn công thức cũ – web đã ngừng (chỉ làm Streamlit).

## Lần sau
- Anh muốn K = 10% cố định thay các cột End user/Buyer thì sửa `item_net` (customer_cost) – hiện giữ cột từng dòng.
- GPT đang tách streamlit_app.py: diff trong file này nhỏ (quote_import_cost + vài dòng), rebase dễ.
