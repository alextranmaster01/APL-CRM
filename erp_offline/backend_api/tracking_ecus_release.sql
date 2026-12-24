BEGIN;
CREATE OR REPLACE FUNCTION public.crm_release_urgent_ecus_invoice(p_id bigint, p_expected text)
RETURNS void LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, public AS $rpc$
BEGIN
    UPDATE public.crm_payments SET source='giao gấp · NK đã về'
      WHERE id=p_id AND xmin::text=p_expected AND source='giao gấp'
        AND payment_status='Đợi xuất hóa đơn';
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Phiếu chờ xuất hóa đơn đã thay đổi' USING ERRCODE='40001';
    END IF;
END $rpc$;
REVOKE ALL ON FUNCTION public.crm_release_urgent_ecus_invoice(bigint,text) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.crm_release_urgent_ecus_invoice(bigint,text) TO service_role;
NOTIFY pgrst,'reload schema';
COMMIT;
