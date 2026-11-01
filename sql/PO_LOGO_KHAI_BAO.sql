-- PO khách (01/11/2026): ghi hàng có logo không + khai báo HQ bằng phương án nào (DHL/OZ/SH/HABA/HANKYU/Other).
-- Chạy 1 lần trong Supabase SQL Editor. Chưa chạy thì app vẫn lưu PO bình thường, chỉ chưa lưu 2 cột này.
alter table db_customer_orders add column if not exists has_logo text;
alter table db_customer_orders add column if not exists customs_method text;
alter table db_supplier_orders add column if not exists has_logo text;
alter table db_supplier_orders add column if not exists customs_method text;
notify pgrst, 'reload schema';
