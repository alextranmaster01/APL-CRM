-- 28/11 anh Alex: thêm lý do chi phí "Mua bù hàng thiếu/mất" (bắt buộc gắn khách + PO khách). Chạy staging trước, main trước khi code lên main.
ALTER TABLE public.crm_company_expenses DROP CONSTRAINT IF EXISTS crm_company_expenses_category_check,
  ADD CONSTRAINT crm_company_expenses_category_check CHECK (category IN ('Vận chuyển','Comm','Quà tặng','Công tác','Taxi','Ăn uống','Chế tài','Mua hàng của nhà cung cấp','Mua bù hàng thiếu/mất','Khác'));
ALTER TABLE public.crm_company_expenses DROP CONSTRAINT IF EXISTS crm_company_expense_mua_bu_po,
  ADD CONSTRAINT crm_company_expense_mua_bu_po CHECK (category <> 'Mua bù hàng thiếu/mất' OR (length(trim(coalesce(customer_po,''))) > 0 AND customer <> 'Toàn công ty'));
