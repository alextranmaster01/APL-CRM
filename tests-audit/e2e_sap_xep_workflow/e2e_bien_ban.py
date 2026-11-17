"""15/11 Biên bản giao về Tracking › Đếm ngược; tab sửa chữa đổi tên. Server: serve.py cổng 8597."""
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
    main = lambda: p.locator("[data-testid=stMain]").inner_text()
    p.goto(U + "/?s=tok-audit_gd"); wait(p, 8000)
    check("Menu có 'Sửa chữa & bảo hành', không còn 'Giao nhận & sửa chữa'", sb().get_by_role("button", name="Sửa chữa & bảo hành").count() == 1 and "Giao nhận & sửa chữa" not in sb().inner_text())
    nav("Sửa chữa & bảo hành")
    check("Trang sửa chữa mở đúng tiêu đề", "Sửa chữa & bảo hành" in main() and not p.locator("[data-testid=stException]").count())
    nav("Tracking")
    btn = p.locator(".st-key-erp_section_btn_tracking_bbgh button")   # 16/11: mục ẩn/hiện thành nút gọn "▾ 🚚 Biên bản giao" cùng hàng với ⏱️ PO đến hạn
    check("Tracking › Đếm ngược có nút 🚚 Biên bản giao (thu gọn)", btn.count() >= 1 and "Biên bản giao" in btn.first.inner_text() and "Tạo theo" not in main())
    btn.first.click(); wait(p, 3000)
    check("Mở ra có form tạo biên bản (Tạo theo PO, nút Tạo)", "Tạo theo" in main() and p.get_by_role("button", name="🚚 Tạo biên bản giao hàng").count() == 1
          and not p.locator("[data-testid=stException]").count())
    p.screenshot(path=OUT + "4_bien_ban_tracking.png", full_page=True)
    nav("Hóa đơn & Chứng từ"); p.get_by_role("tab", name="📁 Chứng từ (0)").click(); wait(p, 2000)
    tabs = [t.inner_text() for t in p.get_by_role("tab").all()]
    check("Hóa đơn › Chứng từ không còn tab Tạo biên bản giao", not any("biên bản" in t.lower() for t in tabs), tabs)
    b.close()
print("FAIL:", bad) if bad else print("ALL PASS")
