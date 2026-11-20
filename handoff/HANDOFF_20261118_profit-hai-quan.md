# HANDOFF 18/11 – Profit thực tab Hải quan (GAP, End user, Buyer) – thread "Tính Net Profit theo công thức mới"

## Mục tiêu (anh Alex 18/11)
Profit = P1 − C − Duty − VAT − GAP − EU − BY; D = P1(1−M)/(1+T), Duty = D·T, VAT = D(1+T)·V, GAP = (P1−P0)·G, EU = P0·U, BY = P1·B.
Ví dụ C 10.000, P0 20.000, P1 30.000, T 10%, M 5%, G 50%, U 5%, B 5%: VAT 8% → 7.629,09 (25,43%); VAT 10% → 7.059,09 (23,53%). Đã kiểm khớp.
GAP/End user/Buyer lấy từ Báo giá (số chuẩn), sang tab Hải quan phải SỬA ĐƯỢC (cả VAT, thuế NK) để Net Profit cập nhật.

## Ánh xạ vào app (khớp Báo giá, không làm công thức riêng)
P1 = Total price (sau Nego) · P0 = AP total price · C = Total buying price · G = 1 − Payback % (app trừ cả GAP rồi cộng lại Payback) ·
U = End user % (trên AP) · B = Buyer % (trên giá bán) · Quản lý + Vận chuyển nếu có vẫn trừ (thường 0). VAT = D(1+T)V = (D+Duty)V như 17/11.

## Đã làm (nhánh hai-quan-profit-gap-eu-buyer)
- `erp_customs_profit`: `item_rates` (tỷ lệ mặc định từ báo giá), `item_detail` (Profit + Duty/VAT/GAP/EU/BY), `item_net` gọi item_detail; tham số t nhận số (thuế) hoặc dict {'t','v','g','u','b'} (`_ov`).
  Ô không sửa giữ đúng TIỀN của báo giá. `saved_rates` đọc formula `=SALE*(1-5%)/(1+10%);V=8%;G=50%;U=5%;B=5%` (bản cũ vẫn đọc). po_view thêm cột GAP/End user/Buyer.
- `erp_customs_valuation`: Bảng giá khai HQ (Tracking › Giao nhận) ô sửa từng dòng: Thuế NK %, VAT %, GAP trả %, End user %, Buyer % (4 ô sau chỉ người xem được lãi);
  Net Profit + dòng diễn giải "Doanh thu − Giá mua − Thuế − VAT − GAP − End user − Buyer → Net (x%)" đổi ngay; 💾 Lưu ghi đủ % vào formula (không SQL mới).
- `erp_expenses.cost_report`: End user/Buyer/Payback/Thuế/VAT theo số đã sửa ở Hải quan → Chi phí, Dashboard, Quản lý PO cùng số.

## Test
- tests/test_net_profit_cong_thuc.py: NetProfit18 (ví dụ 18/11 VAT 8/10, công thức rút gọn, sửa ô → with_hq = cost_report, ô không sửa giữ tiền báo giá), HaiQuanApp (AppTest: chọn PO → % 10/8/50/5/5 → Net 7,629 (25.43%) → sửa VAT 10 → 7,059 → Lưu → Chi phí 7.059,09).
- tests/test_customs_quick.py cập nhật formula mới. tests + tests-erp + tests-audit: 4.219 PASS (trừ test ancestor do clone shallow). e2e_net_profit PASS.
- tests-audit/apptest_chi_phi_rev2.py trên máy cloud vẫn FAIL cả ở main (không đọc được metric) → môi trường, không do PR này.

## Lần sau
- Muốn % riêng cho Quản lý / Vận chuyển ở Hải quan: thêm key vào OV_KEYS + OV_LABELS.
