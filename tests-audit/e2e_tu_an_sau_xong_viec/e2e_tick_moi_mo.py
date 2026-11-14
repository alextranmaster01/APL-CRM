"""15/11 anh Alex: chưa tick thì không mở; tick → mở; bỏ tick → ẩn. Trả NCC (tìm ra 1 đợt) + Quản lý PO (gõ đúng số PO).
Cần serve.py chạy ở cổng 8599. Chạy: python tests-audit/e2e_tu_an_sau_xong_viec/e2e_tick_moi_mo.py"""
import os
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/")
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
def tick(p, grid):   # glide grid: rê chuột trước rồi bấm ô tick dòng 1
    grid.scroll_into_view_if_needed(); bb = grid.bounding_box()
    p.mouse.move(bb["x"] + 18, bb["y"] + 55); p.wait_for_timeout(300); p.mouse.click(bb["x"] + 18, bb["y"] + 55); wait(p)
res = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1600, "height": 1000})
    p.goto("http://localhost:8599/?s=tok-audit_gd"); wait(p, 6000)
    # A. Trả NCC: tìm ra đúng 1 đợt -> KHÔNG tự mở form
    p.get_by_role("button", name="Hóa đơn & Chứng").first.click(); wait(p)
    p.get_by_role("tab", name="Trả NCC").first.click(); wait(p)
    q = p.get_by_placeholder("VD: P26-K7M3X-Q", exact=False).first; q.fill("NCC-AN-1"); q.press("Enter"); wait(p)
    t = p.inner_text("body")
    res["tra_ncc_tim_1_khong_mo"] = "Đợt đang xử lý" not in t and "Nhấn một dòng" in t
    p.screenshot(path=out + "tick_1_tra_ncc_chua_tick.png")
    g = p.locator("[data-testid=stDataFrame]:visible").filter(has_text="NCC-AN-1").first
    tick(p, g); res["tra_ncc_tick_mo"] = "Đợt đang xử lý: NCC-AN-1" in p.inner_text("body")
    p.screenshot(path=out + "tick_2_tra_ncc_da_tick.png")
    tick(p, g); res["tra_ncc_bo_tick_an"] = "Đợt đang xử lý" not in p.inner_text("body")
    # B. Quản lý PO: gõ đúng số PO -> chỉ lọc, chưa mở công cụ PO
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
    box = p.get_by_placeholder("Tìm số PO", exact=False).first; box.fill("AN-1"); box.press("Enter"); wait(p)
    res["po_go_dung_so_khong_mo"] = p.get_by_role("button", name="Sửa PO khách").count() == 0
    p.screenshot(path=out + "tick_3_po_chua_tick.png")
    g = p.locator("[data-testid=stDataFrame]:visible").filter(has_text="AN-1").first
    tick(p, g); res["po_tick_mo"] = p.get_by_role("button", name="Sửa PO khách").count() > 0
    p.screenshot(path=out + "tick_4_po_da_tick.png")
    tick(p, g); res["po_bo_tick_an"] = p.get_by_role("button", name="Sửa PO khách").count() == 0
    res["khong_loi"] = p.locator("[data-testid=stException]").count() == 0
    b.close()
print(res); assert all(res.values()), res; print("PASS")
