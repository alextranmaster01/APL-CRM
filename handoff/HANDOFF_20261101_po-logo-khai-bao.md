# HANDOFF 01/11/2026 – PO khách: Logo + Phương án khai báo (web + Streamlit)

**Yêu cầu anh Alex:** khi có PO khách, mọi người phải ghi hàng có logo không + khai báo bằng phương án nào (DHL, SH, Hankyu…); không conflict tab khác.

**Đã làm (branch claude/po-logo-khai-bao):**
- Streamlit: hằng `LOGO_COL/DECL_COL/LOGO_OPTS/CUSTOMS_PROVIDERS` + `po_missing_logo_decl()` (cạnh CAT_COL). Bảng PO thêm 2 cột chọn "Logo", "Khai báo" sau Loại hàng + 2 ô "… – áp cho cả PO" + cảnh báo số dòng thiếu. `check_ready(need_supplier=True)` (XÁC NHẬN PO / Đặt NCC) chặn nếu thiếu; "Chỉ lưu doanh số" (PO cũ) không bắt.
- Lưu `has_logo`, `customs_method` vào db_customer_orders (save_customer_po) và db_supplier_orders (create_supplier_pos); full_data chi phí tự có 2 cột → mở sửa PO giữ nguyên; po_open_saved fallback lấy từ DB.
- Kiện hàng / Invoice(HQ) (render_shipments): hiện Logo + Khai báo (PO) ở bảng tổng, tạo kiện, chi tiết; "Đơn vị khai báo" trống → mặc định theo PO (phổ biến nhất). Dùng chung danh sách CUSTOMS_PROVIDERS.
- Chi tiết PO (render_po_register) thêm cột has_logo, customs_method.
- Web: `lib/poLogo.ts` (cùng danh sách), PoNew.tsx (2 cột + áp cả PO + chặn lưu), poSave.ts (lưu 2 cột, tự bỏ cột nếu DB chưa có; server cũng chặn), newActions.ts (mở sửa PO nạp lại), lib/shipments.ts + shipments/page.tsx (hiện + mặc định Đơn vị khai báo).
- SQL: `sql/PO_LOGO_KHAI_BAO.sql` (thêm 2 cột vào 2 bảng). Chưa chạy SQL: PO vẫn lưu, chỉ chưa lưu 2 cột (Streamlit db_insert cảnh báo thiếu cột).

**Điểm nối / conflict:** cùng danh sách "Đơn vị khai báo" của Kiện hàng (trước đây hard-code 2 nơi) → 1 nguồn. Báo giá › Trúng PO (web quotes/view) thêm 2 ô Logo / Khai báo áp cả PO (confirmPo chặn nếu thiếu, trừ Chỉ lưu doanh số). Công thức giá không đổi (không cần parity test).

**Test:** tsc sạch, `MOCK=1 next build` OK; hàm po_missing_logo_decl kiểm tay.

**Việc anh cần làm:** chạy `sql/PO_LOGO_KHAI_BAO.sql` trong Supabase SQL Editor.
**Lần sau:** muốn thêm phương án khai báo → sửa CUSTOMS_PROVIDERS ở cả streamlit_app.py và web/lib/poLogo.ts.
