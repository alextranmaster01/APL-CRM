# Handoff 21/11 – Báo giá: Review đủ Item code/Specs + Matching giá đã mua/đã báo

## Mục tiêu (anh Alex 21/11, tab Báo giá main – giao diện cũ)
1. Bảng REVIEW thiếu Item code, Specs; dòng TOTAL hiện "None"; chữ TOTAL gãy dòng; dòng Bảo hành đè tiêu đề.
2. Matching Nozzle 2.0/4.5, Nozzle 2.4/5.0 không ra giá đã mua / đã báo (có ở Kho, PO NCC, Lịch sử BG).

## Đã làm
- `quote_item_fields` (streamlit_app.py): bỏ luật tự xoá Item code/Specs khi trùng Item name → review + file khách hiện đủ như bảng tính.
- Review: tiêu đề + Bảo hành/Pháp nhân gộp 1 dòng markdown; ô trống thay NaN ("None"); cột No rộng 70 → "TOTAL" không gãy.
- `erp_price_history.py` (mới, hàm thuần): `price_history(code,name,specs,rows,customer)` → giá mua mới nhất + giá đã báo mới nhất (ưu tiên cùng khách).
  Cùng hàng = mọi số nhận dạng (2.0/4.5, 213510…) có trong dòng nguồn + chung 1 từ mô tả (bỏ khi khớp mã ≥5 ký tự); '3510' khớp đuôi '213510'; khác COPY/USED/NEW → không ghép.
- Tab Báo giá `match_working_quote`: Kho không khớp tuyệt đối → `quote_price_sources` (Kho crm_purchases + PO NCC db_supplier_orders + Lịch sử BG crm_quotations_log, trừ chính BG đang soạn) → `quote_apply_price_history`:
  điền Giá mua RMB/tỷ giá/VND + NCC (chỉ dòng chưa có giá mua); cùng khách đã báo → khoá Unit price = giá đã báo (`__formulas`, chỉ khi chưa có công thức đơn giá riêng).
  Cảnh báo ghi nguồn: "💡 Giá mua 330.00 RMB – PO NCC 01APTC-KCHE4-1-1 01/11/2026 | 💬 Đã báo 3,500,000 – BG … 01/11/2026". Dòng khớp Kho tuyệt đối: thêm 💬 Đã báo.
- Staging (giao diện mới): cùng thay đổi, phần tab nằm ở streamlit_tab_quote.py.

## Điểm nối / conflict đã kiểm
- Khớp Kho tuyệt đối + khung ⚖️ chọn giá giữ nguyên (fallback chỉ chạy khi Kho không khớp).
- Không ghi DB; không đụng Tải PO (#346/#351/#355 vẫn chỉ ở staging, chưa đưa lại main).
- web/ không sửa (chỉ Streamlit).

## Test
`TZ=ICT-7 python3 tests-audit/e2e_matching_nozzle/apptest_matching_nozzle.py` – dữ liệu = đúng các dòng thật main của 2 item (Kho 21882/21883, PO NCC 129/134, BG …-R1). 8/8 PASS trên main và staging.

## Còn lưu ý
- AP vẫn theo cấu hình chi phí (không lấy AP cũ).
- Backup: backup/main-truoc-review-matching-20261121, backup/staging-truoc-review-matching-20261121.
