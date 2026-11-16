"""16/11 anh Alex: báo giá nhiều dòng (55) – điền tay rồi đổi tab, F5 -> KHÔNG mất dữ liệu; cột điền tay đứng ngay sau Item code/Tên/Specs.
Cần serve.py ở cổng 8598. Chạy: python tests-audit/e2e_chon_ncc/e2e_khong_mat_data.py"""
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
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1600, "height": 1000})
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p, 8000)
    p.get_by_role("button", name="Báo giá").first.click(); wait(p)
    p.screenshot(path=out + "bg_1_cau_hinh.png")
    p.get_by_text("Import Excel/CSV").click(); wait(p)
    p.locator("input[type=file]").first.set_input_files(os.path.dirname(os.path.abspath(__file__)) + "/rfq_55_dong.xlsx"); wait(p, 4000)
    p.get_by_role("button", name="Matching").first.click(); wait(p, 5000)
    grid = lambda: p.locator("[data-testid=stDataFrame]:visible").filter(has_text="English name for customs").first
    head = grid().locator("table tr").first.inner_text()
    res["cot_dien_tay_len_dau"] = head.index("Specs") < head.index("Nhà cung cấp") < head.index("English name for customs") < head.index("Giá mua")
    g = grid(); g.scroll_into_view_if_needed(); wait(p, 800); bb = g.bounding_box()
    p.screenshot(path=out + "bg_2_bang_55.png")
    def cell(xoff, row): return bb["x"] + xoff, bb["y"] + 50 + 36 * row
    def edit(xoff, row, text, enter=True):
        for _ in range(2):
            x, y = cell(xoff, row); p.mouse.dblclick(x, y); p.wait_for_timeout(700); p.keyboard.type(text); p.wait_for_timeout(500)
            p.keyboard.press("Enter"); wait(p, 3000)
            if text.split()[0].upper() in grid().locator("table").inner_text().upper(): return
    sup_x, en_x = 520, 680   # cột Nhà cung cấp / English name (sau Specs) – lệch so với mép trái bảng
    edit(sup_x, 0, "hua")
    edit(en_x, 1, "Rubber belt")
    t = grid().locator("table").inner_text()
    res["dien_tay_vao_bang"] = "HUAWEI TECH" in t and "Rubber belt" in t
    # đổi tab rồi quay lại
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
    p.get_by_role("button", name="Báo giá").first.click(); wait(p, 3000)
    t = grid().locator("table").inner_text(); body = p.inner_text("body")
    res["doi_tab_khong_mat"] = "HUAWEI TECH" in t and "Rubber belt" in t and "55 hạng mục" in body
    # F5
    p.reload(); wait(p, 9000)
    if p.get_by_role("button", name="Báo giá").count() and "Làm báo giá" not in p.inner_text("body"):
        p.get_by_role("button", name="Báo giá").first.click(); wait(p, 4000)
    body = p.inner_text("body")
    t = grid().locator("table").inner_text() if grid().count() else ""
    res["f5_khong_mat"] = "HUAWEI TECH" in t and "Rubber belt" in t and "55 hạng mục" in body
    res["f5_bao_da_mo_lai"] = "Đã mở lại báo giá đang làm dở" in body
    p.screenshot(path=out + "bg_3_sau_f5.png")
    res["khong_loi"] = p.locator("[data-testid=stException]").count() == 0
    b.close()
print(res); assert all(res.values()), res; print("PASS")
