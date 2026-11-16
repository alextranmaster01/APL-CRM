# HANDOFF 16/11/2026 – Sửa số lượng khi nhập Excel báo giá

**Mục tiêu (anh Alex):** tab Báo giá nhập Excel sai số lượng; nhận cột SL bằng Q'ty / Số lượng / Quantity… Anh/Việt/Trung, hoa/thường; áp cho mọi cột mọi tab import.

## Nguyên nhân
1. `read_po_file` đọc Excel `dtype=str` → ô số 1.125 thành chuỗi "1.125" → `parse_number` hiểu kiểu VN = 1125 (cả SL và đơn giá USD 3 số lẻ).
2. Tiêu đề không nhận: tiếng Trung (数量, 采购数量…), "Order Quantity", "Qnty", "Qty Request", "Số lượng\nQuantity" → báo "không tìm thấy bảng hàng".

## Đã sửa (streamlit_app.py, 1 PR)
- `_CJK_HDR` + `_cjk_hdr`: tiêu đề Trung (giản/phồn) → từ khoá Anh (mã, tên, quy cách, SL, đơn giá, thành tiền, ĐVT, NCC, khách, số PO, ngày, tỷ giá, tiền tệ, ghi chú, ảnh, leadtime).
- `hdr_keys(cells)`: bộ khoá tiêu đề DÙNG CHUNG (bỏ dấu, hoa/thường, khoảng trắng, ký tự lạ, phần trong ngoặc, tiếng Trung). Dùng ở `_map_header_row` (Báo giá RFQ, PO khách, báo giá pháp nhân, OCR/PDF), `_kho_map` (Kho), `_map_hist_header` (lịch sử giá), `_follow_map` (file theo dõi PO), `quote_read_file` (form Profit).
- `qty_col_loose`: không khớp khoá chính xác thì nhận ô tiêu đề ngắn (≤3 từ) có qty/qnty/quantity/số lượng. Tên hàng dài ("Bộ đếm số lượng sản phẩm") không bị nhận nhầm.
- Thêm từ đồng nghĩa: mã hàng hoá, mavt, tên hàng hoá, mô tả, thông số kỹ thuật, qnty, qtty, sl (Kho).
- `_xl_rows`: ô số Excel giữ nguyên số; `table_to_po_lines` đọc SL/giá/tiền từ ô gốc (`num`). Chuỗi gõ tay "1.000" / "1,000" vẫn = 1000.
- Không đổi: MISA, ECUS (định dạng xuất cố định), web.

## Test
- tests-audit/test_n_import_headers.py (27 ca: số lẻ, chuỗi VN, 22 kiểu tiêu đề SL, RFQ toàn tiếng Trung, file Kho, tên hàng có chữ số lượng).
- tests-audit 631 passed; test_j_ocr 11/11 (tesseract); tests-erp visual + financial 105 passed (1 lỗi ancestor do clone nông, không liên quan).
- Hàm mới/đổi đã thêm vào allow-list tests-erp/test_sti_reference_visual_100.py.

## Điểm nối / conflict
- Thread "Chọn nhà cung cấp trong Báo giá" cũng sửa tab Báo giá (ô NCC, cột tên HQ): file này không đụng phần đó; main không đổi trong lúc làm.
- OCR dùng chung `_map_header_row`: loose-qty giới hạn ≤3 từ để không xoá dòng hàng khi lọc dòng tiêu đề.

## Lưu ý lần sau
- Thêm từ đồng nghĩa tiêu đề: thêm vào PO_FIELD_KEYS / KHO_HEAD (khoá norm_key) hoặc `_CJK_HDR` (tiếng Trung), không viết bộ dò riêng.
- Backup: /mnt/project-files/backup/main_f8121a2_truoc-so-luong-excel/streamlit_app.py
