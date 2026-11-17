"""17/11 anh Alex: Báo giá 100 item – copy cả cột NCC từ Excel, Ctrl+V 1 lần vào cột Nhà cung cấp → tự khớp tên Master data, NCC mới báo 1 dòng.
Cần serve.py ở cổng 8598. Chạy: python tests-audit/e2e_dan_cot_chon/e2e_dan_100_ncc.py"""
import os
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/")
HERE = os.path.dirname(os.path.abspath(__file__))
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
# cột NCC copy từ Excel: chữ thường, thừa khoảng trắng, gõ tắt, NCC mới
COL = (["huawei tech", " Shenzhen  abc ", "omron-vn", "hua", "NCC MOI VN"] * 20)
res = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    ctx = b.new_context(viewport={"width": 1600, "height": 1000}, permissions=["clipboard-read", "clipboard-write"])
    p = ctx.new_page()
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p, 8000)
    p.get_by_role("button", name="Báo giá").first.click(); wait(p)
    p.get_by_text("Import Excel/CSV").click(); wait(p)
    p.locator("input[type=file]").first.set_input_files(HERE + "/rfq_100_dong.xlsx"); wait(p, 4000)
    p.get_by_role("button", name="Matching").first.click(); wait(p, 6000)
    grid = lambda: p.locator("[data-testid=stDataFrame]:visible").filter(has_text="English name for customs").first
    txt = lambda: grid().locator("table").inner_text()
    res["du_100_dong"] = "100 hạng mục" in p.inner_text("body")
    g = grid(); g.scroll_into_view_if_needed(); wait(p, 800); bb = g.bounding_box()
    p.screenshot(path=out + "dan_0_truoc.png")
    # bấm 1 lần ô NCC dòng 1 → Ctrl+V cả cột 100 dòng
    p.mouse.click(bb["x"] + int(os.environ.get("SUP_X", 520)), bb["y"] + 50); p.wait_for_timeout(600)
    p.evaluate("t => navigator.clipboard.writeText(t)", "\n".join(COL))
    p.keyboard.press("Control+V"); wait(p, 6000)
    t = txt(); body = p.inner_text("body")
    p.screenshot(path=out + "dan_1_sau_ctrl_v.png")
    res["tu_khop_ten_master"] = all(x in t for x in ("HUAWEI TECH", "SHENZHEN ABC", "OMRON VN"))
    res["khong_con_chu_thuong"] = "huawei tech" not in t and "omron-vn" not in t
    res["ncc_moi_bao_1_dong"] = body.count("NCC mới (chưa có trong danh sách)") == 1 and "NCC MOI VN" in body
    res["van_du_100_dong"] = "100 hạng mục" in body
    # cuộn xuống cuối bảng: dòng 100 cũng đã có NCC
    g = grid(); bb = g.bounding_box(); p.mouse.move(bb["x"] + 300, bb["y"] + 200); p.mouse.wheel(0, 8000); p.wait_for_timeout(1200)
    t2 = txt(); p.screenshot(path=out + "dan_2_cuoi_bang.png")
    res["dong_cuoi_co_ncc"] = "P-100" in t2 and "NCC MOI VN" in t2 and "HUAWEI TECH" in t2
    res["khong_loi"] = p.locator("[data-testid=stException]").count() == 0
    b.close()
print(res); assert all(res.values()), res; print("PASS")
