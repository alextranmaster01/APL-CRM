"""Đo tốc độ streamlit_app.py THẬT trên Supabase staging: mỗi trang (vai trò Giám đốc) – lần mở đầu (cache lạnh),
mở lại (cache ấm), 3 lần rerun (giống bấm 1 nút); đếm số request HTTP tới Supabase. Chạy: python bench.py <app_dir> > out.json"""
import os, sys, time, json, tomllib, hashlib, secrets as _s, subprocess
from datetime import datetime, timedelta
APP = sys.argv[1]; os.chdir(APP); sys.path.insert(0, APP)
import httpx
N = {"n": 0}
_orig = httpx.Client.send
def send(self, req, *a, **k):
    if "supabase.co" in str(req.url):
        N["n"] += 1
        if os.environ.get("LOGQ"): print("Q", req.method, str(req.url).split("/rest/v1/")[-1][:140], file=sys.stderr)
    return _orig(self, req, *a, **k)
httpx.Client.send = send
s = tomllib.load(open(os.path.expanduser("~/.streamlit/secrets.toml"), "rb"))["supabase"]
from supabase import create_client
c = create_client(s["url"], s["key"])
tok = _s.token_urlsafe(24)
c.table("crm_sessions").insert({"token_hash": hashlib.sha256(tok.encode()).hexdigest(), "username": "audit_gd",
    "expires_at": (datetime.now() + timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S")}).execute()
from streamlit.testing.v1 import AppTest
from streamlit.runtime.scriptrunner_utils import script_run_context as _x
import streamlit.runtime.scriptrunner.script_cache as _sc
_BC = {}
_og = _sc.ScriptCache.get_bytecode
def _gb(self, path):
    if path not in _BC: _BC[path] = _og(self, path)
    return _BC[path]
_sc.ScriptCache.get_bytecode = _gb   # máy chủ thật dịch script 1 lần; AppTest dịch lại mỗi lần -> loại khỏi phép đo
pages = json.loads(subprocess.check_output([sys.executable, "-c",
    "import sys,json;sys.path.insert(0,'tests-audit');import _load;A=_load.app();"
    "print(json.dumps([p for p in A.NAV_ORDER if p in A.ROLE_PAGES['Giám đốc'] and A.NAV_MERGED.get(p) not in A.ROLE_PAGES['Giám đốc']]))"],
    stderr=subprocess.DEVNULL, text=True).strip().splitlines()[-1])
def run(at):
    N["n"] = 0; t = time.perf_counter(); at.run(timeout=300); return round(time.perf_counter() - t, 2), N["n"]
res = []
PG = os.environ.get("PAGES"); pages = [p for p in pages if not PG or p in PG.split(",")]
for rnd in os.environ.get("ROUNDS", "lanh,am,het_han").split(","):
    for p in pages:
        if rnd == "het_han":   # giả lập cache chung hết hạn (mỗi CACHE_TTL=90s) rồi mở lại trang
            import streamlit as _st; _st.cache_data.clear()
        at = AppTest.from_file("streamlit_app.py", default_timeout=300)
        at.query_params["s"] = tok; at.session_state["main_nav"] = p
        o, q = run(at)
        err = [str(e.message)[:150] for e in at.exception]
        fp = None
        if rnd == "am":
            import hashlib as _h
            def _df(d):
                try: return d.value.to_csv()
                except Exception: return str(d.value)[:2000]
            fp = {"metric": [(m.label, m.value) for m in at.metric], "md": [m.value for m in at.markdown],
                  "df": [_h.md5(_df(d).encode()).hexdigest() for d in at.dataframe], "caption": [m.value for m in at.caption]}
        rr = [run(at) for _ in range(3)] if rnd == "am" else []
        res.append({"vong": rnd, "trang": p, "mo_s": o, "mo_q": q, "rerun_s": [x[0] for x in rr], "rerun_q": [x[1] for x in rr], "loi": err, "fp": fp})
        print(json.dumps(res[-1], ensure_ascii=False), file=sys.stderr, flush=True)
c.table("crm_sessions").delete().eq("token_hash", hashlib.sha256(tok.encode()).hexdigest()).execute()
print(json.dumps(res, ensure_ascii=False))
