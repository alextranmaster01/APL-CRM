"""17/11 anh Alex: Báo giá – khu ③ VAT & Nego, nút gạt mặc định TẮT. Như người dùng: bật Nego, gõ giá Nego, bật VAT 8%, XUẤT BÁO GIÁ
→ tổng/lãi theo giá SAU Nego, Lịch sử lưu giá Nego (PO dùng), file có cột Nego price + VAT 8% + TOTAL (INCL. VAT); mở lại từ Lịch sử đúng như lúc lưu.
DB giả trong RAM. Chạy: TZ=ICT-7 python3 tests-audit/e2e_vat_nego/apptest_vat_nego.py"""
import os, sys, json, io
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase, openpyxl
supabase.create_client = fake.create_client
db = fake.create_client().db
db.setdefault("crm_customers", []).append({"id": 501, "short_name": "TOREX", "cust_code": "TRX", "eng_name": "TOREX CO"})
saved_files = []
_orig_save = openpyxl.Workbook.save
def _cap(self, f):
    _orig_save(self, f)
    if isinstance(f, io.BytesIO): saved_files.append(f.getvalue())
openpyxl.Workbook.save = _cap
from streamlit.testing.v1 import AppTest
res = {}
a = AppTest.from_file("streamlit_app.py", default_timeout=300)
a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = "Báo giá"; a.session_state["q_cust"] = "TOREX"; a.session_state["_pending_q_no"] = "APL-TRX-009"
a.run()
a.session_state["quote_df"] = pd.DataFrame([
    {"Select": False, "No": 1, "Item code": "TX-1", "Item name": "Cảm biến", "Specs": "S1", "Q'ty": 2, "Buying price(VND)": 100000, "AP price(VND)": 120000, "Unit price(VND)": 150000},
    {"Select": False, "No": 2, "Item code": "TX-2", "Item name": "Rơ le", "Specs": "S2", "Q'ty": 1, "Buying price(VND)": 50000, "AP price(VND)": 60000, "Unit price(VND)": 80000}])
a.run()
tg = lambda k: next(t for t in a.toggle if t.key == k)
res["mac_dinh_tat"] = tg("q_vat_on").value is False and tg("q_nego_on").value is False
res["tong_chua_nego"] = a.session_state["quote_df"]["Total price(VND)"].sum() == 380000
tg("q_nego_on").set_value(True).run()
res["bat_nego_co_cot"] = "Nego price(VND)" in a.session_state["quote_df"].columns
q = a.session_state["quote_df"].copy(); q.loc[0, "Nego price(VND)"] = 140000      # gõ giá Nego dòng 1, dòng 2 để trống
a.session_state["quote_df"] = q; a.run()
q = a.session_state["quote_df"]
res["tong_theo_gia_sau_nego"] = list(q["Total price(VND)"]) == [280000, 80000]
res["lai_theo_nego"] = abs(q.loc[0, "GAP"] - (280000 - 240000)) < 1
tg("q_vat_on").set_value(True).run()
next(s for s in a.selectbox if s.key == "q_vat_rate").set_value("8").run()
cap = " ".join(str(c.value) for c in a.caption)
res["dong_tong_gom_vat"] = "Tổng gồm VAT 388,800" in cap.replace(".", ",")
tg("q_remark_on").set_value(True).run()                                  # 17/11: bật Remark, gõ ghi chú dòng 1
q = a.session_state["quote_df"].copy(); q.loc[0, "Remark"] = "Giao trong 2 tuần"; a.session_state["quote_df"] = q; a.run()
btn = lambda lb: next(b for b in a.button if str(b.label).startswith(lb))
btn("📤 XUẤT BÁO GIÁ").click(); a.run()
rows = [r for r in db.get("crm_quotations_log", []) if r.get("customer") == "TOREX"]
res["lich_su_gia_nego"] = sorted(r["unit_price"] for r in rows) == [80000, 140000] and sum(r["total_price_vnd"] for r in rows) == 360000
cfg = json.loads(rows[0]["config_data"]); fd = cfg["full_data"]
res["giu_gia_truoc_nego"] = fd[0].get("List price(VND)") == 150000 and cfg["params"]["nego"] is True and cfg["params"]["vat_out"] == 8
ws = None
for data in reversed(saved_files):
    w = openpyxl.load_workbook(io.BytesIO(data)).active
    if any("Nego" in str(c.value or "") for r in w.iter_rows() for c in r): ws = w; break
vals = [[c.value for c in r] for r in ws.iter_rows()] if ws else []
flat = " | ".join(str(v) for r in vals for v in r if v is not None)
res["file_cot_nego"] = "Nego price (VND)" in flat and "140000" in flat
res["file_vat_8_tong_gom_vat"] = "VAT 8%" in flat and "TOTAL (INCL. VAT)" in flat and "388800" in flat
res["file_remark"] = "Remark" in flat and "Giao trong 2 tuần" in flat
res["khong_loi"] = not a.exception
res = {k: bool(v) for k, v in res.items()}; print(json.dumps(res, ensure_ascii=False, indent=1)); print("errors:", [str(e.value)[:200] for e in a.error], [str(e.message)[:300] for e in a.exception])
sys.exit(0 if all(res.values()) else 1)
