-- Additive setup. Only the trusted server may access this ledger.
create table public.crm_company_expenses (
 id bigint generated always as identity primary key,
 expense_date date not null,
 customer text not null check(length(trim(customer)) > 0),
 customer_po text not null default '',
 cost_group text not null,
 category text not null check(category in ('Vận chuyển','Comm','Quà tặng','Công tác','Taxi','Ăn uống','Chế tài','Mua hàng của nhà cung cấp','Khác')),
 detail text not null check(length(trim(detail)) > 0),
 quantity numeric not null check(quantity > 0 and quantity < 1e9),
 unit_amount numeric not null check(unit_amount >= 0 and unit_amount < 1e15),
 amount numeric generated always as (round(quantity * unit_amount, 0)) stored,
 scope text not null default 'Chờ đối soát' check(scope in ('Chờ đối soát','Chi bổ sung','Đã trong giá vốn PO','Vận chuyển thực tế đã chốt PO')),
 reference text not null default '',
 bill_image text check(length(bill_image) <= 2666668),
 batch_key text not null,
 line_no integer not null,
 created_by text not null,
 created_at timestamptz not null default now(),
 unique(batch_key,line_no),
 check(quantity * unit_amount < 1e15),
 check(scope <> 'Đã trong giá vốn PO' or length(trim(reference)) > 0),
 check(scope <> 'Vận chuyển thực tế đã chốt PO' or (category='Vận chuyển' and length(trim(customer_po))>0 and customer <> 'Toàn công ty')),
 check(not (category='Vận chuyển' and length(trim(customer_po))>0 and scope='Chi bổ sung'))
);
alter table public.crm_company_expenses enable row level security;
revoke all on public.crm_company_expenses from public, anon, authenticated, service_role;
grant select, insert, update on public.crm_company_expenses to service_role;
revoke all on sequence public.crm_company_expenses_id_seq from public,anon,authenticated,service_role;
grant usage, select on sequence public.crm_company_expenses_id_seq to service_role;
create index on public.crm_company_expenses(expense_date,customer);

create table public.crm_company_expense_audit (
 id bigint generated always as identity primary key,
 expense_id bigint not null references public.crm_company_expenses(id),
 actor text not null,
 before_data jsonb,
 after_data jsonb not null,
 changed_at timestamptz not null default now()
);
alter table public.crm_company_expense_audit enable row level security;
revoke all on public.crm_company_expense_audit from public, anon, authenticated, service_role;
grant select,insert on public.crm_company_expense_audit to service_role;
revoke all on sequence public.crm_company_expense_audit_id_seq from public,anon,authenticated,service_role;
grant usage,select on sequence public.crm_company_expense_audit_id_seq to service_role;

create function public.crm_log_company_expense() returns trigger
language plpgsql security invoker set search_path = '' as $$
begin
 if TG_OP = 'UPDATE' and (to_jsonb(new) - 'scope' - 'amount' - 'category') is distinct from (to_jsonb(old) - 'scope' - 'amount' - 'category') then
   raise exception 'Expense details are immutable';
 end if;
 insert into public.crm_company_expense_audit(expense_id,actor,before_data,after_data)
 values(new.id,coalesce(nullif(current_setting('app.expense_actor',true),''),new.created_by),
 case when TG_OP='UPDATE' then to_jsonb(old)-'bill_image' else null end,to_jsonb(new)-'bill_image');
 return new;
end $$;
revoke all on function public.crm_log_company_expense() from public,anon,authenticated;
create trigger crm_company_expense_log after insert or update on public.crm_company_expenses
 for each row execute function public.crm_log_company_expense();

create function public.crm_reconcile_company_expenses(p_rows jsonb,p_scope text,p_actor text)
returns integer language plpgsql security invoker set search_path = '' as $$
declare r jsonb; n integer; expected integer;
begin
 if p_scope not in ('Chờ đối soát','Chi bổ sung','Đã trong giá vốn PO','Vận chuyển thực tế đã chốt PO') then raise exception 'Invalid scope'; end if;
 expected := jsonb_array_length(p_rows);
 if expected = 0 or expected > 10000 then raise exception 'Invalid selection'; end if;
 if (select count(distinct (x->>'id')::bigint) from jsonb_array_elements(p_rows) x) <> expected then raise exception 'Duplicate ids'; end if;
 perform set_config('app.expense_actor',p_actor,true);
 -- Stable locking order prevents deadlocks across concurrent bulk classifications.
 perform id from public.crm_company_expenses where id in (select (x->>'id')::bigint from jsonb_array_elements(p_rows) x) order by id for update;
 update public.crm_company_expenses e set scope=p_scope
 from jsonb_array_elements(p_rows) x where e.id=(x->>'id')::bigint and e.scope=x->>'scope';
 get diagnostics n = row_count;
 if n <> expected then raise exception 'Stale expense selection'; end if;
 return n;
end $$;
revoke all on function public.crm_reconcile_company_expenses(jsonb,text,text) from public,anon,authenticated;
grant execute on function public.crm_reconcile_company_expenses(jsonb,text,text) to service_role;

create unique index crm_company_expense_source_unique on public.crm_company_expenses
 (expense_date,lower(trim(customer)),lower(trim(detail)),quantity,unit_amount,reference);
create function public.crm_classify_company_expenses(p_rows jsonb,p_category text,p_actor text)
returns integer language plpgsql security invoker set search_path='' as $$
declare n integer; expected integer;
begin
 expected:=jsonb_array_length(p_rows);
 if expected=0 or expected>10000 or
   (select count(distinct (x->>'id')::bigint) from jsonb_array_elements(p_rows) x) <> expected then
   raise exception 'Invalid selection';
 end if;
 perform set_config('app.expense_actor',p_actor,true);
 perform id from public.crm_company_expenses where id in
   (select (x->>'id')::bigint from jsonb_array_elements(p_rows) x) order by id for update;
 update public.crm_company_expenses e set category=p_category from jsonb_array_elements(p_rows) x
   where e.id=(x->>'id')::bigint and e.category=x->>'category';
 get diagnostics n=row_count;
 if n <> expected then raise exception 'Stale selection'; end if;
 return n;
end $$;
revoke all on function public.crm_classify_company_expenses(jsonb,text,text) from public,anon,authenticated;
grant execute on function public.crm_classify_company_expenses(jsonb,text,text) to service_role;

create function public.crm_company_expense_snapshot() returns jsonb
language sql stable security invoker set search_path='' as $$
 select coalesce(jsonb_agg(to_jsonb(q) order by q.id),'[]'::jsonb) from
 (select id,expense_date,customer,customer_po,cost_group,category,detail,
 quantity::text,unit_amount::text,amount::text,scope,reference,batch_key,line_no,created_by,created_at
 from public.crm_company_expenses) q;
$$;
revoke all on function public.crm_company_expense_snapshot() from public,anon,authenticated;
grant execute on function public.crm_company_expense_snapshot() to service_role;
