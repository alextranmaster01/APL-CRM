-- Synthetic, no inserts or updates. 1000 valid and 3000 invalid scenarios.
DO $$ DECLARE i int; b jsonb; a jsonb; r jsonb; q int; d int; rejected boolean; BEGIN
 FOR i IN 1..1000 LOOP
 q:=2+i%97; d:=1+i%(q-1);
 r:=jsonb_build_object('id',i,'customer','QA_ONLY','po_no','QA_PO','qty',q,'amount',q*100,'status','open','delivered_qty',null);
 b:=jsonb_build_object('crm_po_follow',jsonb_build_array(r),'crm_tracking','[]'::jsonb,'crm_payments','[]'::jsonb);
 a:=jsonb_build_object('crm_po_follow',jsonb_build_array(r||jsonb_build_object('status','partial','delivered_qty',d,'delivered_by','QA_ONLY','delivered_date','2026-11-19')),'crm_tracking','[]'::jsonb,'crm_payments',jsonb_build_array(jsonb_build_object('po_no','QA_PO','partner','QA_ONLY','amount',d*100,'payment_status','Đợi xuất hóa đơn')));
 PERFORM public.crm_validate_delivery(b,a,'QA_ONLY');
 rejected:=false;
 BEGIN PERFORM public.crm_validate_delivery(b,jsonb_set(a,'{crm_po_follow,0,delivered_qty}',to_jsonb(q+1)),'QA_ONLY'); EXCEPTION WHEN raise_exception THEN rejected:=true; END;
 IF NOT rejected THEN RAISE EXCEPTION 'excess case % accepted',i; END IF;
 rejected:=false;
 BEGIN PERFORM public.crm_validate_delivery(b,jsonb_set(a,'{crm_payments,0,amount}',to_jsonb(d*100+1)),'QA_ONLY'); EXCEPTION WHEN raise_exception THEN rejected:=true; END;
 IF NOT rejected THEN RAISE EXCEPTION 'wrong amount % accepted',i; END IF;
 rejected:=false;
 BEGIN PERFORM public.crm_validate_delivery(b,jsonb_set(a,'{crm_po_follow,0,qty}',to_jsonb(q+1)),'QA_ONLY'); EXCEPTION WHEN raise_exception THEN rejected:=true; END;
 IF NOT rejected THEN RAISE EXCEPTION 'changed order % accepted',i; END IF;
 END LOOP;
END $$;
