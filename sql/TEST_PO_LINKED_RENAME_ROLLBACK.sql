-- STAGING ONLY. Every real rename is deliberately rolled back in a subtransaction.
-- Only session-local temporary tables survive long enough to return evidence.
CREATE TEMP TABLE pdca_rename_results(case_no int, status text, detail text, coverage jsonb);
DO $tests$
DECLARE
  mappings jsonb := '[["db_customer_orders","customer","po_number"],["crm_shared_history","customer","quote_no"],["db_supplier_orders","customer","customer_po"],["crm_purchases","customer","po_no"],["crm_po_follow","customer","po_no"],["crm_payments","partner","po_no"],["crm_tracking","partner","po_no"],["crm_documents","customer","po_no"],["crm_po_files","customer","customer_po"],["crm_supplier_payments","customer","customer_po"],["crm_quote_outcomes","customer","po_no"],["crm_company_expenses","customer","customer_po"],["crm_customs_valuation_lines","customer","customer_po"],["crm_paid_history","customer","po_no"],["crm_payment_tracking","customer","po_no"],["crm_po_tracking","customer","po_no"],["crm_sales_history","customer","po_number"],["crm_delivery_logs","customer_name","po_number"],["crm_order_tracking","partner","po_no"],["crm_orders","partner_name","po_number"],["crm_po_list","Customer","PO_no"]]';
  r record; item jsonb; t text; cc text; pc text; n text;
  before_rows jsonb; after_rows jsonb; before_all jsonb; after_all jsonb;
  snapshots jsonb; untouched jsonb; full_before jsonb; audit_before jsonb;
  out jsonb; preview jsonb; verdict text; message text; coverage jsonb;
  seq integer := 0; old_count integer; follow_count integer;
BEGIN
  -- Stable lock order, including every guard and all identity/audit tables.
  FOR t IN SELECT DISTINCT x FROM (
    SELECT value->>0 x FROM jsonb_array_elements(mappings)
    UNION ALL SELECT unnest(ARRAY['crm_bill_inbox','crm_customs_valuation_batches',
      'crm_project_costs','crm_po_registry','crm_po_aliases','crm_po_change_log',
      'crm_customs_decl','crm_projects','crm_po_archive','crm_quotations_log','crm_progress_events'])
  ) tables ORDER BY x LOOP
    EXECUTE format('LOCK TABLE public.%I IN SHARE ROW EXCLUSIVE MODE',t);
  END LOOP;
  FOR r IN SELECT upper(btrim(customer)) customer, upper(btrim(po_number)) po
    FROM public.db_customer_orders WHERE btrim(coalesce(customer,''))<>''
      AND btrim(coalesce(po_number,''))<>'' GROUP BY 1,2 ORDER BY 1,2 LIMIT 40
  LOOP
    seq:=seq+1; n:='PDCA-ROLLBACK-20261112-'||seq;
    verdict:='PASS'; message:='All non-reference fields, customer isolation and rollback verified';
    snapshots:='{}'; untouched:='{}'; full_before:='{}'; coverage:='{}';
    FOR item IN SELECT value FROM jsonb_array_elements(mappings) LOOP
      t:=item->>0; cc:=item->>1; pc:=item->>2;
      EXECUTE format('SELECT coalesce(jsonb_agg(v ORDER BY v::text),''[]'') FROM (SELECT to_jsonb(a)-$3-CASE WHEN $4=''crm_po_follow'' THEN ''follow_key'' ELSE '''' END v FROM public.%I a WHERE upper(btrim(coalesce(%I::text,'''')))=$1 AND upper(btrim(coalesce(%I::text,'''')))=$2) q',t,cc,pc)
        INTO before_rows USING r.customer,r.po,pc,t;
      snapshots:=snapshots||jsonb_build_object(t,before_rows);
      EXECUTE format('SELECT coalesce(jsonb_agg(to_jsonb(a) ORDER BY to_jsonb(a)::text),''[]'') FROM public.%I a WHERE NOT (coalesce(upper(btrim(%I::text)),'''')=$1 AND coalesce(upper(btrim(%I::text)),'''')=$2)',t,cc,pc)
        INTO before_rows USING r.customer,r.po;
      untouched:=untouched||jsonb_build_object(t,before_rows);
      EXECUTE format('SELECT coalesce(jsonb_agg(to_jsonb(a) ORDER BY to_jsonb(a)::text),''[]'') FROM public.%I a',t) INTO before_all;
      full_before:=full_before||jsonb_build_object(t,before_all);
    END LOOP;
    SELECT jsonb_build_object('registry',(SELECT coalesce(jsonb_agg(to_jsonb(a) ORDER BY to_jsonb(a)::text),'[]') FROM public.crm_po_registry a),
      'aliases',(SELECT coalesce(jsonb_agg(to_jsonb(a) ORDER BY to_jsonb(a)::text),'[]') FROM public.crm_po_aliases a),
      'log',(SELECT coalesce(jsonb_agg(to_jsonb(a) ORDER BY to_jsonb(a)::text),'[]') FROM public.crm_po_change_log a)) INTO audit_before;
    BEGIN
      preview:=public.crm_rename_linked_customer_po(r.customer,r.po,n,'PDCA-ROLLBACK-20261112',true);
      out:=public.crm_rename_linked_customer_po(r.customer,r.po,n,'PDCA-ROLLBACK-20261112',false);
      IF preview->'tables' IS DISTINCT FROM out->'tables' THEN RAISE EXCEPTION 'ASSERT: preview counts differ'; END IF;
      coverage:=out->'tables';
      FOR item IN SELECT value FROM jsonb_array_elements(mappings) LOOP
        t:=item->>0; cc:=item->>1; pc:=item->>2;
        EXECUTE format('SELECT coalesce(jsonb_agg(v ORDER BY v::text),''[]'') FROM (SELECT to_jsonb(a)-$3-CASE WHEN $4=''crm_po_follow'' THEN ''follow_key'' ELSE '''' END v FROM public.%I a WHERE upper(btrim(coalesce(%I::text,'''')))=$1 AND upper(btrim(coalesce(%I::text,'''')))=$2) q',t,cc,pc)
          INTO after_rows USING r.customer,n,pc,t;
        IF after_rows IS DISTINCT FROM snapshots->t THEN RAISE EXCEPTION 'ASSERT: non-reference fields changed in %',t; END IF;
        EXECUTE format('SELECT count(*) FROM public.%I WHERE upper(btrim(coalesce(%I::text,'''')))=$1 AND upper(btrim(coalesce(%I::text,'''')))=$2',t,cc,pc)
          INTO old_count USING r.customer,r.po;
        IF old_count<>0 THEN RAISE EXCEPTION 'ASSERT: old references in %',t; END IF;
        EXECUTE format('SELECT coalesce(jsonb_agg(to_jsonb(a) ORDER BY to_jsonb(a)::text),''[]'') FROM public.%I a WHERE NOT (coalesce(upper(btrim(%I::text)),'''')=$1 AND coalesce(upper(btrim(%I::text)),'''')=$2)',t,cc,pc)
          INTO after_rows USING r.customer,n;
        IF after_rows IS DISTINCT FROM untouched->t THEN RAISE EXCEPTION 'ASSERT: unrelated rows changed in %',t; END IF;
      END LOOP;
      IF NOT EXISTS(SELECT 1 FROM public.crm_po_change_log WHERE po_uid=(out->>'po_uid')::uuid AND new_po=n AND actor='PDCA-ROLLBACK-20261112')
        THEN RAISE EXCEPTION 'ASSERT: missing durable audit'; END IF;
      RAISE EXCEPTION USING ERRCODE='ZP001',MESSAGE='intentional rollback';
    EXCEPTION WHEN SQLSTATE 'ZP001' THEN NULL;
      WHEN OTHERS THEN
        message:=SQLERRM;
        IF message LIKE 'PO đã giao/đã giao một phần%' OR message LIKE 'PO có tham chiếu nhiều mã/chuỗi%' OR message LIKE 'PO xuất hiện trong chuỗi/tài liệu lịch sử%' OR message LIKE 'Có %dòng tham chiếu không rõ khách%' OR message LIKE '%chứa PO cũ thiếu khách%' OR message LIKE 'Không tái tạo được follow_key%' OR message LIKE 'PO có tracking loại NCC%'
          THEN verdict:='BLOCKED'; ELSE verdict:='FAIL'; END IF;
    END;
    FOR item IN SELECT value FROM jsonb_array_elements(mappings) LOOP
      t:=item->>0;
      EXECUTE format('SELECT coalesce(jsonb_agg(to_jsonb(a) ORDER BY to_jsonb(a)::text),''[]'') FROM public.%I a',t) INTO after_all;
      IF after_all IS DISTINCT FROM full_before->t THEN RAISE EXCEPTION 'ROLLBACK RESIDUE in %',t; END IF;
    END LOOP;
    SELECT jsonb_build_object('registry',(SELECT coalesce(jsonb_agg(to_jsonb(a) ORDER BY to_jsonb(a)::text),'[]') FROM public.crm_po_registry a),
      'aliases',(SELECT coalesce(jsonb_agg(to_jsonb(a) ORDER BY to_jsonb(a)::text),'[]') FROM public.crm_po_aliases a),
      'log',(SELECT coalesce(jsonb_agg(to_jsonb(a) ORDER BY to_jsonb(a)::text),'[]') FROM public.crm_po_change_log a)) INTO after_all;
    IF after_all IS DISTINCT FROM audit_before THEN RAISE EXCEPTION 'ROLLBACK RESIDUE in identity/audit'; END IF;
    INSERT INTO pdca_rename_results VALUES(seq,verdict,message,coverage);
  END LOOP;
END $tests$;
SELECT status,count(*) cases,jsonb_agg(jsonb_build_object('case',case_no,'detail',detail,'coverage',coverage) ORDER BY case_no) evidence FROM pdca_rename_results GROUP BY status;
