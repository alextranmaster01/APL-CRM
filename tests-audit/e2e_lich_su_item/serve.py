"""Server giả (DB RAM) cho ảnh 🔍 Lịch sử mua bán. SNAP=<snapshot.json> nạp dữ liệu thật chỉ đọc (KHÔNG commit).
Chạy: SNAP=... TZ=ICT-7 streamlit run tests-audit/e2e_lich_su_item/serve.py --server.port 8597 --server.headless true"""
import os, sys, json, runpy
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); S = R + "/tests-audit"; sys.path[:0] = [R, S]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db
if not getattr(c, "_seeded", False):
    c._seeded = True
    if os.environ.get("SNAP"):
        for t, rows in json.load(open(os.environ["SNAP"])).items(): db[t] = rows
    _rpc = fake.RPC.execute
    def rpc(self):
        if self.name == "crm_recovery_generation": return fake.Res("ram-0")
        if self.name in ("crm_recovery_locked_documents", "crm_company_expense_snapshot"): return fake.Res([])
        return _rpc(self)
    fake.RPC.execute = rpc
runpy.run_path(os.path.join(R, "streamlit_app.py"), run_name="__main__")
