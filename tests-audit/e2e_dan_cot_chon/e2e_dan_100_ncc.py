"""17/11 anh Alex: Báo giá 100 item – ô Nhà cung cấp GIỮ ô chọn danh sách và làm được như Excel:
(1) bấm chọn / gõ lọc, (2) Ctrl+C 1 ô → Ctrl+V ô khác, Ctrl+V cả cột tên đúng danh sách, (3) kéo nút góc dưới phải ô để điền xuống,
(4) nút 📋 Dán cả cột: 100 tên copy từ Excel (hoa thường lệch, NCC mới) → tự khớp Master data, báo NCC mới 1 lần.
Cần serve.py ở cổng 8598. Chạy: python tests-audit/e2e_dan_cot_chon/e2e_dan_100_ncc.py"""
import os
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/")
HERE = os.path.dirname(os.path.abspath(__file__))
SUP_X = int(os.environ.get("SUP_X", 520))      # cột Nhà cung cấp (sau Specs) tính từ mép trái bảng
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
COL = (["huawei tech", " Shenzhen  abc ", "omron-vn", "hua", "NCC MOI VN"] * 20)
res = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    ctx = b.new_context(viewport={"width": 1600, "height": 1000}, permissions=["clipboard-read", "clipboard-write"]); p = ctx.new_page()
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p, 8000)
    p.get_by_role("button", name="Báo giá").first.click(); wait(p)
    p.get_by_text("Import Excel/CSV").click(); wait(p)
    p.locator("input[type=file]").first.set_input_files(HERE + "/rfq_100_dong.xlsx"); wait(p, 4000)
    p.get_by_role("button", name="Matching").first.click(); wait(p, 6000)
    grid = lambda: p.locator("[data-testid=stDataFrame]:visible").filter(has_text="English name for customs").first
    txt = lambda: grid().locator("table").inner_text()
    def box():
        g = grid(); g.scroll_into_view_if_needed(); p.wait_for_timeout(500); return g.bounding_box()
    def cell(row): bb = box(); return bb["x"] + SUP_X, bb["y"] + 50 + 36 * row
    res["du_100_dong"] = "100 hạng mục" in p.inner_text("body")
    # (1) ô chọn: bấm đúp, gõ "hua" → danh sách hiện HUAWEI TECH → Enter
    x, y = cell(0); p.mouse.dblclick(x, y); p.wait_for_timeout(800); p.keyboard.type("hua"); p.wait_for_timeout(800)
    res["o_chon_van_con"] = p.get_by_text("HUAWEI TECH").count() > 0
    p.screenshot(path=out + "ncc_1_o_chon.png")
    p.keyboard.press("Enter"); wait(p, 3000)
    res["chon_xong"] = "HUAWEI TECH" in txt()
    # (2) Ctrl+C ô dòng 1 → Ctrl+V ô dòng 3; Ctrl+V cột tên đúng danh sách vào dòng 4-5
    x, y = cell(0); p.mouse.click(x, y); p.wait_for_timeout(400); p.keyboard.press("Control+C"); p.wait_for_timeout(400)
    x, y = cell(2); p.mouse.click(x, y); p.wait_for_timeout(400); p.keyboard.press("Control+V"); wait(p, 4000)
    x, y = cell(3); p.mouse.click(x, y); p.wait_for_timeout(400)
    p.evaluate("t => navigator.clipboard.writeText(t)", "OMRON VN\nSHENZHEN ABC"); p.keyboard.press("Control+V"); wait(p, 4000)
    t = txt(); res["ctrl_c_v"] = t.count("HUAWEI TECH") >= 2 and "OMRON VN" in t and "SHENZHEN ABC" in t
    # (3) kéo nút góc dưới phải ô dòng 1 xuống dòng 10
    x, y = cell(0); p.mouse.click(x, y); p.wait_for_timeout(500)
    p.screenshot(path=out + "ncc_2_truoc_keo.png")
    bb = box(); fx, fy = bb["x"] + SUP_X + int(os.environ.get("FILL_DX", 28)), y + int(os.environ.get("FILL_DY", 17))   # nút vuông nhỏ ở góc dưới phải ô đang chọn
    p.mouse.move(fx, fy); p.mouse.down(); p.mouse.move(fx, fy + 120, steps=8); p.mouse.move(fx, fy + 9 * 36, steps=8); p.mouse.up(); wait(p, 4000)
    p.screenshot(path=out + "ncc_3_sau_keo.png")
    res["keo_goc_dien_xuong"] = txt().count("HUAWEI TECH") >= 9
    # (4) 📋 Dán cả cột: 100 tên từ Excel (lệch hoa thường, gõ tắt, NCC mới)
    p.get_by_role("button", name="📋 Dán cả cột").first.click(); p.wait_for_timeout(800)
    p.get_by_label("Dán cả cột (mỗi dòng 1 giá trị)").fill("\n".join(COL)); p.wait_for_timeout(300)
    p.get_by_role("button", name="Điền vào bảng").first.click(); wait(p, 5000)
    p.keyboard.press("Escape"); wait(p, 1000)
    t = txt(); body = p.inner_text("body"); p.screenshot(path=out + "ncc_4_dan_ca_cot.png")
    res["dan_ca_cot_tu_khop"] = all(x in t for x in ("HUAWEI TECH", "SHENZHEN ABC", "OMRON VN")) and "omron-vn" not in t
    res["ncc_moi_bao_1_dong"] = body.count("NCC mới (chưa có trong danh sách)") == 1 and "NCC MOI VN" in body
    g = grid(); bb = g.bounding_box(); p.mouse.move(bb["x"] + 300, bb["y"] + 200); p.mouse.wheel(0, 8000); p.wait_for_timeout(1200)
    t2 = txt(); p.screenshot(path=out + "ncc_5_cuoi_bang.png")
    res["dong_100_co_ncc"] = "P-100" in t2 and "NCC MOI VN" in t2
    res["khong_loi"] = p.locator("[data-testid=stException]").count() == 0
    b.close()
print(res); assert all(res.values()), res; print("PASS")
