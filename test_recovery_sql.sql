begin;
do $test$
declare
 cid bigint; sid bigint; ship bigint; rid uuid := 'ca7c3567-12bc-46d9-813b-8b939fffd3d0';
 bid uuid := '56fc8ba8-79d0-443a-8338-5789ef904bc9';
 baseline jsonb := '{}'; removed jsonb := '{}'; work jsonb; response jsonb;
 tb text; rows jsonb; did_fail boolean; original_count integer;
begin
 insert into public.db_customer_orders(customer,po_number,item_code,qty) values('TEST-RESET-20261110','TEST-RESET-20261110-C','TEST-RESET-20261110',1) returning id into cid;
 insert into public.db_supplier_orders(customer,customer_po,supplier,po_number,item_code,qty) values('TEST-RESET-20261110','TEST-RESET-20261110-C','TEST-RESET-20261110-SUP','TEST-RESET-20261110-S','TEST-RESET-20261110',1) returning id into sid;
 insert into public.crm_shipments(carrier,bill_no,dispatched_on,actor) values('TEST-RESET-20261110','TEST-RESET-20261110',current_date,'audit_gd') returning id into ship;
 insert into public.crm_shipment_lines(shipment_id,supplier_order_id,qty) values(ship,sid,1);
 insert into public.crm_tracking(partner,po_no,order_type) values('TEST-RESET-20261110-SUP','TEST-RESET-20261110-S','NCC');
 insert into public.crm_supplier_payments(customer,customer_po,supplier,supplier_po,status) values('TEST-RESET-20261110','TEST-RESET-20261110-C','TEST-RESET-20261110-SUP','TEST-RESET-20261110-S','Chờ trả');
 foreach tb in array array['db_customer_orders','db_supplier_orders','crm_shipment_lines','crm_shipments','crm_tracking','crm_supplier_payments'] loop
  execute format('select coalesce(jsonb_agg(to_jsonb(t)),''[]'') from public.%I t',tb) into rows;
  baseline:=baseline||jsonb_build_object(tb,rows);
  execute format('select coalesce(jsonb_agg(to_jsonb(t)),''[]'') from public.%I t where %s',tb,
    case tb when 'crm_shipment_lines' then 'shipment_id='||ship when 'crm_shipments' then 'id='||ship
     when 'crm_tracking' then 'po_no=''TEST-RESET-20261110-S''' else 'customer=''TEST-RESET-20261110''' end) into rows;
  removed:=removed||jsonb_build_object(tb,rows);
 end loop;
 work:=jsonb_build_object('version',1,'scope','customer_po','identity',jsonb_build_object('customer','TEST-RESET-20261110','po_number','TEST-RESET-20261110-C'),
  'baseline',baseline,'deletes',removed,'updates','{}'::jsonb,
  'order','["crm_shipment_lines","crm_supplier_payments","crm_tracking","crm_shipments","db_supplier_orders","db_customer_orders"]'::jsonb);
 -- Missing child snapshot must abort before deleting anything, even if the FK uses CASCADE.
 did_fail:=false;
 begin
  perform public.crm_recover_data('delete','audit_gd',bid,(work||jsonb_build_object('deletes',removed-'crm_shipment_lines','order','["crm_supplier_payments","crm_tracking","crm_shipments","db_supplier_orders","db_customer_orders"]'::jsonb)));
 exception when others then did_fail:=true;
 end;
 if not did_fail or exists(select 1 from public.crm_data_backups where id=bid) or not exists(select 1 from public.db_customer_orders where id=cid) then raise exception 'FAIL missing child rollback'; end if;
 -- A changed baseline must not be accepted.
 did_fail:=false;
 begin
  perform public.crm_recover_data('delete','audit_gd',bid,jsonb_set(work,'{baseline,crm_tracking}','[]'));
 exception when others then did_fail:=true;
 end;
 if not did_fail or exists(select 1 from public.crm_data_backups where id=bid) then raise exception 'FAIL stale preview'; end if;
 response:=public.crm_recover_data('delete','audit_gd',rid,work);
 if response->>'id'<>rid::text or exists(select 1 from public.db_customer_orders where id=cid) or exists(select 1 from public.db_supplier_orders where id=sid) then raise exception 'FAIL delete'; end if;
 response:=public.crm_recover_data('delete','audit_gd',rid,work);
 if not (response->>'already_saved')::boolean then raise exception 'FAIL idempotent delete'; end if;
 -- Recreated PO must prevent restore and leave snapshot available.
 insert into public.db_customer_orders(customer,po_number) values('TEST-RESET-20261110','TEST-RESET-20261110-C');
 did_fail:=false;
 begin perform public.crm_recover_data('restore','audit_gd',rid); exception when others then did_fail:=true; end;
 if not did_fail or exists(select 1 from public.crm_data_backups where id=rid and restored_at is not null) then raise exception 'FAIL restore conflict'; end if;
 delete from public.db_customer_orders where customer='TEST-RESET-20261110' and po_number='TEST-RESET-20261110-C';
 response:=public.crm_recover_data('restore','audit_gd',rid);
 if not (response->>'restored')::boolean or not exists(select 1 from public.db_customer_orders where id=cid) or not exists(select 1 from public.db_supplier_orders where id=sid) or not exists(select 1 from public.crm_shipment_lines where supplier_order_id=sid) then raise exception 'FAIL restore'; end if;
 response:=public.crm_recover_data('restore','audit_gd',rid);
 if not (response->>'restored')::boolean then raise exception 'FAIL idempotent restore'; end if;
end $test$;
select 'PASS: missing-child rollback, stale-preview, PO cross-tab delete, retry idempotency, restore-conflict, parent-first restore, restore retry' as result;
rollback;

