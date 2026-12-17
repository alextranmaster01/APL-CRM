BEGIN;
CREATE OR REPLACE FUNCTION public.crm_mark_ncc_outside_delivered(
    p_id bigint, p_xmin text, p_patch jsonb
) RETURNS void LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, public AS $rpc$
DECLARE patch public.crm_tracking%ROWTYPE;
BEGIN
    patch := jsonb_populate_record(NULL::public.crm_tracking, p_patch);
    UPDATE public.crm_tracking
    SET status = 'Delivered', last_update = patch.last_update,
        ordered_at = coalesce(patch.ordered_at, ordered_at),
        ordered_by = coalesce(patch.ordered_by, ordered_by)
    WHERE id = p_id AND xmin::text = p_xmin AND order_type = 'NCC';
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Tracking snapshot conflict' USING ERRCODE = '40001';
    END IF;
END $rpc$;
REVOKE ALL ON FUNCTION public.crm_mark_ncc_outside_delivered(bigint,text,jsonb) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.crm_mark_ncc_outside_delivered(bigint,text,jsonb) TO service_role;
COMMIT;
