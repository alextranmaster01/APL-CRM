APL CRM V6 - Customer autocomplete and exact PO lookup
Base: V5. Copy files to repository root and replace matching paths. Never delete original folders.
Fix: typing exact PO auto-selects unique matching PO; when multiple candidates exist user must choose one. Customer input uses type-to-search, only existing CRM customer accepted.
Security: server verifies customer belongs to crm_customers before SQL write; never assign supplier as customer.
SQL: 20261101_kho_assign_missing_customer.sql needed if not previously run. Quote archive SQL do not rerun if already applied.
Verification: source syntax transpile only; Next.js build/live Supabase not verified.
