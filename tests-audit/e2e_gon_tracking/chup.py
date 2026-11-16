"""Chụp 3 tab Tracking (PORT, OUT=thư mục, TAG=truoc/sau, W=rộng)."""
import os
from playwright.sync_api import sync_playwright
out, tag, W = os.environ.get("OUT", "/tmp/"), os.environ.get("TAG", "x"), int(os.environ.get("W", "1440"))
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": W, "height": 1000})
    p.goto(f"http://localhost:{os.environ.get('PORT', '8591')}/?s=tok-audit_gd"); wait(p, 8000)
    p.get_by_role("button", name="Tracking").first.click(); wait(p, 5000)
    for i, t in enumerate(["⏱️ ĐẾM NGƯỢC GIAO HÀNG", "📦 THEO DÕI (ACTIVE)", "🚛 KIỆN HÀNG & HQ"]):
        p.get_by_role("tab", name=t).click(); wait(p, 3000)
        p.screenshot(path=f"{out}{tag}_{i}_{W}.png", full_page=False)
    print("exc", p.locator("[data-testid=stException]").count())
    b.close()
