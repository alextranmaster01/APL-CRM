"""Server giả cho e2e "Admin xem dữ liệu mọi user": alex (Giám đốc, phụ trách AJAX/AMKOR) + david lưu PO HANSOL 'Chỉ lưu doanh số'
(không tracking/không báo giá, Sales martin) + báo giá của martin. Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_admin_xem_tat_ca/serve.py --server.port 8597 --server.headless true"""
import os, sys, runpy, hashlib
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); S = R + "/tests-audit"; sys.path[:0] = [R, S]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db
if not getattr(c, "_seeded", False):
    c._seeded = True
    h = lambda pw, salt="s4lt", it=1000: f"pbkdf2${it}${salt}${hashlib.pbkdf2_hmac('sha256', pw.encode(), salt.encode(), it).hex()}"
    far = "2099-01-01 00:00:00"
    for i, (u, r) in enumerate([("alex", "Giám đốc"), ("david", "Giám đốc"), ("martin", "Sales")]):
        db["crm_users"].append({"id": 950 + i, "username": u, "role": r, "full_name": u.title(), "active": "Y", "pw_hash": h("pw123")})
        db["crm_sessions"].append({"id": 50 + i, "token_hash": hashlib.sha256(f"tok-{u}".encode()).hexdigest(), "username": u, "expires_at": far})
    db.setdefault("crm_customers", []).extend({"id": 400 + i, "short_name": n, "eng_name": n + " CO"} for i, n in enumerate(["AJAX", "AMKOR", "HANSOL", "LOTES"]))
    db.setdefault("crm_sales_assignments", []).extend([
        {"id": 1, "customer": "AJAX", "sales_user": "alex", "from_date": "2000-01-01"}, {"id": 2, "customer": "AMKOR", "sales_user": "alex", "from_date": "2000-01-01"},
        {"id": 3, "customer": "HANSOL", "sales_user": "martin", "from_date": "2000-01-01"}, {"id": 4, "customer": "LOTES", "sales_user": "nathan", "from_date": "2000-01-01"}])
    db.setdefault("db_customer_orders", []).extend(
        {"id": 7300 + i, "created_at": "2026-11-16T00:43:11+00:00", "po_number": "2026100127/MRO/HEV", "customer": "HANSOL", "order_date": "30/10/2026",
         "item_code": f"08016-CBMIT-00{i}", "item_name": f"Cảm biến DV{i}", "specs": f"J9167{i}", "qty": 3, "unit_price": 2377000, "total_price": 7131000,
         "eta": "30/10/2026", "category": "Spare part", "created_by": "david", "sales_owner": "martin", "quote_ref": ""} for i in range(3))
    db.setdefault("db_customer_orders", []).append({"id": 7400, "created_at": "2026-11-10T00:00:00+00:00", "po_number": "AJ-ALEX-1", "customer": "AJAX",
        "order_date": "10/11/2026", "item_code": "AJ1", "item_name": "Hàng Alex", "qty": 1, "unit_price": 1000000, "total_price": 1000000,
        "eta": "20/11/2026", "created_by": "alex", "sales_owner": "alex"})
    db.setdefault("crm_po_follow", []).append({"id": 9101, "source": "CRM", "customer": "AJAX", "po_no": "AJ-ALEX-1", "po_date": "2026-11-10", "deadline": "2026-11-20", "item_code": "AJ1", "item_name": "Hàng Alex", "qty": 1})
    db.setdefault("crm_tracking", []).append({"id": 9201, "order_type": "KH", "partner": "AJAX", "po_no": "AJ-ALEX-1", "status": "Waiting", "eta": "2026-11-20"})
    db.setdefault("crm_quotations_log", []).extend(
        {"id": 8800 + i, "history_id": f"QM{i}", "date": "2026-11-15", "quote_no": "BG-MARTIN-HANSOL-01", "customer": "HANSOL", "item_code": f"QI{i}",
         "item_name": f"Hàng BG {i}", "qty": 1, "unit_price": 500000, "total_price": 500000, "created_by": "martin"} for i in range(2))
    db.setdefault("crm_data_backups", [])
runpy.run_path(os.environ.get("APP", R + "/streamlit_app.py"), run_name="__main__")
