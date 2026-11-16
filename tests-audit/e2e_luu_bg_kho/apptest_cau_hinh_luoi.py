"""16/11 V2: lưới Cấu hình chi phí – Apply AP / Apply Unit / 🎯 Theo % lãi / ✓ Apply chi phí vẫn chạy đúng (DB RAM).
Chạy: TZ=ICT-7 python3 tests-audit/e2e_luu_bg_kho/apptest_cau_hinh_luoi.py"""
import os, sys, json
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase
supabase.create_client = fake.create_client
db = fake.create_client().db
db.setdefault("crm_customers", []).append({"id": 501, "short_name": "TOREX", "cust_code": "TRX", "eng_name": "TOREX CO"})
from streamlit.testing.v1 import AppTest
a = AppTest.from_file("streamlit_app.py", default_timeout=300)
a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = "Báo giá"; a.session_state["q_cust"] = "TOREX"
a.run()
a.session_state["quote_df"] = pd.DataFrame([{"Select": False, "No": 1, "Item code": "TX-1", "Item name": "Cảm biến", "Specs": "S1", "Q'ty": 2, "Buying price(VND)": 100000}])
a.run()
btn = lambda lb: next(b for b in a.button if str(b.label).startswith(lb))
q = lambda c: float(a.session_state["quote_df"].iloc[0][c])
res = {}
a.text_input(key="f_ap").input("BUY*1.1"); btn("Apply AP").click(); a.run()
res["apply_ap"] = round(q("AP price(VND)")) == 110000
a.text_input(key="f_unit").input("AP*1.2"); btn("Apply Unit").click(); a.run()
res["apply_unit"] = round(q("Unit price(VND)")) == 132000
a.text_input(key="input_end").input("5"); btn("✓ Apply chi phí").click(); a.run()
res["apply_chi_phi"] = q("End user %") == 5
ap0 = q("AP price(VND)")
a.number_input(key="target_pct").set_value(20.0); btn("🎯 Theo % lãi").click(); a.run()
res["theo_pct_lai"] = any("Đã tính giá theo LN 20%" in str(t.value) for t in a.toast)   # nút chạy đúng hàm tính giá
res["lam_tron_hien_ngan"] = a.selectbox(key="q_round").format_func("Không làm tròn") == "Không"
res["khong_loi"] = not a.exception and not [e for e in a.error if "Lỗi" in str(e.value)]
print(json.dumps(res, ensure_ascii=False, indent=1)); print([str(e.message)[:300] for e in a.exception], [str(e.value)[:200] for e in a.error])
sys.exit(0 if all(res.values()) else 1)
