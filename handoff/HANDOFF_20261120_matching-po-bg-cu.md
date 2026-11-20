# HANDOFF 20/11/2026 · Sửa matching PO khách với báo giá cũ (repeat order)

## Mục tiêu (anh Alex)
Khách repeat order một phần (vd BG 10 item → PO 2 item) sau vài tháng: Tải PO phải tự khớp TỪNG item, lấy giá mua, NCC, chi phí.

## Nguyên nhân gốc (đo trên dữ liệu staging 2012 dòng lịch sử BG)
1. Lịch sử BG cũ nhập từ file (history_id `IMP-KHO-…`, ~1750 dòng) KHÔNG có giá mua. Khớp được dòng này → app không tra Kho → giá mua 0, NCC trống.
2. `match_quote_line` ưu tiên điểm nhận dạng trước ngày → 223 dòng khớp bản BG CŨ HƠN chỉ vì tên ghi giống hơn.
3. Import gom nhiều năm vào 1 lô (`GIÁ CŨ`) → cùng item ở các ngày khác nhau bị coi là "trùng" (25 dòng) → không khớp.
Không phải lỗi khớp theo số BG/cả bộ: khớp vốn đã theo từng item.

## Đã sửa (PR #346 staging, PR main xem dưới)
- `po_quote_identity.match_quote_line`: chia bậc (cùng P/N ≥90 | cùng mô tả 80–85 | model 70). Cùng bậc → bản mới nhất của khách thắng. "Trùng" chỉ khi cùng history_id + quote_no + ngày; trong 1 BG dòng khớp mạnh hơn vẫn thắng.
- `streamlit_tab_po.py` (khối Tải PO, nhánh upload file): dòng khớp BG không có giá mua → `kho_latest_buy` / `po_stock_match` lấy giá mua (RMB×tỷ giá hoặc VND), NCC, leadtime mới nhất trong Kho. Cảnh báo: "💰 Báo giá cũ chưa có giá mua – lấy từ Kho".
- Chi phí %: vẫn lấy cấu hình của dòng BG (nếu BG lưu bằng app); BG import không có cấu hình → dùng cấu hình mặc định của khách (như cũ).

## Điểm nối / conflict đã kiểm
- Nhánh mở từ Lịch sử BG (`_po_from_quote`) giữ nguyên logic cũ (khung ⚖️ chọn giá Kho vs BG, #294, quote-outcome-rule d49).
- Dùng chung hàm Kho `kho_latest_buy`/`po_stock_match` (một dữ liệu gốc), không thêm đọc DB.
- Ô tìm lịch sử item (#287) không đụng.

## Test
- `tests-audit/e2e_matching_po_bg_cu/apptest_matching_po_bg_cu.py` (DB RAM, lưu BG thật bằng nút, upload Excel PO): bản cũ FAIL 3/9, bản mới 9/9.
- Ca thật dữ liệu staging (snapshot vào DB RAM): AJAX BG 10 item → PO 2 item khớp đủ; HANSOL 2 item BG import: cũ giá mua 0/NCC trống → mới 3.040.000 / 06 APL-HELLER, 260.000 / 01 AP TC SOURCE.
- test_e_po_debt, test_g_po_buy_choice, test_f_one_source, test_item_search_tables, test_1000_cross_tab_regressions PASS; CI.
- Backup: backup/staging-truoc-matching-po-20261120, backup/main-truoc-matching-po-20261120.

## Lưu ý
- Staging: phần lớn dòng Kho cũng không có giá mua (Kho import chỉ có giá bán) → với các item đó vẫn báo thiếu giá mua, đúng dữ liệu.
- `web/api/_po_quote_identity.py` (bản copy cho web cũ) không sửa (quy tắc chỉ làm Streamlit).
