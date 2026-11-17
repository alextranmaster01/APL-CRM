# HANDOFF 17/11/2026 – Báo giá: khu ③ VAT & Nego (nút gạt, mặc định tắt)

**Yêu cầu anh Alex:** khối "⚙️ Cấu hình chi phí & Công thức giá" chia 3 khu rõ rệt: ① Cấu hình chi phí, ② Công thức giá, ③ VAT & Nego. VAT/Nego là nút on/off, bình thường TẮT. Bật Nego thì MỌI tổng giá lấy giá SAU Nego.

## Đã làm (streamlit_app.py)
- Khối cấu hình: hàng tiêu đề 3 khu (`.q-zone-h` gạch màu), thêm cột `_V` vào 3 hàng lưới: `q_vat_on` (toggle "Gồm VAT"), `q_vat_rate` (VAT 8%/10%), `q_nego_on` (toggle "Nego"). Không cần bấm Apply; bật/tắt Nego tự tính lại bảng. 3 key thêm vào `_q_widget_keep`.
- `params` có thêm `vat_out` (0/8/10) và `nego` (bool) → lưu trong config_data.params; `quote_content_sig` có 2 khoá này (đổi VAT/Nego = bản sửa đổi -R).
- Nego: cột `NEGO_COL = "Nego price(VND)"` trong `QUOTE_PRICE_VARS` (gõ số hoặc công thức `=UNIT*0.95`, tên NEGO). `quote_sell_price()` → `quote_calculate` tính Thành tiền/GAP/Buyer/Quản lý/Lãi theo Nego khi bật; dòng để trống Nego = theo Unit price. Cột hiện ngay sau Giá bán, tắt thì ẩn (giữ số).
- Lưu Lịch sử: `quote_nego_save()` → Unit price lưu = giá Nego (PO khách, Dashboard, Hóa đơn, trúng/trượt dùng như cũ, không sửa chỗ nào khác); giá trước giảm lưu ở `LIST_COL = "List price(VND)"` trong full_data. Mở lại: `quote_nego_load()` trả Unit price về giá trước giảm, Nego = giá đã lưu; `quote_restore_costs` bật lại nút gạt theo CHÍNH báo giá đó (không tự bật theo khách – anh không muốn).
- VAT: dòng tổng tại chỗ trên bảng ("Tiền hàng … + VAT 8% … = Tổng gồm VAT …"), Review có VAT + Tổng gồm VAT. Giá vốn/lãi/Dashboard vẫn trước VAT.
- File xuất (Excel + PDF từ Excel), cả 3 kiểu: form pháp nhân `fill_entity_quote` (chèn cột "Nego price" sau Unit price bằng `xl_insert_col`; form có sẵn dòng VAT → đổi % theo lựa chọn; không có → thêm "VAT x%" + "TOTAL (INCL. VAT)" bằng `xl_insert_rows`), template AAA-QUOTATION, form mặc định.
- Ô "VAT %" khu ① vẫn là VAT đầu vào (chi phí), khác "Gồm VAT" khu ③.

## Test
- tests/test_vat_nego.py (9 ca: tắt như cũ, tổng/lãi theo Nego, công thức Nego, lưu/mở lại, file Nego+VAT, form có sẵn dòng VAT).
- tests-audit/e2e_vat_nego/apptest_vat_nego.py: bật Nego, gõ Nego 1 dòng, bật VAT 8%, XUẤT → tổng 360.000 (sau Nego), Tổng gồm VAT 388.800, Lịch sử unit_price = Nego, file có cột Nego + VAT 8% + TOTAL (INCL. VAT): PASS.
- Hồi quy: apptest_xuat_bg, apptest_luu_bg_kho, apptest_cau_hinh_luoi PASS; tests/ PASS; sti_reference: thêm tên hàm mới/đã sửa.
- Playwright 1280x577 DSF1.5: khối cấu hình +27px (hàng tiêu đề 3 khu) khi mở; khi thu gọn không đổi.
- Backup: branch backup/main_d3dbd3c_truoc-vat-nego.

## Lưu ý
- Lịch sử báo giá: cột Unit price = giá thực (Nego); xem giá trước giảm ở cột "List price(VND)" trong bảng chi tiết.
- Form pháp nhân có công thức tham chiếu cột sau Unit price (ngoài vùng hàng/tổng) sẽ không tự dời khi chèn cột Nego.

## 17/11 lần 2 – lỗi anh Alex: tắt Nego mà cột Nego vẫn hiện
- Gốc: lọc ẩn cột Nego đặt TRƯỚC dòng xếp thứ tự `visible = quote_first + hand + …` → `hand` thêm lại cột. Sửa: lọc sau dòng xếp.
- Test: tests/test_vat_nego.py::test_tat_nego_an_cot_trong_bang, tests-audit/e2e_vat_nego/apptest_an_cot_nego.py (column_order gọn/Đủ cột, bật/tắt; FAIL trên main cũ, PASS sau sửa).
- File xuất/Review đã ẩn đúng khi tắt từ trước (theo params.nego).

## Lần 3 (17/11 tối) – Remark + VAT 8/10 + lưu >200 item + 8 khoản 1 hàng
- **Remark**: nút gạt `q_remark_on` ở khu ③ (mặc định tắt, lưu trong params.remark). Bật: cột `Remark` hiện trên bảng + file BG (form có cột Note/Remark thì ghi vào đó, không có thì thêm cột "Remark" cuối). Tắt: ẩn cột bảng + file (chữ đã gõ vẫn giữ).
- **VAT 8%/10%**: ô chọn % cạnh nút gạt VAT, luôn chọn được.
- **Lỗi "read operation timed out" khi lưu >200 item**: nguyên nhân mỗi dòng crm_quotations_log chép cả bảng full_data (N²) + đọc cả bảng log trong khoá.
  Sửa: full_data chỉ ghi dòng đầu (`config_light` cho các dòng khác, vẫn có params); trong khoá chỉ đọc `quote_log_rows(quote_no)` (ilike theo số gốc); insert theo lô 100.
  Đọc ngược tương thích: `quote_content_sig` lấy công thức theo history_id; Lịch sử chọn dòng có full_data; `get_history_payload` thiếu full_data → `quote_full_payload(history_id)` (memo).
- **8 khoản chi phí** 1 hàng ngang (`.cost-strip`), khung "CHI PHÍ" co vừa nội dung khi mở (erp_v4_style.py); "Chi phí từng dòng" giữ nguyên.
- Test: tests/test_vat_nego.py (12), tests-audit/e2e_luu_bg_lon/apptest_luu_250_item.py, e2e_vat_nego/*. Toàn bộ 4199 đạt.
