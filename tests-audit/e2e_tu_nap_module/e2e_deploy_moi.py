"""15/11: giả lập Streamlit Cloud (không theo dõi file): server đang chạy, sửa erp_expenses.py như 1 lần deploy,
mở lại trang -> tab Chi phí phải hiện bản mới, không cần Reboot. Server: TZ=ICT-7 streamlit run tests-audit/e2e_chi_phi/serve.py
--server.port 8597 --server.headless true --server.fileWatcherType none"""
import os, pathlib, time
from playwright.sync_api import sync_playwright
F = pathlib.Path(__file__).resolve().parents[2] / "erp_expenses.py"
OLD, NEW = "'Chi phí theo khách hàng'", "'Chi phí theo khách hàng (bản deploy mới)'"
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
def open_tab(b):
    p = b.new_page(viewport={"width": 1600, "height": 1000})
    p.goto("http://localhost:8597/?s=tok-audit_gd"); wait(p, 8000)
    p.get_by_role("button", name="Chi phí").first.click(); wait(p, 4000)
    t = p.inner_text("body"); p.close(); return t
src = F.read_text(encoding="utf-8"); assert src.count(OLD) == 1
res = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    res["truoc_deploy_ban_cu"] = "bản deploy mới" not in open_tab(b)
    try:
        F.write_text(src.replace(OLD, NEW), encoding="utf-8"); time.sleep(1)
        res["sau_deploy_thay_ban_moi"] = "bản deploy mới" in open_tab(b)
    finally:
        F.write_text(src, encoding="utf-8")
    b.close()
print(res); assert all(res.values()), res; print("PASS")
