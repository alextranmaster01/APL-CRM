-- STAGING ONLY: atomic, nondestructive warehouse import.
-- Deploy only after reviewing existing crm_purchases schema.
-- Each PostgreSQL function call executes within ONE transaction.
create or replace function public.crm_import_kho_safe(
  p_new jsonb, p_existing jsonb, p_actor text
) returns jsonb language plpgsql set search_path=public as $$
declare
  el jsonb;
  rec jsonb;
  expected jsonb;
  actual jsonb;
  previous public.crm_purchases%rowtype;
  next_id bigint;
  target_id bigint;
  inserted_count integer := 0;
  enriched_count integer := 0;
  seen_ids bigint[] := '{}';
  permitted text[] := array[
    'no','po_date','customer','po_no','supplier_name','item_code','item_name',
    'specs','hev_code','imv_code','qty','po_unit_price_vnd','po_total_price_vnd',
    'buying_price_rmb','total_buying_price_rmb','exchange_rate','buying_price_vnd',
    'total_buying_price_vnd','leadtime','image_path','type','nuoc','row_order',
    'sku','vat_pct','image_source','note'
  ];
begin
  if btrim(coalesce(p_actor,''))='' then
    raise exception 'Người thực hiện chưa xác định';
  end if;
  if jsonb_typeof(p_new) is distinct from 'array'
     or jsonb_typeof(p_existing) is distinct from 'array' then
    raise exception 'Dữ liệu import phải là hai mảng JSON';
  end if;
  if jsonb_array_length(p_new) + jsonb_array_length(p_existing) > 5000 then
    raise exception 'Tối đa 5000 dòng mỗi lần import';
  end if;
  -- This lock serializes ID allocation and prevents partial multi-row replacement.
  lock table public.crm_purchases in share row exclusive mode;
  -- Allocate new IDs from the table's identity sequence, never MAX(id)+1.
  for el in select value from jsonb_array_elements(p_existing) loop
    if jsonb_typeof(el) is distinct from 'object'
       or jsonb_typeof(el->'expected') is distinct from 'object'
       or jsonb_typeof(el->'record') is distinct from 'object'
       or coalesce(el->>'id','') !~ '^[0-9]+$' then
      raise exception 'Bản ghi bổ sung dữ liệu không hợp lệ';
    end if;
    target_id := (el->>'id')::bigint;
    if target_id=any(seen_ids) then raise exception 'Trùng ID bổ sung dữ liệu: %',target_id; end if;
    seen_ids := array_append(seen_ids,target_id);
    select * into previous from public.crm_purchases where id=target_id for update;
    if not found then raise exception 'Dòng kho % đã bị xóa; không nhập để tránh nhầm',target_id; end if;
    expected := el->'expected';
    actual := jsonb_build_object(
      'customer',previous.customer,'po_no',previous.po_no,'po_date',previous.po_date,
      'item_name',previous.item_name,'specs',previous.specs,'hev_code',previous.hev_code,
      'qty',previous.qty,'po_unit_price_vnd',previous.po_unit_price_vnd
    );
    if actual <> expected then
      raise exception 'Dòng kho % đã thay đổi từ khi kiểm tra trùng; hãy tải lại',target_id;
    end if;
    rec := el->'record';
    -- Fill missing descriptive fields ONLY. Never overwrite manual prices,
    -- paid amounts, note, PO identity, quantities or existing evidence.
    update public.crm_purchases
    set item_code = case when btrim(coalesce(item_code,''))='' then coalesce(nullif(btrim(rec->>'item_code'),''),item_code) else item_code end,
        item_name = coalesce(nullif(btrim(item_name),''),nullif(btrim(rec->>'item_name'),''),item_name),
        specs = coalesce(nullif(btrim(specs),''),nullif(btrim(rec->>'specs'),''),specs),
        supplier_name = coalesce(nullif(btrim(supplier_name),''),nullif(btrim(rec->>'supplier_name'),''),supplier_name),
        hev_code = coalesce(nullif(btrim(hev_code),''),nullif(btrim(rec->>'hev_code'),''),hev_code),
        imv_code = coalesce(nullif(btrim(imv_code),''),nullif(btrim(rec->>'imv_code'),''),imv_code),
        sku = coalesce(nullif(btrim(sku),''),nullif(btrim(rec->>'sku'),''),sku),
        leadtime = coalesce(nullif(btrim(leadtime),''),nullif(btrim(rec->>'leadtime'),''),leadtime),
        nuoc = coalesce(nullif(btrim(nuoc),''),nullif(btrim(rec->>'nuoc'),''),nuoc),
        image_path = coalesce(nullif(btrim(image_path),''),nullif(btrim(rec->>'image_path'),''),image_path)
    where id=target_id;
    enriched_count := enriched_count + 1;
  end loop;
  for el in select value from jsonb_array_elements(p_new) loop
    if jsonb_typeof(el) is distinct from 'object' then raise exception 'Dòng mới không hợp lệ'; end if;
    select coalesce(jsonb_object_agg(key,value),'{}'::jsonb) into rec
      from jsonb_each(el) where key=any(permitted);
    if btrim(coalesce(rec->>'item_code',''))=''
       and btrim(coalesce(rec->>'item_name',''))='' then
      raise exception 'Dòng mới thiếu mã và tên hàng';
    end if;
    next_id := nextval(pg_get_serial_sequence('public.crm_purchases','id'));
    rec := jsonb_build_object(
      'id',next_id,'created_at',now(),'item_code','',
      'qty',0,'buying_price_rmb',0,'total_buying_price_rmb',0,
      'exchange_rate',0,'buying_price_vnd',0,'total_buying_price_vnd',0
    ) || rec;
    insert into public.crm_purchases
    select (jsonb_populate_record(null::public.crm_purchases,rec)).*;
    inserted_count := inserted_count+1;
  end loop;
  return jsonb_build_object('inserted',inserted_count,'enriched',enriched_count);
end $$;
revoke all on function public.crm_import_kho_safe(jsonb,jsonb,text) from public,anon,authenticated;
grant execute on function public.crm_import_kho_safe(jsonb,jsonb,text) to service_role;
notify pgrst,'reload schema';
