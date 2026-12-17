-- 12/12 CHI CHO DB LOCAL (CHUA CHAY - cho anh Alex duyet).
-- Ly do: service_role o local KHONG co BYPASSRLS (khac Supabase) -> 2 bang moi co RLS ma khong co policy:
--   crm_target_prices: "permission denied" (Master data > Gia target loi)
--   crm_quotation_overwrite_backup: insert bi RLS chan -> Ghi de bao gia bao loi (khong mat du lieu, rollback).
-- Theo mau policy local_delivery_* da co. Khong doi cot, khong dong vao du lieu.
begin;
grant select, insert, update, delete on public.crm_target_prices to service_role;
grant usage, select on all sequences in schema public to service_role;
drop policy if exists local_target_all on public.crm_target_prices;
create policy local_target_all on public.crm_target_prices for all to service_role using (true) with check (true);
drop policy if exists local_qob_read on public.crm_quotation_overwrite_backup;
drop policy if exists local_qob_insert on public.crm_quotation_overwrite_backup;
create policy local_qob_read on public.crm_quotation_overwrite_backup for select to service_role using (true);
create policy local_qob_insert on public.crm_quotation_overwrite_backup for insert to service_role with check (true);
commit;
notify pgrst, 'reload schema';
