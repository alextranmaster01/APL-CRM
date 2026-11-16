-- 16/11/2026: Mã HS + thuế NK theo mã hàng, cùng bảng gốc crm_customs_names (English name for customs / Tên VAT).
-- Chỉ THÊM cột, không đụng dữ liệu cũ. Chạy lại nhiều lần không sao.
alter table public.crm_customs_names add column if not exists hs_code text not null default '';
alter table public.crm_customs_names add column if not exists import_tax_pct numeric;
alter table public.crm_customs_names add column if not exists hs_note text not null default '';
notify pgrst, 'reload schema';
