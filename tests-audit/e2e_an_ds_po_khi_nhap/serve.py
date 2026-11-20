"""Server giả (DB RAM): 10 PO cũ của NOZCO + Kho có giá mua Nozzle 2.0/4.5. e2e Inverse Guard Quản lý PO.
Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_an_ds_po_khi_nhap/serve.py --server.port 8598 --server.headless true"""
import os, sys, runpy, hashlib
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db
if not getattr(c, "_seeded", False):
    c._seeded = True
    db.setdefault("crm_customers", []).append({"id": 701, "short_name": "NOZCO", "cust_code": "NOZ", "eng_name": "NOZ CO"})
    db.setdefault("db_customer_orders", []).extend({"id": 71000 + i, "po_number": f"PO-OLD-{i:02d}", "customer": "NOZCO", "po_date": "2026-10-01", "order_date": "2026-10-01",
        "item_code": f"OLD{i}", "item_name": f"Hàng cũ {i}", "qty": 1, "unit_price": 100000, "total_price": 100000} for i in range(1, 11))
    db.setdefault("crm_purchases", []).append({"id": 72001, "item_code": "NZ-20", "item_name": "Nozzle 2.0/4.5", "specs": "2.0/4.5", "buying_price_rmb": 40,
        "exchange_rate": 3600, "buying_price_vnd": 144000, "supplier_name": "NCC NOZZLE", "created_at": "2026-11-01T00:00:00"})
runpy.run_path(R + "/streamlit_app.py", run_name="__main__")
