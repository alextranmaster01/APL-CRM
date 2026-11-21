"""E2E như người dùng thật (anh Alex 21/11): trả NCC ngay ở tab Chi phí = ghi sổ Trả NCC gốc, không nhập lần 2.
PO 2 NCC: trả xong 1 nhà (bill riêng), nhà còn lại vẫn nợ; PO 1 NCC: 1 lần upload. % đã trả lên Chi phí, Trả NCC, Việc của tôi, Dashboard.
Cần serve.py cổng 8599 (khởi động lại trước mỗi lần chạy). OUT=<thư mục ảnh>."""
import os, re
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/"); bad = []
BILL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bill.png")
if not os.path.exists(BILL):
    import base64; open(BILL, "wb").write(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="))
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, "" if ok else info); (None if ok else bad.append(name))
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=90000)
    except Exception: pass
    p.wait_for_timeout(ms)
def tab(p, name): p.get_by_role("tab", name=name).first.click(); wait(p, 1500)
def expand(p, name): p.locator("[data-testid=stExpander] summary").filter(has_text=name).filter(visible=True).first.click(); wait(p, 1500)
grids = lambda p: p.locator("[data-testid=stDataFrame]:visible")
def grid_with(p, s):
    gs = grids(p)
    for i in range(gs.count()):
        if s in gs.nth(i).evaluate("g => g.textContent"): return gs.nth(i)
def rows(g): return g.evaluate("g => [...g.querySelectorAll('[role=row]')].slice(1).map(r => r.textContent)")
def click_row(p, g, i=0):
    g.scroll_into_view_if_needed(); p.wait_for_timeout(300); bb = g.bounding_box(); x, y = bb["x"] + 22, bb["y"] + 36 + 36 * i + 18
    p.mouse.move(x, y); p.wait_for_timeout(800); p.mouse.click(x, y); wait(p, 2500)
def tick(p, grid_text, row_text):
    g = grid_with(p, grid_text); r = rows(g); click_row(p, g, next(k for k, t in enumerate(r) if row_text in t))
def body(p): return p.locator("body").inner_text()
def pay(p, sup, files=True):
    f = p.locator("[data-testid=stForm]:visible").filter(has_text=f"Ghi đã trả {sup}").first
    if files: f.locator("input[type=file]").set_input_files(BILL)
    f.get_by_label("Số UNC").fill(f"UNC-{sup}"); p.wait_for_timeout(300)
    f.get_by_role("button", name=f"💾 Ghi đã trả {sup}").click(); wait(p, 3500)
def open_po(p, cus, po):
    p.get_by_role("button", name="Chi phí").first.click(); wait(p, 5000)
    tab(p, "Chi phí theo khách hàng")
    tick(p, "KH HAI", cus); expand(p, "Chi phí PO"); tick(p, "P-", po)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1440, "height": 1000})
    p.goto("http://localhost:8599/?s=tok-audit_gd"); wait(p, 8000)
    # 1) PO 2 NCC
    open_po(p, "KH HAI", "P-2NCC")
    t = body(p)
    check("PO 2 NCC: mục 🏦 Trả NCC hiện 0/2 NCC · 0%", "0/2 NCC đã trả xong" in t and "0%" in t, t[-1500:])
    g = grid_with(p, "N-SMC-1"); r = rows(g)
    check("Bảng tách đúng 2 NCC (SMC, Misumi), chưa mở form khi chưa tick", len(r) == 2 and "Misumi" in " ".join(r) and p.get_by_text("Ghi đã trả").count() == 0, r)
    p.screenshot(path=out + "1_po_2_ncc.png", full_page=True)
    tick(p, "N-SMC-1", "Misumi")
    check("Tick Misumi → form trả riêng Misumi, upload bill riêng", p.get_by_role("button", name="💾 Ghi đã trả Misumi").count() == 1)
    pay(p, "Misumi")
    t = body(p)
    check("Ghi Misumi → báo đã cập nhật Trả NCC/Dashboard/Việc của tôi", "Đã ghi trả Misumi" in t, t[:800])
    p.screenshot(path=out + "2_tra_xong_misumi.png", full_page=True)
    # mở lại PO -> % đọc lại từ sổ
    p.goto("http://localhost:8599/?s=tok-audit_gd"); wait(p, 6000)
    open_po(p, "KH HAI", "P-2NCC")
    t = body(p)
    check("Sau trả Misumi: 1/2 NCC · 33.3% (60/180 triệu), SMC vẫn còn 2 đợt", "1/2 NCC đã trả xong" in t and "33.3%" in t and "Còn 2 đợt" in " ".join(rows(grid_with(p, "N-SMC-1"))), t[-1500:])
    tick(p, "N-SMC-1", "SMC")
    pay(p, "SMC", files=False)
    p.goto("http://localhost:8599/?s=tok-audit_gd"); wait(p, 6000)
    open_po(p, "KH HAI", "P-2NCC")
    t = body(p)
    check("Trả xong SMC: 2/2 NCC · 100%", "2/2 NCC đã trả xong" in t and "100%" in t, t[-1500:])
    # 2) PO 1 NCC, chưa có lịch: form mở luôn, 1 lần
    p.goto("http://localhost:8599/?s=tok-audit_gd"); wait(p, 6000)
    p.get_by_role("button", name="Chi phí").first.click(); wait(p, 5000); tab(p, "Chi phí theo khách hàng")
    tick(p, "KH HAI", "KH MOT"); expand(p, "Chi phí PO"); tick(p, "P-", "P-1NCC")
    check("PO 1 NCC: form trả Autonics mở luôn, không cần tick NCC", p.get_by_role("button", name="💾 Ghi đã trả Autonics").count() == 1)
    p.screenshot(path=out + "3_po_1_ncc.png", full_page=True)
    pay(p, "Autonics")
    t = body(p)
    check("PO 1 NCC chưa có lịch: tự tạo lịch theo điều khoản rồi ghi đã trả", "Đã ghi trả Autonics" in t, t[:800])
    # 3) Một dữ liệu gốc: Trả NCC thấy đã trả, không còn đợt chờ
    p.get_by_role("button", name="Hóa đơn & Chứng từ").first.click(); wait(p, 5000)
    for n in ("🏦 Trả NCC", "Trả NCC"):
        if p.get_by_role("tab", name=n).count(): tab(p, n); break
    t = body(p)
    check("Hóa đơn & Chứng từ › Trả NCC: không còn đợt chờ trả, 4 đợt Đã trả (không nhập lại)", "Không còn đợt chờ trả" in t and "Đã trả (4 đợt)" in t, t[:1500])
    p.screenshot(path=out + "4_tra_ncc_tab.png", full_page=True)
    p.get_by_role("button", name="Dashboard").first.click(); wait(p, 6000)
    p.get_by_text("🧭 Điều hành & phân tích").first.click(); wait(p, 5000)
    t = body(p); i = t.find("Phải trả NCC"); seg = t[i:i + 60]
    print("   Dashboard:", seg.replace("\n", " | "))
    check("Dashboard Điều hành: Phải trả NCC = 0 sau khi trả ở Chi phí (đọc cùng sổ)", i >= 0 and re.search(r"Phải trả NCC\s*\n\s*0(?![\d,.])", seg) is not None, seg or t[:600])
    p.screenshot(path=out + "5_dashboard.png", full_page=True)
    p.get_by_role("button", name="Việc của tôi").first.click(); wait(p, 6000)
    t = body(p) + " ".join(g.evaluate("g => g.textContent") for g in p.locator("[data-testid=stDataFrame]").all())
    check("Việc của tôi không còn việc Trả NCC của 3 PO NCC", not any(x in t for x in ("N-SMC-1", "N-MIS-1", "N-AUT-1")), t[:800])
    print("ALL PASS" if not bad else f"FAIL {len(bad)}: {bad}")
