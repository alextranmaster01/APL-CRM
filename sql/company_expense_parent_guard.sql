create function public.crm_company_expense_parent_guard() returns trigger language plpgsql security invoker set search_path='' as $$
declare old_customer text; old_po text; new_po text;
begin
 old_customer:=old.customer;
 if TG_TABLE_NAME='db_customer_orders' then old_po:=old.po_number;
 elsif TG_TABLE_NAME='crm_purchases' then old_po:=old.po_no;
 else old_po:=old.quote_no; end if;
 if TG_OP='DELETE' and nullif(current_setting('crm.recovery_operation',true),'') is not null then
   if nullif(trim(old_po),'') is not null and exists(select 1 from public.crm_company_expenses e where lower(trim(e.customer))=lower(trim(old_customer)) and lower(trim(e.customer_po))=lower(trim(old_po))) then
      raise exception 'PO has a company expense ledger; deletion is blocked';
   end if;
 end if;
 if TG_OP='UPDATE' then
   if TG_TABLE_NAME='db_customer_orders' then new_po:=new.po_number;
   elsif TG_TABLE_NAME='crm_purchases' then new_po:=new.po_no;
   else new_po:=new.quote_no; end if;
   if nullif(trim(old_po),'') is not null and (new.customer is distinct from old.customer or new_po is distinct from old_po) and exists(select 1 from public.crm_company_expenses e where lower(trim(e.customer))=lower(trim(old_customer)) and lower(trim(e.customer_po))=lower(trim(old_po))) then
      raise exception 'PO identity is linked to company expenses';
   end if;
   return new;
 end if;
 return old;
end $$;
revoke all on function public.crm_company_expense_parent_guard() from public,anon,authenticated;
create trigger crm_company_expense_parent_guard before delete or update on public.db_customer_orders for each row execute function public.crm_company_expense_parent_guard();
create trigger crm_company_expense_parent_guard before delete or update on public.crm_shared_history for each row execute function public.crm_company_expense_parent_guard();
create trigger crm_company_expense_parent_guard before delete or update on public.crm_purchases for each row execute function public.crm_company_expense_parent_guard();
