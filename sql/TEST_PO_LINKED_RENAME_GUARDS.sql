-- STAGING ONLY. All fixtures and RPC writes roll back before returning results.
CREATE TEMP TABLE pdca_guard_results(test text,status text,detail text);
DO $guards$
DECLARE dry boolean; outcome text; detail text; label text; response jsonb;
BEGIN
  FOREACH dry IN ARRAY ARRAY[true,false] LOOP
    label:='destination-only collision, dry_run='||dry;
    outcome:='FAIL'; detail:='Collision was accepted';
    BEGIN
      INSERT INTO public.db_customer_orders(customer,po_number)
        VALUES('__PDCA_GUARD_20261112__','PDCA-GUARD-OLD');
      INSERT INTO public.crm_shared_history(customer,quote_no)
        VALUES('__PDCA_GUARD_20261112__','PDCA-GUARD-NEW');
      response:=public.crm_rename_linked_customer_po('__PDCA_GUARD_20261112__','PDCA-GUARD-OLD','PDCA-GUARD-NEW','PDCA-GUARD-20261112',dry);
      RAISE EXCEPTION USING ERRCODE='ZP001',MESSAGE='rollback unexpected success';
    EXCEPTION WHEN SQLSTATE 'ZP001' THEN NULL;
      WHEN OTHERS THEN detail:=SQLERRM;
        IF detail='PO mới đã có dữ liệu tại crm_shared_history' THEN outcome:='PASS'; END IF;
    END;
    INSERT INTO pdca_guard_results VALUES(label,outcome,detail);
    label:='served follow remains protected, dry_run='||dry;
    outcome:='FAIL'; detail:='Served PO was accepted';
    BEGIN
      INSERT INTO public.db_customer_orders(customer,po_number)
        VALUES('__PDCA_GUARD_20261112__','PDCA-GUARD-OLD');
      INSERT INTO public.crm_po_follow(customer,po_no,status,follow_key)
        VALUES('__PDCA_GUARD_20261112__','PDCA-GUARD-OLD','delivered','invalid-key');
      response:=public.crm_rename_linked_customer_po('__PDCA_GUARD_20261112__','PDCA-GUARD-OLD','PDCA-GUARD-NEW','PDCA-GUARD-20261112',dry);
      RAISE EXCEPTION USING ERRCODE='ZP001',MESSAGE='rollback unexpected success';
    EXCEPTION WHEN SQLSTATE 'ZP001' THEN NULL;
      WHEN OTHERS THEN detail:=SQLERRM;
        IF detail LIKE 'PO đã giao/đã giao một phần%' THEN outcome:='PASS'; END IF;
    END;
    INSERT INTO pdca_guard_results VALUES(label,outcome,detail);
  END LOOP;
  outcome:='FAIL'; detail:='Invalid follow key passed preflight';
  BEGIN
    INSERT INTO public.db_customer_orders(customer,po_number)
      VALUES('__PDCA_GUARD_20261112__','PDCA-GUARD-OLD');
    INSERT INTO public.crm_po_follow(customer,po_no,status,follow_key)
      VALUES('__PDCA_GUARD_20261112__','PDCA-GUARD-OLD','pending','invalid-key');
    response:=public.crm_rename_linked_customer_po('__PDCA_GUARD_20261112__','PDCA-GUARD-OLD','PDCA-GUARD-NEW','PDCA-GUARD-20261112',true);
    RAISE EXCEPTION USING ERRCODE='ZP001',MESSAGE='rollback unexpected success';
  EXCEPTION WHEN SQLSTATE 'ZP001' THEN NULL;
    WHEN OTHERS THEN detail:=SQLERRM;
      IF detail LIKE 'Không tái tạo được follow_key%' THEN outcome:='PASS'; END IF;
  END;
  INSERT INTO pdca_guard_results VALUES('invalid follow key rejected in preview',outcome,detail);
  IF EXISTS(SELECT 1 FROM public.db_customer_orders WHERE customer='__PDCA_GUARD_20261112__')
    OR EXISTS(SELECT 1 FROM public.crm_po_follow WHERE customer='__PDCA_GUARD_20261112__')
    OR EXISTS(SELECT 1 FROM public.crm_shared_history WHERE customer='__PDCA_GUARD_20261112__')
    OR EXISTS(SELECT 1 FROM public.crm_po_change_log WHERE actor='PDCA-GUARD-20261112')
  THEN RAISE EXCEPTION 'Guard fixture residue'; END IF;
END $guards$;
SELECT * FROM pdca_guard_results;
