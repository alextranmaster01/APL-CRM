CREATE INDEX IF NOT EXISTS db_customer_orders_po_number_idx
    ON public.db_customer_orders (po_number);

CREATE INDEX IF NOT EXISTS db_customer_orders_customer_order_date_idx
    ON public.db_customer_orders (customer, order_date);

CREATE INDEX IF NOT EXISTS db_supplier_orders_po_number_idx
    ON public.db_supplier_orders (po_number);

CREATE INDEX IF NOT EXISTS db_supplier_orders_customer_po_idx
    ON public.db_supplier_orders (customer_po);

CREATE INDEX IF NOT EXISTS crm_tracking_po_no_order_type_idx
    ON public.crm_tracking (po_no, order_type);

CREATE INDEX IF NOT EXISTS crm_payments_po_no_idx
    ON public.crm_payments (po_no);

CREATE INDEX IF NOT EXISTS crm_payments_invoice_no_idx
    ON public.crm_payments (invoice_no);

CREATE INDEX IF NOT EXISTS crm_quotations_log_customer_date_idx
    ON public.crm_quotations_log (customer, date);

CREATE INDEX IF NOT EXISTS crm_customers_short_name_idx
    ON public.crm_customers (short_name);

CREATE INDEX IF NOT EXISTS crm_purchases_po_no_idx
    ON public.crm_purchases (po_no);

CREATE INDEX IF NOT EXISTS crm_purchases_customer_po_date_idx
    ON public.crm_purchases (customer, po_date);
