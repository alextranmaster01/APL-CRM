"""Server giả cho e2e cột Image Báo giá. Ảnh Kho ở http://localhost:8599/a.png (python -m http.server 8599 trong thư mục này).
Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_image_bao_gia/serve.py --server.port 8598 --server.headless true"""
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
    db.setdefault("crm_customers", []).append({"id": 501, "short_name": "TOREX", "cust_code": "TRX", "eng_name": "TOREX CO"})
    db.setdefault("crm_purchases", []).extend([
        {"id": 99, "no": "1", "item_code": "E3Z-D61", "item_name": "Cảm biến quang", "specs": "OMRON", "qty": 1, "buying_price_vnd": 350000, "supplier_name": "OMRON VN", "image_path": "http://localhost:8599/a.png"},
        {"id": 98, "no": "2", "item_code": "MY2N-24VDC", "item_name": "Rơ le", "specs": "OMRON", "qty": 1, "buying_price_vnd": 80000, "supplier_name": "OMRON VN", "image_path": "http://localhost:8599/b.png"}])
runpy.run_path(os.environ.get("APP", R + "/streamlit_app.py"), run_name="__main__")
