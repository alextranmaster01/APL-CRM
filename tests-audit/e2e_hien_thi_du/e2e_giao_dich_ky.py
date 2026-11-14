"""Dashboard Giao dich theo ky: chup hang loc, o so, dropdown Nam. W=be ngang, TAG=truoc|sau."""
import os
from playwright.sync_api import sync_playwright
W=int(os.environ.get("W",1100)); tag=os.environ.get("TAG","sau")
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path="/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"); p=b.new_page(viewport={"width":W,"height":800})
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p,6000)
    p.get_by_role("button",name="Dashboard",exact=True).first.click(); wait(p)
    h=p.get_by_text("Giao dịch theo kỳ:").first; h.scroll_into_view_if_needed(); p.mouse.wheel(0,-60); wait(p,500)
    p.screenshot(path=os.environ.get("OUT","/tmp/")+f"dash_{W}_{tag}.png"); p.mouse.move(600,500); p.mouse.wheel(0,330); wait(p,600); p.screenshot(path=os.environ.get("OUT","/tmp/")+f"dash_{W}_{tag}_kpi.png")
    p.get_by_role("button",name="Chọn",exact=True).first.click(); wait(p)
    h=p.get_by_text("Giao dịch theo kỳ:").first; h.scroll_into_view_if_needed(); wait(p,500)
    p.locator("[data-testid=stSelectbox]").filter(has_text="Năm").first.click(); wait(p,800)
    p.screenshot(path=os.environ.get("OUT","/tmp/")+f"dash_{W}_{tag}_dd.png")
    print(p.locator("[role=option]").all_inner_texts()[:10])
    b.close()
