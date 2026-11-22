-- Auto backup (tools/auto_backup): bộ đếm thay đổi rẻ cho mỗi bảng public.
-- Script máy Alex gọi 5 phút/lần; chỉ tải bảng có số đếm đổi -> không tốn egress khi data đứng yên.
-- Chỉ đọc thống kê, không đụng dữ liệu. Chạy lại nhiều lần an toàn.
create or replace function public.apl_backup_fingerprint()
returns jsonb
language sql
stable
set search_path = pg_catalog
as $$
  select coalesce(jsonb_object_agg(relname, n_tup_ins + n_tup_upd + n_tup_del), '{}'::jsonb)
  from pg_stat_user_tables
  where schemaname = 'public';
$$;

revoke all on function public.apl_backup_fingerprint() from public, anon, authenticated;
grant execute on function public.apl_backup_fingerprint() to service_role;
