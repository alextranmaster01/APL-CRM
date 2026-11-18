"""18/11 anh Alex: Báo giá – bật nút gạt Image → cột ảnh (lấy từ Kho) trên bảng; tick dòng → 🖼 Ảnh (upload / Kho / bỏ). Chụp màn hình như người dùng.
Cần serve.py ở cổng 8598 + http.server 8599. Chạy: OUT=/tmp/ python tests-audit/e2e_image_bao_gia/e2e_image.py"""
import os
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/")
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
res = {}
with sync_playwright() as pw:
    b = pw.chromium.launch()
    p = b.new_page(viewport={"width": 1280, "height": 577}, device_scale_factor=1.5)
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p, 8000)
    p.get_by_role("button", name="Báo giá").first.click(); wait(p)
    p.get_by_text("Import Excel/CSV").click(); wait(p)
    p.locator("input[type=file]").first.set_input_files(os.path.dirname(os.path.abspath(__file__)) + "/rfq_anh.xlsx"); wait(p, 4000)
    p.get_by_role("button", name="Matching").first.click(); wait(p, 4000)
    if p.get_by_role("button", name="Áp giá đã chọn").count(): p.get_by_role("button", name="Áp giá đã chọn").first.click(); wait(p, 3000)
    tgl = p.locator(".st-key-q_image_on, [class*='st-key-q_image_on']").first
    if not tgl.is_visible():
        p.get_by_text("Cấu hình chi phí").first.click(); wait(p)
    tgl = p.locator("[class*='st-key-q_image_on']").first
    tgl.scroll_into_view_if_needed(); p.screenshot(path=out + "img_0_nut_gat.png")
    res["co_nut_gat"] = tgl.count() > 0
    tgl.locator("label").first.click(); wait(p, 4000)
    grid = p.locator("[data-testid=stDataFrame]:visible").filter(has_text="Item code").first
    grid.scroll_into_view_if_needed(); wait(p, 1500)
    p.screenshot(path=out + "img_1_bang_co_anh.png")
    res["cot_image_hien"] = "Image" in grid.inner_text()
    bb = grid.bounding_box()
    p.mouse.click(bb["x"] + 22, bb["y"] + 60); wait(p)
    pop = p.get_by_role("button", name="🖼 Ảnh")
    res["nut_anh_khi_tick"] = pop.count() > 0
    if pop.count(): pop.first.click(); wait(p, 1500); p.screenshot(path=out + "img_2_popover.png")
    p.keyboard.press("Escape"); wait(p)
    tgl.locator("label").first.click(); wait(p, 3000)
    res["tat_an_cot"] = "Image" not in p.locator("[data-testid=stDataFrame]:visible").filter(has_text="Item code").first.inner_text()
    res["khong_loi"] = p.locator("[data-testid=stException]").count() == 0
    b.close()
print(res); assert all(res.values()), res; print("PASS")
