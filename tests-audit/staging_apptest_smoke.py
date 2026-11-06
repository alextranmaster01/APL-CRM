"""E2-xxx: chạy streamlit_app.py THẬT với Supabase STAGING (AppTest, không phải trình duyệt).
Đăng nhập từng vai trò bằng form thật, mở từng trang được phép, ghi exception/lỗi hiển thị + thời gian.
Chạy: AUDIT_PW=... python tests-audit/staging_apptest_smoke.py > out.json  (cần ~/.streamlit/secrets.toml trỏ staging)."""
import os, time, json, sys
from streamlit.testing.v1 import AppTest
sys.path.insert(0, os.path.dirname(__file__))
import _load

PW = os.environ["AUDIT_PW"]
A = _load.app()
USERS = {"audit_gd": "Giám đốc", "audit_sales": "Sales", "audit_kt": "Kế toán", "audit_admin": "Admin"}
ONLY = os.environ.get("ONLY")
results = []


def pages_for(role):
    allowed = A.ROLE_PAGES.get(role, [])
    return [p for p in A.NAV_ORDER if p in allowed and A.NAV_MERGED.get(p) not in allowed]


def snapshot(at):
    errs = [str(e.message)[:400] for e in at.exception]
    shown = [str(e.value)[:200] for e in at.error]
    return errs, shown


n = 0
for user, role in USERS.items():
    if ONLY and user != ONLY: continue
    t = time.time()
    at = AppTest.from_file("streamlit_app.py", default_timeout=240).run()
    at.text_input(key="login_user").input(user)
    at.text_input(key="login_pw").input(PW)
    at.button[0].click()
    at.run()
    ok = "auth_user" in at.session_state and at.session_state["auth_user"]["role"] == role
    errs, shown = snapshot(at)
    n += 1
    results.append({"id": f"E2-{n:03d}", "role": role, "page": "(đăng nhập)", "status": "PASS" if ok and not errs else "FAIL",
                    "sec": round(time.time() - t, 1), "exception": errs, "error_boxes": shown[:5]})
    if not ok: continue
    for p in pages_for(role):
        n += 1; t = time.time()
        at.session_state["main_nav"] = p
        try:
            at.run(timeout=240); errs, shown = snapshot(at)
            status = "FAIL" if errs else "PASS"
        except Exception as exc:
            errs, shown, status = [f"{type(exc).__name__}: {str(exc)[:300]}"], [], "FAIL"
        results.append({"id": f"E2-{n:03d}", "role": role, "page": p, "status": status, "sec": round(time.time() - t, 1),
                        "exception": errs, "error_boxes": shown[:5]})
        print(json.dumps(results[-1], ensure_ascii=False), file=sys.stderr, flush=True)
print(json.dumps(results, ensure_ascii=False, indent=1))
