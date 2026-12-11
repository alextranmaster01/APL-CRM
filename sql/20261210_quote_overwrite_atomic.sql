-- Run only in the intended environment after a schema/dossier compatibility check.
-- SECURITY INVOKER: no grants on production quotation or backup data are expanded.
begin;
create table if not exists public.crm_quotation_overwrite_backup (
  backup_id bigint generated always as identity primary key,
  history_id text not null,
  quote_no text not null,
  actor text not null,
  backed_up_at timestamptz not null default clock_timestamp(),
  rows_before jsonb not null
);
alter table public.crm_quotation_overwrite_backup enable row level security;
revoke all on public.crm_quotation_overwrite_backup from public, anon, authenticated;
grant insert, select on public.crm_quotation_overwrite_backup to service_role;
grant usage, select on sequence public.crm_quotation_overwrite_backup_backup_id_seq to service_role;

create or replace function public.crm_quote_overwrite_v1(
  p_history_id text, p_actor text, p_expected jsonb, p_rows jsonb
) returns jsonb
language plpgsql security invoker
set search_path = pg_catalog, public
as $fn$
declare
  before_rows jsonb;
  expected_rows jsonb;
  chosen_no text;
  chosen_customer text;
  chosen_date date;
  lock_day date;
  affected_count integer;
  backup_key bigint;
  col_list text;
  row_fields text;
  update_fields text;
  allowed constant text[] := array[
    'history_id','date','quote_no','customer','item_code','item_name','specs','qty','unit_price',
    'total_price_vnd','profit_vnd','buying_price_rmb','total_buying_price_rmb','exchange_rate',
    'buying_price_vnd','total_buying_price_vnd','ap_price_vnd','ap_total_price_vnd','gap',
    'end_user_pct','buyer_pct','import_tax_pct','vat_pct','vat_money','transportation',
    'management_fee_pct','payback_pct','profit_pct_display','total_cogs_vnd','supplier_name',
    'leadtime','sku','cust_item_code','vat_in_pct','category','created_by','config_data'];
begin
  if nullif(btrim(p_history_id),'') is null or p_history_id like 'IMP-%'
     or nullif(btrim(p_actor),'') is null
     or jsonb_typeof(p_expected) is distinct from 'array' or jsonb_typeof(p_rows) is distinct from 'array'
     or jsonb_array_length(p_expected) not between 1 and 2000
     or jsonb_array_length(p_rows) not between 1 and 2000 then
    raise exception 'Dữ liệu ghi đè không hợp lệ';
  end if;
  -- Match the existing recovery/PO-rename write guard before taking the table
  -- lock. Never block while holding one lock and waiting for the other.
  if not pg_try_advisory_xact_lock(hashtext('crm_rename_customer_po')) then
    raise exception 'Dữ liệu ERP đang được cập nhật. Chưa ghi đè; hãy thử lại.'
      using errcode = '55P03';
  end if;
  begin
    lock table public.crm_quotations_log in share row exclusive mode nowait;
  exception when lock_not_available then
    raise exception 'Đang có phiên lưu báo giá khác. Chưa ghi đè; hãy thử lại.'
      using errcode = '55P03';
  end;
  select jsonb_agg(to_jsonb(q) order by q.winrate_row_id), min(q.quote_no), min(q.customer),
         min(q.date::date) into before_rows, chosen_no, chosen_customer, chosen_date
    from public.crm_quotations_log q where q.history_id=p_history_id;
  select jsonb_agg(to_jsonb(r) order by r.winrate_row_id) into expected_rows
    from jsonb_populate_recordset(null::public.crm_quotations_log, p_expected) r;
  if before_rows is null or before_rows is distinct from expected_rows then
    raise exception 'Báo giá đã thay đổi. Hãy mở lại trước khi ghi đè.';
  end if;
  if chosen_date is null or exists (
    select 1 from jsonb_array_elements(before_rows) v
    where v->>'quote_no' is distinct from chosen_no or v->>'customer' is distinct from chosen_customer
       or (v->>'date')::date is distinct from chosen_date or v->>'winrate_row_id' is null
  ) then raise exception 'Không xác định duy nhất hồ sơ và ngày báo giá'; end if;
  if to_regclass('public.crm_settings') is not null then
    select nullif(value::text,'')::date into lock_day from public.crm_settings where key='period_locked_until' for share;
    if chosen_date <= lock_day then raise exception 'Kỳ của báo giá đã khóa'; end if;
  end if;
  if exists (
    select 1 from jsonb_array_elements(p_rows) v
    where jsonb_typeof(v) <> 'object' or v->>'history_id' is distinct from p_history_id
       or v->>'quote_no' is distinct from chosen_no or v->>'customer' is distinct from chosen_customer
       or (v->>'date')::date is distinct from chosen_date
       or exists(select 1 from jsonb_object_keys(v) k where not k=any(allowed))
       or not (v ?& allowed)
  ) then raise exception 'Bản ghi mới không đúng định danh hồ sơ'; end if;
  insert into public.crm_quotation_overwrite_backup(history_id,quote_no,actor,rows_before)
    values(p_history_id,chosen_no,p_actor,before_rows) returning backup_id into backup_key;
  -- Preserve old row IDs for matching item identities (duplicates matched in order).
  select string_agg(format('%I',c),', '),string_agg(format('r.%I',c),', '),
         string_agg(format('%I=src.%I',c,c),', ')
    into col_list,row_fields,update_fields from unnest(allowed) c;
  execute format($stmt$
    with old as (
      select q.winrate_row_id, q.item_code, q.item_name, q.specs,
             row_number() over (partition by q.item_code,q.item_name,q.specs order by q.winrate_row_id) as nth
      from public.crm_quotations_log q where q.history_id=$2
    ), incoming as (
      select %2$s, row_number() over (partition by r.item_code,r.item_name,r.specs order by j.ord) as nth,
             j.ord
      from jsonb_array_elements($1) with ordinality j(v,ord)
      cross join lateral jsonb_populate_record(null::public.crm_quotations_log,j.v) r
    ), src as (
      select incoming.*, old.winrate_row_id as previous_id
      from incoming left join old on old.item_code is not distinct from incoming.item_code
        and old.item_name is not distinct from incoming.item_name and old.specs is not distinct from incoming.specs and old.nth=incoming.nth
    ), updated as (
      update public.crm_quotations_log as q set %3$s from src
      where src.previous_id=q.winrate_row_id and q.history_id=$2 returning q.winrate_row_id
    ), removed as (
      delete from public.crm_quotations_log q where q.history_id=$2
      and not exists(select 1 from src where src.previous_id=q.winrate_row_id) returning q.winrate_row_id
    ), added as (
      insert into public.crm_quotations_log(%1$s)
      select %2$s from src r where r.previous_id is null order by r.ord returning winrate_row_id
    )
    select (select count(*) from updated)+(select count(*) from added)
  $stmt$, col_list,row_fields,update_fields) into affected_count using p_rows,p_history_id;
  if affected_count <> jsonb_array_length(p_rows) then raise exception 'Số dòng ghi không đúng'; end if;
  return jsonb_build_object('history_id',p_history_id,'rows',affected_count,'backup_id',backup_key);
end;
$fn$;
revoke all on function public.crm_quote_overwrite_v1(text,text,jsonb,jsonb) from public, anon, authenticated;
grant execute on function public.crm_quote_overwrite_v1(text,text,jsonb,jsonb) to service_role;
notify pgrst, 'reload schema';
commit;
