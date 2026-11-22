-- Additive quantity state. Legacy delivered rows retain their original quantity and dates.
ALTER TABLE public.crm_po_follow ADD COLUMN IF NOT EXISTS delivered_qty numeric;
ALTER TABLE public.crm_po_follow ADD CONSTRAINT crm_follow_delivered_qty_range
 CHECK (delivered_qty IS NULL OR (delivered_qty::text NOT IN ('NaN','Infinity','-Infinity') AND delivered_qty >= 0 AND delivered_qty <= qty));

CREATE OR REPLACE FUNCTION public.crm_delivery_value_v2(r jsonb)
RETURNS numeric LANGUAGE sql IMMUTABLE SET search_path=pg_catalog AS $$
 SELECT CASE WHEN r->>'status'='delivered' THEN (r->>'amount')::numeric
   WHEN coalesce((r->>'delivered_qty')::numeric,0)=0 THEN 0
   ELSE round((r->>'amount')::numeric*(r->>'delivered_qty')::numeric/nullif((r->>'qty')::numeric,0),2) END
$$;
REVOKE ALL ON FUNCTION public.crm_delivery_value_v2(jsonb) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.crm_delivery_value_v2(jsonb) TO service_role;

CREATE OR REPLACE FUNCTION public.crm_validate_delivery(p_before jsonb,p_after jsonb,p_actor text)
RETURNS void LANGUAGE plpgsql SET search_path=pg_catalog,public AS $$
DECLARE t text; o jsonb; n jsonb; g record; q numeric; oldq numeric; newq numeric;
 old_value numeric; new_value numeric; old_wait numeric; new_wait numeric; old_issued numeric; wait_count integer;
BEGIN
 FOR t IN SELECT unnest(ARRAY['crm_po_follow','crm_tracking','crm_payments']) LOOP
  IF jsonb_typeof(p_before->t) IS DISTINCT FROM 'array' OR jsonb_typeof(p_after->t) IS DISTINCT FROM 'array' THEN RAISE EXCEPTION 'Incomplete delivery snapshot'; END IF;
  FOR o IN SELECT value FROM jsonb_array_elements(p_before->t) LOOP
   IF (SELECT count(*) FROM jsonb_array_elements(p_after->t) x WHERE x->>'id'=o->>'id')<>1 THEN RAISE EXCEPTION 'Delivery must retain each existing ID exactly once'; END IF;
  END LOOP;
 END LOOP;
 FOR n IN SELECT value FROM jsonb_array_elements(p_after->'crm_po_follow') LOOP
  SELECT value INTO o FROM jsonb_array_elements(p_before->'crm_po_follow') x WHERE x->>'id'=n->>'id';
  IF NOT FOUND OR (n-ARRAY['status','delivered_qty','delivered_date','late_days','delivered_by','proof_folder','proof_files']) IS DISTINCT FROM (o-ARRAY['status','delivered_qty','delivered_date','late_days','delivered_by','proof_folder','proof_files']) THEN RAISE EXCEPTION 'Delivery cannot change financial line identity/amount'; END IF;
  IF n=o THEN CONTINUE; END IF;
  IF coalesce(n->>'customer','')='' OR coalesce(n->>'po_no','')='' OR n->>'qty' IS NULL OR n->>'amount' IS NULL OR n->>'qty' IN ('NaN','Infinity','-Infinity') OR n->>'amount' IN ('NaN','Infinity','-Infinity') OR (n->>'amount')::numeric<0 OR n->>'delivered_qty' IN ('NaN','Infinity','-Infinity') THEN RAISE EXCEPTION 'Invalid delivery quantity or value'; END IF;
  q:=(n->>'qty')::numeric;
  oldq:=CASE WHEN o->>'status'='delivered' THEN q ELSE coalesce((o->>'delivered_qty')::numeric,0) END;
  newq:=CASE WHEN n->>'status'='delivered' THEN q ELSE coalesce((n->>'delivered_qty')::numeric,0) END;
  IF q<=0 OR oldq<0 OR oldq>q OR newq<0 OR newq>q OR newq=oldq OR (n->>'status') IS DISTINCT FROM (CASE WHEN newq=0 THEN 'open' WHEN newq=q THEN 'delivered' ELSE 'partial' END) OR (n->>'delivered_qty' IS NOT NULL AND (n->>'delivered_qty')::numeric<>newq) THEN RAISE EXCEPTION 'Invalid delivery quantity transition'; END IF;
  IF newq>oldq AND (n->>'delivered_by' IS DISTINCT FROM p_actor OR nullif(n->>'delivered_date','') IS NULL) THEN RAISE EXCEPTION 'Delivery actor and date required'; END IF;
 END LOOP;
 -- Existing issued/settled invoices are immutable; exactly one open invoice per changed PO.
 FOR g IN SELECT DISTINCT a->>'customer' customer,a->>'po_no' po FROM jsonb_array_elements(p_after->'crm_po_follow') a JOIN jsonb_array_elements(p_before->'crm_po_follow') b ON b->>'id'=a->>'id' WHERE a IS DISTINCT FROM b LOOP
  SELECT coalesce(sum(public.crm_delivery_value_v2(x)),0) INTO old_value FROM jsonb_array_elements(p_before->'crm_po_follow') x WHERE x->>'customer'=g.customer AND x->>'po_no'=g.po;
  SELECT coalesce(sum(public.crm_delivery_value_v2(x)),0) INTO new_value FROM jsonb_array_elements(p_after->'crm_po_follow') x WHERE x->>'customer'=g.customer AND x->>'po_no'=g.po;
  SELECT coalesce(sum((x->>'amount')::numeric),0) INTO old_issued FROM jsonb_array_elements(p_before->'crm_payments') x WHERE x->>'partner'=g.customer AND x->>'po_no'=g.po AND x->>'payment_status' IN ('Đợi thanh toán','Đã nhận thanh toán') AND nullif(btrim(x->>'invoice_no'),'') IS NOT NULL;
  IF EXISTS(SELECT 1 FROM jsonb_array_elements(p_before->'crm_payments') x WHERE x->>'partner'=g.customer AND x->>'po_no'=g.po AND (x->>'amount' IS NULL OR x->>'amount' IN ('NaN','Infinity','-Infinity') OR (x->>'amount')::numeric<0 OR (x->>'payment_status'='Đợi xuất hóa đơn') IS DISTINCT FROM (nullif(btrim(x->>'invoice_no'),'') IS NULL) OR x->>'payment_status' NOT IN ('Đợi xuất hóa đơn','Đợi thanh toán','Đã nhận thanh toán'))) THEN RAISE EXCEPTION 'Existing receivable requires reconciliation'; END IF;
  SELECT count(*),coalesce(sum((x->>'amount')::numeric),0) INTO wait_count,old_wait FROM jsonb_array_elements(p_before->'crm_payments') x WHERE x->>'partner'=g.customer AND x->>'po_no'=g.po AND x->>'payment_status'='Đợi xuất hóa đơn';
  IF wait_count>1 OR old_wait+old_issued IS DISTINCT FROM old_value THEN RAISE EXCEPTION 'Existing delivery balance requires reconciliation'; END IF;
  SELECT count(*),coalesce(sum((x->>'amount')::numeric),0) INTO wait_count,new_wait FROM jsonb_array_elements(p_after->'crm_payments') x WHERE x->>'partner'=g.customer AND x->>'po_no'=g.po AND x->>'payment_status'='Đợi xuất hóa đơn';
  IF wait_count<>1 OR new_wait<0 OR new_wait::text IN ('NaN','Infinity','-Infinity') OR new_wait+old_issued IS DISTINCT FROM new_value THEN RAISE EXCEPTION 'Delivery receivable delta mismatch or issued invoice reversal'; END IF;
 END LOOP;
 FOR n IN SELECT value FROM jsonb_array_elements(p_after->'crm_payments') LOOP
  SELECT value INTO o FROM jsonb_array_elements(p_before->'crm_payments') x WHERE x->>'id'=n->>'id';
  IF n=o THEN CONTINUE; END IF;
  IF n->>'payment_status' IS DISTINCT FROM 'Đợi xuất hóa đơn' OR nullif(btrim(n->>'invoice_no'),'') IS NOT NULL OR n->>'amount' IS NULL OR n->>'amount' IN ('NaN','Infinity','-Infinity') THEN RAISE EXCEPTION 'Issued invoice requires reconciliation'; END IF;
  IF o IS NOT NULL THEN
   IF o->>'payment_status' IS DISTINCT FROM 'Đợi xuất hóa đơn' OR (n-ARRAY['amount','delivered_date','source']) IS DISTINCT FROM (o-ARRAY['amount','delivered_date','source']) THEN RAISE EXCEPTION 'Delivery cannot change invoice identity or settlement'; END IF;
  ELSIF n ? 'id' OR (n-ARRAY['po_no','partner','amount','payment_status','delivered_date','eta_payment','source'])<>'{}'::jsonb THEN RAISE EXCEPTION 'Invalid new delivery receivable'; END IF;
  IF NOT EXISTS(SELECT 1 FROM jsonb_array_elements(p_after->'crm_po_follow') a JOIN jsonb_array_elements(p_before->'crm_po_follow') b ON a->>'id'=b->>'id' WHERE a->>'customer'=n->>'partner' AND a->>'po_no'=n->>'po_no' AND a IS DISTINCT FROM b) THEN RAISE EXCEPTION 'Receivable changed without delivery transition'; END IF;
 END LOOP;
 FOR n IN SELECT value FROM jsonb_array_elements(p_after->'crm_tracking') LOOP
  SELECT value INTO o FROM jsonb_array_elements(p_before->'crm_tracking') x WHERE x->>'id'=n->>'id';
  IF NOT FOUND THEN RAISE EXCEPTION 'Delivery cannot insert Tracking'; END IF;
  IF n=o THEN CONTINUE; END IF;
  IF n->>'order_type' IS DISTINCT FROM 'KH' OR (n-ARRAY['status','delivered_on','last_update','eta','proof_folder','proof_files','proof_image']) IS DISTINCT FROM (o-ARRAY['status','delivered_on','last_update','eta','proof_folder','proof_files','proof_image']) THEN RAISE EXCEPTION 'Delivery cannot change Tracking owner'; END IF;
  IF NOT EXISTS(SELECT 1 FROM jsonb_array_elements(p_after->'crm_po_follow') a JOIN jsonb_array_elements(p_before->'crm_po_follow') b ON a->>'id'=b->>'id' WHERE a->>'customer'=n->>'partner' AND a->>'po_no'=n->>'po_no' AND a IS DISTINCT FROM b) THEN RAISE EXCEPTION 'Tracking changed without delivery transition'; END IF;
  IF n->>'status'='Delivered' AND EXISTS(SELECT 1 FROM jsonb_array_elements(p_after->'crm_po_follow') x WHERE x->>'customer'=n->>'partner' AND x->>'po_no'=n->>'po_no' AND coalesce(x->>'status','')<>'delivered') THEN RAISE EXCEPTION 'Cannot close partially delivered Tracking'; END IF;
 END LOOP;
END $$;
