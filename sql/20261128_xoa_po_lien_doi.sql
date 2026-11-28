-- 28/11/2026 anh Alex: xoá PO khách phải xoá sạch dữ liệu liên quan (Chi phí gắn PO + nhật ký, phiếu thu, trả hàng),
-- trong cùng bản chụp khôi phục được. Chạy được nhiều lần. Chạy trên STAGING trước, rồi MAIN.
-- 1) Bản chụp được xoá hẳn Chi phí gắn PO (+ nhật ký) – chỉ qua crm_recover_data (có bản chụp), app không có nút xoá riêng.
grant delete on public.crm_company_expenses, public.crm_company_expense_audit to service_role;
-- 2) Thêm 4 bảng vào danh sách bảng được phép của crm_recover_data (vá đúng bản đang chạy trên DB, không ghi đè phần khác).
do $patch$
declare d text;
begin
 d:=pg_get_functiondef('public.crm_recover_data(text,text,uuid,jsonb)'::regprocedure);
 if position('''crm_company_expenses''' in d)=0 then
  d:=replace(d,'allowed text[] := array[''crm_bill_inbox'',',
               'allowed text[] := array[''crm_bill_inbox'',''crm_company_expense_audit'',''crm_company_expenses'',''crm_receipts'',''crm_returns'',');
  if position('''crm_company_expenses''' in d)=0 then raise exception 'Không tìm thấy danh sách allowed trong crm_recover_data'; end if;
  execute d;
 end if;
end $patch$;
-- 3) Xoá/khôi phục báo giá, PO gửi bản đối chiếu vài MB: 8 giây mặc định có lúc không đủ (statement timeout) -> 30 giây cho key server.
alter role service_role set statement_timeout = '30s';
notify pgrst, 'reload config';
notify pgrst, 'reload schema';
-- Kiểm: select position('crm_company_expenses' in pg_get_functiondef('public.crm_recover_data(text,text,uuid,jsonb)'::regprocedure))>0;
