"""Server giả e2e "Trả NCC ngay ở tab Chi phí" (21/11): KH HAI · PO P-2NCC (2 NCC: SMC cọc 30%/70%, Misumi 100%, chưa trả),
KH MOT · PO P-1NCC (1 NCC Autonics, CHƯA có lịch trả -> ghi ở Chi phí tự tạo lịch theo điều khoản rồi trả).
Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_tra_ncc_chi_phi/serve.py --server.port 8599 --server.headless true"""
import os, sys, json, runpy, hashlib
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db
K = ['Total price(VND)', 'Total buying price(VND)', 'GAP', 'End user(%)', 'Buyer(%)', 'Management fee(%)', 'Import tax(%)', 'VAT', 'Transportation', 'Payback(%)', 'Profit(VND)']
ITEM = (100e6, 60e6, 0, 4e6, 3e6, 2e6, 5e6, 5e6, 1e6, 0, 20e6)
if not getattr(c, "_seeded_sn", False):
    c._seeded_sn = True
    h = lambda pw, salt="s4lt", it=1000: f"pbkdf2${it}${salt}${hashlib.pbkdf2_hmac('sha256', pw.encode(), salt.encode(), it).hex()}"
    for u in db["crm_users"]:
        if u["username"] == "audit_gd": u["pw_hash"] = h("pw123")
    def po(cus, no, n, base, sups):
        full = [dict(zip(K, ITEM), **{"No": i + 1, "Item code": f"{no}-{i+1}", "Item name": f"Xi lanh {i+1}", "Q'ty": 1.0}) for i in range(n)]
        db.setdefault("crm_shared_history", []).extend({"id": base + i, "history_id": f"PO_{no}_{i}", "customer": cus, "quote_no": no, "date": "2026-11-01",
            "item_code": f"{no}-{i+1}", "qty": 1, "total_price_vnd": 100e6, "profit_vnd": 20e6, "config_data": json.dumps({"full_data": full}) if i == 0 else "{}"} for i in range(n))
        db.setdefault("db_customer_orders", []).extend({"id": base + 100 + i, "customer": cus, "po_number": no, "order_date": "2026-11-01", "item_code": f"{no}-{i+1}",
            "item_name": f"Xi lanh {i+1}", "qty": 1, "unit_price": 100e6, "total_price": 100e6} for i in range(n))
        db.setdefault("db_supplier_orders", []).extend({"id": base + 200 + i, "po_number": sups(i)[0], "supplier": sups(i)[1], "customer": cus, "customer_po": no,
            "item_code": f"{no}-{i+1}", "item_name": f"Xi lanh {i+1}", "specs": "", "qty": 1, "total_vnd": 60e6, "order_date": "01/11/2026"} for i in range(n))
    po("KH HAI", "P-2NCC", 3, 9000, lambda i: ("N-SMC-1", "SMC") if i < 2 else ("N-MIS-1", "Misumi"))
    po("KH MOT", "P-1NCC", 2, 9500, lambda i: ("N-AUT-1", "Autonics"))
    po("KH BA", "P-3NCC", 3, 9600, lambda i: [("N-OMR-1", "Omron"), ("N-FES-1", "Festo"), ("N-KEY-1", "Keyence")][i])   # 21/11: PO 3 NCC, trả từng nhà
    db.setdefault("crm_suppliers", []).extend([{"id": 9901 + i, "short_name": n, "payment_term": "100% in advance"} for i, n in enumerate(["Autonics", "Omron", "Festo", "Keyence"])])
    db["crm_supplier_payments"] = [
        {"id": 9301, "supplier_po": "N-SMC-1", "supplier": "SMC", "customer": "KH HAI", "customer_po": "P-2NCC", "stage": "Cọc 30%", "percent": 30, "status": "Chờ trả",
         "amount_vnd_est": 36e6, "currency": "VND", "due_date": "01/11/2026"},
        {"id": 9302, "supplier_po": "N-SMC-1", "supplier": "SMC", "customer": "KH HAI", "customer_po": "P-2NCC", "stage": "Còn lại 70%", "percent": 70, "status": "Chờ trả",
         "amount_vnd_est": 84e6, "currency": "VND", "due_date": "25/11/2026"},
        {"id": 9303, "supplier_po": "N-MIS-1", "supplier": "Misumi", "customer": "KH HAI", "customer_po": "P-2NCC", "stage": "Trả 100%", "percent": 100, "status": "Chờ trả",
         "amount_vnd_est": 60e6, "currency": "VND", "due_date": "20/11/2026"}]
    db.setdefault("crm_tracking", []).extend({"id": 9700 + i, "po_no": p, "order_type": "NCC", "status": "Ordered", "ordered_at": "2026-11-01"} for i, p in enumerate(["N-SMC-1", "N-MIS-1", "N-AUT-1"]))
    db["crm_company_expenses"], db["crm_cost_recognition"], db["crm_cost_adjustments"] = [], [], []
    def rpc(self):
        a = self.args or {}
        if self.name == "crm_company_expense_snapshot":
            rows = db.get("crm_company_expenses", [])
            for i, r in enumerate(rows, 1): r.setdefault("id", 9800 + i); r["amount"] = str(round(float(r["quantity"]) * float(r["unit_amount"])))
            return fake.Res([{k: v for k, v in r.items() if k != "bill_image"} for r in rows])
        if self.name == "crm_reconcile_company_expenses":   # 21/11 Comm thực tế: khoản cũ -> Đã trong giá vốn PO
            ids = {x["id"] for x in a["p_rows"]}
            for r in db["crm_company_expenses"]:
                if r.get("id") in ids: r["scope"] = a["p_scope"]
            return fake.Res(len(ids))
        if self.name == "crm_recovery_generation": return fake.Res("ram-0")
        if self.name == "crm_recovery_locked_documents": return fake.Res([])
        raise Exception(f"rpc {self.name} không có trong bản giả")
    fake.RPC.execute = rpc
runpy.run_path(R + "/streamlit_app.py", run_name="__main__")
