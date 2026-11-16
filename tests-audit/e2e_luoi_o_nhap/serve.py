"""Server giả cho e2e lưới ô nhập: dữ liệu như e2e_tu_an_sau_xong_viec + 1 khách / 1 NCC để lưu được phiếu sửa chữa.
Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_luoi_o_nhap/serve.py --server.port 8599 --server.headless true"""
import os, sys, runpy
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]
import _ramdb as fake
db = fake.create_client().db
db.setdefault("crm_customers", []) or db["crm_customers"].append({"id": 1, "short_name": "KH LUOI"})
db.setdefault("crm_suppliers", []) or db["crm_suppliers"].append({"id": 1, "short_name": "NCC LUOI"})
runpy.run_path(R + "/tests-audit/e2e_tu_an_sau_xong_viec/serve.py", run_name="__main__")
