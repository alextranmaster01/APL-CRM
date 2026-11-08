-- DỌN SẠCH dữ liệu giả TEST-S trên Supabase STAGING (qxmmqwrnbfibhvdimusl). KHÔNG chạy trên main.
-- Tương đương: python tests-audit/staging_seed_issues.py --clean
begin;
delete from crm_customs_lines where decl_no ilike 'TEST-S-%';
delete from crm_customs_decl where decl_no ilike 'TEST-S-%';
delete from crm_shipments where bill_no ilike 'TEST-S-%';
delete from crm_supplier_payments where supplier_po ilike 'TEST-S-%';
delete from crm_payments where po_no ilike 'TEST-S-%';
delete from crm_po_follow where po_no ilike 'TEST-S-%';
delete from crm_tracking where po_no ilike 'TEST-S-%';
delete from db_supplier_orders where po_number ilike 'TEST-S-%';
delete from db_customer_orders where po_number ilike 'TEST-S-%';
delete from crm_quote_outcomes where quote_no ilike 'TEST-S-%';
delete from crm_quotations_log where quote_no ilike 'TEST-S-%';
delete from crm_purchases where item_code ilike 'TEST-S-%';
delete from crm_issues where customer_name ilike 'TEST-S%';
delete from crm_repair_jobs where job_key ilike 'TEST-S-%';
delete from crm_project_tasks where project_code ilike 'TEST-S-%';
delete from crm_projects where project_code ilike 'TEST-S-%';
delete from crm_documents where po_no ilike 'TEST-S-%';
commit;
