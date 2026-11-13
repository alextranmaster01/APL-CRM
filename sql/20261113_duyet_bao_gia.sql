-- T05 DUYỆT BÁO GIÁ LÃI THẤP (13/11/2026). Chạy STAGING trước (sql/CHAY_TREN_STAGING.md), rồi MAIN. Chạy lại không sao.
-- Không xóa / sửa dữ liệu cũ. Chưa chạy file này -> app chạy như cũ (tính năng TẮT).
-- Mặc định TẮT: Giám đốc bật ở Người dùng › Phân quyền › "Duyệt báo giá lãi thấp".

create table if not exists crm_settings (
  key        text primary key,
  value      text,
  updated_at timestamptz not null default now()
);
alter table crm_settings enable row level security;
insert into crm_settings (key, value) values
  ('quote_approval_enabled', 'false'),
  ('quote_approval_min_pct', '10'),
  ('quote_approval_scope',   'total')
on conflict (key) do nothing;

-- Mỗi lần Giám đốc Duyệt / Từ chối = 1 dòng (không sửa, không xóa -> lịch sử đầy đủ). sig = chữ ký nội dung bản báo giá.
create table if not exists crm_quote_approvals (
  id          bigserial primary key,
  customer    text not null,
  quote_no    text not null,
  sig         text not null,
  pct         numeric,
  status      text not null check (status in ('approved', 'rejected')),
  reason      text,
  decided_by  text,
  decided_at  text,
  created_at  timestamptz not null default now(),
  check (status = 'approved' or coalesce(btrim(reason), '') <> '')
);
create index if not exists crm_quote_approvals_cq on crm_quote_approvals (lower(customer), upper(quote_no));
alter table crm_quote_approvals enable row level security;

notify pgrst, 'reload schema';
