"""Standalone V4 Streamlit smoke app with deterministic source rows.

No login, network requests or credentials. Used only in staging CI AppTest
to exercise actual Streamlit widgets, unlike pure mock-based unit tests.
"""
from datetime import date
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
from erp_v4_home import render_v4_home

CUSTOMER = "V4-TEST-CUSTOMER"
PO = "V4-TEST-PO-001"
customer_orders = [
    {"customer": CUSTOMER, "po_number": PO, "order_date": "2026-11-03",
     "total_price": 1200, "item_code": "PART-001", "id": 1},
]
history = [
    {"customer": CUSTOMER, "po_number": PO, "date": "2026-11-03",
     "total_price_vnd": 1200, "profit_vnd": 180, "id": 1},
]
payments = [
    {"partner": CUSTOMER, "po_no": PO, "payment_status": "Chưa thu",
     "amount": 1200, "id": 1}
]
tracking_rows = [
    {"partner": CUSTOMER, "po_no": PO, "order_type": "KH",
     "status": "Shipping", "eta": "2026-11-04", "id": 1}
]
datasets = {
    "db_customer_orders": customer_orders,
    "crm_shared_history": history,
    "crm_payments": payments,
    "crm_tracking": tracking_rows,
    "crm_quotations_log":[
        {"customer": CUSTOMER, "quote_no":"V4-QUOTE-001",
         "item_code":"PART-001", "item_name":"Test component", "qty":1,
         "date":"2026-11-01", "unit_price":1200}
    ],
    "crm_quote_outcomes":[
        {"customer":CUSTOMER, "quote_no":"V4-QUOTE-001",
         "quote_rev":"V4-QUOTE-001", "status":"won", "po_no":PO}
    ],
}
render_v4_home(
    st=st, user={"full_name": "V4 Test", "username": "test", "role": "Giám đốc"},
    pages=("Trung tâm công việc", "Kho hàng", "Quản lý PO", "Báo giá",
           "Tracking", "Hóa đơn & Chứng từ", "Dashboard"),
    alerts={"follow_today":[{"PO": PO, "Đối tác": CUSTOMER,
                              "Hạn": "03/11/2026",
                              "__target_kind": "follow", "__target_id": 1}]},
    customer_orders=customer_orders, history=history, payments=payments,
    supplier_payments=[{"customer": CUSTOMER, "customer_po": PO,
                        "status": "Chưa trả", "amount_vnd_est": 700}],
    targets=[{"year": 2026, "month": 11, "target_vnd": 1800}],
    tracking_rows=tracking_rows, fetch_related=lambda table: datasets.get(table, []),
    notices=(), drive_error="", data_errors=(),
    my_customers=(CUSTOMER,), see_price=True, see_cost=True,
    can_pay_supplier=True, today=date(2026,11,3)
)
