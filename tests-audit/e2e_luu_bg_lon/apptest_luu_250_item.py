"""17/11 anh Alex: lưu báo giá >200 item bị 'The read operation timed out'. Nguyên nhân: mọi dòng chép cả bảng full_data (N²) + đọc cả bảng log.
Như người dùng: 250 item -> XUẤT BÁO GIÁ -> chỉ 1 dòng mang full_data, payload nhỏ; lưu lại không đổi -> không tạo -R1; đổi giá -> -R1;
bản cũ (mọi dòng có full_data) so với bản mới cùng nội dung -> chữ ký như nhau. DB giả trong RAM.
Chạy: TZ=ICT-7 python3 tests-audit/e2e_luu_bg_lon/apptest_luu_250_item.py"""
import os, sys, json
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase
supabase.create_client = fake.create_client
db = fake.create_client().db
db.setdefault("crm_customers", []).append({"id": 501, "short_name": "TOREX", "cust_code": "TRX", "eng_name": "TOREX CO"})
from streamlit.testing.v1 import AppTest
N = 250
res = {}
a = AppTest.from_file("streamlit_app.py", default_timeout=600)
a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = "Báo giá"; a.session_state["q_cust"] = "TOREX"; a.session_state["_pending_q_no"] = "APL-TRX-250"
a.run()
def load(price):
    a.session_state["quote_df"] = pd.DataFrame([{"Select": False, "No": i + 1, "Item code": f"TX-{i}", "Item name": f"Hàng {i}", "Specs": f"S{i}", "Q'ty": 1 + i % 5,
                                                 "Buying price(VND)": 100000 + i, "AP price(VND)": 120000, "Unit price(VND)": price + i} for i in range(N)])
    a.run()
btn = lambda lb: next(b for b in a.button if str(b.label).startswith(lb))
load(150000)
btn("📤 XUẤT BÁO GIÁ").click(); a.run()
rows = lambda: [r for r in db.get("crm_quotations_log", []) if r.get("customer") == "TOREX"]
r1 = rows()
res["luu_du_250_dong"] = len(r1) == N
full = [r for r in r1 if "full_data" in json.loads(r["config_data"])]
res["chi_1_dong_full_data"] = len(full) == 1 and len(json.loads(full[0]["config_data"])["full_data"]) == N
size = sum(len(r["config_data"]) for r in r1)
res["payload_nho"] = size < 2_000_000
print("config_data tổng:", size, "byte")
res["dong_khac_van_co_params"] = all("params" in json.loads(r["config_data"]) for r in r1)
load(150000); btn("📤 XUẤT BÁO GIÁ").click(); a.run()
res["luu_lai_khong_doi_khong_tao_R1"] = len(rows()) == N
for r in rows(): r["config_data"] = full[0]["config_data"]      # giả bản lưu kiểu CŨ (mọi dòng chép cả bảng) -> cùng nội dung vẫn không tạo -R1
load(150000); btn("📤 XUẤT BÁO GIÁ").click(); a.run()
res["ban_cu_cung_noi_dung_khong_tao_R1"] = len(rows()) == N
load(160000); btn("📤 XUẤT BÁO GIÁ").click(); a.run()
res["doi_gia_tao_R1"] = sorted({r["quote_no"] for r in rows()}) == ["APL-TRX-250", "APL-TRX-250-R1"]
res["khong_loi"] = not a.exception
res = {k: bool(v) for k, v in res.items()}; print(json.dumps(res, ensure_ascii=False, indent=1)); print("errors:", [str(e.value)[:200] for e in a.error], [str(e.message)[:300] for e in a.exception])
sys.exit(0 if all(res.values()) else 1)
