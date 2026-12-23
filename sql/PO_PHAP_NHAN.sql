-- PO khách (23/12/2026): pháp nhân nhận PO (APL / CSG / OLP / NEXGA). Trống = suy từ số báo giá như trước.
-- Chạy 1 lần trong Supabase SQL Editor. Chưa chạy thì app vẫn lưu PO bình thường, chỉ chưa hiện ô Pháp nhân.
alter table db_customer_orders add column if not exists entity text;
notify pgrst, 'reload schema';
