"""Quản lý PO: tra AN-1 → ✏️ Sửa PO khách → bảng PO phải có cột End User/Buyer/Quản lý (Tiền) NGAY TRONG BẢNG (trước đây bị giấu vào
thẻ "Chi phí" thu gọn → anh Alex không thấy, không sửa được) → gõ End user dòng 1 = 77777 → giữ số, TOTAL cập nhật.
Cần serve.py chạy cổng 8598 (APP=<bản cũ> để so). Lưới glide vẽ canvas: kiểm bằng độ rộng lưới + ảnh OUT/*.png (xem bằng mắt)."""
import os
import sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from e2e_gfind import gfind
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/")
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1600, "height": 1000})
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p, 6000)
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
    gfind(p, "AN-1", wait)
    # quy tắc 15/11 "tick mới mở": phải tick dòng PO thì nút Sửa PO khách mới hiện
    g0 = p.locator("[data-testid=stDataFrame]:visible").filter(has_text="AN-1").first; bb0 = g0.bounding_box()
    p.mouse.move(bb0["x"] + 18, bb0["y"] + 55); p.wait_for_timeout(300); p.mouse.click(bb0["x"] + 18, bb0["y"] + 55); wait(p)
    p.get_by_role("button", name="Sửa PO khách").first.click(); wait(p, 5000)
    p.get_by_role("button", name="XÁC NHẬN PO (Lưu tất cả)").scroll_into_view_if_needed(); p.wait_for_timeout(1000)
    grid = p.locator("[data-testid=stDataFrame]").last
    scroll = lambda x: grid.evaluate(f"g=>{{const s=g.querySelector('.dvn-scroller'); s.scrollLeft={x}; return s.scrollWidth}}")
    width = scroll(2100); p.wait_for_timeout(1200); p.screenshot(path=out + "1_cot_chi_phi.png")
    edited = False
    if width > 4000:   # có cột chi phí: End User (Tiền) dòng 1 nằm ở x≈1400 khi cuộn 2100
        bb = grid.bounding_box()
        p.mouse.dblclick(1400, bb["y"] + 67); p.wait_for_timeout(800); p.keyboard.press("Control+a"); p.keyboard.type("77777")
        p.keyboard.press("Enter"); p.mouse.click(5, 500); wait(p, 4000)
        scroll(2100); p.wait_for_timeout(1200); p.screenshot(path=out + "2_sua_end_user.png"); edited = True
    res = dict(do_rong_luoi=width, co_cot_chi_phi=width > 4000, da_sua=edited, loi=p.locator("[data-testid=stException]").count())
    print(res); b.close()
    assert res["co_cot_chi_phi"] and not res["loi"], res
