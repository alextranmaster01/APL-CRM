-- 16/11/2026: thêm "Tên VAT" (tên tiếng Việt xuất hoá đơn) vào cùng bảng gốc theo mã hàng crm_customs_names. Chỉ thêm cột, không đụng dữ liệu.
alter table public.crm_customs_names add column if not exists vat_name text not null default '';
notify pgrst, 'reload schema';
