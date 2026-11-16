"""16/11 Dashboard: DB giả có PO NEXGA lưu 8 dòng × CÙNG bảng full_data 8 item (giống dữ liệu thật main) + 1 PO 1 dòng.
Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_dashboard_ky/serve_dash.py --server.port 8598 --server.headless true (APP=bản cũ để chụp trước)."""
import os, sys, json, runpy, hashlib
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db
if not getattr(c, "_seeded", False):
    c._seeded = True
    h = lambda pw, salt="s4lt", it=1000: f"pbkdf2${it}${salt}${hashlib.pbkdf2_hmac('sha256', pw.encode(), salt.encode(), it).hex()}"
    for u in db["crm_users"]:
        if u["username"] == "audit_gd": u["pw_hash"] = h("pw123")
    def rpc(self):
        if self.name == "crm_recovery_generation": return fake.Res("ram-0")
        if self.name in ("crm_recovery_locked_documents", "crm_company_expense_snapshot"): return fake.Res([])
        raise Exception(f"rpc {self.name} không có trong bản giả")
    fake.RPC.execute = rpc
    it = lambda code, s, b, t, p: {"Item code": code, "Item name": code, "Q'ty": 1, "Total price(VND)": s, "Total buying price(VND)": b,
                                   "Import tax(%)": t, "Profit(VND)": p, "Transportation": 0}
    nex = [it(f"N{i}", *((14000000, 5280000, 528000, 4969600) if i in (1, 6) else (11600000, 4480000, 448000, 3993600) if i == 2
                         else (7600000, 4480000, 448000, 793600))) for i in range(8)]
    one = [it("A1", 64800000, 9800000, 0, 39312000)]
    H = db.setdefault("crm_shared_history", []); O = db.setdefault("db_customer_orders", [])
    for k, x in enumerate(nex):   # mỗi dòng mang lại CẢ bảng 8 item
        H.append({"id": 9000 + k, "customer": "NEXGA-AJAX", "quote_no": "VTN00001451", "date": "2026-11-01", "item_code": x["Item code"],
                  "total_price_vnd": x["Total price(VND)"], "profit_vnd": x["Profit(VND)"], "config_data": json.dumps({"full_data": nex})})
        O.append({"id": 9100 + k, "customer": "NEXGA-AJAX", "po_number": "VTN00001451", "order_date": "2026-11-01", "item_code": x["Item code"], "total_price": x["Total price(VND)"]})
    H.append({"id": 9050, "customer": "AJAX", "quote_no": "VTN00001854", "date": "2026-11-03", "item_code": "A1", "total_price_vnd": 64800000,
              "profit_vnd": 39312000, "config_data": json.dumps({"full_data": one})})
    O.append({"id": 9150, "customer": "AJAX", "po_number": "VTN00001854", "order_date": "2026-11-03", "item_code": "A1", "total_price": 64800000})
runpy.run_path(os.environ.get("APP", R + "/streamlit_app.py"), run_name="__main__")
