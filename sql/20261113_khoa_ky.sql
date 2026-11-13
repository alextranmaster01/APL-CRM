-- T06 KHÓA KỲ (13/11/2026). Chạy 1 lần trong Supabase SQL Editor (STAGING trước, rồi MAIN). Chạy lại không sao.
-- Không xóa / sửa dữ liệu nào. Chưa đặt ngày khóa (period_locked_until rỗng) = không khóa gì (như cũ).
-- Chặn ở DATABASE: tạo / sửa / xóa chứng từ có ngày <= ngày khóa -> lỗi "Kỳ đến dd/mm/yyyy đã khóa – nhờ Giám đốc mở khóa".
-- Ngày chứng từ: PO khách / PO NCC = order_date; crm_payments = invoice_date (phần HĐ) + payment_date (phần thu);
-- crm_supplier_payments = paid_date (chỉ dòng 'Đã trả'); crm_company_expenses = expense_date; tờ khai = reg_date (dòng tờ khai theo decl_no).

create table if not exists crm_settings (
  key        text primary key,
  value      text not null default '',
  updated_by text,
  updated_at timestamptz not null default now()
);
alter table crm_settings enable row level security;   -- app dùng key server; anon không đọc / ghi được
insert into crm_settings (key, value) values ('period_locked_until', '') on conflict (key) do nothing;

-- Đọc ngày dạng text: dd/mm/YYYY | YYYY-mm-dd(...) ; sai -> null
create or replace function crm_try_date(v text) returns date language plpgsql immutable set search_path = public as $$
begin
  v := left(btrim(coalesce(v, '')), 10);
  if v ~ '^\d{4}-\d{2}-\d{2}$' then return v::date; end if;
  if v ~ '^\d{1,2}/\d{1,2}/\d{4}$' then return to_date(v, 'DD/MM/YYYY'); end if;
  return null;
exception when others then return null;
end $$;

create or replace function crm_period_locked_until() returns date language sql stable set search_path = public as $$
  select crm_try_date(value) from crm_settings where key = 'period_locked_until'
$$;

-- Ngày chứng từ của 1 dòng theo bảng; part = 'all' | 'inv' (phần HĐ) | 'pay' (phần thu, crm_payments)
create or replace function crm_doc_date(tbl text, r jsonb, part text default 'all') returns date language plpgsql stable set search_path = public as $$
begin
  case tbl
    when 'db_customer_orders', 'db_supplier_orders' then return crm_try_date(r->>'order_date');
    when 'crm_payments' then
      if part = 'inv' then return crm_try_date(r->>'invoice_date'); end if;
      if part = 'pay' then return crm_try_date(r->>'payment_date'); end if;
      return least(crm_try_date(r->>'invoice_date'), crm_try_date(r->>'payment_date'));
    when 'crm_supplier_payments' then
      if btrim(coalesce(r->>'status', '')) <> 'Đã trả' then return null; end if;
      return crm_try_date(r->>'paid_date');
    when 'crm_company_expenses' then return crm_try_date(r->>'expense_date');
    when 'crm_customs_decl' then return crm_try_date(r->>'reg_date');
    when 'crm_customs_lines' then
      return (select crm_try_date(d.reg_date) from crm_customs_decl d where d.decl_no = btrim(r->>'decl_no') limit 1);
    else return null;
  end case;
end $$;

create or replace function crm_period_lock_guard() returns trigger language plpgsql set search_path = public as $$
declare
  lk date := crm_period_locked_until();
  o jsonb; n jsonb; chg text[]; pay_only boolean; inv_only boolean; msg text;
begin
  if lk is null then return coalesce(new, old); end if;
  msg := 'Kỳ đến ' || to_char(lk, 'DD/MM/YYYY') || ' đã khóa – nhờ Giám đốc mở khóa';
  if tg_op = 'INSERT' then
    if crm_doc_date(tg_table_name, to_jsonb(new)) <= lk then raise exception '%', msg using errcode = 'P0001'; end if;
    return new;
  end if;
  o := to_jsonb(old);
  if tg_op = 'DELETE' then
    if crm_doc_date(tg_table_name, o) <= lk then raise exception '%', msg using errcode = 'P0001'; end if;
    return old;
  end if;
  n := to_jsonb(new);
  select array_agg(k) into chg from jsonb_object_keys(n) k
   where k not in ('id', 'created_at', 'updated_at') and coalesce(n->>k, '') is distinct from coalesce(o->>k, '');
  if chg is null then return new; end if;                       -- ghi lại y hệt
  if tg_table_name = 'crm_payments' then
    pay_only := chg <@ array['payment_status', 'payment_date'];
    inv_only := not (chg && array['payment_status', 'payment_date']);
    if (not pay_only and (crm_doc_date(tg_table_name, o, 'inv') <= lk or crm_doc_date(tg_table_name, n, 'inv') <= lk))
       or (not inv_only and (crm_doc_date(tg_table_name, o, 'pay') <= lk or crm_doc_date(tg_table_name, n, 'pay') <= lk)) then
      raise exception '%', msg using errcode = 'P0001';
    end if;
    return new;
  end if;
  if crm_doc_date(tg_table_name, o) <= lk or crm_doc_date(tg_table_name, n) <= lk then raise exception '%', msg using errcode = 'P0001'; end if;
  return new;
end $$;

do $$ declare t text; begin
  foreach t in array array['db_customer_orders', 'db_supplier_orders', 'crm_payments', 'crm_supplier_payments',
                           'crm_company_expenses', 'crm_customs_decl', 'crm_customs_lines'] loop
    if to_regclass('public.' || t) is not null then
      execute format('drop trigger if exists trg_period_lock on public.%I', t);
      execute format('create trigger trg_period_lock before insert or update or delete on public.%I for each row execute function crm_period_lock_guard()', t);
    end if;
  end loop;
end $$;

revoke execute on function crm_period_lock_guard() from anon, authenticated, public;
notify pgrst, 'reload schema';

-- Kiểm tra nhanh:  select crm_period_locked_until();
-- Khóa đến 31/10/2026 (nên làm trên app, trang Người dùng › Phân quyền):
--   update crm_settings set value = '2026-10-31', updated_by = 'sql' where key = 'period_locked_until';
-- Mở khóa: update crm_settings set value = '' where key = 'period_locked_until';
