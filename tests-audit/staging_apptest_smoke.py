"""E2-xxx: chạy streamlit_app.py THẬT với Supabase STAGING (AppTest, không phải trình duyệt).
Đăng nhập từng vai trò bằng form thật, mở từng trang được phép, ghi exception/lỗi hiển thị + thời gian.
Chạy: AUDIT_PW=... python tests-audit/staging_apptest_smoke.py > out.json  (cần ~/.streamlit/secrets.toml trỏ staging)."""
import os, time, json, sys
from streamlit.testing.v1 import AppTest
import subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Lấy danh sách trang theo vai trò ở TIẾN TRÌNH RIÊNG (nạp app trong tiến trình này làm hỏng AppTest)
_PAGES = json.loads(subprocess.check_output([sys.executable, "-c",
    "import sys,json;sys.path.insert(0,'tests-audit');import _load;A=_load.app();"
    "print(json.dumps({r:[p for p in A.NAV_ORDER if p in A.ROLE_PAGES[r] and A.NAV_MERGED.get(p) not in A.ROLE_PAGES[r]] for r in A.ROLE_PAGES}))"],
    stderr=subprocess.DEVNULL, text=True).strip().splitlines()[-1])

PW = os.environ["AUDIT_PW"]
USERS = {"audit_gd": "Giám đốc", "audit_sales": "Sales", "audit_kt": "Kế toán", "audit_admin": "Admin"}
ONLY = os.environ.get("ONLY")
results = []


def pages_for(role):
    return _PAGES.get(role, [])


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
    tok = at.query_params.get("s")
    tok = tok[0] if isinstance(tok, list) else tok
    for p in pages_for(role):
        n += 1; t = time.time()
        try:   # mỗi trang 1 phiên mới, vào bằng token đăng nhập (giống F5 trên trình duyệt) + chọn sẵn trang
            pt = AppTest.from_file("streamlit_app.py", default_timeout=240)
            pt.query_params["s"] = tok
            pt.session_state["main_nav"] = p
            pt.run(timeout=240); errs, shown = snapshot(pt)
            on_page = pt.session_state["main_nav"] == p if "main_nav" in pt.session_state else False
            logged = "auth_user" in pt.session_state
            status = "FAIL" if errs or not logged or not on_page else "PASS"
            if not logged: errs.append("không giữ được đăng nhập bằng token")
            if not on_page: errs.append("không mở được trang")
        except Exception as exc:
            errs, shown, status = [f"{type(exc).__name__}: {str(exc)[:300]}"], [], "FAIL"
        results.append({"id": f"E2-{n:03d}", "role": role, "page": p, "status": status, "sec": round(time.time() - t, 1),
                        "exception": errs, "error_boxes": shown[:5]})
        print(json.dumps(results[-1], ensure_ascii=False), file=sys.stderr, flush=True)
    # Chặn quyền: cố mở trang KHÔNG được phép (giả mạo session_state) -> app phải tự đưa về trang được phép
    for p in sorted({x for v in _PAGES.values() for x in v} - set(pages_for(role))):
        n += 1; t = time.time()
        try:
            pt = AppTest.from_file("streamlit_app.py", default_timeout=240)
            pt.query_params["s"] = tok; pt.session_state["main_nav"] = p
            pt.run(timeout=240); errs, shown = snapshot(pt)
            blocked = pt.session_state["main_nav"] != p
            status = "PASS" if blocked and not errs else "FAIL"
            if not blocked: errs.append("MỞ ĐƯỢC trang không có quyền")
        except Exception as exc:
            errs, shown, status = [f"{type(exc).__name__}: {str(exc)[:300]}"], [], "FAIL"
        results.append({"id": f"E2-{n:03d}", "role": role, "page": "CHẶN: " + p, "status": status, "sec": round(time.time() - t, 1),
                        "exception": errs, "error_boxes": shown[:5]})
print(json.dumps(results, ensure_ascii=False, indent=1))
