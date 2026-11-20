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

## Phần 2 (20/11 chiều) – anh báo: Tải PO vẫn không lấy lại giá từ Lịch sử PO / Kho (PR #350 staging, #351 main)
- Màn duy nhất upload PO khách: Quản lý PO › ☰ › Upload PO › 🚀 Tải PO & Load lịch sử. Deploy/reload module sau tách tab OK (main có #349).
- Gốc 1: Tải PO chưa bao giờ đọc `db_supplier_orders` (giá mua thật trên PO NCC đã đặt); xác nhận PO không ghi giá vào Kho → item đặt lại theo PO cũ không có giá. Sửa: `po_ncc_buy_rows()` gộp PO NCC (dạng dòng Kho, `_src="PO NCC <số>"`) vào `master_recs`.
- Gốc 2: `kho_latest_buy` so chuỗi `po_date` → dòng import ("PO HY 04-Jan-2025") thắng giá mới lưu từ báo giá (po_date trống). Sửa: `buy_date`/`buy_order` theo ngày thật rồi `created_at`.
- `latest_buy()` = `kho_latest_buy` → `po_stock_match` (chỉ dòng có giá); dùng ở nhánh chưa báo giá và nhánh BG thiếu giá mua. Cảnh báo ghi nguồn.
- Đọc `db_supplier_orders` bằng `_read_table` (chỉ khi bấm Tải PO).
- Test e2e thêm 2 ca → 11/11. Chưa có dữ liệu ca thật anh gặp (chờ anh gửi số PO/khách để replay).
- Lỗi có sẵn trên staging (không phải PR này): test_torex_export_check::test_open_history_preserves_toolbar_container đỏ từ 0b44267 (tab Báo giá) – đã báo coordinator.

## Phần 3 – ca thật Nozzle 2.0/4.5 (PR #354 staging, #355 main)
- Gốc: P/N `213510`, mô tả "Vòi phun 3510" → `_identity_numbers` coi `3510` là kích thước khác → loại khớp BG/Kho.
- Sửa `po_quote_identity._identity_numbers`: bỏ số ≥3 ký tự nằm trong chính P/N (tên gọi tắt).
- Backup main: `backup/main-truoc-ma-ngan-20261120`. Test e2e thêm ca 4 (Nozzle) → 12/12.
