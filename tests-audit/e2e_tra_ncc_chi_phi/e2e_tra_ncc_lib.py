"""Helper chung e2e Trả NCC (Chi phí)."""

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
def done(): print("FAIL:", bad) if bad else print("ALL PASS")
