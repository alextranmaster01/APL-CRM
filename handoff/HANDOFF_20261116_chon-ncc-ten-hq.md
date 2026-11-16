# HANDOFF 16/11/2026 – Báo giá: chọn NCC + English name for customs

**Mục tiêu (anh Alex):** (1) ô Supplier ở Báo giá bấm để chọn hoặc gõ chữ để lọc NCC; (2) thêm cột "English name for customs" (tên tiếng Anh chuẩn khai HQ), dùng cho mọi tab.

## Đã làm
- `supplier_options(extra)`: danh sách NCC = Master data `crm_suppliers.short_name` + `crm_purchases.supplier_name` + tên đang có trong bảng (không mất tên dán Excel/NCC mới). Memo `_app_memo("supplier_opts")` theo phiên bản 2 bảng → 0 lần gọi DB mỗi cú bấm.
- Báo giá: cột Supplier = `SelectboxColumn` (option "" đầu để ô trống không hiện "None"). NCC mới: tick dòng → ô "🏭 NCC cho dòng đã chọn" (`accept_new_options`) trong thanh chọn dòng (`selection_bar(extra=_q_sup)`).
- Quản lý PO › Sửa/Nhập PO: cột Supplier cũng là ô chọn/gõ lọc (học 1 biết 10).
- English name for customs – 1 BẢNG GỐC `crm_customs_names` (item_key = `c:<mã>` hoặc `n:<tên>`), SQL `sql/20261116_customs_names.sql` ĐÃ CHẠY main + staging 16/11 (anh duyệt trong thread). Hàm: `customs_key`, `customs_names` (memo, bảng thiếu → {} không báo lỗi), `customs_name_of`, `customs_fill` (ô trống tự điền theo mã), `customs_save` (upsert chỉ dòng đổi; lỗi không chặn lưu BG/PO).
  - Nhập/sửa: Báo giá (QUOTE_EDIT_FIELDS, lưu khi 💾 LƯU LỊCH SỬ), PO khách (lưu khi lưu PO).
  - Chỉ xem: PO NCC liên kết + chi tiết PO (render_po_register), Kho (cột customs_name, disabled, không vào EDIT_COLS), Kiện hàng/Invoice(HQ) (render_shipments), Giá khai HQ `erp_customs_valuation.render_quick` + Excel khai HQ (cột "English name for customs" cạnh Description).
- Test: `tests/test_customs_names.py`, e2e `tests-audit/e2e_chon_ncc` (serve.py cổng 8598 + e2e_chon_ncc.py: gõ "hua" → HUAWEI TECH, tên HQ tự điền, gõ tên HQ, NCC mới cho dòng tick). Ảnh: project-files audit/chon_ncc_ten_hq_20261116/.
- Hàm mới đã thêm vào tests-erp/test_sti_reference_visual_100.py.

## Điểm nối / conflict đã kiểm
- Không thêm cột vào bảng cũ (db_insert fail-closed) → không ảnh hưởng lưu PO/BG khi bảng mới lỗi.
- Kho: cột chỉ xem, không lọt vào payload `db_update` (EDIT_COLS).
- Giá khai HQ: `customs_name` không nằm trong SAVE_FIELDS → không ghi vào lô khai.
- Backup: project-files backup/main_7f21f44_truoc-chon-ncc-bao-gia/.

## Lưu ý lần sau
- Tên HQ theo MÃ HÀNG: đổi ở 1 chỗ là mọi tab đổi theo. Muốn sửa từ tab khác → thêm customs_save vào luồng lưu của tab đó.
- Kho tra theo item_code → hev_code → sku → tên.
