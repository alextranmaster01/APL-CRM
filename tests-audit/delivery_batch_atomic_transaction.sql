BEGIN;
SET LOCAL ROLE service_role;
DO $qa$
DECLARE id1 bigint; id2 bigint; snap jsonb; afters jsonb; gen text; result jsonb; op uuid; wait_id bigint;
BEGIN
 INSERT INTO public.crm_po_follow(follow_key,source,customer,po_no,item_code,item_name,qty,amount,unit_price,status) VALUES('QA-BATCH-20261119-A','CRM','QA_BATCH_TMP','QA_BATCH_A','QA1','Synthetic QA',10,1000,100,'open') RETURNING id INTO id1;
 INSERT INTO public.crm_po_follow(follow_key,source,customer,po_no,item_code,item_name,qty,amount,unit_price,status) VALUES('QA-BATCH-20261119-B','CRM','QA_BATCH_TMP','QA_BATCH_B','QA2','Synthetic QA',5,500,100,'open') RETURNING id INTO id2;
 gen:=public.crm_recovery_generation();
 snap:=public.crm_atomic_replace('delivery','ALL',gen)->'snapshot';
 afters:=jsonb_set(snap,'{crm_po_follow}',(SELECT jsonb_agg(CASE WHEN (x->>'id')::bigint=id1 THEN x||jsonb_build_object('status','partial','delivered_qty',4,'delivered_date','2026-11-19','delivered_by','QA_BATCH_TMP') WHEN (x->>'id')::bigint=id2 THEN x||jsonb_build_object('status','delivered','delivered_qty',5,'delivered_date','2026-11-19','delivered_by','QA_BATCH_TMP') ELSE x END) FROM jsonb_array_elements(snap->'crm_po_follow') x));
 afters:=jsonb_set(afters,'{crm_payments}',snap->'crm_payments'||jsonb_build_array(jsonb_build_object('po_no','QA_BATCH_A','partner','QA_BATCH_TMP','amount',400,'payment_status','Đợi xuất hóa đơn'),jsonb_build_object('po_no','QA_BATCH_B','partner','QA_BATCH_TMP','amount',500,'payment_status','Đợi xuất hóa đơn')));
 op:=gen_random_uuid();
 result:=public.crm_atomic_replace('delivery','ALL',gen,snap,afters,op,'QA_BATCH_TMP');
 IF NOT coalesce((result->>'ok')::boolean,false) OR (SELECT delivered_qty FROM public.crm_po_follow WHERE id=id1)<>4 OR (SELECT status FROM public.crm_po_follow WHERE id=id2)<>'delivered' THEN RAISE EXCEPTION 'Batch write mismatch'; END IF;
 IF public.crm_atomic_replace('delivery','ALL',gen,snap,afters,op,'QA_BATCH_TMP') IS DISTINCT FROM result THEN RAISE EXCEPTION 'Retry mismatch'; END IF;
 UPDATE public.crm_payments SET payment_status='Đợi thanh toán',invoice_no='QA-INV' WHERE partner='QA_BATCH_TMP' AND po_no='QA_BATCH_A' RETURNING id INTO wait_id;
 snap:=public.crm_atomic_replace('delivery','ALL',gen)->'snapshot';
 afters:=jsonb_set(snap,'{crm_po_follow}',(SELECT jsonb_agg(CASE WHEN (x->>'id')::bigint=id1 THEN x||jsonb_build_object('status','delivered','delivered_qty',10,'delivered_date','2026-11-19','delivered_by','QA_BATCH_TMP') ELSE x END) FROM jsonb_array_elements(snap->'crm_po_follow') x));
 afters:=jsonb_set(afters,'{crm_payments}',snap->'crm_payments'||jsonb_build_array(jsonb_build_object('po_no','QA_BATCH_A','partner','QA_BATCH_TMP','amount',600,'payment_status','Đợi xuất hóa đơn')));
 result:=public.crm_atomic_replace('delivery','ALL',gen,snap,afters,gen_random_uuid(),'QA_BATCH_TMP');
 IF NOT coalesce((result->>'ok')::boolean,false) OR (SELECT delivered_qty FROM public.crm_po_follow WHERE id=id1)<>10 OR (SELECT amount FROM public.crm_payments WHERE id=wait_id)<>400 OR (SELECT sum(amount) FROM public.crm_payments WHERE partner='QA_BATCH_TMP' AND po_no='QA_BATCH_A')<>1000 THEN RAISE EXCEPTION 'Second batch mismatch'; END IF;
END $qa$;
ROLLBACK;