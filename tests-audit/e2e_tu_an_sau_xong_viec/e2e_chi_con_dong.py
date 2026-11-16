"""15/11 anh Alex: chọn 1 dòng -> bảng chỉ còn dòng đó; bấm lại dòng / ✖ Bỏ chọn / Esc -> hiện lại cả bảng. Tracking + Quản lý PO + Trả NCC.
Cần serve.py cổng 8599. OUT=<thư mục ảnh>."""
import os
from playwright.sync_api import sync_playwright
out, bad = os.environ.get("OUT", "/tmp/"), []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info); (None if ok else bad.append(name))
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
def rows(g): return int(g.locator("[role=grid]").first.get_attribute("aria-rowcount") or 0) - 1
def click(p, g, i=0):
    g.scroll_into_view_if_needed(); p.wait_for_timeout(300); bb = g.bounding_box()
    x, y = bb["x"] + 160, bb["y"] + 36 + 35 * i + 17; p.mouse.move(x, y); p.wait_for_timeout(600); p.mouse.click(x, y); wait(p)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1440, "height": 1000})
    p.goto(f"http://localhost:{os.environ.get('PORT', '8599')}/?s=tok-audit_gd"); wait(p, 8000)
    def open_page(page):
        p.get_by_role("button", name=page).first.click(); wait(p, 5000)
        if page == "Tracking": p.get_by_role("tab", name="📦 THEO DÕI (ACTIVE)").click(); wait(p, 3000)
        if page == "Báo giá":
            p.evaluate("document.querySelector('.st-key-tool_q_hist button').click()"); wait(p, 4000)   # nút nằm trong thanh công cụ (có thể thu gọn)
            if not p.locator("[class*='st-key-qh_sum'] [data-testid=stDataFrame]").filter(visible=True).count():   # danh sách mở sẵn khi chưa chọn
                p.locator("[data-testid=stExpander] summary").filter(has_text="Danh sách lịch sử báo giá").first.click(); wait(p, 3000)
    pages = [("Tracking", "tracking_active_select_grid"), ("Báo giá", "qh_sum")] if os.environ.get("PORT") == "8597" else [("Quản lý PO", "po_register_table")]
    for page, key in pages:
        open_page(page)
        def g():
            loc = p.locator(f"[class*='st-key-{key}'] [data-testid=stDataFrame]").filter(visible=True)
            if page == "Báo giá" and not loc.count():   # chọn báo giá xong danh sách tự thu gọn -> mở lại để xem
                p.locator("[data-testid=stExpander] summary").filter(has_text="Danh sách lịch sử báo giá").first.click(); wait(p, 2500)
            return loc.first
        if not g().count(): check(f"{page}: có bảng", False); continue
        n0 = rows(g()); click(p, g(), 0)
        check(f"{page}: chọn 1 dòng → bảng chỉ còn 1 dòng ({n0} → 1)", n0 > 1 and rows(g()) == 1, rows(g()))
        check(f"{page}: có nút Bỏ chọn (Esc)", p.get_by_role("button", name="✖ Bỏ chọn (Esc)").filter(visible=True).count() == 1)
        p.screenshot(path=out + f"chi_con_dong_{key}.png")
        p.evaluate("document.activeElement && document.activeElement.blur()"); p.keyboard.press("Escape"); wait(p)
        check(f"{page}: Esc → hiện lại cả bảng", rows(g()) == n0, rows(g()))
        click(p, g(), 0); click(p, g(), 0)
        check(f"{page}: bấm lại dòng đang chọn (bỏ tick) → hiện lại cả bảng", rows(g()) == n0, rows(g()))
    check("Không lỗi trang", p.locator("[data-testid=stException]").count() == 0)
    b.close()
print("KẾT QUẢ:", f"FAIL {len(bad)} {bad}" if bad else "PASS hết"); raise SystemExit(1 if bad else 0)
