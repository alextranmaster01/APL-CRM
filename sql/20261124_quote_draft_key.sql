-- Prevent concurrent recovery of a browser draft from creating duplicate rows.
create unique index if not exists crm_quote_drafts_draft_key_uidx
    on public.crm_quote_drafts (draft_key);
