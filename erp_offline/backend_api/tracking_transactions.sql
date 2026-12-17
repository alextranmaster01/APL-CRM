BEGIN;
CREATE OR REPLACE FUNCTION public.crm_receive_outside_shipment(
 p_tracking bigint, p_lines jsonb, p_day date, p_reason text, p_actor text
) RETURNS jsonb LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, public AS $rpc$
DECLARE tr public.crm_tracking%ROWTYPE; line record; fulfilled boolean; original jsonb;
BEGIN
 SELECT * INTO STRICT tr FROM public.crm_tracking WHERE id=p_tracking AND order_type='NCC' FOR UPDATE;
 original := to_jsonb(tr);
 IF p_day IS NULL OR p_day > (now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date OR tr.status IN ('Waiting','Chờ đặt hàng','Arrived','Delivered') THEN
  RAISE EXCEPTION 'Trạng thái hoặc ngày nhận hàng không hợp lệ';
 END IF;
 IF jsonb_typeof(p_lines) IS DISTINCT FROM 'array' OR jsonb_array_length(p_lines)=0 THEN RAISE EXCEPTION 'Cần số lượng theo từng dòng'; END IF;
 IF EXISTS(SELECT 1 FROM public.crm_shipment_lines s JOIN public.db_supplier_orders o ON o.id=s.supplier_order_id WHERE upper(o.po_number)=upper(tr.po_no)) THEN
  RAISE EXCEPTION 'PO đã chia kiện';
 END IF;
 FOR line IN SELECT * FROM jsonb_to_recordset(p_lines) AS x(id bigint, qty numeric) ORDER BY id LOOP
  IF line.qty IS NULL OR line.qty::text IN ('NaN','Infinity','-Infinity') OR line.qty < 0 THEN RAISE EXCEPTION 'Số lượng không hợp lệ'; END IF;
  UPDATE public.db_supplier_orders SET qty_received=line.qty
    WHERE id=line.id AND upper(po_number)=upper(tr.po_no) AND lower(supplier)=lower(tr.partner)
      AND line.qty BETWEEN coalesce(qty_received,0) AND qty;
  IF NOT FOUND THEN RAISE EXCEPTION 'Số lượng nhận vượt PO hoặc thấp hơn số đã nhận'; END IF;
 END LOOP;
 SELECT NOT EXISTS(SELECT 1 FROM public.db_supplier_orders WHERE upper(po_number)=upper(tr.po_no)
   AND coalesce(qty_received,0)<coalesce(qty,0)) INTO fulfilled;
 IF NOT fulfilled AND btrim(coalesce(p_reason,''))='' THEN RAISE EXCEPTION 'Cần lý do hoặc phương án xử lý phần còn thiếu'; END IF;
 UPDATE public.crm_tracking SET status=CASE WHEN fulfilled THEN 'Arrived' ELSE 'Shipping' END,
  received_on=CASE WHEN fulfilled THEN p_day ELSE received_on END,
  bill_note=CASE WHEN fulfilled THEN '' ELSE 'Nhận thiếu – chờ đợt sau' END,
  progress_note=coalesce(p_reason,''), last_update=to_char(now() AT TIME ZONE 'Asia/Ho_Chi_Minh','DD/MM/YYYY')
  WHERE id=p_tracking RETURNING * INTO tr;
 INSERT INTO public.crm_progress_events(target_kind,target_id,po_no,partner,action,effective_date,old_status,new_status,note,actor,before_data,after_data)
 VALUES ('tracking',p_tracking,tr.po_no,tr.partner,'received',p_day,original->>'status',tr.status,coalesce(p_reason,''),p_actor,original,to_jsonb(tr));
 RETURN to_jsonb(tr);
END $rpc$;

CREATE OR REPLACE FUNCTION public.crm_apply_dhl_inbox(
 p_message bigint,p_message_version text,p_tracking bigint,p_tracking_version text,p_inbox jsonb,p_patch jsonb
) RETURNS boolean LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, public AS $rpc$
DECLARE msg public.crm_bill_inbox%ROWTYPE; patch public.crm_tracking%ROWTYPE; entry public.crm_bill_inbox%ROWTYPE;
BEGIN
 SELECT * INTO msg FROM public.crm_bill_inbox WHERE id=p_message AND xmin::text=p_message_version
   AND (coalesce(status,'') IN ('','new') OR
        (status='pending' AND p_tracking IS NOT NULL AND p_inbox->>'manual'='true')) FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'DHL snapshot conflict' USING ERRCODE='40001'; END IF;
 entry := jsonb_populate_record(NULL::public.crm_bill_inbox,p_inbox);
 IF p_tracking IS NOT NULL THEN
  patch := jsonb_populate_record(NULL::public.crm_tracking,p_patch);
  UPDATE public.crm_tracking SET awb=patch.awb,carrier=patch.carrier,bill_note=patch.bill_note,
   bill_at=patch.bill_at,last_update=patch.last_update,status=coalesce(patch.status,status),
   ordered_at=coalesce(patch.ordered_at,ordered_at),ordered_by=coalesce(patch.ordered_by,ordered_by)
   WHERE id=p_tracking AND xmin::text=p_tracking_version AND order_type='NCC' AND po_no=entry.po_no;
  IF NOT FOUND THEN RAISE EXCEPTION 'Tracking snapshot conflict' USING ERRCODE='40001'; END IF;
 END IF;
 UPDATE public.crm_bill_inbox SET awb=entry.awb,sender=entry.sender,note=entry.note,
   status=CASE WHEN p_tracking IS NULL THEN 'pending' ELSE 'matched' END,
   po_no=CASE WHEN p_tracking IS NULL THEN po_no ELSE entry.po_no END,
   files=CASE WHEN p_tracking IS NULL THEN files ELSE '' END WHERE id=p_message;
 RETURN p_tracking IS NOT NULL;
END $rpc$;

REVOKE ALL ON FUNCTION public.crm_receive_outside_shipment(bigint,jsonb,date,text,text) FROM PUBLIC,anon,authenticated;
REVOKE ALL ON FUNCTION public.crm_apply_dhl_inbox(bigint,text,bigint,text,jsonb,jsonb) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.crm_receive_outside_shipment(bigint,jsonb,date,text,text) TO service_role;
GRANT EXECUTE ON FUNCTION public.crm_apply_dhl_inbox(bigint,text,bigint,text,jsonb,jsonb) TO service_role;
NOTIFY pgrst,'reload schema';
COMMIT;
