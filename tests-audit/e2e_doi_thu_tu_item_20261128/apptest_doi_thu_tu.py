"""28/11 anh Alex: đổi thứ tự item (No 6 lên 2) ở Báo giá và PO: ↕ Kéo thả + ↕ Vị trí. DB giả RAM, bấm nút thật.
Chạy: TZ=ICT-7 python3 tests-audit/e2e_doi_thu_tu_item_20261128/apptest_doi_thu_tu.py"""
import os, sys, io
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase
supabase.create_client = fake.create_client
db = fake.create_client().db
db.setdefault("crm_customers", []).append({"id": 601, "short_name": "ORDERCO", "cust_code": "ORD", "eng_name": "ORDER CO"})
from streamlit.testing.v1 import AppTest
import crm_sortable
DRAG = {}   # giả lập 1 lần kéo thả: key -> thứ tự mới (AppTest không kéo chuột được trong iframe)
crm_sortable.sortable = lambda st, items, key, heads=None: DRAG.pop(key, None)
from streamlit.delta_generator import DeltaGenerator
UP = []
_orig_up = DeltaGenerator.file_uploader
DeltaGenerator.file_uploader = lambda self, label, *a, **k: list(UP) if str(label).startswith("Upload PO") else _orig_up(self, label, *a, **k)
res = {}
a = AppTest.from_file("streamlit_app.py", default_timeout=300)
a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = "Báo giá"; a.session_state["q_cust"] = "ORDERCO"
btn = lambda k: next(b for b in a.button if b.key == k or str(b.label).startswith(k))
items = lambda df, col="Item code": list(df[col])
# 1) Báo giá 8 item, tick dòng 6 -> ↕ Vị trí 2
a.session_state["quote_view_mode"] = "editor"; a.session_state["_pending_q_no"] = "BG-ORD-1"; a.run()
a.session_state["quote_df"] = pd.DataFrame([{"Select": i == 5, "No": i + 1, "Item code": f"IT-{i+1}", "Item name": f"Hàng {i+1}", "Specs": "S",
    "Q'ty": 1, "Buying price(VND)": 1000, "Unit price(VND)": 2000, "Total price(VND)": 2000, "Supplier": "NCC A"} for i in range(8)])
a.run()
res["1_co_nut_doi_vi_tri"] = any(b.key == "sel_q_go" for b in a.button)
a.number_input(key="sel_q_to").set_value(2); btn("sel_q_go").click(); a.run()
q = a.session_state["quote_df"]
res["1_dong6_len_2"] = items(q)[:3] == ["IT-1", "IT-6", "IT-2"] and list(map(int, q["No"])) == list(range(1, 9))
# kéo thả: dòng 8 lên đầu
DRAG["q_drag"] = [7, 0, 1, 2, 3, 4, 5, 6]; a.run()
q = a.session_state["quote_df"]
res["1_keo_tha_8_len_dau"] = items(q)[:3] == ["IT-8", "IT-1", "IT-6"] and list(map(int, q["No"])) == list(range(1, 9))
# 2) Lưu lịch sử giữ thứ tự mới
btn("💾 LƯU LỊCH SỬ").click(); a.run()
h = [r for r in db.get("crm_quotations_log", []) if r.get("quote_no") == "BG-ORD-1"]
res["2_luu_dung_thu_tu"] = [r.get("item_code") for r in h][:3] == ["IT-8", "IT-1", "IT-6"] and len(h) == 8
# 3) PO: tick dòng 4 -> ⬆
buf = io.BytesIO(); pd.DataFrame([[i, f"P-{i}", f"PO hàng {i}", "S", 1, 5000] for i in range(1, 5)],
    columns=["No", "Item code", "Item name", "Specs", "Q'ty", "Unit price"]).to_excel(buf, index=False); buf.seek(0); buf.name = "PO-ORD-1.xlsx"; UP[:] = [buf]
a.session_state["_pending_nav"] = "Quản lý PO"; a.run()
a.session_state["_pending_po_no"] = "PO-ORD-1"; a.session_state["_pending_po_cust"] = "ORDERCO"; a.run()
btn("btn_load_po_action").click(); a.run()
p = a.session_state["po_main_df"]; p["✅"] = p["Item code"].eq("P-4"); a.session_state["po_main_df"] = p; a.run()
a.number_input(key="sel_po_to").set_value(2); btn("sel_po_go").click(); a.run()
p = a.session_state["po_main_df"]
res["3_po_dong4_len_2"] = items(p) == ["P-1", "P-4", "P-2", "P-3"] and list(map(int, p["No"])) == [1, 2, 3, 4]
DRAG["po_drag"] = [3, 0, 1, 2]; a.run()
res["3_po_keo_tha"] = items(a.session_state["po_main_df"]) == ["P-3", "P-1", "P-4", "P-2"]
for k, v in res.items(): print(("PASS" if v else "FAIL"), k)
print("EXC", [e.value for e in a.exception][:2])
sys.exit(0 if all(res.values()) and not a.exception else 1)
