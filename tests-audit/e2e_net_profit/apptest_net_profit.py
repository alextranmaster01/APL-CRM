"""17/11 anh Alex – CÔNG THỨC NET PROFIT, test như người dùng (DB giả trong RAM):
Báo giá: nhập mua 10.000 / bán 20.000, End user 10%, Thuế NK 10%, VAT 8%, ô mới Lãi khai HQ % = 5, VAT khấu trừ % = 0 → ✓ Apply
→ Lãi 4.752,73 (23,76%); đổi VAT 10% → 4.372,73 (21,86%); VAT khấu trừ 100% → VAT không vào chi phí.
Rồi PO lưu bảng chi phí đó → tab Chi phí: Net Profit = 4.753 (cùng số), không lỗi.
Chạy: TZ=ICT-7 python3 tests-audit/e2e_net_profit/apptest_net_profit.py"""
import os, sys, json
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase
supabase.create_client = fake.create_client
db = fake.create_client().db
class RPC(fake.RPC):   # sổ chi phí phát sinh rỗng (như apptest_chi_phi_rev2)
    def execute(self):
        if self.name == "crm_company_expense_snapshot": return fake.Res([])
        if self.name == "crm_recovery_generation": return fake.Res("g-test")
        return super().execute()
fake.Client.rpc = lambda self, name, args=None, **k: RPC(name, args)
from streamlit.testing.v1 import AppTest
res = {}
def app(page):
    a = AppTest.from_file("streamlit_app.py", default_timeout=300)
    a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
    a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = page; a.run(); return a
a = app("Báo giá")
a.session_state["quote_df"] = pd.DataFrame([{"Select": False, "No": 1, "Item code": "VD-1", "Item name": "Ví dụ anh Alex", "Specs": "S", "Q'ty": 1,
                                             "Buying price(VND)": 10000, "AP price(VND)": 20000, "Unit price(VND)": 20000}])
a.run()
ti = lambda k: next(t for t in a.text_input if t.key == k)
res["co_o_M_R"] = bool(ti("input_hqm").value == "5" and ti("input_vatr").value == "0")
for k, v in (("input_end", "10"), ("input_tax", "10")): ti(k).set_value(v)
next(s for s in a.selectbox if s.key == "input_vat").set_value(next(o for o in next(s for s in a.selectbox if s.key == "input_vat").options if o.startswith("8")))
a.run(); a.button(key="q_apply_costs").click().run()
q = a.session_state["quote_df"].iloc[0]
res["vat8_lai_4752_73"] = bool(round(q["Profit(VND)"], 2) == 4752.73 and q["Profit(%)"] == "23.76%" and round(q["Import tax(%)"], 2) == 1727.27 and round(q["VAT"], 2) == 1520)
sel = next(s for s in a.selectbox if s.key == "input_vat"); sel.set_value(next(o for o in sel.options if o.startswith("10"))).run()
a.button(key="q_apply_costs").click().run()
q = a.session_state["quote_df"].iloc[0]
res["vat10_lai_4372_73"] = bool(round(q["Profit(VND)"], 2) == 4372.73 and q["Profit(%)"] == "21.86%")
ti("input_vatr").set_value("100").run(); a.button(key="q_apply_costs").click().run()
q = a.session_state["quote_df"].iloc[0]
res["khau_tru_het_vat_0"] = bool(q["VAT"] == 0 and round(q["Profit(VND)"], 2) == round(20000 - 10000 - 1727.2727 - 2000, 2))
res["bao_gia_khong_loi"] = bool(not a.exception)
item = {k: (float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v) for k, v in q.to_dict().items() if not str(k).startswith("__") and k != "Select"}
ti("input_vatr").set_value("0").run(); a.button(key="q_apply_costs").click().run()
item = {k: (float(v) if hasattr(v, "__float__") and not isinstance(v, (bool, str)) else v) for k, v in a.session_state["quote_df"].iloc[0].to_dict().items() if not str(k).startswith("__") and k != "Select"}
# PO đã lưu bảng chi phí (crm_shared_history) -> tab Chi phí đọc Net Profit
db.setdefault("crm_shared_history", []).append({"id": 1, "history_id": "PO_VD_1", "date": "2026-11-17", "quote_no": "PO-VD-1", "customer": "VIDU",
    "item_code": "VD-1", "qty": 1, "unit_price": 20000, "total_price_vnd": 20000, "profit_vnd": item["Profit(VND)"], "config_data": json.dumps({"full_data": [item]})})
import streamlit as _st; _st.cache_data.clear(); _st.cache_resource.clear(); sys.modules.pop("_apl_crm_memo", None)   # như người khác vừa lưu PO
c = app("Chi phí")
mets = {m.label: m.value for m in c.metric}
net = next((v for k, v in mets.items() if k.startswith("Net Profit")), "")
res["chi_phi_net_4372_73_lam_tron_hien_thi"] = bool(net.replace(".", ",").startswith("4,373"))   # VAT 10% đang chọn -> 4.372,73 -> hiển thị 4,373
res["chi_phi_khong_loi"] = bool(not c.exception)
print(json.dumps(res, ensure_ascii=False, indent=1)); print("metrics:", mets); print("exc:", [str(e.message)[:300] for e in list(a.exception) + list(c.exception)])
assert all(res.values())
