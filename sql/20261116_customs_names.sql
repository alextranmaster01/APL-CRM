-- 16/11/2026: 1 bảng gốc "English name for customs" theo mã hàng (nhập 1 lần ở Báo giá/PO, mọi tab dùng chung).
-- Thêm mới, không đụng bảng cũ. Chỉ server (service_role) đọc/ghi.
create table if not exists public.crm_customs_names (
  item_key text primary key check (length(trim(item_key)) > 0),
  item_code text not null default '',
  item_name text not null default '',
  customs_name text not null default '',
  updated_by text not null default '',
  updated_at timestamptz not null default now()
);
alter table public.crm_customs_names enable row level security;
revoke all on public.crm_customs_names from public, anon, authenticated;
grant select, insert, update, delete on public.crm_customs_names to service_role;
notify pgrst, 'reload schema';
