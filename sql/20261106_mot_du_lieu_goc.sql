-- MỘT DỮ LIỆU GỐC (06/11/2026). Chạy 1 lần trong Supabase SQL Editor của STAGING. Chạy lại không sao (IF NOT EXISTS).
-- Không xóa / sửa dữ liệu nào, chỉ THÊM cột + chỉ mục. App tự nhận: chưa chạy file này thì app vẫn chạy như cũ.

-- 1) Dòng tờ khai nhập ↔ dòng PO NCC: thuế NK, VAT, cước của từng dòng tờ khai tính đúng vào item / PO khách
alter table if exists crm_customs_lines add column if not exists supplier_po text;
alter table if exists crm_customs_lines add column if not exists supplier_line_key text;
create index if not exists crm_customs_lines_sup_idx on crm_customs_lines (supplier_po, supplier_line_key);

-- 2) Khóa dòng cố định cho dòng PO khách / PO NCC (lưu lại PO không đổi khóa -> các bảng khác trỏ vào không bị mồ côi)
alter table if exists db_customer_orders add column if not exists line_key text;
alter table if exists db_supplier_orders add column if not exists line_key text;
create index if not exists db_customer_orders_line_key_idx on db_customer_orders (line_key);
create index if not exists db_supplier_orders_line_key_idx on db_supplier_orders (line_key);

-- 3) Nhật ký: giá trị TRƯỚC / SAU khi sửa, xóa bảng tiền (công nợ, trả NCC, PO, tờ khai)
alter table if exists crm_audit add column if not exists before_data jsonb;
alter table if exists crm_audit add column if not exists after_data jsonb;

notify pgrst, 'reload schema';
