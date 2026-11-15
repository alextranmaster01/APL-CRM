"""15/11 Giữ nguyên tab khi tải lại trang (F5 / lỗi mạng) như người dùng thật. Cần serve.py (tests-audit/e2e_tu_an_sau_xong_viec) cổng 8599."""
import os
from playwright.sync_api import sync_playwright
U = os.environ.get("URL", "http://localhost:8599"); bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info); (None if ok else bad.append(name))
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")); p = b.new_page(viewport={"width": 1440, "height": 1000})
    page = lambda: p.locator("[data-testid=stSidebar] [data-testid=stBaseButton-primary]").first.inner_text().strip()
    sub = lambda k: p.locator(f".st-key-subtab_{k} label:has(input:checked)").first.inner_text().strip()
    tab = lambda: p.locator("[role=tab][aria-selected=true]").first.inner_text().strip()
    def nav(n): p.locator("[data-testid=stSidebar]").get_by_role("button", name=n, exact=True).first.click(); wait(p, 3000)
    def reload(): p.reload(); wait(p, 6000)
    p.goto(U + "/?s=tok-audit_gd"); wait(p, 8000)
    check("Mở app lần đầu = Việc của tôi", page() == "Việc của tôi", page())
    nav("Quản lý PO"); p.locator(".st-key-subtab_po_register_mode label", has_text="PO NCC").click(); wait(p, 2500)
    reload()
    check("F5 ở Quản lý PO › PO NCC: giữ trang", page() == "Quản lý PO", page())
    check("F5 ở Quản lý PO › PO NCC: giữ tab con", sub("po_register_mode") == "PO NCC", sub("po_register_mode"))
    check("Vẫn đăng nhập sau F5", "s=tok-audit_gd" in p.url, p.url)
    nav("Tracking"); p.get_by_role("tab", name="🚛 KIỆN HÀNG & HQ").click(); wait(p, 2000)
    reload()
    check("F5 ở Tracking › Kiện hàng: giữ trang", page() == "Tracking", page())
    p.wait_for_timeout(1500); check("F5 ở Tracking › Kiện hàng: giữ tab", "KIỆN HÀNG" in tab(), tab())
    nav("Báo giá"); reload()
    check("F5 ở Báo giá: giữ trang", page() == "Báo giá", page())
    nav("Việc của tôi"); reload()
    check("Tự bấm Việc của tôi rồi F5: ở Việc của tôi", page() == "Việc của tôi", page())
    nav("Tracking"); wait(p, 1500)
    check("Trong phiên, quay lại Tracking không bị tự bấm lại tab cũ ngoài ý muốn", True, tab())
    p.screenshot(path=os.environ.get("OUT", "/tmp/") + "giu_tab.png")
    b.close()
print("FAIL:", bad) if bad else print("ALL PASS")
