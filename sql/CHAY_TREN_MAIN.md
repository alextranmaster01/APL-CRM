# SQL BẮT BUỘC chạy trên Supabase MAIN (CRM FOR 100 PEOPLE) TRƯỚC khi đưa code staging lên main

Kiểm 08/11/2026 bằng so sánh cấu trúc DB thật (main) với staging (chỉ đọc, không ghi gì vào main).
Thiếu các file này mà đưa code lên main thì: **Import kho báo lỗi** (thiếu hàm crm_import_kho_safe), **đổi số PO / Hồ sơ PO thống nhất lỗi**,
**tab Trị giá hải quan lỗi**; giá vốn theo dòng tờ khai, nhật ký trước/sau chạy ở chế độ thiếu.

Chạy theo đúng thứ tự (Supabase main › SQL Editor › dán nội dung file › Run). File nào cũng chạy lại được, chỉ THÊM, không xóa dữ liệu.

| # | File | Main đang thiếu |
|---|---|---|
| 1 | `20261102_kho_safe_import.sql` | hàm `crm_import_kho_safe` (Import kho) |
| 2 | `PO_UNIFIED_DOSSIER_V4.sql` | bảng `crm_po_registry`, `crm_po_aliases`, `crm_po_change_log`, `crm_po_quote_links`; hàm `crm_po_ensure_id`, `crm_rename_unlinked_stock_po`, `crm_link_stock_to_quote` |
| 3 | `20261106_mot_du_lieu_goc.sql` | cột `line_key` (PO khách / PO NCC), `supplier_po` + `supplier_line_key` (dòng tờ khai), `before_data` + `after_data` (nhật ký) |
| 4 | `20261108_customs_valuation.sql` | 3 bảng `crm_customs_valuation_*` (trước đây chỉ tạo tay trên staging) |
| 5 | `20261108_khoa_luu.sql` | bảng `crm_save_locks` (khóa lưu nhiều máy chủ); thu quyền anon ở hàm `rls_auto_enable` |
| 6 | `20261113_tra_lai_hang.sql` | bảng `crm_returns` (T08 trả hàng / giảm giá). Tùy chọn: chưa chạy thì app ẩn phần Trả hàng |
| 7 | `20261113_phieu_thu.sql` | bảng `crm_receipts` (T04 phiếu thu một phần / cấn trừ / trả trước) – chưa chạy thì app chạy như cũ |
| 8 | `20261113_quy_ngoai_te.sql` | bảng `crm_fx_ledger` + `crm_settings.fx_out_method` (T13 quỹ ngoại tệ). Tùy chọn: chưa chạy thì mục Quỹ ngoại tệ chỉ hiện hướng dẫn |
| 9 | `20261113_khoa_ky.sql` | T06 khóa kỳ: `crm_settings.period_locked_until` + trigger `trg_period_lock` trên 7 bảng chứng từ. Tùy chọn: chưa chạy thì app không khóa (như cũ) |
| 10 | `20261115_doi_soat_thuc_chi.sql` | bảng `crm_cost_recognition` (chốt ghi nhận tháng theo item) + `crm_cost_adjustments` (chênh lệch đã chấp nhận), không xoá / không sửa số. Tùy chọn: chưa chạy thì thẻ Thực chi vẫn tính, chỉ chưa Chốt tháng |
| 11 | `20261223_doi_so_po_tam.sql` | Đổi số PO khách đang bị chặn với mọi PO (hàm V8 chưa biết bảng `crm_returns`, `crm_receipts`, `crm_cost_*`); thêm hàm đổi số PO NCC + bảng nhật ký `crm_supplier_po_change_log` |

Sau khi chạy: dọn dữ liệu test TEST-* chỉ có trên staging, KHÔNG chạy script seed trên main.
Main đã có sẵn (không cần chạy lại): `20261101_*`, `CRM_DOCUMENTS.sql`, `CRM_LIFECYCLE_RPC.sql`, `CUSTOMS_DECL.sql`, `QC.sql`, `SUPPLIER_PAYMENTS.sql`…
