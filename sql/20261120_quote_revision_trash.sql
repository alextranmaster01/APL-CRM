create table if not exists public.crm_quote_revision_trash (
  customer text not null,
  quote_no text not null,
  quote_date text not null,
  archived_at timestamptz not null default now(),
  archived_by text not null,
  primary key (customer, quote_no, quote_date)
);
alter table public.crm_quote_revision_trash enable row level security;
revoke all on public.crm_quote_revision_trash from public, anon, authenticated;
grant select, insert, delete on public.crm_quote_revision_trash to service_role;

create or replace function public.crm_set_quote_revision_trash(
  p_customer text, p_quote_no text, p_quote_date text, p_actor text, p_trash boolean
) returns boolean
language plpgsql security invoker set search_path = ''
as $$
declare
  actor_role text;
  base_number text := pg_catalog.regexp_replace(pg_catalog.lower(p_quote_no), '-r[0-9]+$', '');
  changed boolean;
begin
  select u.role into actor_role from public.crm_users u
  where u.username = p_actor and upper(coalesce(u.active, 'Y')) not in ('N', 'FALSE', '0');
  if actor_role is null or actor_role not in ('Giám đốc', 'Admin') then
    raise exception 'Không có quyền quản lý Thùng rác báo giá';
  end if;
  if p_trash then
    lock table public.crm_quotations_log, public.crm_quote_outcomes,
      public.db_customer_orders, public.crm_po_quote_links in share mode;
    if not exists (select 1 from public.crm_quotations_log q
        where (q.customer, q.quote_no, q.date) = (p_customer, p_quote_no, p_quote_date)
          and coalesce(q.history_id, '') not like 'IMP-%') then
      raise exception 'Không tìm thấy phiên bản báo giá đã chọn';
    end if;
    if exists (select 1 from public.crm_quote_outcomes o
        where lower(trim(o.customer)) = lower(trim(p_customer))
          and regexp_replace(lower(trim(o.quote_no)), '-r[0-9]+$', '') = base_number) then
      raise exception 'Báo giá đã có kết quả Trúng/Trượt';
    end if;
    if exists (select 1 from public.db_customer_orders o
        where lower(trim(o.customer)) = lower(trim(p_customer))
          and regexp_replace(lower(trim(o.quote_ref)), '-r[0-9]+$', '') = base_number)
      or exists (select 1 from public.crm_po_quote_links l
        where lower(trim(l.customer_key)) = lower(trim(p_customer))
          and (regexp_replace(lower(trim(l.quote_no)), '-r[0-9]+$', '') = base_number
            or l.history_id in (select q.history_id from public.crm_quotations_log q
                where (q.customer, q.quote_no, q.date) = (p_customer, p_quote_no, p_quote_date)))) then
      raise exception 'Báo giá đã liên kết PO';
    end if;
    insert into public.crm_quote_revision_trash(customer, quote_no, quote_date, archived_by)
      values (p_customer, p_quote_no, p_quote_date, p_actor) on conflict do nothing;
    changed := found;
  else
    delete from public.crm_quote_revision_trash r
      where (r.customer, r.quote_no, r.quote_date) = (p_customer, p_quote_no, p_quote_date);
    changed := found;
  end if;
  if changed then
    insert into public.crm_audit(ts, username, role, action, tbl, detail)
      values (now()::text, p_actor, actor_role,
              case when p_trash then 'Đưa phiên bản vào Thùng rác' else 'Khôi phục phiên bản báo giá' end,
              'crm_quote_revision_trash', concat_ws(' · ', p_customer, p_quote_no, p_quote_date));
  end if;
  return changed;
end;
$$;
revoke all on function public.crm_set_quote_revision_trash(text,text,text,text,boolean) from public, anon, authenticated;
grant execute on function public.crm_set_quote_revision_trash(text,text,text,text,boolean) to service_role;
