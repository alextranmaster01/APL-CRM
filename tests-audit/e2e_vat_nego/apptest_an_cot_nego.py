"""17/11 lỗi anh Alex: TẮT Nego mà cột Nego price vẫn hiện trong bảng tính giá. Kiểm column_order bảng Báo giá (gọn + Đủ cột, bật/tắt).
Chạy: TZ=ICT-7 python3 tests-audit/e2e_vat_nego/apptest_an_cot_nego.py"""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0]=[R,R+"/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase
supabase.create_client = fake.create_client
from streamlit.testing.v1 import AppTest
a = AppTest.from_file("streamlit_app.py", default_timeout=300)
a.secrets["supabase"]={"url":"http://fake","key":"fake"}; a.secrets["google_oauth"]={"client_id":"x","client_secret":"x","refresh_token":"x"}
a.query_params["s"]="tok-audit_gd"; a.session_state["_pending_nav"]="Báo giá"; a.run()
a.session_state["quote_df"]=pd.DataFrame([{"Select":False,"No":1,"Item code":"TX-1","Item name":"A","Specs":"S","Q'ty":1,"Unit price(VND)":100}]); a.run()
def cols():
    out=[]
    for e in a.get("arrow_data_frame"):
        co=list(e.proto.column_order)
        if "Item code" in co: out.append(co)
    return out
tg=lambda k: next(t for t in a.toggle if t.key==k)
r={}
r["tat_gon"]=not any("Nego price(VND)" in c for c in cols())
tg("q_full_cols").set_value(True).run(); r["tat_du_cot"]=not any("Nego price(VND)" in c for c in cols())
tg("q_nego_on").set_value(True).run(); r["bat_du_cot"]=any("Nego price(VND)" in c for c in cols())
tg("q_full_cols").set_value(False).run(); c=cols()[0]; r["bat_gon_sau_unit"]=c[c.index("Unit price(VND)")+1]=="Nego price(VND)"
tg("q_nego_on").set_value(False).run(); r["tat_lai"]=not any("Nego price(VND)" in c for c in cols())
# 17/11 Remark: tắt mặc định -> không có cột; bật -> có (gọn + Đủ cột); tắt -> mất
r["remark_mac_dinh_tat"]=tg("q_remark_on").value is False and not any("Remark" in c for c in cols())
tg("q_remark_on").set_value(True).run(); r["remark_bat_gon"]=any("Remark" in c for c in cols())
tg("q_full_cols").set_value(True).run(); r["remark_bat_du_cot"]=any("Remark" in c for c in cols())
tg("q_remark_on").set_value(False).run(); r["remark_tat_du_cot"]=not any("Remark" in c for c in cols())
print(r, "exc:", [str(e.message)[:200] for e in a.exception]); assert all(r.values())
