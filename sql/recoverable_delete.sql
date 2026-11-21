-- Atomic recoverable deletes. Call only from the trusted server after password verification.
create table if not exists public.crm_data_backups (
 id uuid primary key,
 created_at timestamptz not null default now(),
 actor text not null,
 scope text not null,
 plan jsonb not null,
 restored_at timestamptz,
 restored_by text
);
alter table public.crm_data_backups enable row level security;
revoke all on public.crm_data_backups from public,anon,authenticated;
grant select,insert,update on public.crm_data_backups to service_role;

create or replace function public.crm_recover_data(
 p_action text, p_actor text, p_id uuid, p_plan jsonb default null
) returns jsonb language plpgsql security invoker set search_path=pg_catalog,public as $function$
declare
 allowed text[] := array['crm_bill_inbox','crm_customers','crm_customs_decl','crm_customs_lines','crm_customs_valuation_audit','crm_customs_valuation_batches','crm_customs_valuation_lines','crm_delivery_logs','crm_documents','crm_import_data','crm_item_aliases','crm_items','crm_misa_stock','crm_payments','crm_po_aliases','crm_po_change_log','crm_po_files','crm_po_follow','crm_po_list','crm_po_quote_links','crm_po_registry','crm_po_tracking','crm_progress_events','crm_project_costs','crm_project_items','crm_project_logs','crm_project_tasks','crm_projects','crm_purchases','crm_quotations_log','crm_quote_archives','crm_quote_drafts','crm_quote_items','crm_quote_outcomes','crm_quotes','crm_repair_jobs','crm_sales_assignments','crm_sales_history','crm_shared_history','crm_shipment_lines','crm_shipments','crm_supplier_payments','crm_suppliers','crm_templates','crm_tracking','db_customer_orders','db_supplier_orders'];
 tb text; actual jsonb; expected jsonb; part jsonb; oldrow jsonb; newrow jsonb;
 cols text; n bigint; expected_n bigint; saved public.crm_data_backups;
 fk record; join_condition text; work jsonb; names text[]; ord text[]; count_map jsonb := '{}'; update_map jsonb := '{}';
begin
 if p_action not in ('delete','restore') or p_id is null then raise exception 'Thao tác không hợp lệ'; end if;
 if not exists(select 1 from public.crm_users where username=p_actor and upper(coalesce(active,'Y')) not in ('N','FALSE','0') and role in ('Giám đốc','Admin')) then
  -- 20/11: Sales chỉ được XOÁ 1 báo giá (scope quote) của khách mình phụ trách vào ngày báo giá
  -- (bảng gán Sales; khách chưa từng gán -> crm_customers.sales_owner) hoặc báo giá do chính mình lưu.
  -- Không khôi phục, không bảng nào khác, không xoá kết quả TRÚNG. Dòng trong plan còn được đối chiếu đúng DB ở dưới.
  if p_action<>'delete' or coalesce(p_plan->>'scope','')<>'quote'
     or not exists(select 1 from public.crm_users where username=p_actor and upper(coalesce(active,'Y')) not in ('N','FALSE','0') and role='Sales')
     or jsonb_typeof(p_plan->'deletes')<>'object'
     or jsonb_typeof(coalesce(p_plan->'deletes'->'crm_quotations_log','null'::jsonb))<>'array'
     or exists(select 1 from jsonb_object_keys(p_plan->'deletes') k where k not in ('crm_quotations_log','crm_quote_outcomes'))
     or exists(select 1 from jsonb_object_keys(coalesce(p_plan->'updates','{}'::jsonb)) k where k<>'crm_projects')
     or exists(select 1 from jsonb_array_elements(p_plan->'deletes'->'crm_quotations_log') q
               where coalesce(q.value->>'created_by','')<>p_actor and not (
                 case when exists(select 1 from public.crm_sales_assignments a where lower(btrim(a.customer))=lower(btrim(q.value->>'customer')))
                 then exists(select 1 from public.crm_sales_assignments a where lower(btrim(a.customer))=lower(btrim(q.value->>'customer')) and a.sales_user=p_actor
                        and left(coalesce(a.from_date,''),10)<=left(coalesce(q.value->>'date',''),10)
                        and (nullif(btrim(coalesce(a.to_date,'')),'') is null or left(a.to_date,10)>=left(coalesce(q.value->>'date',''),10)))
                 else exists(select 1 from public.crm_customers c where lower(btrim(c.short_name))=lower(btrim(q.value->>'customer')) and c.sales_owner=p_actor) end))
     or exists(select 1 from jsonb_array_elements(coalesce(p_plan->'deletes'->'crm_quote_outcomes','[]'::jsonb)) o
               where o.value->>'status'='won' or lower(btrim(o.value->>'customer')) not in
                 (select lower(btrim(q.value->>'customer')) from jsonb_array_elements(p_plan->'deletes'->'crm_quotations_log') q))
  then
   raise exception 'Không có quyền xoá / khôi phục';
  end if;
 end if;
 perform pg_advisory_xact_lock(hashtext('crm_rename_customer_po'));
 perform set_config('crm.recovery_operation',p_id::text,true);
 select * into saved from public.crm_data_backups where id=p_id for update;
 if p_action='delete' and found then
  if saved.actor<>p_actor then raise exception 'Mã thao tác đã được sử dụng'; end if;
  return jsonb_build_object('id',p_id,'already_saved',true,'restored',saved.restored_at is not null);
 end if;
 if p_action='restore' then
  if saved.id is null then raise exception 'Không tìm thấy bản chụp'; end if;
  if saved.restored_at is not null then return jsonb_build_object('id',p_id,'restored',true); end if;
  work:=saved.plan;
 else
  work:=p_plan;
 end if;
 if coalesce((work->>'version')::integer,0)<>1 or jsonb_typeof(work->'deletes')<>'object' or jsonb_typeof(work->'updates')<>'object' then
  raise exception 'Bản chụp không hợp lệ';
 end if;
 select array_agg(distinct x order by x) into names from (
  select jsonb_object_keys(work->'deletes') x union select jsonb_object_keys(work->'updates')
  union select jsonb_object_keys(coalesce(work->'baseline','{}'))
 ) q;
 if names is null or not names <@ allowed then raise exception 'Bảng nằm ngoài phạm vi được phép'; end if;
 select array_agg(value) into ord from jsonb_array_elements_text(work->'order');
 if coalesce(cardinality(ord),0)<>(select count(*) from jsonb_object_keys(work->'deletes')) or
    (select count(distinct x) from unnest(ord) x)<>coalesce(cardinality(ord),0) or
    exists(select 1 from jsonb_object_keys(work->'deletes') x where not x=any(coalesce(ord,'{}'))) then
  raise exception 'Thứ tự xoá không hợp lệ';
 end if;
 -- Prevent concurrent inserts/updates while checking the preview and writing its snapshot.
 foreach tb in array names loop
  execute format('lock table public.%I in share row exclusive mode',tb);
 end loop;
 if p_action='delete' then
  if not names <@ array(select jsonb_object_keys(work->'baseline')) then raise exception 'Thiếu đối chiếu dữ liệu gốc'; end if;
  foreach tb in array names loop
   execute format('select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)::text),''[]''::jsonb) from public.%I t',tb) into actual;
   select coalesce(jsonb_agg(value order by value::text),'[]'::jsonb) into expected from jsonb_array_elements(work->'baseline'->tb);
   if actual<>expected then raise exception 'Dữ liệu % đã thay đổi. Xem lại phạm vi trước khi xoá.',tb; end if;
  end loop;
  for tb,part in select key,value from jsonb_each(work->'deletes') loop
   if exists(select 1 from jsonb_array_elements(part) r where not (work->'baseline'->tb) @> jsonb_build_array(r.value)) then
    raise exception 'Dòng xoá không khớp dữ liệu gốc';
   end if;
  end loop;
  for tb,part in select key,value from jsonb_each(work->'updates') loop
   for oldrow,newrow in select value->'before',value->'after' from jsonb_array_elements(part) loop
    if not (work->'baseline'->tb) @> jsonb_build_array(oldrow) or
       exists(select 1 from jsonb_array_elements(coalesce(work->'deletes'->tb,'[]')) d where d.value=oldrow) then
     raise exception 'Dòng cập nhật không hợp lệ';
    end if;
   end loop;
  end loop;
  -- Never let a CASCADE delete an unrecorded child, including future schema additions.
  for fk in select c.oid,c.conrelid,c.confrelid,child.relname child_name,parent.relname parent_name
    from pg_constraint c join pg_class child on child.oid=c.conrelid join pg_class parent on parent.oid=c.confrelid
    where c.contype='f' and c.confrelid in (select format('public.%I',x)::regclass from unnest(ord) x)
  loop
   select string_agg(format('to_jsonb(t)->%L = s.value->%L',ca.attname,pa.attname),' and ' order by k.n) into join_condition
   from pg_constraint c cross join lateral unnest(c.conkey,c.confkey) with ordinality k(child_key,parent_key,n)
   join pg_attribute ca on ca.attrelid=c.conrelid and ca.attnum=k.child_key
   join pg_attribute pa on pa.attrelid=c.confrelid and pa.attnum=k.parent_key where c.oid=fk.oid;
   execute format('select count(*) from %s t where exists(select 1 from jsonb_array_elements($1) s where %s) and not $2 @> jsonb_build_array(to_jsonb(t))',fk.conrelid::regclass,join_condition)
    into n using work->'deletes'->fk.parent_name,coalesce(work->'deletes'->fk.child_name,'[]'::jsonb);
   if n>0 then raise exception 'Còn dữ liệu con % chưa có trong bản chụp; chưa xoá',fk.child_name; end if;
  end loop;
  -- Backup failure aborts the entire operation before any delete occurs.
  insert into public.crm_data_backups(id,actor,scope,plan) values(p_id,p_actor,work->>'scope',work-'baseline');
 else
  -- Do not mix a recovered PO with a newly recreated order bearing the same identity.
  foreach tb in array array['db_customer_orders','db_supplier_orders'] loop
   if work->'deletes' ? tb then
    execute format($sql$select count(*) from public.%I t join jsonb_array_elements($1) s on
      lower(btrim(to_jsonb(t)->>'customer'))=lower(btrim(s.value->>'customer')) and
      lower(btrim(to_jsonb(t)->>'po_number'))=lower(btrim(s.value->>'po_number')) and
      ($2 <> 'db_supplier_orders' or (
       lower(btrim(to_jsonb(t)->>'supplier'))=lower(btrim(s.value->>'supplier')) and
       lower(btrim(to_jsonb(t)->>'customer_po'))=lower(btrim(s.value->>'customer_po'))))$sql$,tb) into n using work->'deletes'->tb,tb;
    if n>0 then raise exception 'PO đã được tạo lại; chưa khôi phục để tránh trộn số liệu'; end if;
   end if;
  end loop;
  -- Reverse the stored order so parents are restored before children.
  select array_agg(x order by position desc) into ord from unnest(ord) with ordinality u(x,position);
 end if;
 if p_action='restore' then
  -- Preflight all update conflicts before inserting anything.
  for tb,part in select key,value from jsonb_each(work->'updates') loop
   for newrow in select value->'after' from jsonb_array_elements(part) loop
    execute format('select count(*) from public.%I t where to_jsonb(t)=$1',tb) into n using newrow;
    if n<>1 then raise exception 'Liên kết % đã đổi; không ghi đè dữ liệu mới',tb; end if;
   end loop;
  end loop;
 end if;
 foreach tb in array coalesce(ord,'{}') loop
  part:=work->'deletes'->tb;expected_n:=jsonb_array_length(part);
  if p_action='delete' then
   execute format('delete from public.%I t where to_jsonb(t) in (select value from jsonb_array_elements($1))',tb) using part;
  else
   select string_agg(quote_ident(attname),',' order by attnum) into cols from pg_attribute where attrelid=format('public.%I',tb)::regclass and attnum>0 and not attisdropped and attgenerated='';
   execute format('insert into public.%I (%s) overriding system value select %s from jsonb_populate_recordset(null::public.%I,$1)',tb,cols,cols,tb) using part;
  end if;
  get diagnostics n=row_count;
  if n<>expected_n then raise exception 'Số dòng % không khớp; đã huỷ toàn bộ thao tác',tb; end if;
  count_map:=count_map||jsonb_build_object(tb,n);
 end loop;
 for tb,part in select key,value from jsonb_each(work->'updates') loop
  select string_agg(quote_ident(attname),',' order by attnum) into cols from pg_attribute where attrelid=format('public.%I',tb)::regclass and attnum>0 and not attisdropped and attgenerated='';
  for oldrow,newrow in select case when p_action='delete' then value->'before' else value->'after' end,
                                     case when p_action='delete' then value->'after' else value->'before' end from jsonb_array_elements(part) loop
   execute format('update public.%I t set (%s)=(select %s from jsonb_populate_record(null::public.%I,$1)) where to_jsonb(t)=$2',tb,cols,cols,tb) using newrow,oldrow;
   get diagnostics n=row_count;
   if n<>1 then raise exception 'Liên kết % đã đổi; huỷ toàn bộ thao tác',tb; end if;
  end loop;
  update_map:=update_map||jsonb_build_object(tb,jsonb_array_length(part));
 end loop;
 if p_action='restore' then
  update public.crm_data_backups set restored_at=now(),restored_by=p_actor where id=p_id;
 end if;
 insert into public.crm_audit(ts,username,role,action,tbl,detail)
 values(to_char(now() at time zone 'Asia/Ho_Chi_Minh','DD/MM/YYYY HH24:MI:SS'),p_actor,
        (select role from public.crm_users where username=p_actor),p_action||' có bản chụp','crm_data_backups',p_id::text||' · '||coalesce(work->>'scope',''));
 return jsonb_build_object('id',p_id,'counts',count_map,'updated_counts',update_map,'restored',p_action='restore');
end $function$;
revoke all on function public.crm_recover_data(text,text,uuid,jsonb) from public,anon,authenticated;
grant execute on function public.crm_recover_data(text,text,uuid,jsonb) to service_role;
notify pgrst,'reload schema';


-- Every session checks this before processing editors. A deleted PO must not
-- be recreated accidentally from another browser's stale in-memory editor.
create or replace function public.crm_recovery_generation()
returns text language sql stable security invoker set search_path=pg_catalog,public as $$
 select md5(coalesce(string_agg(id::text || coalesce(restored_at::text,''),',' order by id),'')) from public.crm_data_backups;
$$;
revoke all on function public.crm_recovery_generation() from public,anon,authenticated;
grant execute on function public.crm_recovery_generation() to service_role;

-- Snapshot-owned documents cannot be edited/restored/purged individually.
create or replace function public.crm_recovery_locked_documents()
returns jsonb language sql stable security invoker set search_path=pg_catalog,public as $$
 select coalesce(jsonb_agg(distinct u.value->'before'->'id'),'[]'::jsonb)
 from public.crm_data_backups b cross join lateral jsonb_array_elements(coalesce(b.plan#>'{updates,crm_documents}','[]'::jsonb)) u
 where b.restored_at is null;
$$;
revoke all on function public.crm_recovery_locked_documents() from public,anon,authenticated;
grant execute on function public.crm_recovery_locked_documents() to service_role;

create or replace function public.crm_recovery_document_guard()
returns trigger language plpgsql security invoker set search_path=pg_catalog,public as $$
begin
 if new is distinct from old and exists(
  select 1 from public.crm_data_backups b cross join lateral jsonb_array_elements(coalesce(b.plan#>'{updates,crm_documents}','[]'::jsonb)) u
  where b.restored_at is null and u.value->'before'->>'id'=old.id::text
   and b.id::text is distinct from current_setting('crm.recovery_operation',true)
 ) then raise exception 'Chứng từ thuộc bản chụp xoá PO/Reset. Chỉ được khôi phục cả bản chụp, không sửa/khôi phục/xoá hẳn riêng lẻ.'; end if;
 return new;
end $$;
drop trigger if exists crm_recovery_document_guard on public.crm_documents;
create trigger crm_recovery_document_guard before update on public.crm_documents for each row execute function public.crm_recovery_document_guard();
revoke all on function public.crm_recovery_document_guard() from public,anon,authenticated;

-- Validate editor generations in the same DB transaction as normal writes.
-- The advisory lock serializes this check with recoverable delete/restore.
create or replace function public.crm_recovery_write_guard()
returns trigger language plpgsql security invoker set search_path=pg_catalog,public as $$
declare headers jsonb; expected text; op text;
begin
 op:=nullif(current_setting('crm.recovery_operation',true),'');
 if op is not null and exists(select 1 from public.crm_data_backups where id::text=op) then return null; end if;
 -- SQL console/admin connections have no HTTP request context.
 if nullif(current_setting('request.headers',true),'') is null then return null; end if;
 perform pg_advisory_xact_lock(hashtext('crm_rename_customer_po'));
 headers:=current_setting('request.headers',true)::jsonb;
 expected:=headers->>'x-crm-recovery-generation';
 if expected is null and not exists(select 1 from public.crm_data_backups) then return null; end if;
 if expected is distinct from public.crm_recovery_generation() then
  raise exception 'Dữ liệu đã xoá/khôi phục ở phiên khác. Hãy tải lại và làm lại từ đầu; chưa ghi dữ liệu cũ.';
 end if;
 return null;
end $$;
revoke all on function public.crm_recovery_write_guard() from public,anon,authenticated;
do $install$
declare tb text;
begin
 foreach tb in array array['crm_bill_inbox','crm_customers','crm_customs_decl','crm_customs_lines','crm_customs_valuation_audit','crm_customs_valuation_batches','crm_customs_valuation_lines','crm_delivery_logs','crm_documents','crm_import_data','crm_item_aliases','crm_items','crm_misa_stock','crm_payments','crm_po_aliases','crm_po_change_log','crm_po_files','crm_po_follow','crm_po_list','crm_po_quote_links','crm_po_registry','crm_po_tracking','crm_progress_events','crm_project_costs','crm_project_items','crm_project_logs','crm_project_tasks','crm_projects','crm_purchases','crm_quotations_log','crm_quote_archives','crm_quote_drafts','crm_quote_items','crm_quote_outcomes','crm_quotes','crm_repair_jobs','crm_sales_assignments','crm_sales_history','crm_shared_history','crm_shipment_lines','crm_shipments','crm_supplier_payments','crm_suppliers','crm_templates','crm_tracking','db_customer_orders','db_supplier_orders'] loop
  execute format('drop trigger if exists crm_recovery_write_guard on public.%I',tb);
  if tb='crm_bill_inbox' then continue; end if; -- external Apps Script ingestion is not an open UI editor
  execute format('create trigger crm_recovery_write_guard before insert or update or delete on public.%I for each statement execute function public.crm_recovery_write_guard()',tb);
 end loop;
end $install$;

