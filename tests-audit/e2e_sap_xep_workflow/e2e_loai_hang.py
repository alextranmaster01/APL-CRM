"""15/11 Loại hàng Nội địa/Nhập khẩu ở PO NCC + mọi tab không lỗi sau khi thêm thanh 8 bước. Server: serve.py cổng 8597."""
import os
from playwright.sync_api import sync_playwright
U = os.environ.get("URL", "http://localhost:8597"); OUT = os.environ.get("OUT", "/tmp/"); bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info); (None if ok else bad.append(name))
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")); p = b.new_page(viewport={"width": 1440, "height": 1000})
    sb = lambda: p.locator("[data-testid=stSidebar]")
    def nav(n): sb().get_by_role("button", name=n, exact=True).first.click(); wait(p, 3000)
    p.goto(U + "/?s=tok-audit_gd"); wait(p, 8000)
    for pg in ["Trung tâm công việc", "Việc của tôi", "Dashboard", "Báo giá", "Quản lý PO", "Dự án", "Tracking", "Sửa chữa & bảo hành", "Hóa đơn & Chứng từ", "Chi phí", "Kho hàng"]:
        nav(pg); check(f"{pg}: không lỗi", p.locator("[data-testid=stException]").count() == 0)
    nav("Quản lý PO"); p.locator(".st-key-subtab_po_register_mode label", has_text="PO NCC").click(); wait(p, 3000)
    check("PO NCC: không lỗi", p.locator("[data-testid=stException]").count() == 0)
    p.screenshot(path=OUT + "8_po_ncc_loai_hang.png")
    p.locator(".st-key-subtab_po_register_mode label", has_text="Hoàn tất").click(); wait(p, 3000)
    check("✅ Hoàn tất: không lỗi", p.locator("[data-testid=stException]").count() == 0)
    p.screenshot(path=OUT + "6_hoan_tat_chua_du.png")
    b.close()
print("FAIL:", bad) if bad else print("ALL PASS")
