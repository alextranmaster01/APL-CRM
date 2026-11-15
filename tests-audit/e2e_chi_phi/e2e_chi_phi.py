"""Tab Chi phí như người dùng thật (anh Alex 14/11): 1) nhập tay từng khách/từng khoản + nhập Excel báo lỗi từng dòng, lưu xong số liệu
Net Profit đổi đúng; 2) chi tiết từng khách ẩn/hiện; 3) số tiền có dấu phân cách + đọc tỉ/triệu/nghìn.
Cần serve.py cổng 8597. OUT=<thư mục ảnh>."""
import os, io, re
import pandas as pd
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/"); res, bad = {}, []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info); (None if ok else bad.append(name))
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
def metric(p, label):
    return p.locator("[data-testid=stMetric]").filter(has_text=label).first.locator("[data-testid=stMetricValue]").inner_text()
def pick(p, label, option):
    p.locator(f"[data-testid=stSelectbox]:visible").filter(has_text=label).first.click(); p.wait_for_timeout(500)
    p.get_by_role("option", name=option, exact=True).first.click(); wait(p, 1500)
def tab(p, name): p.get_by_role("tab", name=name).first.click(); wait(p, 1500)
def L(p, label): return p.get_by_label(label, exact=True).filter(visible=True).first   # nhãn trùng ở ô nhập nhanh (ẩn) -> chỉ lấy ô đang hiện
def SEL(p, label): return p.locator("[data-testid=stSelectbox]").filter(visible=True).filter(has_text=label).first
def expand(p, name): p.locator("[data-testid=stExpander] summary").filter(has_text=name).filter(visible=True).first.click(); wait(p, 1500)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1440, "height": 1000})
    p.goto("http://localhost:8597/?s=tok-audit_gd"); wait(p, 8000)
    p.get_by_role("button", name="Chi phí").first.click(); wait(p, 5000)
    net0 = metric(p, "Net Profit"); check("Net ban đầu = Σ lãi 5 PO thật − taxi 250k", net0 == "46,030,320 VND", net0)
    check("Metric có đọc tỉ/triệu/nghìn", "46 triệu 30 nghìn" in p.locator("[data-testid=stMetric]").filter(has_text="Net Profit").inner_text())
    # 2) bảng chi phí theo khách: ẩn/hiện; bấm khách -> PO của khách; bấm PO -> item (không liệt kê dài)
    tab(p, "Chi phí theo khách hàng")
    panel = p.locator("[role=tabpanel]:visible").first
    grids = lambda: p.locator("[data-testid=stDataFrame]:visible")
    check("Bảng theo khách hiện sẵn, chỉ 1 bảng", grids().count() == 1, grids().count())
    def click_row(g, i):
        g.scroll_into_view_if_needed(); p.wait_for_timeout(300); bb = g.bounding_box(); x, y = bb["x"] + 22, bb["y"] + 36 + 36 * i + 18
        p.mouse.move(x, y); p.wait_for_timeout(800); p.mouse.click(x, y); wait(p, 2500)
    p.screenshot(path=out + "2a_bang_khach.png")
    click_row(grids().nth(0), 0)   # AJAX (trị giá lớn nhất)
    nrow = lambda g: int(g.locator("[role=grid]").first.get_attribute("aria-rowcount") or 0) - 1
    check("Tick AJAX → bảng khách chỉ còn đúng 1 dòng AJAX (khách khác ẩn)", nrow(grids().nth(0)) == 1 and "AJAX" in grids().nth(0).evaluate("g => g.textContent"), nrow(grids().nth(0)))
    check("Bấm khách → 2 mục xổ xuống thu gọn, chưa mở bảng PO", grids().count() == 1 and panel.get_by_text("AJAX · 2 PO").count() > 0, grids().count())
    expand(p, "Chi phí PO")
    check("Mở mục Chi phí PO → hiện bảng PO của khách", grids().count() == 2, grids().count())
    click_row(grids().nth(1), 0)   # VTN00001854 (mới nhất)
    check("Bấm PO → hiện item", grids().count() == 3 and panel.get_by_text("PO VTN00001854").count() > 0, grids().count())
    item = grids().nth(2).evaluate("g => g.textContent")
    check("Item có cột chi phí phát sinh phân bổ + lãi sau chi phí (taxi 250k → lãi 39,062,000)",
          "Chi phát sinh (phân bổ)" in item and "250000" in item and "39062000" in item, item)
    p.screenshot(path=out + "2b_khach_po_item.png")
    click_row(grids().nth(0), 0)   # bỏ tick khách
    check("Bỏ tick khách → ẩn cả bảng PO + item", grids().count() == 1, grids().count())
    check("Bỏ tick → bảng khách hiện lại đủ 3 khách", nrow(grids().nth(0)) == 3, nrow(grids().nth(0)))
    click_row(grids().nth(0), 0)   # tick lại
    if grids().count() == 1: expand(p, "Chi phí PO")
    check("Tick lại → chỉ bảng PO (item cũ không tự hiện)", grids().count() == 2, grids().count())
    click_row(grids().nth(1), 0); click_row(grids().nth(1), 0)
    check("Bỏ tick PO → ẩn item", grids().count() == 2, grids().count())
    panel.get_by_text("Hiện bảng chi phí theo khách hàng").click(); wait(p)
    check("Tắt toggle → ẩn bảng", grids().count() == 0, grids().count())
    panel.get_by_text("Hiện bảng chi phí theo khách hàng").click(); wait(p)
    check("Bật lại → bảng hiện", grids().count() >= 1)
    # 1a) nhập tay: lỗi rõ ràng khi thiếu nội dung
    tab(p, "Nhập chi phí")
    p.get_by_role("button", name="Lưu khoản chi").filter(visible=True).first.click(); wait(p)
    check("Thiếu khách → báo lỗi rõ, không lưu", p.get_by_text("Chọn khách hàng").filter(visible=True).count() > 0)
    pick(p, "Khách hàng", "AJAX"); pick(p, "PO khách", "VTN00001854"); pick(p, "Khoản chi", "Taxi")
    L(p, "Nội dung").fill("Taxi giao hàng e2e"); L(p, "Nội dung").press("Enter"); wait(p, 1000)
    price = L(p, "Đơn giá (VND)"); price.fill("1250000"); price.press("Enter"); wait(p, 1500)
    check("Ô tiền hiện dấu phân cách + chữ", p.get_by_text("= 1,250,000 VND · 1 triệu 250 nghìn").count() > 0)
    p.screenshot(path=out + "1_nhap_tay.png")
    p.get_by_role("button", name="Lưu khoản chi").filter(visible=True).first.click(); wait(p, 4000)
    check("Lưu xong báo rõ", p.get_by_text("Đã lưu: AJAX · PO VTN00001854 · Taxi · Taxi giao hàng e2e · 1,250,000 VND").count() > 0)
    net1 = metric(p, "Net Profit"); check("Net giảm đúng 1,250,000 (Chi bổ sung)", net1 == "44,780,320 VND", net1)
    check("Form trống lại để nhập khoản tiếp", L(p, "Nội dung").input_value() == "")
    # 1b) Excel: tên khách viết thường, tiền 1.200.000, ngày dd/mm/yyyy, dòng trống, khách sai -> báo đúng dòng
    df = pd.DataFrame([{"Ngày chi": "13/11/2026", "Tên khách hàng": "lotes", "Phân loại": "ăn uống", "Chi tiết": "Tiếp khách", "Số tiền": "1.200.000"},
                       {}, {"Tên khách hàng": "KHÁCH LẠ", "Phân loại": "Taxi", "Chi tiết": "x", "Số tiền": 100000}])
    buf = io.BytesIO(); df.to_excel(buf, index=False); path = out + "chi_phi_test.xlsx"; open(path, "wb").write(buf.getvalue())
    p.get_by_text("Nhập Excel", exact=True).click(); wait(p)
    with p.expect_download() as d: p.get_by_role("button", name="Tải mẫu Excel").click()
    tpl = pd.ExcelFile(d.value.path()); check("File mẫu có sheet Danh mục + PO theo khách", tpl.sheet_names == ["Chi phí", "Danh mục", "PO theo khách"], tpl.sheet_names)
    p.locator("[data-testid=stFileUploader]:visible input[type=file]").first.set_input_files(path); wait(p, 4000)
    check("Excel: báo đúng dòng 3 khách lạ", p.get_by_text("1 dòng chưa đúng").count() > 0)
    btn = p.get_by_role("button", name=re.compile(r"Lưu 1 khoản · 1,200,000 VND"))
    check("Excel: nút Lưu ghi rõ số khoản + tổng tiền", btn.count() == 1)
    p.screenshot(path=out + "3_excel.png")
    btn.click(); wait(p, 4000)
    net2 = metric(p, "Net Profit"); check("Excel lưu → Net giảm 1,200,000", net2 == "43,580,320 VND", net2)
    tab(p, "Sổ chi phí phát sinh")
    led = p.locator("[role=tabpanel]:visible").first.locator("[data-testid=stDataFrame]").first
    bb = led.bounding_box(); p.mouse.move(bb["x"] + 18, bb["y"] + 53); p.wait_for_timeout(800); p.mouse.click(bb["x"] + 18, bb["y"] + 53); wait(p, 2500)   # LOTES (tổng lớn nhất 1,800,000)
    check("Sổ: bấm khách → từng khoản (LOTES 2 khoản 1,800,000)", p.get_by_text("LOTES · 2 khoản · 1,800,000 VND").count() > 0)
    # 3) Chi phí 3 loại nhập ngay trong mục xổ xuống (15/11): PO mới, riêng khách, chung công ty -> Net giảm đúng, khớp bảng tháng
    TXT = lambda g: g.evaluate("g => g.textContent")
    def save_inline(detail, amount, cat="Khác"):
        SEL(p, "Khoản chi").click(); p.wait_for_timeout(400); p.get_by_role("option", name=cat, exact=True).first.click(); wait(p, 1000)
        L(p, "Nội dung").fill(detail); L(p, "Nội dung").press("Enter"); wait(p, 800)
        L(p, "Đơn giá (VND)").fill(str(amount)); L(p, "Đơn giá (VND)").press("Enter"); wait(p, 1000)
        p.get_by_role("button", name="Lưu khoản chi").filter(visible=True).first.click(); wait(p, 4000)
    tab(p, "Chi phí theo khách hàng")
    click_row(grids().nth(0), 0); expand(p, "Chi phí PO")
    L(p, "Tìm số PO").fill("1722"); L(p, "Tìm số PO").press("Enter"); wait(p, 2000)
    check("Tìm PO '1722' → chỉ 1 PO, chưa tự mở item", grids().count() == 2 and "VTN00001722" in TXT(grids().nth(1)) and "VTN00001854" not in TXT(grids().nth(1)), grids().count())
    L(p, "Tìm số PO").fill(""); L(p, "Tìm số PO").press("Enter"); wait(p, 1500)
    SEL(p, "PO khách").click(); p.keyboard.type("PO-MOI-E2E"); p.wait_for_timeout(600); p.keyboard.press("Enter"); wait(p, 1500)
    save_inline("Phí làm hàng PO mới", 500000)
    p.screenshot(path=out + "dbg_po_moi.png", full_page=True)
    check("Ô nhập nhanh PO mới → lưu, báo rõ", p.get_by_text("Đã lưu: AJAX · PO PO-MOI-E2E · Khác · Phí làm hàng PO mới · 500,000 VND").count() > 0)
    net3 = metric(p, "Net Profit"); check("PO mới −500,000 → Net giảm đúng", net3 == "43,080,320 VND", net3)
    if grids().count() == 1: expand(p, "Chi phí PO")
    po_txt = " | ".join(TXT(grids().nth(i)) for i in range(grids().count()))
    check("Bảng PO có dòng PO mới (chưa có trong hệ thống)", grids().count() == 2 and "PO-MOI-E2E" in TXT(grids().nth(1)), TXT(grids().nth(1))[:300])
    expand(p, "Chi phí PO")   # thu gọn để chỉ còn 1 ô nhập đang hiện
    expand(p, "Chi phí khách hàng")
    save_inline("Quà tặng khách AJAX", 300000, "Quà tặng")
    net4 = metric(p, "Net Profit"); check("Chi phí riêng khách −300,000 → Net giảm đúng", net4 == "42,780,320 VND", net4)
    cus = TXT(grids().nth(0)); check("Bảng khách: cột Chi phí riêng khách = 300,000", "Chi phí riêng khách" in cus and "300000" in cus, cus[:160])
    p.screenshot(path=out + "5_chi_phi_khach.png")
    nbtn = p.get_by_role("button", name="✖ Bỏ chọn (Esc)").filter(visible=True).count()
    check("Đang chọn khách → có nút Bỏ chọn (Esc)", nbtn >= 1, nbtn)
    p.mouse.click(1300, 120); p.keyboard.press("Escape"); wait(p, 2500)   # Esc = bỏ chọn (nút Bỏ chọn trong cùng)
    for _ in range(3):   # Esc lần lượt từ bảng trong cùng ra ngoài
        if not p.get_by_role("button", name="✖ Bỏ chọn (Esc)").filter(visible=True).count(): break
        p.keyboard.press("Escape"); wait(p, 2500)
    check("Esc → hiện lại cả bảng, ẩn mục Chi phí PO / khách hàng", p.locator("[data-testid=stExpander] summary").filter(has_text="Chi phí PO").filter(visible=True).count() == 0)
    expand(p, "Chi phí chung công ty")
    save_inline("Thuê văn phòng tháng 11", 1000000)
    net5 = metric(p, "Net Profit"); check("Chi phí chung −1,000,000 → Net giảm đúng", net5 == "41,780,320 VND", net5)
    if p.locator("[data-testid=stExpander] summary").filter(has_text="Chi phí chung công ty").locator("..").get_attribute("open") is None: expand(p, "Chi phí chung công ty")
    month = " | ".join(TXT(grids().nth(i)) for i in range(grids().count())); check("Bảng tháng: dòng TỔNG Net = Net Profit trên đầu tab", "TỔNG" in month and "41780320" in month, month[-160:])
    p.screenshot(path=out + "6_chi_phi_chung.png")
    check("Không lỗi trang", p.locator("[data-testid=stException]").count() == 0)
    p.screenshot(path=out + "4_sau_luu.png")
    b.close()
print("FAIL", len(bad), bad); raise SystemExit(1 if bad else 0)
