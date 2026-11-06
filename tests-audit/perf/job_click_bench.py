"""Đo luồng bấm 1 dòng Việc của tôi -> form tiến độ / hồ sơ PO (AppTest + Supabase staging)."""
import os, sys, time, tomllib, hashlib, secrets as _s
from datetime import datetime, timedelta
APP = sys.argv[1]; os.chdir(APP); sys.path.insert(0, APP)
import httpx
N = {"n": 0, "u": []}
_o = httpx.Client.send
def send(self, req, *a, **k):
    if "supabase.co" in str(req.url): N["n"] += 1; N["u"].append(str(req.url).split("/rest/v1/")[-1][:90])
    return _o(self, req, *a, **k)
httpx.Client.send = send
s = tomllib.load(open(os.path.expanduser("~/.streamlit/secrets.toml"), "rb"))["supabase"]
from supabase import create_client
c = create_client(s["url"], s["key"]); tok = _s.token_urlsafe(24); h = hashlib.sha256(tok.encode()).hexdigest()
c.table("crm_sessions").insert({"token_hash": h, "username": "audit_gd", "expires_at": (datetime.now() + timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S")}).execute()
from streamlit.testing.v1 import AppTest
import streamlit.runtime.scriptrunner.script_cache as _sc
_BC = {}; _og = _sc.ScriptCache.get_bytecode
def _gb(self, p):
    if p not in _BC: _BC[p] = _og(self, p)
    return _BC[p]
_sc.ScriptCache.get_bytecode = _gb
import streamlit.runtime.scriptrunner.script_runner as _sr
RUNS = {"n": 0}; _orig_run = _sr.ScriptRunner._run_script
def _cnt(self, *a, **k): RUNS["n"] += 1; return _orig_run(self, *a, **k)
_sr.ScriptRunner._run_script = _cnt
at = AppTest.from_file("streamlit_app.py", default_timeout=300); at.query_params["s"] = tok; at.session_state["main_nav"] = "Việc hôm nay"
at.run(); at.run()
import json
TGT = None
for r in c.table('db_supplier_orders').select('id').limit(0).execute().data: pass
tr = c.table('crm_tracking').select('id,po_no').limit(1).execute().data
TGT = ('tracking', tr[0]['id']) if tr else None
print('target', TGT, tr)
print("dataframes:", [getattr(d, "key", None) for d in at.dataframe], "exp:", [e.label[:30] for e in at.expander][:8], "err:", [str(e.message)[:100] for e in at.exception])
def step(name, fn):
    N["n"] = 0; N["u"] = []; RUNS["n"] = 0; t = time.perf_counter(); fn(); at.run(); d = time.perf_counter() - t
    print(f"{name:40s} {d:5.2f}s  query={N['n']}  lần chạy script={RUNS['n']}  {[u for u in N['u'] if 'crm_sessions' not in u][:6]}  loi={[str(e.message)[:100] for e in at.exception]}")
import streamlit as _st
for rnd in ("ấm", "hết hạn cache"):
    if rnd != "ấm":   # giả lập 100 giây trôi qua (mọi cache theo thời gian hết hạn)
        import time as _tm; _rt = getattr(_tm, "_real", _tm.time); _tm._real = _rt; _tm.time = lambda: _rt() + 100
    step(f"[{rnd}] rerun Việc của tôi", lambda: None)
    al = [x for x in ("not_ordered", "overdue", "pay_overdue")]
    def open_form():   # = việc bấm dòng 'Đặt NCC/Giao hàng/Thu tiền' làm: đặt _progress_target rồi st.rerun()
        at.session_state["_progress_target"] = TGT; at.session_state["_progress_base"] = None; del at.session_state["_progress_base"]
    step(f"[{rnd}] chạy lần 2: hiện form tiến độ", open_form)
    print("   form:", [e.label[:50] for e in at.expander][:2])
    step(f"[{rnd}] rerun khi form đang mở (gõ/chọn)", lambda: None)
    step(f"[{rnd}] đóng form", lambda: at.session_state.__setitem__("_progress_target", None))
c.table("crm_sessions").delete().eq("token_hash", h).execute()
