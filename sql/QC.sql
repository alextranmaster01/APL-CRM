-- Kiểm tra chất lượng hàng về (Đợt C, 30/10/2026): kết quả QC trên từng dòng PO NCC. Chạy 1 lần trên Supabase › SQL Editor.
alter table db_supplier_orders add column if not exists qc_status text;      -- Đạt / Lỗi (trống = chưa QC)
alter table db_supplier_orders add column if not exists qc_fail_qty numeric;
alter table db_supplier_orders add column if not exists qc_note text;
alter table db_supplier_orders add column if not exists qc_by text;
alter table db_supplier_orders add column if not exists qc_at text;
