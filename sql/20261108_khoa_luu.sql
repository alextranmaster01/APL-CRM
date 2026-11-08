-- KHÓA LƯU DÙNG CHUNG + THU QUYỀN HÀM (08/11/2026). Chạy 1 lần trong Supabase SQL Editor. Chạy lại không sao.
-- Không xóa / sửa dữ liệu nào. App tự nhận: chưa chạy file này thì app vẫn chạy như cũ (chỉ khóa trong 1 tiến trình).

-- 1) Khóa lưu PO / báo giá trên DATABASE: 2 người (2 máy chủ / 2 tiến trình) lưu cùng 1 lúc phải xếp hàng, không ghi đè nhau.
create table if not exists crm_save_locks (
  lock_key   text primary key,
  owner      text not null,
  holder     text,
  expires_at timestamptz not null,
  created_at timestamptz not null default now()
);
alter table crm_save_locks enable row level security;   -- anon không đọc / ghi được (app dùng key server)

-- 2) Hàm hệ thống rls_auto_enable (SECURITY DEFINER) đang cho anon gọi qua API: thu quyền (cảnh báo bảo mật của Supabase).
do $$ begin
  if exists (select 1 from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='public' and p.proname='rls_auto_enable') then
    revoke execute on function public.rls_auto_enable() from anon, authenticated, public;
  end if;
  if exists (select 1 from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='public' and p.proname='crm_documents_no_delete') then
    alter function public.crm_documents_no_delete() set search_path = public;
  end if;
end $$;

notify pgrst, 'reload schema';
