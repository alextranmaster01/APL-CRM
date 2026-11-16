# HANDOFF 16/11/2026 – Báo giá: gọn Cấu hình chi phí, cột điền tay lên đầu, không mất data, Tên VAT

**Yêu cầu anh Alex:** (1) Cấu hình chi phí gọn: trái chi phí, phải Công thức giá, ô vừa số; (2) cột điền tay (NCC…) lên đầu bảng; điền tay không được mất data khi app chạy lại/F5; (3) thêm cột "Tên VAT" (tên tiếng Việt xuất hoá đơn) cho mọi tab.

## Đã làm (streamlit_app.py)
- Cấu hình chi phí: expander "⚙️ Cấu hình chi phí & Công thức giá" chia `_cfg_left` (3:2) – 4 ô/hàng (END USER, BUYER, PAYBACK, QUẢN LÝ / THUẾ NK, VAT, VẬN CHUYỂN, TỶ GIÁ / Làm tròn, TNDN, Loại hàng, nút áp loại) + Chi không HĐ + Apply; `_cfg_right` = Công thức giá (AP, Unit, % lãi mục tiêu) hiện luôn, bỏ popover.
- Bảng báo giá: `hand` = Supplier, English name for customs, Tên VAT, Q'ty, ĐVT, giá mua RMB, tỷ giá, giá vốn, AP, giá bán, Leadtime, Loại hàng → đứng ngay sau Select/No/Item code/Tên/Specs (cả chế độ gọn và Đủ cột).
- Không mất data:
  - Đổi tab rồi quay lại: Streamlit xoá state ô không hiện → trước đây Import Excel tự về Nhập tay, bảng biến mất. Nay `_q_widget_keep` (đầu `if t3:`) giữ bản sao q_input_source, q_entity, q_cust, q_no, q_warranty, q_round, q_full_cols, input_vat, q_nondeduct.
  - F5/mất mạng/phiên mới: nháp đã tự lưu (crm_quote_drafts) nay ghi `owner`; phiên mới bảng trống → TỰ MỞ nháp mới nhất của chính người dùng (≤24h) + báo "↩️ Đã mở lại…" (`_open_draft`, cờ `_q_auto_restored_<mode>`).
- Tên VAT: cột `vat_name` cùng bảng gốc `crm_customs_names` (SQL sql/20261116_vat_name.sql ĐÃ CHẠY main + staging, anh duyệt). `ITEM_NAME_FIELDS`, `vat_name_of`, `customs_fill`/`customs_save` xử lý cả 2 tên (gõ 1 tên không xoá tên kia; thiếu cột vat_name vẫn lưu English). Hiện ở: Báo giá + PO (sửa được), PO NCC, chi tiết PO, Kho, Kiện hàng/Invoice(HQ) (chỉ xem), Hóa đơn › Xuất hoá đơn cuối tháng: tick PO → "📄 Hàng xuất hoá đơn" có Tên VAT + ⬇ Excel hàng xuất HĐ (báo dòng thiếu Tên VAT).

## Test
- tests/test_customs_names.py (thêm ca Tên VAT), tests/, tests-erp/test_sti_reference_visual_100.py: 214 PASS.
- e2e tests-audit/e2e_chon_ncc/e2e_khong_mat_data.py: 55 dòng, điền NCC + English, đổi tab, F5 → không mất, cột điền tay lên đầu: PASS.
- e2e tests-audit/e2e_chon_ncc/e2e_chon_ncc.py: + Tên VAT tự điền, Hóa đơn có Tên VAT + nút Excel: PASS. Ảnh: project-files audit/bao_gia_bo_cuc_20261116/.
- Backup: project-files backup/main_17f542e_truoc-bao-gia-bo-cuc/.

## Lưu ý
- Tự mở nháp chỉ khi bảng đang trống và chỉ nháp của chính user (owner); nháp cũ trước 16/11 không có owner → vẫn mở tay ở "📝 Nháp".
- Thêm widget mới ở tab Báo giá mà cần giữ khi đổi tab → thêm key vào danh sách `_q_widget_keep`.
