-- STAGING ONLY / NOT APPROVED FOR PRODUCTION
-- Separate atomic customer-PO rename; never call crm_rename_unlinked_stock_po.
-- All UPDATEs run in ONE postgres transaction or none.
create or replace function public.crm_rename_linked_customer_po_v1(
  p_customer text, p_old text, p_new text, p_actor text
) returns jsonb language plpgsql set search_path=public as $$
declare
  c text := btrim(coalesce(p_customer,''));
  o text := btrim(coalesce(p_old,''));
  n text := btrim(coalesce(p_new,''));
  actor text := btrim(coalesce(p_actor,''));
  uid uuid;
  total int;
  affected int;
  counts jsonb := '{}'::jsonb;
begin
  if c='' or o='' or n='' or actor='' then raise exception 'Thiếu khách, PO cũ/mới hoặc người thao tác'; end if;
  if length(n)>100 then raise exception 'Số PO mới quá dài'; end if;
  if upper(o)=upper(n) then raise exception 'Số PO mới không khác số cũ'; end if;
  perform pg_advisory_xact_lock(hashtext('crm-customer-po-rename:'||upper(c)));

  select count(*) into total from db_customer_orders where customer=c and upper(btrim(po_number))=upper(o);
  if total=0 then raise exception 'Không tìm thấy PO khách đã lưu (không dùng luồng PO Kho)'; end if;
  if exists(select 1 from db_customer_orders where customer=c and upper(btrim(po_number))=upper(n))
   or exists(select 1 from crm_po_registry where customer_key=upper(c) and current_po=upper(n))
   or exists(select 1 from crm_po_aliases where customer_key=upper(c) and alias_po=upper(n))
   or exists(select 1 from crm_purchases where customer=c and upper(btrim(po_no))=upper(n))
   or exists(select 1 from db_supplier_orders where customer=c and upper(btrim(customer_po))=upper(n))
   or exists(select 1 from crm_tracking where order_type='KH' and partner=c and upper(btrim(po_no))=upper(n))
   or exists(select 1 from crm_po_follow where customer=c and upper(btrim(po_no))=upper(n))
   or exists(select 1 from crm_payments where partner=c and upper(btrim(po_no))=upper(n))
   or exists(select 1 from crm_documents where customer=c and upper(btrim(po_no))=upper(n))
   or exists(select 1 from crm_po_files where customer=c and upper(btrim(customer_po))=upper(n))
   then raise exception 'PO mới đã được dùng trong dữ liệu hoặc định danh'; end if;
  -- Ambiguous references must be examined by a human, never silently skipped.
  if exists(select 1 from crm_customs_decl
     where position(upper(o) in upper(coalesce(customer_pos,'')))>0
        or position(upper(o) in upper(coalesce(supplier_pos,'')))>0)
   or exists(select 1 from crm_projects where customer_name=c and position(upper(o) in upper(coalesce(po_refs,'')))>0)
   or exists(select 1 from crm_project_costs where upper(btrim(coalesce(ref_po,'')))=upper(o))
   or exists(select 1 from crm_quotations_log where customer=c and position(upper(o) in upper(coalesce(config_data::text,'')))>0)
   or exists(select 1 from crm_company_expenses where upper(btrim(coalesce(customer,'')))=upper(c) and upper(btrim(coalesce(customer_po,'')))=upper(o))
   or exists(select 1 from crm_delivery_logs where upper(btrim(coalesce(customer_name,'')))=upper(c) and upper(btrim(coalesce(po_number,'')))=upper(o))
   or exists(select 1 from crm_customs_valuation_lines where upper(btrim(coalesce(customer,'')))=upper(c) and upper(btrim(coalesce(customer_po,'')))=upper(o))
   or exists(select 1 from crm_customs_valuation_batches where upper(btrim(coalesce(customer_po,'')))=upper(o))
   or exists(select 1 from crm_order_tracking where upper(btrim(coalesce(partner,'')))=upper(c) and upper(btrim(coalesce(po_no,'')))=upper(o))
   or exists(select 1 from crm_paid_history where upper(btrim(coalesce(customer,'')))=upper(c) and upper(btrim(coalesce(po_no,'')))=upper(o))
   or exists(select 1 from crm_po_tracking where upper(btrim(coalesce(customer,'')))=upper(c) and upper(btrim(coalesce(po_no,'')))=upper(o))
   or exists(select 1 from crm_progress_events where upper(btrim(coalesce(partner,'')))=upper(c) and upper(btrim(coalesce(po_no,'')))=upper(o))
   or exists(select 1 from crm_sales_history where upper(btrim(coalesce(customer,'')))=upper(c) and upper(btrim(coalesce(po_number,'')))=upper(o))
   or exists(select 1 from crm_bill_inbox where upper(btrim(coalesce(po_no,'')))=upper(o))
   then raise exception 'PO có tham chiếu Hải quan/Dự án/cấu hình chưa được đối soát; dừng an toàn'; end if;

  uid := crm_po_ensure_id(upper(c),upper(o),actor);
  update db_customer_orders set po_number=n where customer=c and upper(btrim(po_number))=upper(o);
  get diagnostics affected=row_count;
  if affected<>total then raise exception 'Số dòng PO khách bị thay đổi đồng thời'; end if;
  counts := counts || jsonb_build_object('customer_orders',affected);
  update db_supplier_orders set customer_po=n where customer=c and upper(btrim(customer_po))=upper(o);
  get diagnostics affected=row_count; counts := counts || jsonb_build_object('supplier_orders',affected);
  update crm_tracking set po_no=n where order_type='KH' and partner=c and upper(btrim(po_no))=upper(o);
  get diagnostics affected=row_count; counts := counts || jsonb_build_object('tracking',affected);
  update crm_po_follow set po_no=n where customer=c and upper(btrim(po_no))=upper(o);
  get diagnostics affected=row_count; counts := counts || jsonb_build_object('delivery_follow',affected);
  update crm_payments set po_no=n where partner=c and upper(btrim(po_no))=upper(o);
  get diagnostics affected=row_count; counts := counts || jsonb_build_object('payments',affected);
  update crm_shared_history set quote_no=n where customer=c and upper(btrim(quote_no))=upper(o);
  get diagnostics affected=row_count; counts := counts || jsonb_build_object('shared_history',affected);
  update crm_quote_outcomes set po_no=n where customer=c and upper(btrim(po_no))=upper(o);
  get diagnostics affected=row_count; counts := counts || jsonb_build_object('quote_outcomes',affected);
  update crm_purchases set po_no=n where customer=c and upper(btrim(po_no))=upper(o);
  get diagnostics affected=row_count; counts := counts || jsonb_build_object('stock',affected);
  update crm_documents set po_no=n where customer=c and upper(btrim(po_no))=upper(o);
  get diagnostics affected=row_count; counts := counts || jsonb_build_object('documents',affected);
  update crm_po_files set customer_po=n where customer=c and upper(btrim(customer_po))=upper(o);
  get diagnostics affected=row_count; counts := counts || jsonb_build_object('files',affected);
  update crm_supplier_payments set customer_po=n where customer=c and upper(btrim(customer_po))=upper(o);
  get diagnostics affected=row_count; counts := counts || jsonb_build_object('supplier_payments',affected);

  update crm_po_registry set current_po=upper(n) where po_uid=uid;
  insert into crm_po_aliases(customer_key,alias_po,po_uid)
    values(upper(c),upper(n),uid);
  insert into crm_po_change_log(po_uid,customer_key,old_po,new_po,stock_items_count,actor)
    values(uid,upper(c),o,n,0,actor);
  return jsonb_build_object('changed',total,'old',o,'new',n,'counts',counts,'po_uid',uid);
end $$;

revoke all on function public.crm_rename_linked_customer_po_v1(text,text,text,text) from public,anon,authenticated;
grant execute on function public.crm_rename_linked_customer_po_v1(text,text,text,text) to service_role;
