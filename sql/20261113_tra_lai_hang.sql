-- T08 TRẢ LẠI HÀNG / GIẢM GIÁ hàng bán + hàng mua (MISA M04-03, M05-03). 13/11/2026.
-- Chạy STAGING trước, kiểm xong mới chạy MAIN (Supabase › SQL Editor › dán › Run). Chạy lại không sao, chỉ THÊM, không sửa/xóa dữ liệu cũ.
-- Chưa chạy file này: app ẩn phần Trả hàng, báo cáo giữ nguyên như cũ.
create table if not exists crm_returns (
  id          bigserial primary key,
  kind        text not null check (kind in ('sale', 'purchase')),   -- sale = khách trả / giảm giá bán; purchase = trả NCC / NCC giảm giá
  po_no       text not null,              -- PO khách (sale) hoặc PO NCC (purchase)
  customer_po text,                        -- PO khách chịu điều chỉnh lãi
  customer    text,
  item_code   text,                        -- rỗng = giảm giá cả PO (qty = 0)
  qty         numeric not null default 0 check (qty >= 0),
  unit_price  numeric not null default 0,  -- đơn giá dòng theo tiền tệ gốc
  amount      numeric not null default 0 check (amount >= 0),
  currency    text not null default 'VND',
  rate        numeric not null default 1 check (rate > 0),
  amount_vnd  numeric not null default 0 check (amount_vnd >= 0),
  reason      text,
  doc_date    date not null,
  created_by  text,
  created_at  timestamptz not null default now(),
  deleted     boolean not null default false,
  deleted_by  text,
  deleted_at  text
);
alter table crm_returns add column if not exists customer_po text;
alter table crm_returns add column if not exists amount_vnd numeric not null default 0;
alter table crm_returns add column if not exists deleted_by text;
alter table crm_returns add column if not exists deleted_at text;
create index if not exists crm_returns_po_idx on crm_returns (upper(btrim(po_no)));
create index if not exists crm_returns_cpo_idx on crm_returns (upper(btrim(customer_po)));
alter table crm_returns enable row level security;   -- anon không đọc / ghi (app dùng key server)

notify pgrst, 'reload schema';
