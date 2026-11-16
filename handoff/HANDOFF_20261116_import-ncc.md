# HANDOFF 16/11 – Sửa lỗi import danh sách NCC (Master data) + rà mọi import

## Mục tiêu
Anh Alex: import Supplier list vào Master data không được, data NCC trước đó loạn. Tìm gốc, sửa triệt để, rà mọi tab có lỗi tương tự.

## Nguyên nhân (đã chứng minh bằng file thật anh gửi + audit log main)
- 16/11 09:24 anh Reset (xoá 19 NCC) rồi import file `SUPPLIER LIST.xlsx` → chỉ ghi 1 dòng `N/A` (No 23).
- File có **sheet ẩn `Sheet3` đứng đầu** (short name toàn `N/A`). Code cũ đọc `wb.worksheets[0]` = sheet ẩn → mọi dòng short_name `N/A` → gộp trùng còn 1 dòng. Chạy bản cũ trên file cho đúng `{no:23, short_name:N/A, phone:'', supp_code:''}` = dòng trên DB.
- Sheet thật `Sheet1`: tên NCC nằm ở cột `Supplier` (đúng tên đang dùng trên PO/Kho: `01 AP TC SOURCE`, `06 APL-HELLER`…), các cột form chuẩn toàn `N/A` → code cũ không biết cột `Supplier`.
- Lỗi chung mọi import: `load_workbook(read_only=True)` tin kích thước khai trong file (`<dimension ref>`); file WPS/MISA/web khai sai là **mất cột/dòng** (đã thử: khai A1:C3 → chỉ đọc 3×3).
- Ô trống trong file **ghi đè xoá** dữ liệu cũ khi cập nhật; khớp tên chỉ `.upper()` ('AP-FUJI' ≠ 'ap fuji').
- IMPORT DATA (Master data) ghép **theo thứ tự 10 cột đầu** → lệch cột là loạn; xoá cũ trước khi ghi mới (lỗi giữa chừng mất hết).

## Đã sửa (streamlit_app.py)
- `load_workbook` (top-level, thay import openpyxl): read_only thì `reset_dimensions()` mọi sheet → áp dụng cho MỌI import Excel (NCC/khách, Kho, PO, lịch sử giá, file theo dõi, mã kín, báo giá…). `ws.iter_rows(max_row=40)` ở `quote_read_file` (không dùng ws.max_row nữa).
- `read_partner_file` + `_partner_map`: chỉ sheet ĐANG HIỆN, chọn dòng tiêu đề khớp nhiều cột nhất (15 dòng đầu, mọi sheet), dùng `hdr_keys` (Anh/Việt/Trung); ô `N/A`/`-`/trống = trống; dòng chỉ có N/A/Tổng bị bỏ; không có short_name → lấy cột `Supplier`/`NCC`/`Customer` GIỮ NGUYÊN tên (để nối PO/Kho), không có thì gợi ý từ tên công ty (`derive_short_name`). Thêm từ khoá: Supplier name, Tên công ty (tiếng Anh/Việt), Mã nhà cung cấp/khách hàng (→ Mã MISA), tiêu đề tiếng Trung (公司名称, 电话, 地址, 联系人, 税号, 付款条件…).
- `partner_import_plan` + `render_partner_import`: **xem trước** (sheet, dòng tiêu đề, cột Excel → trường, số thêm/cập nhật/bỏ qua, 10 dòng đầu) rồi mới bấm `🚀 Import (n mới, m cập nhật)`; khớp `norm_key`; ô trống giữ dữ liệu cũ; xoá toàn bộ = ghi mới xong mới xoá cũ (`db_insert_each`).
- `read_import_data` + IMPORT DATA: ghép theo tên cột (No, Name Forwarder/Supplier/Customer, Qty, UoM, Price, Tax, HSCode, Info hoặc tên cột DB), thiếu cột báo rõ; ghi mới xong mới xoá cũ.
- Kho / PO / lịch sử giá / file theo dõi đã ghép theo tên (PR #277) – chỉ bị lỗi kích thước file → đã sửa chung. Chi phí (pd.read_excel) không bị.

## Test
- `tests-audit/test_o_import_ncc.py` (8 test: kích thước sai, tiêu đề Việt + sheet thứ 2, MISA/Trung, N/A, ô trống giữ cũ, IMPORT DATA đổi thứ tự, Kho, cấu trúc file anh Alex) + test_n 27 PASS; tests-audit 638 PASS; visual_100 PASS (thêm tên hàm vào danh sách).
- e2e `tests-audit/e2e_import_ncc` (serve.py cổng 8597 + e2e_import_ncc.py): file WPS 20 NCC → xem trước 19 mới/1 cập nhật → Import → 20 NCC; import lại = không có gì mới; file dạng anh Alex → 23 mới → 43. Ảnh: project-files/audit/import_ncc_20261116/.
- Backup: project-files/backup/main_62fbe98_truoc-import-ncc/.

## Dữ liệu main (chưa đổi – chờ anh)
- crm_suppliers main chỉ còn 1 dòng `N/A` (id 21). Kho/PO NCC đang dùng: `01 AP TC SOURCE`, `06 APL-HELLER`, `SCLEAN` (SCLEAN bị xoá ở lần Reset 09:24, file không có).
- Sau khi deploy: import lại file → 23 NCC; xoá dòng N/A; thêm SCLEAN.

## Lưu ý
- Thêm field mới cho NCC/khách → thêm vào `PARTNER_HEAD` + `PARTNER_LABEL`.
- Panel import chỉ đọc DB khi đã chọn file (không thêm lần gọi DB khi bấm ở chỗ khác).
