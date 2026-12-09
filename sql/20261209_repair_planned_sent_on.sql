-- Add optional planning date without changing historical dates or RPC privileges.
SET LOCAL lock_timeout = '4s';
ALTER TABLE public.crm_repair_jobs ADD COLUMN IF NOT EXISTS planned_sent_on date;

CREATE OR REPLACE FUNCTION public.crm_save_repair_grid(p_project_key text, p_job_key text, p_expected_updated_at timestamp with time zone, p_item jsonb, p_new_items jsonb)
 RETURNS void
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
declare
    item public.crm_repair_jobs;
begin
    if p_job_key is not null then
        item := jsonb_populate_record(null::public.crm_repair_jobs, p_item);
        update public.crm_repair_jobs as j
        set item_name = item.item_name,
            specs = item.specs,
            serial_no = item.serial_no,
            qty = item.qty,
            unit = item.unit,
            supplier = item.supplier,
            received_on = item.received_on,
            sent_on = item.sent_on,
            planned_sent_on = case when p_item ? 'planned_sent_on' then item.planned_sent_on else j.planned_sent_on end,
            expected_return_on = item.expected_return_on,
            returned_on = item.returned_on,
            repair_success = item.repair_success,
            repair_cost = item.repair_cost,
            warranty_required = item.warranty_required,
            warranty_months = item.warranty_months,
            warranty_claim_on = item.warranty_claim_on,
            delivered_on = item.delivered_on,
            delivery_method = item.delivery_method,
            return_due_on = item.return_due_on,
            note = item.note,
            images = item.images,
            updated_at = now()
        where j.project_key = p_project_key and j.job_key = p_job_key
          and j.updated_at is not distinct from p_expected_updated_at
          and j.archived is not true;
        if not found then
            raise exception 'Phiếu đã thay đổi hoặc đã đóng. Tải lại phiếu trước khi lưu.';
        end if;
    end if;

    insert into public.crm_repair_jobs (
        job_key, project_key, customer, created_by, item_name, specs, serial_no, qty, unit, supplier, received_on, planned_sent_on, sent_on, expected_return_on, returned_on, repair_success, repair_cost, warranty_required, warranty_months, warranty_claim_on, delivered_on, delivery_method, return_due_on, note, images
    )
    select n.job_key, p_project_key, n.customer, n.created_by, n.item_name, n.specs, n.serial_no, n.qty, n.unit, n.supplier, n.received_on, n.planned_sent_on, n.sent_on, n.expected_return_on, n.returned_on, n.repair_success, n.repair_cost, n.warranty_required, n.warranty_months, n.warranty_claim_on, n.delivered_on, n.delivery_method, n.return_due_on, n.note, n.images
    from jsonb_populate_recordset(null::public.crm_repair_jobs, p_new_items) as n;
end;
$function$;
