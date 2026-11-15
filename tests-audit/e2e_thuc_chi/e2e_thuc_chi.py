"""E2E "Thực chi & ghi nhận tháng" như người dùng thật (anh Alex 15/11): không trùng, không lệch thực tế.
Cần serve.py cổng 8596 (khởi động lại server trước mỗi lần chạy: dữ liệu RAM). OUT=<thư mục ảnh>."""
import os, re
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/"); bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info if not ok else ""); (None if ok else bad.append(name))
def wait(p, ms=1800):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=90000)
    except Exception: pass
    p.wait_for_timeout(ms)
def metric(p, label):
    return p.locator("[data-testid=stMetric]").filter(has_text=label).first.locator("[data-testid=stMetricValue]").inner_text()
def panel(p): return p.locator("[role=tabpanel]:visible").first
def text(p): return panel(p).inner_text()
def click_row(p, g, i=0):
    g.scroll_into_view_if_needed(); p.wait_for_timeout(300); bb = g.bounding_box(); x, y = bb["x"] + 22, bb["y"] + 36 + 36 * i + 18
    p.mouse.move(x, y); p.wait_for_timeout(700); p.mouse.click(x, y); wait(p, 2500)
def grid_with(p, s):
    gs = panel(p).locator("[data-testid=stDataFrame]")
    for i in range(gs.count()):
        if s in gs.nth(i).evaluate("g => g.textContent"): return gs.nth(i)
def issues_n(p):
    m = re.search(r"④ Việc cần xử lý \((\d+)\)", text(p)); return int(m.group(1)) if m else -1
def open_issues(p):
    s = panel(p).locator("[data-testid=stExpander] summary").filter(has_text="④ Việc cần xử lý").first
    if not s.evaluate("e => e.closest('details').open"): s.click(); wait(p, 1500)
def tick_issue(p, s):
    open_issues(p); g = grid_with(p, "LoạiKhách")
    rows = g.evaluate("g => [...g.querySelectorAll('[role=row]')].slice(1).map(r => r.textContent)")
    i = next(k for k, r in enumerate(rows) if s in r)
    click_row(p, g, i)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1440, "height": 1000})
    p.goto("http://localhost:8596/?s=tok-audit_gd"); wait(p, 8000)
    # 0) Việc của tôi có việc đối soát + chuông việc treo > 7 ngày; bấm việc -> Chi phí, thẻ Thực chi đứng đầu, đúng việc đã chọn sẵn
    def my_work_text():
        for s_ in p.locator("[data-testid=stExpander] summary").all():
            if s_.is_visible() and not s_.evaluate("e => e.closest('details').open"): s_.click(); wait(p, 800)
        return " ".join(g.evaluate("g => g.textContent") for g in p.locator("[data-testid=stDataFrame]").all()) + p.locator("body").inner_text()
    body = my_work_text()
    check("Việc của tôi có việc 'Tiền chi chưa gắn đơn' (Đối soát chi phí)", "Tiền chi chưa gắn đơn" in body, body[:500])
    p.locator("[data-testid=stPopover] button").filter(has_text="🔔").first.click(); wait(p, 800)
    check("Chuông báo việc đối soát treo quá 7 ngày", p.get_by_text("việc đối soát chi phí treo quá 7 ngày").count() > 0)
    p.keyboard.press("Escape"); wait(p, 600)
    p.get_by_role("button", name="Chi phí").first.click(); wait(p, 5000)
    p.get_by_role("tab", name="💸 Thực chi & ghi nhận tháng").first.click(); wait(p, 3000)
    t = text(p)
    total = metric(p, "① Thực chi tháng")
    check("Thực chi T11 = Σ bảng gốc (NCC 627,300,000 + tờ khai 111,500,000 + sổ 3,850,000)", total == "742,650,000", total)
    check("Kiểm tổng lệch 0 đ", "lệch 0 đ" in t and "✓ Kiểm tổng" in t)
    check("Chưa gắn đơn = 22,500,000 (Autonics) + 1,500,000 (tờ khai TK-LA)", metric(p, "④ Chưa gắn đơn") == "24,000,000", metric(p, "④ Chưa gắn đơn"))
    # chi phí thực PO = 800tr dự kiến + 4.8tr NCC chênh + 250k taxi = 805,050,000; khách trả 800tr -> 8/10 item
    check("Ghi nhận vào lãi = 8/10 item × 80,505,000 + chi phí chung 3,000,000", metric(p, "② Chi phí ghi nhận vào lãi") == "647,040,000", metric(p, "② Chi phí ghi nhận vào lãi"))
    check("Chờ ghi nhận = 2 item chưa trả = 161,010,000", metric(p, "③ Chờ ghi nhận") == "161,010,000", metric(p, "③ Chờ ghi nhận"))
    p.screenshot(path=out + "1_tong_quan.png", full_page=True)
    g = grid_with(p, "FULL-10"); click_row(p, g, 0)
    it = grid_with(p, "Xi lanh 1")
    txt = it.evaluate("g => g.textContent") if it else ""
    check("Tick PO → bảng item: 8 'Đã trả đủ', 2 'Chưa trả'", txt.count("Đã trả đủ") == 8 and txt.count("Chưa trả") == 2, txt[:300])
    check("Tick PO → bảng dự kiến ↔ thực tế theo khoản", grid_with(p, "Tiền mua NCC") is not None)
    p.screenshot(path=out + "2_po_item.png", full_page=True)
    p.get_by_role("button", name="✖ Bỏ chọn (Esc)").first.click(); wait(p)
    n0 = issues_n(p)
    check("4 việc: Autonics, TK-LA, ăn trưa chờ đối soát, lệch NCC 4.8tr", n0 == 4, n0)
    check("Chưa xử lý hết thì nút Chốt tháng bị khoá", p.get_by_role("button", name=re.compile("Chốt ghi nhận")).first.is_disabled())
    # (a) Gắn khoản trả NCC mồ côi vào PO
    tick_issue(p, "Autonics")
    p.screenshot(path=out + "3_gan_don.png", full_page=True)
    sb = panel(p).locator("[data-testid=stSelectbox]").filter(has_text="Gắn vào PO khách").first
    sb.click(); p.wait_for_timeout(500); p.get_by_role("option", name="FULL-10 · KH FULL").first.click(); wait(p, 1200)
    p.get_by_role("button", name="🔗 Gắn").first.click(); wait(p, 3500)
    check("Gắn xong → việc tự mất (còn 3)", issues_n(p) == 3, issues_n(p))
    check("Gắn xong → Chưa gắn đơn còn 1,500,000", metric(p, "④ Chưa gắn đơn") == "1,500,000", metric(p, "④ Chưa gắn đơn"))
    check("Tổng thực chi không đổi sau khi gắn (không trùng)", metric(p, "① Thực chi tháng") == total)
    # (a) Gắn tờ khai không PO vào PO NCC
    tick_issue(p, "Tờ khai · Thuế NK")
    ms = panel(p).locator("[data-testid=stMultiSelect]").filter(has_text="Gắn tờ khai vào PO NCC").first
    ms.click(); p.wait_for_timeout(500); p.get_by_role("option", name="NCC-MIS-1").first.click(); wait(p, 1200); p.keyboard.press("Escape")
    p.get_by_role("button", name="🔗 Gắn").first.click(); wait(p, 3500)
    open_issues(p)
    check("Gắn tờ khai → Chưa gắn đơn = 0; thuế PO thành 51.5tr > dự kiến 50tr → tự sinh việc lệch Thuế NK (còn 3)",
          issues_n(p) == 3 and metric(p, "④ Chưa gắn đơn") == "0" and "Thuế NK" in grid_with(p, "LoạiKhách").evaluate("g => g.textContent"), (issues_n(p), metric(p, "④ Chưa gắn đơn")))
    check("Kiểm tổng vẫn lệch 0 đ", "lệch 0 đ" in text(p))
    # hạch toán khoản chờ đối soát
    tick_issue(p, "Ăn uống")
    p.screenshot(path=out + "3b_hach_toan.png", full_page=True)
    p.get_by_role("button", name="💾 Lưu hạch toán").first.click(); wait(p, 3500)
    p.screenshot(path=out + "3c_sau_hach_toan.png", full_page=True)
    check("Hạch toán xong → còn 2 việc", issues_n(p) == 2, (issues_n(p), text(p)[:600]))
    # (c) chấp nhận chênh lệch
    tick_issue(p, "Tiền mua NCC")
    check("Việc lệch hiện dự kiến/thực tế/chênh 4,800,000", "4,800,000" in text(p))
    p.screenshot(path=out + "4_lech.png", full_page=True)
    sb = panel(p).locator("[data-testid=stSelectbox]").filter(has_text="Lý do chênh").first
    sb.click(); p.wait_for_timeout(500); p.get_by_role("option", name="Chênh tỷ giá").first.click(); wait(p, 1000)
    p.get_by_role("button", name="✔ Chấp nhận chênh lệch").first.click(); wait(p, 3500)
    check("Chấp nhận → còn 1 việc", issues_n(p) == 1, issues_n(p))
    tick_issue(p, "Thuế NK")
    p.get_by_role("button", name="✔ Chấp nhận chênh lệch").first.click(); wait(p, 3500)
    check("Chấp nhận lệch thuế (lý do mặc định Phí ngân hàng) → hết việc", issues_n(p) == 0, issues_n(p))
    check("Bước tiếp chuyển sang Chốt tháng", "bấm 🔒 Chốt ghi nhận tháng" in text(p))
    rec_before = metric(p, "② Chi phí ghi nhận vào lãi")
    p.get_by_role("button", name=re.compile("Chốt ghi nhận Tháng 11")).first.click(); wait(p, 3500)
    t = text(p)
    check("Chốt xong → 8 dòng item 'Đã ghi nhận', tháng hiện đã chốt", "đã chốt: 8 dòng item" in t and "Tháng 11 đã chốt" in t, t[:400])
    check("Số ghi nhận giữ nguyên sau chốt", metric(p, "② Chi phí ghi nhận vào lãi") == rec_before, (rec_before, metric(p, "② Chi phí ghi nhận vào lãi")))
    p.screenshot(path=out + "5_da_chot.png", full_page=True)
    # Việc của tôi hết việc đối soát
    p.get_by_role("button", name="Việc của tôi").first.click(); wait(p, 4000)
    body = my_work_text()
    check("Xử lý xong → Việc của tôi không còn việc đối soát", "Tiền chi chưa gắn đơn" not in body and "Lệch dự kiến" not in body)
    b.close()
print("ALL PASS" if not bad else f"FAIL {len(bad)}: {bad}")
