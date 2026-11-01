-- APPLY ON TEST DATABASE FIRST. This does NOT delete existing quotation rows.
create table if not exists public.crm_quote_archives (
  customer text not null,
  quote_no text not null,
  archived_at timestamptz not null default now(),
  archived_by text not null,
  reason text not null,
  primary key (customer, quote_no)
);
create index if not exists crm_quote_archives_date_idx on public.crm_quote_archives (archived_at desc);
-- Do not grant anonymous write access; server uses Supabase service role.
