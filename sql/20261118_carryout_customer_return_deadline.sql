-- STAGING applied 2026-11-18; MAIN requires separate release gate.
alter table public.crm_repair_jobs add column if not exists return_due_on date;
