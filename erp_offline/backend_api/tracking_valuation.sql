BEGIN;
CREATE OR REPLACE FUNCTION public.crm_tracking_save_declared_price(
    p_po text, p_actor text, p_pct numeric, p_lines jsonb
) RETURNS text LANGUAGE plpgsql SECURITY INVOKER SET search_path=pg_catalog,public AS $rpc$
DECLARE b public.crm_customs_valuation_batches%ROWTYPE;
    line public.crm_customs_valuation_lines%ROWTYPE; rec jsonb;
    prior jsonb := '[]'::jsonb; next_rows jsonb := '[]'::jsonb;
    code text := 'HQ-' || p_po;
BEGIN
    IF jsonb_typeof(p_lines) IS DISTINCT FROM 'array' OR jsonb_array_length(p_lines)=0 OR p_pct NOT BETWEEN 10 AND 100 THEN
        RAISE EXCEPTION 'Dữ liệu giá khai không hợp lệ';
    END IF;
    SELECT * INTO b FROM public.crm_customs_valuation_batches WHERE batch_code=code FOR UPDATE;
    IF NOT FOUND THEN
        INSERT INTO public.crm_customs_valuation_batches(batch_code,status,currency,supplier_po,customer_po,supplier,notes,created_by,updated_by)
        VALUES(code,'APPROVED','VND',p_po,p_lines->0->>'customer_po',p_lines->0->>'supplier',
               format('Giá khai = %s%% giá mua VND',p_pct),p_actor,p_actor) RETURNING * INTO b;
    ELSE
        UPDATE public.crm_customs_valuation_batches
        SET status='APPROVED',currency='VND',notes=format('Giá khai = %s%% giá mua VND',p_pct),
            updated_by=p_actor,version=version+1 WHERE id=b.id;
    END IF;
    FOR rec IN SELECT value FROM jsonb_array_elements(p_lines) LOOP
        line := jsonb_populate_record(NULL::public.crm_customs_valuation_lines,rec);
        IF line.supplier_po IS DISTINCT FROM p_po OR line.declaration_unit IS NULL OR NOT EXISTS(
            SELECT 1 FROM public.db_supplier_orders o WHERE o.id=line.source_supplier_line_id AND o.po_number=p_po
        ) THEN RAISE EXCEPTION 'Dòng giá khai không thuộc PO NCC hoặc thiếu giá'; END IF;
        SELECT prior || coalesce(jsonb_agg(jsonb_build_object('item_code',item_code,'declaration_unit',declaration_unit,
               'currency',declaration_currency)),'[]'::jsonb) INTO prior FROM public.crm_customs_valuation_lines
               WHERE batch_id=b.id AND source_supplier_line_id=line.source_supplier_line_id;
        INSERT INTO public.crm_customs_valuation_lines(batch_id,source_supplier_line_id,supplier_po,customer_po,customer,supplier,
            item_code,item_name,specs,qty,uom,buy_unit,buy_currency,reference_unit,fx_rate,declaration_unit,declaration_currency,formula)
        VALUES(b.id,line.source_supplier_line_id,line.supplier_po,line.customer_po,line.customer,line.supplier,
            line.item_code,line.item_name,line.specs,line.qty,line.uom,line.buy_unit,line.buy_currency,line.reference_unit,
            line.fx_rate,line.declaration_unit,line.declaration_currency,line.formula)
        ON CONFLICT(batch_id,source_supplier_line_id) DO UPDATE SET
            supplier_po=excluded.supplier_po,customer_po=excluded.customer_po,customer=excluded.customer,supplier=excluded.supplier,
            item_code=excluded.item_code,item_name=excluded.item_name,specs=excluded.specs,qty=excluded.qty,uom=excluded.uom,
            buy_unit=excluded.buy_unit,buy_currency=excluded.buy_currency,reference_unit=excluded.reference_unit,
            fx_rate=excluded.fx_rate,declaration_unit=excluded.declaration_unit,declaration_currency=excluded.declaration_currency,
            formula=excluded.formula;
        next_rows := next_rows || jsonb_build_array(jsonb_build_object('item_code',line.item_code,'declaration_unit',line.declaration_unit));
    END LOOP;
    INSERT INTO public.crm_customs_valuation_audit(batch_id,actor,action,details)
    VALUES(b.id,p_actor,'SAVE_DECLARED_PRICE',jsonb_build_object('pct',p_pct,'before',prior,'after',next_rows));
    RETURN code;
END $rpc$;
REVOKE ALL ON FUNCTION public.crm_tracking_save_declared_price(text,text,numeric,jsonb) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.crm_tracking_save_declared_price(text,text,numeric,jsonb) TO service_role;
NOTIFY pgrst,'reload schema';
COMMIT;
