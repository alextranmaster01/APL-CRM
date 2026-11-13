"""13/11 anh Alex: bấm 1 việc ở Việc của tôi phải thấy NGAY PO đó gồm item gì.
Chạy: TZ=ICT-7 python tests-audit/apptest_my_work_items.py  (dữ liệu: tests-audit/realdb/*.json – bản chụp staging TEST-R, không commit).
Bấm lần lượt mọi dòng của mọi nhóm (như người dùng chọn dòng bảng) -> kiểm: không lỗi, có khung 📦 Item đúng số PO, đủ số dòng item."""
import os, sys, json
S = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(S); sys.path[:0] = [R, S]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
from streamlit.testing.v1 import AppTest
db = fake.create_client().db
pk = lambda v: ("" if v is None else str(v)).strip().upper()
n_items = lambda po: (sum(pk(r.get("po_number")) == pk(po) for r in db["db_customer_orders"]) or
                      sum(pk(r.get("po_number")) == pk(po) for r in db["db_supplier_orders"]))

def need_n(po):   # PO NCC: số dòng của chính PO NCC đó; PO khách: số dòng PO khách
    c = sum(pk(r.get("po_number")) == pk(po) for r in db["db_customer_orders"])
    return c or sum(pk(r.get("po_number")) == pk(po) for r in db["db_supplier_orders"])

def app(state=None):
    a = AppTest.from_file("streamlit_app.py", default_timeout=300); a.query_params["s"] = "tok-audit_gd"
    a.session_state["main_nav"] = "Việc hôm nay"
    for k, v in (state or {}).items(): a.session_state[k] = v
    return a.run(timeout=300)

a = app()
assert not a.exception, [e.message for e in a.exception]
lvs = [lv for lv, t in (("bad", "🔴"), ("warn", "🟠"), ("info", "🔵")) if any(e.label.startswith(t) for e in a.expander)]
rows = {f"mw_{lv}": d.value for lv, d in zip(lvs, a.dataframe)}   # bảng theo thứ tự nhóm 🔴 🟠 🔵
print("Nhóm:", {k: len(v) for k, v in rows.items()})
res, seen = [], set()
for key, df in rows.items():
    for i, r in df.reset_index(drop=True).iterrows():
        if (r["Làm"], r["PO"]) in seen or sum(x[0] == r["Làm"] for x in seen) >= 3: continue   # mỗi loại việc thử tối đa 3 PO
        seen.add((r["Làm"], r["PO"]))
        b = app({key: {"selection": {"rows": [i], "columns": [], "cells": []}}})
        try: b.run(timeout=300)          # sau st.rerun của open_work_item -> trang đích
        except Exception: pass
        txt = " ".join(str(m.value) for m in b.markdown) + " ".join(str(e.label) for e in b.expander)
        peek = f"Item của PO {r['PO']}" in txt or f"Item của PO NCC {r['PO']}" in txt
        import re
        m = re.search(r"Item của PO(?: NCC)? " + re.escape(str(r["PO"])) + r"[^*]*\*\* · (\d+) dòng", txt)
        if peek and need_n(r["PO"]) and (not m or int(m.group(1)) != need_n(r["PO"])): peek = False   # sai số dòng item = lỗi
        if peek and need_n(r["PO"]) and "Tiến độ: " not in txt: peek = False   # phải thấy cả thanh tiến độ
        ISS = {"Tạo PO NCC": "Đang đặt NCC", "Đặt NCC": "Đang đặt NCC", "Hỏi NCC": "Đang về", "QC": "Đã về kho", "Giao hàng": "Đã giao",
               "Chuẩn bị giao": "Đã giao", "Xuất HĐ": "Đã xuất HĐ", "Bổ sung": "Đã xuất HĐ", "Thu tiền": "Đã thu tiền", "Nhắc thu": "Đã thu tiền"}
        if peek and need_n(r["PO"]) and (f"Việc cần làm: {r['Việc']}" not in txt.replace("&amp;", "&") or
                                         (r["Làm"] in ISS and f"⚠ {ISS[r['Làm']]}" not in txt)): peek = False   # đánh dấu đúng bước + tên việc
        need = r["Làm"] != "Gọi hỏi lại" and n_items(r["PO"]) > 0
        okk = not b.exception and (peek or not need)
        res.append(dict(Làm=r["Làm"], PO=r["PO"], trang=b.session_state["main_nav"], thấy_item=peek, cần=need, ok=okk,
                        lỗi=[e.message[:150] for e in b.exception]))
for x in res: print(("PASS " if x["ok"] else "FAIL ") + json.dumps(x, ensure_ascii=False))
print(f"\n{sum(x['ok'] for x in res)}/{len(res)} đạt")
w = [x for x in fake.WRITES if x[0] != "select"]; print("Ghi DB khi chỉ bấm xem:", w[:5])
sys.exit(0 if all(x["ok"] for x in res) else 1)
