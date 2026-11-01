-- V5: One-time migration. Assign missing Customer atomically, without changing other tabs.
-- Execute in Supabase SQL Editor before deploying V5. Requires existing tables.
create or replace function public.crm_assign_kho_po_customer(p_po text, p_customer text)
returns jsonb language plpgsql security invoker set search_path = public as $$
declare v_count integer := 0;
begin
  p_po := btrim(coalesce(p_po,'')); p_customer := btrim(coalesce(p_customer,''));
  if p_po = '' or p_customer = '' then raise exception 'PO/Customer cannot be blank'; end if;
  perform pg_advisory_xact_lock(hashtext('kho_customer_' || upper(p_po)));
  if not exists (select 1 from crm_customers where btrim(short_name) = p_customer) then
    raise exception 'Customer is not in CRM master'; end if;
  if not exists (select 1 from crm_purchases where btrim(po_no) = p_po) then
    raise exception 'PO not present in Kho'; end if;
  if exists (select 1 from crm_purchases where btrim(po_no) = p_po
      and nullif(btrim(coalesce(customer,'')), '') is not null
      and btrim(customer) <> p_customer) then
    raise exception 'PO already belongs to a different customer in Kho'; end if;
  if exists (select 1 from db_customer_orders where btrim(po_number) = p_po
      and btrim(coalesce(customer,'')) <> p_customer) then
    raise exception 'PO belongs to another customer in Customer PO'; end if;
  if exists (select 1 from crm_tracking where btrim(po_no) = p_po and order_type = 'KH'
      and btrim(coalesce(partner,'')) <> p_customer) then
    raise exception 'PO belongs to another customer in Tracking'; end if;
  if exists (select 1 from crm_payments where btrim(po_no) = p_po
      and btrim(coalesce(partner,'')) <> p_customer) then
    raise exception 'PO belongs to another customer in Payments'; end if;
  if exists (select 1 from crm_documents where btrim(po_no) = p_po
      and btrim(coalesce(customer,'')) <> p_customer) then
    raise exception 'PO belongs to another customer in Documents'; end if;
  if exists (select 1 from db_supplier_orders where btrim(customer_po) = p_po
      and btrim(coalesce(customer,'')) <> p_customer) then
    raise exception 'PO belongs to another customer in Supplier PO'; end if;
  if exists (select 1 from crm_po_follow where btrim(po_no) = p_po
      and btrim(coalesce(customer,'')) <> p_customer) then
    raise exception 'PO belongs to another customer in PO Follow'; end if;
  if exists (select 1 from crm_po_files where btrim(customer_po) = p_po
      and btrim(coalesce(customer,'')) <> p_customer) then
    raise exception 'PO belongs to another customer in PO Files'; end if;
  if exists (select 1 from crm_quote_outcomes where btrim(po_no) = p_po
      and btrim(coalesce(customer,'')) <> p_customer) then
    raise exception 'PO belongs to another customer in Quote Outcomes'; end if;
  update crm_purchases set customer = p_customer
    where btrim(po_no) = p_po and nullif(btrim(coalesce(customer,'')), '') is null;
  get diagnostics v_count = row_count;
  return jsonb_build_object('changed',v_count);
end $$;
