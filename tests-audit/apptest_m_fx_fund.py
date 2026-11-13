"""Chạy: python tests-audit/apptest_m_fx_fund.py  – Hóa đơn & Chứng từ › Trả NCC › 💱 Quỹ ngoại tệ: nhập 2 lần + chi, sửa lần nhập đầu -> lần chi tự tính lại."""
import os, sys, json
S = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(S); sys.path.insert(0, S); sys.path.insert(0, R); os.chdir(R)
import _ramdb as realfake, supabase
supabase.create_client = realfake.create_client
from streamlit.testing.v1 import AppTest
c = realfake.create_client(); db = c.db
db["crm_supplier_payments"] = [{"id": 7, "supplier_po": "ABC-1", "supplier": "ABC", "stage": "Cọc", "currency": "RMB", "amount_fc": 1500,
                                "amount_vnd_est": 5_200_000, "status": "Chờ trả", "due_date": "01/12/2026"}]
db["crm_fx_ledger"] = [{"id": 1, "currency": "RMB", "direction": "in", "amount_fc": 1000, "rate": 3500, "amount_vnd": 3_500_000, "doc_date": "01/10/2026", "deleted": False},
                       {"id": 2, "currency": "RMB", "direction": "in", "amount_fc": 2000, "rate": 3600, "amount_vnd": 7_200_000, "doc_date": "05/10/2026", "deleted": False}]
db["crm_settings"] = [{"key": "fx_out_method", "value": "instant"}]
out = {}
# Trang Hóa đơn cần Google Drive thật -> chạy riêng render_fx_fund (hàm thật trong streamlit_app.py) với DB giả.
SCRIPT = f"""
import sys; sys.path.insert(0, {S!r}); sys.path.insert(0, {R!r})
import _ramdb, supabase as _sb; _sb.create_client = _ramdb.create_client
import ast, streamlit as st
# chỉ nạp def / import / gán top-level (bỏ khối UI, st.stop) để không chạy cả trang
ns = {{"__name__": "fx_apptest"}}
for node in ast.parse(open({R!r} + "/streamlit_app.py", encoding="utf-8").read()).body:
    if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign)):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and getattr(node.value.func, "id", "") == "require_login": continue
        try: exec(compile(ast.Module(body=[node], type_ignores=[]), "streamlit_app.py", "exec"), ns)
        except BaseException: pass
ns["CACHE_TTL"] = 0; ns["_raw_supabase"] = _ramdb.create_client(); AUD = st.session_state.setdefault("AUD", []); ns["audit"] = lambda *a, **k: AUD.append(a[:2]); ns["supabase"] = _ramdb.create_client(); ns["CURRENT_USER"] = {{"username": "audit_gd", "role": "Giám đốc"}}
st.session_state["auth_user"] = ns["CURRENT_USER"]
ns["render_fx_fund"]()
"""
at = AppTest.from_string(SCRIPT, default_timeout=300)
at.run(timeout=300)
out["exc0"] = [str(e.message)[:300] for e in at.exception]
sb = [s for s in at.selectbox if s.label == "Loại"][0]; sb.set_value("out")
[n for n in at.number_input if n.label == "Số ngoại tệ *"][0].set_value(1500)
[s for s in at.selectbox if s.label.startswith("Gắn đợt")][0].set_value("7")
[b for b in at.button if "Ghi sổ quỹ" in b.label][0].click(); at.run(timeout=300)
o = [r for r in db["crm_fx_ledger"] if r.get("direction") == "out"]
out["out_after_insert"] = [(r.get("rate"), r.get("amount_vnd")) for r in o]
# sửa lần nhập đầu: 3500 -> 3400 => chi 1500 = 5.300.000
[s for s in at.selectbox if s.key == "fx_edit_id"][0].set_value("1"); at.run(timeout=300)
[n for n in at.number_input if n.key == "fx_e_rt_1"][0].set_value(3400)
[b for b in at.button if b.key == "fx_e_save"][0].click(); at.run(timeout=300)
out["out_after_edit"] = [(r.get("rate"), r.get("amount_vnd")) for r in db["crm_fx_ledger"] if r.get("direction") == "out"]
out["audit"] = at.session_state["AUD"]
out["sup_paid_untouched"] = db["crm_supplier_payments"][0].get("amount_vnd_paid") is None
out["errors"] = [str(e.value)[:200] for e in at.error]; out["exc"] = [str(e.message)[:300] for e in at.exception]
print(json.dumps(out, ensure_ascii=False, indent=1))
assert out["out_after_insert"] == [(3566.6667, 5_350_000)] and out["out_after_edit"] == [(3533.3333, 5_300_000)] and not out["exc"] and len(out["audit"]) >= 3, out
print("OK")
