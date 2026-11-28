"""28/11: sau khi xoá PO (staging_chuoi_xoa_po.py NO_RESTORE=1) mở MỌI trang của Giám đốc bằng app thật + Supabase STAGING:
không exception, không hộp lỗi đỏ. Chạy: TOK=<token phiên claude_test> python tests-audit/e2e_xoa_po_lien_doi_20261128/staging_mo_moi_tab.py"""
import os, sys, json, subprocess, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(R); sys.path.insert(0, R)
from streamlit.testing.v1 import AppTest
pages = json.loads(subprocess.check_output([sys.executable, "-c",
    "import sys,json;sys.path.insert(0,'tests-audit');import _load;A=_load.app();"
    "print(json.dumps([p for p in A.NAV_ORDER if p in A.ROLE_PAGES['Giám đốc'] and A.NAV_MERGED.get(p) not in A.ROLE_PAGES['Giám đốc']]))"],
    stderr=subprocess.DEVNULL, text=True).strip().splitlines()[-1])
bad = []
for p in pages:
    t = time.time(); at = AppTest.from_file("streamlit_app.py", default_timeout=300)
    at.query_params["s"] = os.environ["TOK"]; at.session_state["main_nav"] = p
    try:
        at.run(timeout=300)
        errs = [str(e.message)[:300] for e in at.exception]; shown = [str(e.value)[:200] for e in at.error if "Drive" not in str(e.value)]
        ok = not errs and not shown and at.session_state["main_nav"] == p
    except Exception as e: errs, shown, ok = [repr(e)[:300]], [], False
    print(("PASS " if ok else "FAIL ") + p, f"{time.time()-t:.0f}s", "" if ok else (errs, shown), flush=True); (None if ok else bad.append(p))
print("KẾT QUẢ:", "OK" if not bad else f"{len(bad)} FAIL: {bad}"); sys.exit(1 if bad else 0)
