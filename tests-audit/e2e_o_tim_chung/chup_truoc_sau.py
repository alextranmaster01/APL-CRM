"""Chụp trước/sau 1100px (anh zoom): PORT=8598 bản cũ (APP=backup), 8599 bản mới. OUT=thư mục ảnh."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from e2e_gfind import gfind
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/")
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
    for tag, port in (("truoc", 8598), ("sau", 8599)):
        p = b.new_page(viewport={"width": 1100, "height": 760})
        p.goto(f"http://localhost:{port}/?s=tok-audit_gd"); wait(p, 6000)
        for i, page in enumerate(("Quản lý PO", "Tracking", "Kho hàng")):
            p.get_by_role("button", name=page).first.click(); wait(p)
            p.screenshot(path=f"{out}{i+1}_{tag}_{page.replace(' ', '_')}.png")
        if tag == "sau":
            p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
            p.locator(".st-key-crm_hdr_tools [data-testid=stPopover] button").first.click(); p.wait_for_timeout(500)
            box = p.get_by_placeholder("Gõ số PO", exact=False).first; box.fill("AN"); box.press("Enter"); wait(p)
            p.screenshot(path=f"{out}4_sau_go_tim_AN.png")
            p.keyboard.press("Escape"); wait(p, 800)
            p.screenshot(path=f"{out}5_sau_tab_da_loc_chip.png")
        p.close()
    b.close()
print("OK")
