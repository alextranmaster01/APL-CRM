"""16/11: bấm 📤 XUẤT BÁO GIÁ khi CHƯA lưu -> app tự lưu Lịch sử báo giá trước (crm_quotations_log có dòng) rồi mới xuất file.
Trước sửa: báo giá Torex có file trên Drive nhưng không có trong Lịch sử. DB giả trong RAM (tests-audit/_ramdb.py), không ra mạng.
Chạy: TZ=ICT-7 python3 tests-audit/e2e_xuat_bg_luu_lich_su/apptest_xuat_bg.py"""
import os, sys, json
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase
supabase.create_client = fake.create_client
db = fake.create_client().db
db.setdefault("crm_customers", []).append({"id": 501, "short_name": "TOREX", "cust_code": "TRX", "eng_name": "TOREX CO"})
from streamlit.testing.v1 import AppTest
res = {}
def app():
    a = AppTest.from_file("streamlit_app.py", default_timeout=300)
    a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
    a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = "Báo giá"; a.session_state["q_cust"] = "TOREX"
    a.session_state["_pending_q_no"] = "APL-TRX-001"
    return a
a = app(); a.run()
a.session_state["quote_df"] = pd.DataFrame([{"Select": False, "No": 1, "Item code": "TX-1", "Item name": "Cảm biến", "Specs": "S1", "Q'ty": 2,
                                             "Buying price(VND)": 100000, "Unit price(VND)": 150000, "Total price(VND)": 300000}])
a.run()
btn = lambda a, lb: next(b for b in a.button if str(b.label).startswith(lb))
res["truoc_xuat_chua_co_lich_su"] = len([r for r in db.get("crm_quotations_log", []) if r.get("customer") == "TOREX"]) == 0
btn(a, "📤 XUẤT BÁO GIÁ").click(); a.run()
rows = [r for r in db.get("crm_quotations_log", []) if r.get("customer") == "TOREX"]
res["xuat_tu_luu_lich_su"] = len(rows) == 1 and rows[0]["quote_no"] == "APL-TRX-001" and rows[0]["created_by"] == "audit_gd"
txt = " ".join(str(x.value) for x in list(a.success) + list(a.warning) + list(a.error) + list(a.toast))
res["sau_luu_da_xuat_file"] = "Đã xuất báo giá" in txt or any("Tải File" in str(getattr(d, "label", "")) for d in a.get("download_button"))
res["khong_loi"] = not a.exception and not [e for e in a.error if "Lỗi" in str(e.value) and "upload Drive" not in str(e.value)]
# Xuất lần 2 không đổi gì -> không lưu trùng, vẫn xuất
btn(a, "📤 XUẤT BÁO GIÁ").click(); a.run()
res["xuat_lan_2_khong_luu_trung"] = len([r for r in db.get("crm_quotations_log", []) if r.get("customer") == "TOREX"]) == 1
txt = " ".join(str(x.value) for x in list(a.success) + list(a.warning) + list(a.toast))
res["xuat_lan_2_van_xuat"] = "Đã xuất báo giá" in txt
print(json.dumps(res, ensure_ascii=False, indent=1)); print("errors:", [str(e.value)[:200] for e in a.error], [str(e.message)[:200] for e in a.exception])
sys.exit(0 if all(res.values()) else 1)
