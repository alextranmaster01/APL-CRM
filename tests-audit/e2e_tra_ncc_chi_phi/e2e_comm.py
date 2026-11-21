"""E2E Comm (anh Alex 21/11): mặc định số báo giá; Chi phí → tìm PO → sửa Comm → Lưu → Net Profit dùng số mới, sửa lần 2 không cộng dồn.
Cần serve.py cổng 8599 (khởi động lại trước mỗi lần chạy). OUT=<thư mục ảnh>."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/"); bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, "" if ok else info); (None if ok else bad.append(name))
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=90000)
    except Exception: pass
    p.wait_for_timeout(ms)
def metric(p, label):
    return p.locator("[data-testid=stMetric]").filter(has_text=label).first.locator("[data-testid=stMetricValue]").inner_text()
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
def num(s): return int(re.sub(r"[^\d-]", "", s.split("VND")[0]))
def open_po(p):
    p.goto("http://localhost:8599/?s=tok-audit_gd"); wait(p, 6000)
    p.get_by_role("button", name="Chi phí").first.click(); wait(p, 5000)
    p.get_by_role("tab", name="Chi phí theo khách hàng").first.click(); wait(p, 1500)
    tick(p, "KH HAI", "KH HAI")
    p.locator("[data-testid=stExpander] summary").filter(has_text="Chi phí PO").filter(visible=True).first.click(); wait(p, 1500)
    p.get_by_label("Tìm số PO").filter(visible=True).first.fill("2NCC"); p.keyboard.press("Enter"); wait(p, 2000)
    tick(p, "P-", "P-2NCC")
def set_comm(p, v):
    box = p.get_by_label("💼 Comm PO P-2NCC (VND)").first
    box.fill(str(v)); box.press("Enter"); wait(p, 800)
    p.get_by_role("button", name="💾 Lưu Comm").first.click(); wait(p, 3500)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1440, "height": 1000})
    open_po(p)
    net0 = num(metric(p, "Net Profit"))
    t = p.locator("body").inner_text()
    check("Tìm PO → tick → ô Comm có sẵn số báo giá 21,000,000 (3 item × (4tr+3tr))", "Báo giá: 21,000,000 VND" in t and "số báo giá" in t, t[-800:])
    p.screenshot(path=out + "c1_comm_bao_gia.png", full_page=True)
    set_comm(p, 15000000)
    t = p.locator("body").inner_text()
    check("Lưu Comm 15tr → báo đã lưu", "Đã lưu Comm PO P-2NCC" in t, t[:600])
    net1 = num(metric(p, "Net Profit"))
    check("Net Profit tăng đúng 6tr (21tr báo giá → 15tr thực tế), không trừ 2 lần", net1 - net0 == 6000000, f"{net0} -> {net1}")
    open_po(p)
    t = p.locator("body").inner_text()
    check("Mở lại PO: ô Comm đang dùng 15,000,000 (thực tế đã sửa)", "đang dùng: 15,000,000 VND" in t and "thực tế đã sửa" in t, t[-800:])
    set_comm(p, 25000000)
    net2 = num(metric(p, "Net Profit"))
    check("Sửa lần 2 = 25tr: Net = ban đầu − 4tr (không cộng dồn 15tr cũ)", net0 - net2 == 4000000, f"{net0} -> {net2}")
    p.screenshot(path=out + "c2_comm_sua.png", full_page=True)
    p.get_by_role("button", name="Dashboard").first.click(); wait(p, 6000)
    t = p.locator("body").inner_text()
    check("Dashboard không báo lỗi đối chiếu chi phí", "chưa đối chiếu được chi phí" not in t, t[:400])
    print("ALL PASS" if not bad else f"FAIL {len(bad)}: {bad}")
