ALTER TABLE public.crm_delivery_batches ADD COLUMN reversed_at timestamptz;
ALTER TABLE public.crm_delivery_batches ADD COLUMN reversed_by text;
ALTER TABLE public.crm_delivery_batches ADD COLUMN reverse_operation uuid UNIQUE;
GRANT UPDATE(reversed_at,reversed_by,reverse_operation) ON public.crm_delivery_batches TO service_role;

CREATE OR REPLACE FUNCTION public.crm_delivery_batch_reverse(p_id uuid,p_operation_id uuid,p_generation text,p_actor text,p_session_hash text)
RETURNS jsonb LANGUAGE plpgsql SECURITY INVOKER SET search_path=pg_catalog,public AS $$
DECLARE batch public.crm_delivery_batches%rowtype; original jsonb; snap jsonb; afters jsonb; result jsonb; p record;
BEGIN
 IF current_user<>'service_role' OR NOT EXISTS(SELECT 1 FROM public.crm_users u JOIN public.crm_sessions s ON s.username=u.username WHERE u.username=p_actor AND u.role='Giám đốc' AND s.token_hash=p_session_hash AND public.crm_pdca_session_expiry_current(s.expires_at) AND upper(btrim(coalesce(u.active,'Y'))) NOT IN ('N','FALSE','0')) THEN RAISE EXCEPTION 'Director session required'; END IF;
 IF p_operation_id IS NULL OR p_operation_id=p_id THEN RAISE EXCEPTION 'Invalid reversal UUID'; END IF;
 PERFORM pg_advisory_xact_lock(hashtext('crm_rename_customer_po'));
 SELECT * INTO batch FROM public.crm_delivery_batches WHERE id=p_id FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Delivery batch not found'; END IF;
 IF batch.reversed_at IS NOT NULL THEN
  IF batch.reverse_operation=p_operation_id THEN RETURN jsonb_build_object('ok',true,'operation_id',p_operation_id,'kind','delivery'); END IF;
  RAISE EXCEPTION 'Batch already reversed';
 END IF;
 SELECT payload INTO original FROM public.crm_atomic_operations WHERE operation_id=p_id;
 IF original IS NULL THEN RAISE EXCEPTION 'Missing original delivery journal'; END IF;
 snap:=public.crm_atomic_replace('delivery','ALL',p_generation)->'snapshot';
 IF EXISTS(SELECT 1 FROM jsonb_array_elements(batch.details) d LEFT JOIN jsonb_array_elements(snap->'crm_po_follow') f ON d->>'id'=f->>'id' LEFT JOIN jsonb_array_elements(original->'batches'->'crm_po_follow') a ON d->>'id'=a->>'id' WHERE f IS NULL OR a IS NULL OR f->>'customer' IS DISTINCT FROM batch.customer OR f->>'po_no' IS DISTINCT FROM d->>'po_no' OR f->>'delivered_qty' IS DISTINCT FROM a->>'delivered_qty' OR f->>'status' IS DISTINCT FROM a->>'status' OR f->>'proof_folder' IS DISTINCT FROM a->>'proof_folder') THEN RAISE EXCEPTION 'A later delivery or PO change requires reconciliation'; END IF;
 IF EXISTS(SELECT 1 FROM public.crm_payments x WHERE x.partner=batch.customer AND x.po_no IN (SELECT d->>'po_no' FROM jsonb_array_elements(batch.details) d) AND x.payment_status<>'Đợi xuất hóa đơn') THEN RAISE EXCEPTION 'Issued invoice requires accounting reconciliation before reversal'; END IF;
 -- Preserve all protected PO attributes; restore only the fields written by this delivery.
 afters:=jsonb_set(snap,'{crm_po_follow}',(SELECT jsonb_agg(CASE WHEN d IS NULL THEN f ELSE f||jsonb_build_object('status',b->'status','delivered_qty',b->'delivered_qty','delivered_date',b->'delivered_date','delivered_by',b->'delivered_by','late_days',b->'late_days','proof_folder',b->'proof_folder','proof_files',b->'proof_files') END) FROM jsonb_array_elements(snap->'crm_po_follow') f LEFT JOIN jsonb_array_elements(batch.details) d ON f->>'id'=d->>'id' LEFT JOIN jsonb_array_elements(original->'expected'->'crm_po_follow') b ON d->>'id'=b->>'id'));
 FOR p IN SELECT d->>'po_no' po,sum((d->>'amount')::numeric) amount FROM jsonb_array_elements(batch.details) d GROUP BY 1 LOOP
  afters:=jsonb_set(afters,'{crm_payments}',(SELECT jsonb_agg(CASE WHEN x->>'partner'=batch.customer AND x->>'po_no'=p.po AND x->>'payment_status'='Đợi xuất hóa đơn' THEN x||jsonb_build_object('amount',(x->>'amount')::numeric-p.amount) ELSE x END) FROM jsonb_array_elements(afters->'crm_payments') x));
 END LOOP;
 afters:=jsonb_set(afters,'{crm_tracking}',(SELECT coalesce(jsonb_agg(CASE WHEN t->>'order_type'='KH' AND t->>'partner'=batch.customer AND t->>'status'='Delivered' AND EXISTS(SELECT 1 FROM jsonb_array_elements(afters->'crm_po_follow') f WHERE f->>'customer'=batch.customer AND f->>'po_no'=t->>'po_no' AND f->>'status'<>'delivered') AND t->>'po_no' IN (SELECT d->>'po_no' FROM jsonb_array_elements(batch.details) d) THEN t||jsonb_build_object('status',coalesce(b->>'status','Waiting'),'delivered_on',b->'delivered_on','last_update',b->'last_update','proof_folder',b->'proof_folder','proof_files',b->'proof_files') ELSE t END),'[]'::jsonb) FROM jsonb_array_elements(snap->'crm_tracking') t LEFT JOIN jsonb_array_elements(original->'expected'->'crm_tracking') b ON t->>'id'=b->>'id'));
 result:=public.crm_atomic_replace('delivery','ALL',p_generation,snap,afters,p_operation_id,p_actor);
 UPDATE public.crm_delivery_batches SET reversed_at=now(),reversed_by=p_actor,reverse_operation=p_operation_id WHERE id=p_id;
 RETURN result;
END $$;
REVOKE ALL ON FUNCTION public.crm_delivery_batch_reverse(uuid,uuid,text,text,text) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.crm_delivery_batch_reverse(uuid,uuid,text,text,text) TO service_role;
