-- T04 PHIẾU THU (13/11/2026): thu nhiều lần / cấn trừ nhiều HĐ / thu vượt -> trả trước. Chạy STAGING trước, rồi MAIN.
-- Supabase › SQL Editor › dán › Run. Chạy lại không sao. Chỉ THÊM bảng mới, không sửa / xóa dữ liệu cũ (crm_payments giữ nguyên).
-- Chưa chạy file này: app vẫn chạy như cũ (mục 💵 Phiếu thu chỉ hiện hướng dẫn).
-- payment_id rỗng = dòng TRẢ TRƯỚC của khách (thu vượt: amount_vnd > 0; dùng cấn trừ HĐ sau: amount_vnd < 0).
create table if not exists crm_receipts (
  id          bigserial primary key,
  receipt_no  text not null,
  payment_id  bigint,
  po_no       text default '',
  partner     text not null,
  amount      numeric not null default 0,
  currency    text not null default 'VND',
  rate        numeric not null default 1,
  amount_vnd  numeric not null default 0,
  receipt_date date not null,
  method      text default '',
  note        text default '',
  created_by  text default '',
  created_at  timestamptz not null default now(),
  deleted     boolean not null default false
);
alter table crm_receipts add column if not exists receipt_no text;
alter table crm_receipts add column if not exists deleted boolean not null default false;
create index if not exists crm_receipts_payment_idx on crm_receipts (payment_id) where not deleted;
create index if not exists crm_receipts_partner_idx on crm_receipts (partner) where not deleted;
create index if not exists crm_receipts_no_idx on crm_receipts (receipt_no);
alter table crm_receipts enable row level security;   -- như các bảng khác: app dùng key server

-- Không cho xóa hẳn: xóa phiếu thu = đánh dấu deleted (giữ vết kiểm toán)
create or replace function crm_receipts_no_delete() returns trigger language plpgsql set search_path = public as $$
begin raise exception 'Không xóa hẳn phiếu thu – đánh dấu deleted = true'; end $$;
drop trigger if exists crm_receipts_no_delete on crm_receipts;
create trigger crm_receipts_no_delete before delete on crm_receipts for each row execute function crm_receipts_no_delete();

notify pgrst, 'reload schema';
