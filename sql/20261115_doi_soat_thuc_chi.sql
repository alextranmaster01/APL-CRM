-- ĐỐI SOÁT THỰC CHI ↔ DỰ KIẾN (15/11/2026). Supabase › SQL Editor › dán › Run. Chạy lại không sao.
-- Chỉ THÊM 2 bảng mới, không sửa / xoá dữ liệu cũ. Chưa chạy: app vẫn tính Thực chi & ghi nhận, chỉ chưa bấm Chốt tháng / Chấp nhận chênh lệch.

-- 1) Chốt ghi nhận tháng: mỗi item 1 dòng "Đã ghi nhận tháng X". Không xoá, không sửa số; mở khoá = đánh dấu voided (lưu người, lý do).
create table if not exists crm_cost_recognition (
  id          bigserial primary key,
  period      text not null check (period ~ '^\d{4}-\d{2}$'),
  customer    text not null default '',
  customer_po text not null default '',
  item_key    text not null,
  item_code   text not null default '',
  revenue     numeric not null default 0,
  cost        numeric not null default 0,
  paid_pct    numeric not null default 0,
  created_by  text not null default '',
  created_at  timestamptz not null default now(),
  voided      boolean not null default false,
  voided_by   text,
  void_reason text,
  voided_at   text
);
create unique index if not exists crm_cost_recognition_uq on crm_cost_recognition (period, upper(customer), upper(customer_po), item_key) where not voided;
create index if not exists crm_cost_recognition_period on crm_cost_recognition (period);
alter table crm_cost_recognition enable row level security;

-- 2) Chênh lệch đã chấp nhận (phí ngân hàng, tỷ giá, làm tròn…): không phải tiền chi, chỉ đóng việc lệch.
create table if not exists crm_cost_adjustments (
  id          bigserial primary key,
  issue_key   text not null,
  customer    text not null default '',
  customer_po text not null default '',
  item        text not null default '',
  amount      numeric not null default 0,
  reason      text not null check (length(btrim(reason)) > 0),
  created_by  text not null default '',
  created_at  timestamptz not null default now(),
  voided      boolean not null default false,
  voided_by   text,
  void_reason text,
  voided_at   text
);
create index if not exists crm_cost_adjustments_key on crm_cost_adjustments (issue_key) where not voided;
alter table crm_cost_adjustments enable row level security;

-- Không xoá hẳn; chỉ được đổi voided false -> true (kèm người / lý do), các cột số liệu giữ nguyên.
create or replace function crm_cost_lock_guard() returns trigger language plpgsql set search_path = public as $$
begin
  if tg_op = 'DELETE' then raise exception 'Không xoá dòng đã chốt / đã chấp nhận – dùng Mở khoá (voided)'; end if;
  if old.voided then raise exception 'Dòng đã huỷ, không sửa được'; end if;
  if not new.voided or coalesce(btrim(new.void_reason), '') = '' or coalesce(btrim(new.voided_by), '') = ''
     or (to_jsonb(new) - array['voided','voided_by','void_reason','voided_at']) <> (to_jsonb(old) - array['voided','voided_by','void_reason','voided_at'])
  then raise exception 'Chỉ được mở khoá (voided = true, có người + lý do); không sửa số đã chốt'; end if;
  return new;
end $$;
drop trigger if exists crm_cost_recognition_guard on crm_cost_recognition;
create trigger crm_cost_recognition_guard before update or delete on crm_cost_recognition for each row execute function crm_cost_lock_guard();
drop trigger if exists crm_cost_adjustments_guard on crm_cost_adjustments;
create trigger crm_cost_adjustments_guard before update or delete on crm_cost_adjustments for each row execute function crm_cost_lock_guard();

notify pgrst, 'reload schema';
