-- T10 TỒN KHO ÂM + KIỂM KÊ (13/11/2026). Chạy STAGING trước (sql/CHAY_TREN_STAGING.md), rồi MAIN. Chạy lại không sao.
-- Chỉ TẠO bảng mới, không xóa / sửa dữ liệu cũ. Chưa chạy file này: app chạy như cũ (chỉ cảnh báo, ẩn kiểm kê).

-- 1) Cấu hình: stock_negative = warn (mặc định, chỉ cảnh báo) | block (chặn chốt giao khi xuất vượt tồn)
create table if not exists crm_settings (
  key        text primary key,
  value      text not null default '',
  updated_by text,
  updated_at timestamptz not null default now()
);
insert into crm_settings (key, value) values ('stock_negative', 'warn') on conflict (key) do nothing;

-- 2) Phiếu kiểm kê: diff = actual_qty - system_qty; Giám đốc duyệt -> status approved + sinh dòng crm_stock_moves
create table if not exists crm_stock_counts (
  id          bigserial primary key,
  count_id    text not null,
  item_code   text not null,
  system_qty  numeric not null default 0,
  actual_qty  numeric not null default 0,
  diff        numeric not null default 0,
  reason      text,
  counted_by  text,
  date        date,
  status      text not null default 'pending',   -- pending | approved | rejected
  approved_by text,
  approved_at text,
  created_at  timestamptz not null default now()
);
create index if not exists crm_stock_counts_cid on crm_stock_counts (count_id);

-- 3) Dòng điều chỉnh tồn (chỉ THÊM, không sửa): qty có dấu (+ thừa / − thiếu)
create table if not exists crm_stock_moves (
  id         bigserial primary key,
  date       text,
  item_code  text not null,
  qty        numeric not null,
  kind       text,
  ref        text,
  created_by text,
  created_at timestamptz not null default now()
);
create index if not exists crm_stock_moves_item on crm_stock_moves (item_code);

alter table crm_settings enable row level security;
alter table crm_stock_counts enable row level security;
alter table crm_stock_moves enable row level security;
notify pgrst, 'reload schema';
