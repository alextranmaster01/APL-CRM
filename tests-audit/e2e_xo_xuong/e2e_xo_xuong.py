"""Bố cục xổ xuống 15/11 như người dùng thật: Dự án, Giao nhận, Hóa đơn › Theo PO. Cần serve.py cổng 8596. OUT=<thư mục ảnh>."""
import os
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/"); bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info); (None if ok else bad.append(name))
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1100, "height": 1000})
    grids = lambda: p.locator("[data-testid=stDataFrame]:visible")
    txt = lambda: p.locator("section.main, [data-testid=stMain]").first.inner_text()
    def click_row(g, i, rh=36):
        g.scroll_into_view_if_needed(); p.wait_for_timeout(300); bb = g.bounding_box(); x, y = bb["x"] + 22, bb["y"] + 36 + rh * i + rh // 2
        p.mouse.move(x, y); p.wait_for_timeout(800); p.mouse.click(x, y); wait(p, 2500)
    def nav(n): p.get_by_role("button", name=n, exact=True).first.click(); wait(p, 3000)
    def search(ph, v):
        box = p.locator(f"input[placeholder*='{ph}']:visible").first; box.fill(v); box.press("Enter"); wait(p, 2500)
    p.goto("http://localhost:8596/?s=tok-audit_gd"); wait(p, 8000)
    # ---- Dự án ----
    nav("Dự án")
    check("Dự án: chưa tick → chưa mở chi tiết", "Tổng quan" not in txt() and grids().count() == 1)
    check("Dự án: không còn nút ➕ Dự án mới riêng", p.get_by_text("➕ Dự án mới").count() == 0)
    click_row(grids().nth(0), 0, 64)   # cột Ảnh -> dòng cao 64px
    t = txt(); check("Dự án: tick → mở dự án đó, 1 dòng", "Cải tạo máy CNC" in t and "Nhật ký" in t, "")
    check("Dự án: mục xổ xuống, chỉ Tổng quan mở sẵn", p.locator("[data-testid=stExpander] details[open]").count() == 1, p.locator("[data-testid=stExpander] details[open]").count())
    p.screenshot(path=out + "du_an_tick.png", full_page=True)
    click_row(grids().nth(0), 0, 64)
    check("Dự án: bỏ tick → ẩn hết", "Nhật ký" not in txt())
    search("tên dự án", "Robot hàn mới")
    check("Dự án: gõ tên chưa có → form tạo mới điền sẵn", p.locator("input[value='Robot hàn mới']").count() > 0)
    p.screenshot(path=out + "du_an_tao_moi.png", full_page=True)
    p.get_by_role("button", name="💾 Tạo dự án").click(); wait(p, 3000)
    t = txt(); check("Dự án: tạo xong tự mở dự án mới", "Robot hàn mới" in t and "Nhật ký" in t)
    # ---- Giao nhận ----
    nav("Sửa chữa & bảo hành")
    check("Giao nhận: chưa tick → không hiện form", p.get_by_role("button", name="💾 Lưu phiếu giao nhận").count() == 0)
    search("serial", "SN111")
    check("Giao nhận: gõ serial có → lọc 1 phiếu, chưa mở", grids().count() == 1 and p.get_by_role("button", name="💾 Lưu phiếu giao nhận").count() == 0)
    click_row(grids().nth(0), 0)
    check("Giao nhận: tick → mở form phiếu đó", p.get_by_role("button", name="💾 Lưu phiếu giao nhận").count() == 1 and p.locator("input[value='SN111']").count() > 0)
    search("serial", "SN999")
    check("Giao nhận: gõ serial chưa có → form phiếu mới điền sẵn serial", p.locator("input[value='SN999']").count() > 0 and "Chưa có phiếu cho" in txt())
    p.screenshot(path=out + "giao_nhan_moi.png", full_page=True)
    p.get_by_label("Name").fill("Biến tần")
    p.locator("[data-testid=stSelectbox]:visible").filter(has_text="Khách hàng").first.click(); p.wait_for_timeout(500)
    p.get_by_role("option").nth(1).click(); p.wait_for_timeout(500)
    p.get_by_role("button", name="💾 Lưu phiếu giao nhận").click(); wait(p, 3000)
    p.screenshot(path=out + "giao_nhan_sau_luu.png", full_page=True)
    check("Giao nhận: lưu xong → mở đúng phiếu vừa tạo, ô tìm xoá", p.locator("input[value='SN999']").count() > 0 and p.locator("input[placeholder*='serial']").first.input_value() == "",
          (p.locator("input[value='SN999']").count(), p.locator("input[placeholder*='serial']").first.input_value()))
    # ---- Hóa đơn › Theo PO ----
    nav("Hóa đơn & Chứng từ")
    p.get_by_role("tab", name="Theo PO").first.click(); wait(p, 2000)
    # 16/11: mặc định hiện ĐỦ (không cần tắt lọc); bật "Chỉ PO còn thiếu" → chỉ còn AN-1
    p.get_by_text("Chỉ PO còn thiếu").first.click(); wait(p, 2000)
    check("Hóa đơn: bật 'Chỉ PO còn thiếu' → chỉ AN-1", [r for r in grids().nth(0).locator("[role=row]").all_inner_texts() if "AN-" in r and "AN-9" in r] == [])
    p.get_by_text("Chỉ PO còn thiếu").first.click(); wait(p, 2000)
    rows = [r for r in grids().nth(0).locator("[role=row]").all_inner_texts() if "AN-" in r]
    check("Hóa đơn: PO thiếu (AN-1) lên trước PO đủ (AN-9)", len(rows) == 2 and "AN-1" in rows[0] and "AN-9" in rows[1], [r[:30] for r in rows])
    click_row(grids().nth(0), 0)
    check("Hóa đơn: tick PO thiếu → tự mở mục Chứng từ còn thiếu + form bổ sung", "Chứng từ còn thiếu · PO AN-1" in txt() and p.get_by_role("button", name="💾 Lưu vào hồ sơ PO này").count() == 1)
    p.screenshot(path=out + "hoa_don_tick.png", full_page=True)
    click_row(grids().nth(0), 0)
    check("Hóa đơn: bỏ tick → ẩn mục", "Chứng từ còn thiếu · PO" not in txt())
    b.close()
print("KẾT QUẢ:", "PASS hết" if not bad else f"FAIL {len(bad)}: {bad}")
