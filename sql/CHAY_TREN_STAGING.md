# SQL cần chạy trên Supabase STAGING (kiểm 06/11/2026)

Kiểm bằng REST schema của staging (bảng / cột / hàm RPC có hay chưa). Claude không chạy được DDL qua REST,
nên các file **CHƯA CHẠY** anh mở Supabase staging › SQL Editor, dán nội dung file, bấm Run. File nào cũng chạy lại được, chỉ THÊM, không xóa dữ liệu.

| File | Trạng thái staging | Ghi chú |
|---|---|---|
| `20261113_phieu_thu.sql` | **CHƯA CHẠY** | T04 bảng `crm_receipts` (phiếu thu). App vẫn chạy khi chưa có. |
| `20261113_quy_ngoai_te.sql` | **CHƯA CHẠY** | T13: crm_fx_ledger, crm_settings (fx_out_method=instant). Chưa chạy: app như cũ, mục Quỹ ngoại tệ chỉ hiện hướng dẫn. |
| `20261113_ton_kho_am_kiem_ke.sql` | **CHƯA CHẠY** | T10: crm_settings (stock_negative=warn), crm_stock_counts, crm_stock_moves. Chưa chạy: app chỉ cảnh báo, ẩn kiểm kê. |
| `20261113_khoa_ky.sql` | **CHƯA CHẠY** | T06 khóa kỳ: crm_settings.period_locked_until (mặc định rỗng = không khóa) + trigger chặn sửa/xóa chứng từ kỳ đã khóa. Chưa chạy: app không khóa. |
| `20261106_mot_du_lieu_goc.sql` | **CHƯA CHẠY** | line_key PO, nối dòng tờ khai ↔ dòng PO NCC, nhật ký trước/sau. App vẫn chạy khi chưa có (tự nhận). |
| `20261106_crm_projects_docs.sql` | Đã có cột | Chỉ cần cho DB khác (main). |
| `20261101_kho_assign_missing_customer.sql` | Đã có | RPC crm_assign_kho_po_customer |
| `20261101_quote_archives.sql` | Đã có | |
| `20261102_kho_safe_import.sql` | Đã có | RPC crm_import_kho_safe |
| `CRM_DOCUMENTS.sql` | Đã có | (crm_documents_no_delete là hàm trigger, REST không liệt kê – bình thường) |
| `CRM_LIFECYCLE_RPC.sql` | Đã có | crm_repair_jobs trên staging không có cột `id` (bảng tạo trước file này); app dùng `job_key` nên không ảnh hưởng |
| `CUSTOMS_DECL.sql`, `PO_LOGO_KHAI_BAO.sql`, `PO_NCC_BILL.sql`, `PO_UNIFIED_DOSSIER_V4.sql`, `QC.sql`, `SUPPLIER_PAYMENTS.sql` | Đã có | |

Kiểm lại: `python3 tests-audit/staging_sql_probe.py` (cần ~/.streamlit/secrets.toml trỏ staging).
