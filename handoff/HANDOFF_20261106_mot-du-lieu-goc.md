# Handoff 06/11/2026 – Một dữ liệu gốc (PR #168 → staging)

Nguyên tắc (anh Alex): một dữ liệu gốc, nhiều bộ phận dùng chung, mọi thay đổi truy vết được.

## Đã làm
| Bước | Nội dung | Hàm |
|---|---|---|
| B1 | Đếm ngược giao hàng đồng bộ theo dòng PO khách (bỏ dòng → xóa dòng chưa giao; dòng đã giao giữ + chuông; lưu lại ngày khác không nhân đôi) | follow_from_crm_po, follow_stale_rows, follow_drop_removed |
| SP09 | Điều khoản NCC tổng % > 100: báo đỏ + chặn lưu (Master data, Import, KH mới); không tự lập lịch | pay_term_error, supplier_pay_plan (raise), supplier_pay_create |
| B2 | Khóa dòng PO cố định; đổi số PO NCC đồng bộ tracking + sổ trả NCC + tờ khai; tab Kiểm tra liên kết (mồ côi) | order_line_key, with_line_keys, line_keys_of, rename_supplier_po, data_orphans, table_has_col |
| B3 | Tờ khai: cột "Dòng PO NCC" (tự gợi ý mã + SL); thuế/cước/VAT theo dòng, phần chưa nối chia theo trị giá | supplier_lines_ref, suggest_decl_links, decl_costs, save_declaration |
| B4 | Giá vốn thực từng item từ dữ liệu gốc; lãi thực PO dùng chung | item_landed_cost, po_profit_actual |
| B5 | Đối soát công nợ theo PO + cờ lệch (Báo cáo quản trị) | po_reconcile |
| B6 | Sửa/xóa 6 bảng tiền ghi trước/sau vào crm_audit | MONEY_TABLES, _money_before, _QueryProxy, audit |

Thay đổi số liệu có chủ đích (đã duyệt hash trong tests-erp/test_financial_immutability.py):
- Lãi thực: PO NCC chưa có lịch trả dùng giá trị PO NCC (trước: bỏ sót → lãi thực cao hơn thật).
- Tờ khai thuế 0 / cước 0 vẫn tính là số thực (trước: giữ số dự kiến).

## Kiểm chéo
| Hàm sửa | Nơi gọi / tab | Kiểm |
|---|---|---|
| follow_from_crm_po | Lưu PO khách (Quản lý PO) | FL001–004; import sheet (follow_save_lines) không đổi |
| supplier_pay_plan/create | Đặt hàng NCC (có try), nút tạo lịch (Sổ trả NCC) | SP01–SP10, SP09b/c |
| Master data lưu / import | Khách + NCC | chỉ chặn dòng có điều khoản ĐỔI; dữ liệu cũ sai chỉ cảnh báo |
| _QueryProxy / audit | Mọi lệnh ghi | AU01–04 + toàn bộ test ghi fakedb |
| create_supplier_pos | 3 nút lưu PO | rename_supplier_po + rollback; LK04, DI012 |
| save_declaration / render_customs_decl | Invoice(HQ) › Tờ khai | DI001–013, DL01–08 |
| po_profit_actual / report_data | Báo cáo quản trị | PP001–005, DL05–08, property bảo toàn thuế/cước |
| test_sti_reference_visual_100 | guard giao diện | thêm DATA_CHANGES_20261106 (chỉ các hàm trên), mọi hàm khác vẫn khóa |

## Bằng chứng
- `pytest tests-audit tests-erp`: 3952 đạt, 0 lỗi (gồm 35 test mới).
- E2E staging (AppTest thật, 4 vai trò): 56/56 PASS – audit/evidence/E2_staging_mot-du-lieu-goc.json (hộp lỗi Drive ở Hóa đơn & Chứng từ = OAuth giả trong môi trường test).
- Ghi thật staging DBW: 8/9 như mốc (DBW-007 = bằng chứng race khi không khóa, DBW-009 có khóa PASS) – audit/evidence/DBW_staging_mot-du-lieu-goc.json.
- Dữ liệu staging: đối soát 7 PO, 0 cờ; mồ côi 2 (1 công nợ không có PO, 1 tracking NCC không có PO NCC).

## Còn lại
- **Anh chạy `sql/20261106_mot_du_lieu_goc.sql`** trên staging (SQL Editor). Chưa chạy thì app vẫn chạy: chưa lưu nối dòng tờ khai, line_key, nhật ký trước/sau ghi vào cột detail (cắt 500 ký tự). Danh sách SQL: sql/CHAY_TREN_STAGING.md; kiểm lại: tests-audit/staging_sql_probe.py.
- RLS bằng anon key: CHƯA KIỂM. Máy anh không ra được Supabase (proxy 403), và không được chép key lên cloud. Cách làm: thêm SUPABASE_ANON_KEY vào biến môi trường của cloud environment, hoặc anh tự chạy script khi có mạng.
- Race nhiều tiến trình (nhiều instance Streamlit) vẫn còn; khóa hiện tại chỉ trong 1 tiến trình.
- Đổi số PO khách (crm_rename_unlinked_stock_po) chưa đổi crm_customs_decl.customer_pos (tờ khai xuất).

## Backup
staging 78b05ce → /mnt/project-files/backup/staging_78b05ce_truoc-merge-mot-du-lieu-goc + branch backup/staging-78b05ce-truoc-mot-du-lieu-goc.
