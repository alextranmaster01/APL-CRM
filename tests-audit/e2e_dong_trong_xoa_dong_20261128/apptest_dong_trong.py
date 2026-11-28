"""28/11 anh Alex: (1) xoá hết dữ liệu dòng -> dòng bỏ hẳn, không tự hiện Q'ty 1 / % / Thành tiền; (2) tick dòng -> 🗑 Xóa dòng hiện NGAY trên bảng (không giấu trong ☰).
Chạy: TZ=ICT-7 python3 tests-audit/e2e_dong_trong_xoa_dong_20261128/apptest_dong_trong.py"""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase
supabase.create_client = fake.create_client
db = fake.create_client().db
db.setdefault("crm_customers", []).append({"id": 602, "short_name": "BLANKCO", "cust_code": "BLK", "eng_name": "BLANK CO"})
from streamlit.testing.v1 import AppTest
res = {}
a = AppTest.from_file("streamlit_app.py", default_timeout=300)
a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = "Báo giá"; a.session_state["q_cust"] = "BLANKCO"
a.session_state["quote_view_mode"] = "editor"; a.session_state["_pending_q_no"] = "BG-BLK-1"; a.run()
a.session_state["quote_df"] = pd.DataFrame([{"Select": i == 1, "No": i + 1, "Item code": f"IT-{i+1}", "Item name": f"Hàng {i+1}", "Specs": "S",
    "Q'ty": 2, "Buying price(RMB)": 100, "Exchange rate": 4000, "Supplier": "NCC A"} for i in range(3)])
a.run()
def walk(n):
    yield n
    ch = getattr(n, "children", None) or {}
    for c in (ch.values() if isinstance(ch, dict) else ch): yield from walk(c)
nodes = list(walk(a._tree))
pops = [n for n in nodes if getattr(n, "type", "") == "popover"]
plabel = lambda n: getattr(getattr(getattr(n, "proto", None), "popover", None), "label", "")
menu = next((n for n in pops if "Thao tác dòng hàng" in plabel(n)), None)
res["2_tick_co_xoa_dong"] = any(getattr(n, "key", None) == "sel_q_delok" for n in nodes)
res["2_xoa_dong_khong_giau_trong_menu"] = menu is not None and not any(getattr(n, "key", None) == "sel_q_delok" for n in walk(menu))
btn = next(b for b in a.button if b.key == "sel_q_delok"); btn.click(); a.run()
q = a.session_state["quote_df"]
res["2_xoa_dong_2"] = list(q["Item code"]) == ["IT-1", "IT-3"] and list(map(int, q["No"])) == [1, 2]
# (1) quote_sync_editor: dòng xoá hết dữ liệu (tỷ giá ẩn vẫn còn) -> bỏ hẳn
import ast
src = open("streamlit_app.py", encoding="utf-8").read(); ns = {}
for n in ast.parse(src).body:
    if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.Assign)):
        try: exec(compile(ast.Module([n], []), "streamlit_app.py", "exec"), ns)
        except Exception: pass
P = {"end": 5, "buy": 5, "tax": 10, "vat": 8, "pay": 50, "mgmt": 10, "trans": 0, "rate": 4000, "cit": 20, "round_step": 0}
cur = ns["quote_sync_editor"](pd.DataFrame([{"__row_id": c, "Item code": c, "Item name": c, "Q'ty": 3, "Buying price(RMB)": 100} for c in "ABC"]), pd.DataFrame(), P)
ed = cur.astype(object).copy()
for i in (1, 2):
    for c in ("Item code", "Item name", "Specs", "Q'ty", "Buying price(RMB)", "Buying price(VND)", "AP price(VND)", "Unit price(VND)"): ed.at[i, c] = ""
out = ns["quote_sync_editor"](ed, cur, P)
res["1_xoa_het_du_lieu_dong_bo_han"] = list(out["Item code"]) == ["A"]
ed2 = cur.astype(object).copy()
for c in ("Item code", "Item name", "Buying price(RMB)"): ed2.at[1, c] = ""   # chỉ xoá chữ + RMB: giá vốn VND tự tính cũ không được giữ dòng
res["1_xoa_rmb_gia_von_cu_khong_giu_dong"] = list(ns["quote_sync_editor"](ed2, cur, P)["Item code"]) == ["A", "C"]
res["1_dong_moi_chi_go_gia_van_giu"] = len(ns["quote_sync_editor"](pd.DataFrame([{"__row_id": "", "Buying price(RMB)": "50"}]), pd.DataFrame(), P)) == 1
res["1_dong_trong_mau_khong_q1"] = "\"Q'ty\": 1.0" not in open("streamlit_tab_quote.py", encoding="utf-8").read()
for k, v in res.items(): print(("PASS" if v else "FAIL"), k)
print("EXC", [e.value for e in a.exception][:2])
sys.exit(0 if all(res.values()) and not a.exception else 1)
