-- Repair archive contract for the existing UI. Apply and validate on Staging only.
ALTER TABLE public.crm_repair_projects ADD COLUMN IF NOT EXISTS archived boolean NOT NULL DEFAULT false;

CREATE OR REPLACE FUNCTION public.crm_repair_set_archived(
    p_kind text, p_project text, p_rows jsonb, p_archived boolean
)
RETURNS integer
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
SET lock_timeout = '3s'
AS $archive$
DECLARE
    expected integer;
    changed integer;
    changed_at timestamptz := clock_timestamp();
BEGIN
    IF p_kind IS NULL OR p_kind NOT IN ('job','project') OR p_archived IS NULL THEN
        RAISE EXCEPTION 'Thao tác lưu trữ không hợp lệ.';
    END IF;
    IF p_rows IS NULL OR jsonb_typeof(p_rows) <> 'array' THEN
        RAISE EXCEPTION 'Chọn từ 1 đến 100 mục.';
    END IF;
    expected := jsonb_array_length(p_rows);
    IF expected NOT BETWEEN 1 AND 100 THEN
        RAISE EXCEPTION 'Chọn từ 1 đến 100 mục.';
    END IF;
    IF EXISTS (
        SELECT 1 FROM jsonb_array_elements(p_rows) AS e(value)
        WHERE jsonb_typeof(e.value) <> 'object'
           OR jsonb_typeof(e.value->'key') IS DISTINCT FROM 'string'
           OR jsonb_typeof(e.value->'version') IS DISTINCT FROM 'string'
           OR nullif(btrim(e.value->>'key'),'') IS NULL
           OR nullif(btrim(e.value->>'version'),'') IS NULL
    ) OR (
        SELECT count(DISTINCT e.value->>'key') FROM jsonb_array_elements(p_rows) AS e(value)
    ) <> expected THEN
        RAISE EXCEPTION 'Mã trùng hoặc thiếu mã/phiên bản.';
    END IF;

    IF p_kind = 'job' THEN
        IF nullif(btrim(p_project),'') IS NULL THEN RAISE EXCEPTION 'Thiếu phạm vi dự án.'; END IF;
        -- Acquire relation locks before the project row, matching normal job writes.
        LOCK TABLE public.crm_repair_jobs IN ROW EXCLUSIVE MODE;
        PERFORM 1 FROM public.crm_repair_projects p WHERE p.project_key=p_project AND NOT p.archived FOR UPDATE;
        IF NOT FOUND THEN RAISE EXCEPTION 'Dự án đã đổi trạng thái hoặc ngoài phạm vi.'; END IF;
        UPDATE public.crm_repair_jobs j SET archived=p_archived, updated_at=changed_at
        FROM jsonb_to_recordset(p_rows) AS r(key text, version timestamptz)
        WHERE j.job_key=r.key AND j.project_key=p_project AND j.updated_at=r.version
          AND coalesce(j.archived,false) IS DISTINCT FROM p_archived;
    ELSE
        IF nullif(btrim(p_project),'') IS NOT NULL THEN RAISE EXCEPTION 'Phạm vi dự án không hợp lệ.'; END IF;
        IF p_archived THEN
            -- The active-ticket check and archive must see the same ticket set.
            LOCK TABLE public.crm_repair_jobs IN SHARE ROW EXCLUSIVE MODE;
        END IF;
        PERFORM 1 FROM public.crm_repair_projects p
          JOIN jsonb_to_recordset(p_rows) AS r(key text, version timestamptz) ON p.project_key=r.key
          ORDER BY p.project_key FOR UPDATE OF p;
        IF p_archived AND EXISTS (
            SELECT 1 FROM public.crm_repair_jobs j
            JOIN jsonb_to_recordset(p_rows) AS r(key text, version timestamptz) ON j.project_key=r.key
            WHERE NOT coalesce(j.archived,false) AND j.delivered_on IS NULL
        ) THEN RAISE EXCEPTION 'Còn phiếu chưa trả khách. Chưa thể lưu trữ dự án.'; END IF;
        UPDATE public.crm_repair_projects p SET archived=p_archived, updated_at=changed_at
        FROM jsonb_to_recordset(p_rows) AS r(key text, version timestamptz)
        WHERE p.project_key=r.key AND p.updated_at=r.version AND p.archived IS DISTINCT FROM p_archived;
    END IF;
    GET DIAGNOSTICS changed = ROW_COUNT;
    IF changed <> expected THEN
        RAISE EXCEPTION 'Dòng đã đổi phiên bản, trạng thái hoặc nằm ngoài phạm vi. Tải lại rồi thử.';
    END IF;
    RETURN changed;
END;
$archive$;

REVOKE ALL ON FUNCTION public.crm_repair_set_archived(text,text,jsonb,boolean) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.crm_repair_set_archived(text,text,jsonb,boolean) TO service_role;
NOTIFY pgrst, 'reload schema';
