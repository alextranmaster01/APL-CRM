"""Kiểm RLS staging bằng anon key (người lạ, chưa đăng nhập). CHỈ ĐỌC + sửa 1 dòng id=-999999 (không tồn tại) -> không đổi dữ liệu.
Chạy: SUPABASE_ANON_KEY=... python tests-audit/staging_rls_check.py  (URL lấy từ ~/.streamlit/secrets.toml). Không in key.
PASS = mọi bảng chặn đọc (401/403 hoặc 0 dòng do policy) và chặn sửa."""
import os, json, tomllib, requests
url = tomllib.load(open(os.path.expanduser("~/.streamlit/secrets.toml"), "rb"))["supabase"]["url"]
anon = os.environ["SUPABASE_ANON_KEY"]
H = {"apikey": anon, "Authorization": "Bearer " + anon, "Content-Type": "application/json", "Prefer": "return=representation"}
spec = requests.get(url + "/rest/v1/", headers=H, timeout=30)
tables = sorted(p[1:] for p in (spec.json().get("paths", {}) if spec.ok else {}) if p.count("/") == 1 and p != "/" and not p.startswith("/rpc"))
out = {"openapi_status": spec.status_code, "tables_exposed_to_anon": len(tables), "rows": []}
for t in tables:
    r = requests.get(f"{url}/rest/v1/{t}?select=*&limit=1", headers=H, timeout=20)
    w = requests.patch(f"{url}/rest/v1/{t}?id=eq.-999999", headers=H, json={"id": -999999}, timeout=20)
    n = len(r.json()) if r.ok and isinstance(r.json(), list) else None
    out["rows"].append({"table": t, "read": r.status_code, "rows_visible": n, "patch": w.status_code,
                        "status": "FAIL" if (n or 0) > 0 or w.status_code in (200, 204) else "PASS"})
print(json.dumps(out, ensure_ascii=False, indent=1))
