"""16/11 anh Alex: Báo giá – ô NCC bấm chọn / gõ lọc; NCC mới cho dòng đã tick; English name for customs tự điền theo mã + gõ tay.
Cần serve.py ở cổng 8598. Chạy: python tests-audit/e2e_chon_ncc/e2e_chon_ncc.py"""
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
    p.get_by_text("Import Excel/CSV").click(); wait(p)
    p.locator("input[type=file]").first.set_input_files(os.path.dirname(os.path.abspath(__file__)) + "/rfq_mau.xlsx"); wait(p, 4000)
    p.get_by_role("button", name="Matching").first.click(); wait(p, 4000)
    if p.get_by_role("button", name="Áp giá đã chọn").count(): p.get_by_role("button", name="Áp giá đã chọn").first.click(); wait(p, 3000)   # khớp kho: áp giá như người dùng
    grid = lambda: p.locator("[data-testid=stDataFrame]:visible").filter(has_text="English name for customs").first
    txt = lambda: grid().locator("table").inner_text()
    res["ten_hq_tu_dien_theo_ma"] = "Proximity sensor" in txt()
    res["ten_vat_tu_dien_theo_ma"] = "Cảm biến tiệm cận" in txt()
    g = grid(); g.scroll_into_view_if_needed(); wait(p, 800); bb = g.bounding_box()
    # 1. Bấm ô NCC dòng 1, gõ "hua" -> hiện HUAWEI TECH -> Enter chọn
    p.mouse.dblclick(bb["x"] + 520, bb["y"] + 50); p.wait_for_timeout(800); p.keyboard.type("hua"); p.wait_for_timeout(800)
    res["go_hua_hien_ncc"] = p.get_by_text("HUAWEI TECH").count() > 0
    p.screenshot(path=out + "ncc_1_go_loc.png")
    p.keyboard.press("Enter"); wait(p, 3000)
    res["chon_ncc_luu_vao_bang"] = "HUAWEI TECH" in txt()
    # 2. Gõ tên HQ dòng 2 (cột English name for customs)
    g = grid(); bb = g.bounding_box()
    for _ in range(3):   # bảng có thể vẽ lại 1 lần sau khi chọn NCC -> gõ lại nếu chưa ăn
        g = grid(); bb = g.bounding_box()
        p.mouse.dblclick(bb["x"] + 680, bb["y"] + 86); p.wait_for_timeout(800); p.keyboard.type("Rubber belt"); p.keyboard.press("Enter"); wait(p, 3000)
        if "Rubber belt" in txt(): break
    res["go_ten_hq_dong_2"] = "Rubber belt" in txt()
    # 3. Tick dòng 2 -> ô 'NCC cho dòng đã chọn' gõ NCC mới
    g = grid(); bb = g.bounding_box()
    p.mouse.move(bb["x"] + 22, bb["y"] + 86); p.wait_for_timeout(300); p.mouse.click(bb["x"] + 22, bb["y"] + 86); wait(p)
    inp = p.locator("[data-testid=stSelectbox]").filter(has_text="NCC cho dòng đã chọn").locator("input").first
    inp.click(); p.keyboard.type("NCC MOI VN"); p.wait_for_timeout(800); p.screenshot(path=out + "ncc_2_ncc_moi.png"); p.keyboard.press("Enter"); wait(p, 3000)
    res["ncc_moi_cho_dong_tick"] = "NCC MOI VN" in txt()
    p.screenshot(path=out + "ncc_3_sau.png")
    # 4. Hóa đơn: xuất HĐ cuối tháng -> tick PO -> bảng hàng + Tên VAT tự lấy theo mã hàng
    p.get_by_role("button", name="Hóa đơn & Chứng").first.click(); wait(p)
    for lab in ("Thanh toán", "Công nợ"):
        if p.get_by_role("tab", name=lab).count(): p.get_by_role("tab", name=lab).first.click(); wait(p); break
    exp = p.get_by_text("Xuất hoá đơn cuối tháng").first
    if exp.count(): exp.click(); wait(p)
    p.get_by_placeholder("Nhập PO, item code").first.fill("AN-1"); p.keyboard.press("Enter"); wait(p, 3000)
    p.get_by_role("button", name="KH AN (1 đơn)").first.click(); wait(p, 3000)
    hd = p.get_by_text("Hàng xuất hoá đơn").first
    if hd.count(): hd.click(); wait(p, 1500)
    p.screenshot(path=out + "ncc_4_hoa_don_ten_vat.png", full_page=True)
    res["hoa_don_co_ten_vat"] = "đủ Tên VAT" in p.inner_text("body") and p.get_by_role("button", name="Xuất Excel hàng xuất HĐ").count() > 0
    res["khong_loi"] = p.locator("[data-testid=stException]").count() == 0
    b.close()
print(res); assert all(res.values()), res; print("PASS")
