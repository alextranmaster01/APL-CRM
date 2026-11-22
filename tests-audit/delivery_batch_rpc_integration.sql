BEGIN;
SET LOCAL ROLE service_role;
DO $qa$
DECLARE id1 bigint; id2 bigint; snap jsonb; afters jsonb; gen text; result jsonb; op uuid; wait_id bigint;
BEGIN
 INSERT INTO public.crm_users(username,role,active,pw_hash,full_name) VALUES ('QA_BATCH_TMP','Giám đốc','Y','QA-fixture-not-a-password','QA fixture');
 INSERT INTO public.crm_sessions(token_hash,username,expires_at) VALUES ('QA_FAKE_SESSION','QA_BATCH_TMP','2099-01-01 00:00:00');
 INSERT INTO public.crm_documents(doc_no,customer,doc_type,file_id) VALUES ('QA-PROOF','QA_BATCH_TMP','Biên bản giao hàng','QA-fixture');
 INSERT INTO public.crm_po_follow(follow_key,source,customer,po_no,item_code,item_name,qty,amount,unit_price,status) VALUES('QA-BATCH-20261119-A','CRM','QA_BATCH_TMP','QA_BATCH_A','QA1','Synthetic QA',10,1000,100,'open') RETURNING id INTO id1;
 INSERT INTO public.crm_po_follow(follow_key,source,customer,po_no,item_code,item_name,qty,amount,unit_price,status) VALUES('QA-BATCH-20261119-B','CRM','QA_BATCH_TMP','QA_BATCH_B','QA2','Synthetic QA',5,500,100,'open') RETURNING id INTO id2;
 UPDATE public.crm_settings SET value='block' WHERE key='stock_negative';

 gen:=public.crm_recovery_generation();
 snap:=public.crm_atomic_replace('delivery','ALL',gen)->'snapshot';
 afters:=jsonb_set(snap,'{crm_po_follow}',(SELECT jsonb_agg(CASE WHEN (x->>'id')::bigint=id1 THEN x||jsonb_build_object('status','partial','delivered_qty',4,'delivered_date','2026-11-19','delivered_by','QA_BATCH_TMP','proof_folder','QA-folder') WHEN (x->>'id')::bigint=id2 THEN x||jsonb_build_object('status','delivered','delivered_qty',5,'delivered_date','2026-11-19','delivered_by','QA_BATCH_TMP','proof_folder','QA-folder') ELSE x END) FROM jsonb_array_elements(snap->'crm_po_follow') x));
 afters:=jsonb_set(afters,'{crm_payments}',snap->'crm_payments'||jsonb_build_array(jsonb_build_object('po_no','QA_BATCH_A','partner','QA_BATCH_TMP','amount',400,'payment_status','Đợi xuất hóa đơn'),jsonb_build_object('po_no','QA_BATCH_B','partner','QA_BATCH_TMP','amount',500,'payment_status','Đợi xuất hóa đơn')));
 op:=gen_random_uuid();
 BEGIN PERFORM public.crm_delivery_batch_apply('QA_BATCH_TMP','2026-11-19',gen,snap,afters,op,'QA_BATCH_TMP','QA_FAKE_SESSION','QA-PROOF'); RAISE EXCEPTION 'Insufficient stock incorrectly accepted'; EXCEPTION WHEN raise_exception THEN IF SQLERRM<>'Delivery exceeds available stock' THEN RAISE; END IF; END;
 INSERT INTO public.crm_stock_moves(date,item_code,qty,kind,ref,created_by) VALUES ('2026-11-19','QA1',10,'Kiểm kê','QA-BATCH','QA_BATCH_TMP'),('2026-11-19','QA2',5,'Kiểm kê','QA-BATCH','QA_BATCH_TMP');
 result:=public.crm_delivery_batch_apply('QA_BATCH_TMP','2026-11-19',gen,snap,afters,op,'QA_BATCH_TMP','QA_FAKE_SESSION','QA-PROOF');
 IF NOT coalesce((result->>'ok')::boolean,false) OR (SELECT delivered_qty FROM public.crm_po_follow WHERE id=id1)<>4 OR (SELECT status FROM public.crm_po_follow WHERE id=id2)<>'delivered' THEN RAISE EXCEPTION 'Batch write mismatch'; END IF;
 IF public.crm_delivery_batch_apply('QA_BATCH_TMP','2026-11-19',gen,snap,afters,op,'QA_BATCH_TMP','QA_FAKE_SESSION','QA-PROOF') IS DISTINCT FROM result THEN RAISE EXCEPTION 'Retry mismatch'; END IF;
 UPDATE public.crm_payments SET payment_status='Đợi thanh toán',invoice_no='QA-INV' WHERE partner='QA_BATCH_TMP' AND po_no='QA_BATCH_A' RETURNING id INTO wait_id;
 snap:=public.crm_atomic_replace('delivery','ALL',gen)->'snapshot';
 afters:=jsonb_set(snap,'{crm_po_follow}',(SELECT jsonb_agg(CASE WHEN (x->>'id')::bigint=id1 THEN x||jsonb_build_object('status','delivered','delivered_qty',10,'delivered_date','2026-11-19','delivered_by','QA_BATCH_TMP','proof_folder','QA-folder') ELSE x END) FROM jsonb_array_elements(snap->'crm_po_follow') x));
 afters:=jsonb_set(afters,'{crm_payments}',snap->'crm_payments'||jsonb_build_array(jsonb_build_object('po_no','QA_BATCH_A','partner','QA_BATCH_TMP','amount',600,'payment_status','Đợi xuất hóa đơn')));
 result:=public.crm_delivery_batch_apply('QA_BATCH_TMP','2026-11-19',gen,snap,afters,gen_random_uuid(),'QA_BATCH_TMP','QA_FAKE_SESSION','QA-PROOF');
 IF NOT coalesce((result->>'ok')::boolean,false) OR (SELECT delivered_qty FROM public.crm_po_follow WHERE id=id1)<>10 OR (SELECT amount FROM public.crm_payments WHERE id=wait_id)<>400 OR (SELECT sum(amount) FROM public.crm_payments WHERE partner='QA_BATCH_TMP' AND po_no='QA_BATCH_A')<>1000 THEN RAISE EXCEPTION 'Second batch mismatch'; END IF;
END $qa$;
ROLLBACK;