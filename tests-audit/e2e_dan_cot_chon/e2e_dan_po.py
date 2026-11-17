"""17/11 anh Alex (học 1 biết 10): Quản lý PO › Sửa PO khách – nút 📋 Dán cả cột: Logo / Khai báo copy từ Excel (chữ thường) → tự khớp tên.
Cần tests-audit/e2e_sua_po_chi_phi/serve.py ở cổng 8598. Chạy: python tests-audit/e2e_dan_cot_chon/e2e_dan_po.py"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from e2e_gfind import gfind
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/")
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
res = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    ctx = b.new_context(viewport={"width": 1600, "height": 1000}, permissions=["clipboard-read", "clipboard-write"]); p = ctx.new_page()
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p, 6000)
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
    gfind(p, "AN-1", wait)
    g0 = p.locator("[data-testid=stDataFrame]:visible").filter(has_text="AN-1").first; bb0 = g0.bounding_box()
    p.mouse.move(bb0["x"] + 18, bb0["y"] + 55); p.wait_for_timeout(300); p.mouse.click(bb0["x"] + 18, bb0["y"] + 55); wait(p)
    p.get_by_role("button", name="Sửa PO khách").first.click(); wait(p, 5000)
    p.get_by_role("button", name="XÁC NHẬN PO (Lưu tất cả)").scroll_into_view_if_needed(); p.wait_for_timeout(1000)
    grid = lambda: p.locator("[data-testid=stDataFrame]").filter(has=p.locator("canvas")).last
    def paste(n_right, lines):    # bấm ô "No" dòng 1 → mũi tên sang phải tới cột cần dán → Ctrl+V cả cột
        g = grid(); g.scroll_into_view_if_needed(); bb = g.bounding_box()
        p.mouse.click(bb["x"] + 80, bb["y"] + 67); p.wait_for_timeout(500)
        for _ in range(n_right): p.keyboard.press("ArrowRight")
        p.evaluate("t => navigator.clipboard.writeText(t)", "\n".join(lines)); p.keyboard.press("Control+V"); wait(p, 5000)
    def dan_cot(col, lines):   # nút 📋 Dán cả cột → chọn cột → dán → Điền vào bảng
        p.get_by_role("button", name="📋 Dán cả cột").first.click(); p.wait_for_timeout(800)
        sb = p.locator("[data-testid=stPopoverBody] [data-testid=stSelectbox]").first; sb.click(); p.wait_for_timeout(400)
        p.keyboard.type(col); p.wait_for_timeout(400); p.keyboard.press("Enter"); wait(p, 800)
        p.get_by_label("Dán cả cột (mỗi dòng 1 giá trị)").fill("\n".join(lines))
        p.get_by_role("button", name="Điền vào bảng").first.click(); wait(p, 4000); p.keyboard.press("Escape"); wait(p, 800)
    dan_cot("Logo", ["co logo", "KHONG LOGO"])
    dan_cot("Khai báo", ["dhl", "sh"])
    p.get_by_role("button", name="XÁC NHẬN PO (Lưu tất cả)").scroll_into_view_if_needed(); p.wait_for_timeout(800)
    p.screenshot(path=out + "dan_po_1_logo_khai_bao.png")
    t = grid().inner_text() + grid().locator("table").inner_text() if grid().locator("table").count() else ""
    body = p.inner_text("body")
    res["po_het_canh_bao_thieu_logo"] = "chưa ghi Logo / Khai báo" not in body     # 2 dòng đủ Logo + Khai báo sau khi dán
    res["khong_loi"] = p.locator("[data-testid=stException]").count() == 0
    b.close()
print(res); assert all(res.values()), res; print("PASS")
