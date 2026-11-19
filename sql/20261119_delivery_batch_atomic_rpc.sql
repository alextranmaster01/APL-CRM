CREATE TABLE public.crm_delivery_batches (
 id uuid PRIMARY KEY, customer text NOT NULL, actor text NOT NULL,
 delivered_on date NOT NULL, details jsonb NOT NULL, proof_doc text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(),
 CHECK (jsonb_typeof(details)='array' AND jsonb_array_length(details)>0)
);
ALTER TABLE public.crm_delivery_batches ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.crm_delivery_batches FROM PUBLIC,anon,authenticated,service_role;
GRANT SELECT,INSERT ON public.crm_delivery_batches TO service_role;

CREATE OR REPLACE FUNCTION public.crm_delivery_stock_key(p_code text,p_partner text)
RETURNS text LANGUAGE plpgsql STABLE SECURITY INVOKER SET search_path=pg_catalog,public AS $$
DECLARE k text; chosen text; n integer;
BEGIN
 k:=regexp_replace(lower(coalesce(p_code,'')),'[^a-z0-9]','','g');
 IF k='' THEN RAISE EXCEPTION 'Missing stock item code'; END IF;
 SELECT min(sku),count(DISTINCT sku) INTO chosen,n FROM public.crm_item_aliases WHERE regexp_replace(lower(alias_code),'[^a-z0-9]','','g')=k AND lower(coalesce(partner,''))=lower(coalesce(p_partner,''));
 IF n>1 THEN RAISE EXCEPTION 'Ambiguous customer item alias'; END IF;
 IF n=1 THEN RETURN regexp_replace(lower(chosen),'[^a-z0-9]','','g'); END IF;
 SELECT min(sku),count(DISTINCT sku) INTO chosen,n FROM (SELECT upper(sku) sku FROM public.crm_item_aliases WHERE regexp_replace(lower(alias_code),'[^a-z0-9]','','g')=k UNION SELECT upper(sku) FROM public.crm_items WHERE regexp_replace(lower(sku),'[^a-z0-9]','','g')=k) x;
 IF n>1 THEN RAISE EXCEPTION 'Ambiguous stock item alias'; END IF;
 RETURN CASE WHEN n=1 THEN regexp_replace(lower(chosen),'[^a-z0-9]','','g') ELSE k END;
END $$;
REVOKE ALL ON FUNCTION public.crm_delivery_stock_key(text,text) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.crm_delivery_stock_key(text,text) TO service_role;

CREATE OR REPLACE FUNCTION public.crm_delivery_batch_apply(p_customer text,p_day date,p_generation text,p_expected jsonb,p_batches jsonb,p_operation_id uuid,p_actor text,p_session_hash text,p_proof_doc text)
RETURNS jsonb LANGUAGE plpgsql SECURITY INVOKER SET search_path=pg_catalog,public AS $$
DECLARE role_name text; details jsonb; result jsonb; prior public.crm_delivery_batches%rowtype;
BEGIN
 IF current_user<>'service_role' THEN RAISE EXCEPTION 'service_role required'; END IF;
 SELECT u.role INTO role_name FROM public.crm_users u JOIN public.crm_sessions s ON s.username=u.username
 WHERE u.username=p_actor AND s.token_hash=p_session_hash AND public.crm_pdca_session_expiry_current(s.expires_at)
 AND upper(btrim(coalesce(u.active,'Y'))) NOT IN ('N','FALSE','0') LIMIT 1;
 IF role_name IS NULL OR role_name NOT IN ('Giám đốc','Sales','Kế toán') THEN RAISE EXCEPTION 'Delivery role or session invalid'; END IF;
 IF p_operation_id IS NULL OR nullif(btrim(p_customer),'') IS NULL OR p_day IS NULL OR p_day>(now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date THEN RAISE EXCEPTION 'Invalid batch identity/date'; END IF;
 IF role_name='Sales' AND NOT EXISTS(SELECT 1 FROM public.crm_sales_assignments s WHERE lower(btrim(s.customer))=lower(btrim(p_customer)) AND s.sales_user=p_actor AND s.from_date::date<=(now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date AND (nullif(s.to_date::text,'') IS NULL OR s.to_date::date>=(now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date)) THEN RAISE EXCEPTION 'Customer not assigned to current sales user'; END IF;
 PERFORM pg_advisory_xact_lock(hashtext('crm_rename_customer_po'));
 SELECT * INTO prior FROM public.crm_delivery_batches WHERE id=p_operation_id;
 IF FOUND THEN
   IF prior.customer<>p_customer OR prior.actor<>p_actor OR prior.delivered_on<>p_day OR prior.proof_doc<>p_proof_doc THEN RAISE EXCEPTION 'Batch UUID conflict'; END IF;
   RETURN public.crm_atomic_replace('delivery','ALL',p_generation,p_expected,p_batches,p_operation_id,p_actor);
 END IF;
 SELECT jsonb_agg(jsonb_build_object('id',a->'id','po_no',a->'po_no','item_code',a->'item_code','qty_before',coalesce((b->>'delivered_qty')::numeric,CASE WHEN b->>'status'='delivered' THEN (b->>'qty')::numeric ELSE 0 END),'qty_after',coalesce((a->>'delivered_qty')::numeric,CASE WHEN a->>'status'='delivered' THEN (a->>'qty')::numeric ELSE 0 END),'amount',public.crm_delivery_value_v2(a)-public.crm_delivery_value_v2(b))) INTO details
 FROM jsonb_array_elements(p_batches->'crm_po_follow') a JOIN jsonb_array_elements(p_expected->'crm_po_follow') b ON a->>'id'=b->>'id' WHERE a IS DISTINCT FROM b;
 IF details IS NULL OR EXISTS(SELECT 1 FROM jsonb_array_elements(p_batches->'crm_po_follow') a JOIN jsonb_array_elements(p_expected->'crm_po_follow') b ON a->>'id'=b->>'id' WHERE a IS DISTINCT FROM b AND (a->>'customer' IS DISTINCT FROM p_customer OR a->>'delivered_date' IS DISTINCT FROM p_day::text OR a->>'delivered_by' IS DISTINCT FROM p_actor OR nullif(a->>'proof_folder','') IS NULL)) OR EXISTS(SELECT 1 FROM jsonb_array_elements(details) d WHERE (d->>'qty_after')::numeric<=(d->>'qty_before')::numeric) THEN RAISE EXCEPTION 'Invalid delivery batch changes'; END IF;
 IF NOT EXISTS(SELECT 1 FROM public.crm_documents d WHERE d.doc_no=p_proof_doc AND d.customer=p_customer AND d.doc_type='Biên bản giao hàng' AND NOT coalesce(d.deleted,false) AND NOT coalesce(d.purged,false) AND nullif(d.file_id,'') IS NOT NULL) THEN RAISE EXCEPTION 'Missing signed delivery proof'; END IF;
 -- Serialize stock reads with receiving, adjustment, and other delivery writers.
 LOCK TABLE public.crm_po_follow,public.crm_tracking,public.db_customer_orders,public.db_supplier_orders,public.crm_stock_moves,public.crm_item_aliases,public.crm_items,public.crm_settings IN SHARE ROW EXCLUSIVE MODE;
 IF EXISTS(SELECT 1 FROM public.crm_settings WHERE key='stock_negative' AND value='block') AND EXISTS(
  WITH needed AS (SELECT public.crm_delivery_stock_key(d->>'item_code',p_customer) k,sum((d->>'qty_after')::numeric-(d->>'qty_before')::numeric) q FROM jsonb_array_elements(details) d GROUP BY 1),
  incoming AS (SELECT public.crm_delivery_stock_key(s.item_code,s.supplier) k,sum(CASE WHEN s.qty_received IS NULL AND EXISTS(SELECT 1 FROM public.crm_tracking t WHERE t.order_type='NCC' AND t.po_no=s.po_number AND t.partner=s.supplier AND t.status IN ('Arrived','Delivered')) THEN coalesce(s.qty,0) ELSE coalesce(s.qty_received,0) END) q FROM public.db_supplier_orders s WHERE nullif(btrim(s.item_code),'') IS NOT NULL GROUP BY 1),
  outgoing AS (SELECT public.crm_delivery_stock_key(f.item_code,f.customer) k,sum(CASE WHEN f.status='delivered' THEN coalesce(f.qty,0) ELSE coalesce(f.delivered_qty,0) END) q FROM public.crm_po_follow f WHERE nullif(btrim(f.item_code),'') IS NOT NULL GROUP BY 1),
  legacy AS (SELECT public.crm_delivery_stock_key(o.item_code,o.customer) k,sum(o.qty) q FROM public.db_customer_orders o WHERE nullif(btrim(o.item_code),'') IS NOT NULL AND EXISTS(SELECT 1 FROM public.crm_tracking t WHERE t.order_type='KH' AND t.po_no=o.po_number AND t.partner=o.customer AND t.status='Delivered') AND NOT EXISTS(SELECT 1 FROM public.crm_po_follow f WHERE f.po_no=o.po_number AND f.customer=o.customer) GROUP BY 1),
  adjustments AS (SELECT public.crm_delivery_stock_key(m.item_code,'') k,sum(m.qty) q FROM public.crm_stock_moves m WHERE nullif(btrim(m.item_code),'') IS NOT NULL GROUP BY 1)
  SELECT 1 FROM needed n LEFT JOIN incoming i USING(k) LEFT JOIN outgoing o USING(k) LEFT JOIN legacy l USING(k) LEFT JOIN adjustments a USING(k) WHERE n.q>coalesce(i.q,0)-coalesce(o.q,0)-coalesce(l.q,0)+coalesce(a.q,0)
 ) THEN RAISE EXCEPTION 'Delivery exceeds available stock'; END IF;
 result:=public.crm_atomic_replace('delivery','ALL',p_generation,p_expected,p_batches,p_operation_id,p_actor);
 INSERT INTO public.crm_delivery_batches(id,customer,actor,delivered_on,details,proof_doc) VALUES(p_operation_id,p_customer,p_actor,p_day,details,p_proof_doc);
 RETURN result;
END $$;
REVOKE ALL ON FUNCTION public.crm_delivery_batch_apply(text,date,text,jsonb,jsonb,uuid,text,text,text) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.crm_delivery_batch_apply(text,date,text,jsonb,jsonb,uuid,text,text,text) TO service_role;
