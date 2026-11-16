"""Server giả cho e2e import danh sách NCC. Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_import_ncc/serve.py --server.port 8597 --server.headless true"""
import os, sys, runpy
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); S = R + "/tests-audit"; sys.path[:0] = [R, S]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db
if not getattr(c, "_seeded", False):
    c._seeded = True
    def rpc(self):
        if self.name == "crm_recovery_generation": return fake.Res("ram-0")
        if self.name in ("crm_recovery_locked_documents", "crm_company_expense_snapshot"): return fake.Res([])
        raise Exception(f"rpc {self.name} không có trong bản giả")
    fake.RPC.execute = rpc
    db["crm_suppliers"] = [{"id": 1, "no": "1", "short_name": "AP-FUJI", "eng_name": "Fuji Old Co", "phone": "0909", "address_1": "Old addr", "supp_code": ""}]
runpy.run_path(os.environ.get("APP", R + "/streamlit_app.py"), run_name="__main__")
