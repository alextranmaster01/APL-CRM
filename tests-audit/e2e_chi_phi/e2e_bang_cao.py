"""Robot 15/11 (anh Alex): bảng không cắt chữ dòng cuối, ≤10 dòng thì cao đủ dòng, >10 dòng thì cuộn dọc; bảng khách/PO/item như nhau.
Server: MANY=12 TZ=ICT-7 streamlit run tests-audit/e2e_chi_phi/serve.py --server.port 8598 --server.headless true. OUT=<thư mục ảnh>."""
import os
from playwright.sync_api import sync_playwright
out, port = os.environ.get("OUT", "/tmp/"), os.environ.get("PORT", "8598"); bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info); (None if ok else bad.append(name))
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
JS = """g => { const s = g.querySelector('.dvn-scroller'), c = g.querySelector('[role=grid]');
  return {h: g.getBoundingClientRect().height, rows: +(c && c.getAttribute('aria-rowcount') || 0) - 1,
          sh: s ? s.scrollHeight : 0, ch: s ? s.clientHeight : 0, sw: s ? s.scrollWidth : 0, cw: s ? s.clientWidth : 0}; }"""
def grid_ok(name, g, rh=36):
    m = g.evaluate(JS); n = min(m["rows"], 10); hbar = 14 if m["sw"] > m["cw"] else 0
    need = (n + 1) * rh + hbar                 # tiêu đề + n dòng + thanh cuộn ngang (nếu có)
    check(f"{name}: cao đủ {n} dòng, không cắt dòng cuối", m["h"] >= need, m)
    check(f"{name}: không thừa khoảng trống (≤ 1 dòng)", m["h"] <= need + rh + 20, m)
    if m["rows"] > 10: check(f"{name}: >10 dòng có cuộn dọc", m["sh"] > m["ch"] + 5, m)
    return m
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"), ignore_default_args=["--hide-scrollbars"])
    p = b.new_page(viewport={"width": 1440, "height": 1000})
    p.goto(f"http://localhost:{port}/?s=tok-audit_gd"); wait(p, 8000)
    p.get_by_role("button", name="Chi phí").first.click(); wait(p, 5000)
    p.get_by_role("tab", name="Chi phí theo khách hàng").first.click(); wait(p, 1500)
    grids = lambda: p.locator("[data-testid=stDataFrame]:visible")
    m = grid_ok("Bảng khách (15 khách)", grids().nth(0))
    check("Bảng khách đủ 15 dòng dữ liệu", m["rows"] == 15, m)
    grids().nth(0).scroll_into_view_if_needed(); p.screenshot(path=out + "bang_khach_nhieu.png")
    def click_row(g, i):
        g.scroll_into_view_if_needed(); p.wait_for_timeout(300); bb = g.bounding_box(); x, y = bb["x"] + 18, bb["y"] + 36 + 36 * i + 18
        p.mouse.move(x, y); p.wait_for_timeout(800); p.mouse.click(x, y); wait(p, 2500)
    click_row(grids().nth(0), 0)   # AJAX lớn nhất
    p.locator("[data-testid=stExpander] summary").filter(has_text="Chi phí PO").filter(visible=True).first.click(); wait(p, 1500)
    check("Tick AJAX → bảng PO", grids().count() == 2, grids().count())
    grid_ok("Bảng PO AJAX", grids().nth(1))
    click_row(grids().nth(1), 1)   # VTN00001722: 6 item
    check("Tick PO → bảng item", grids().count() == 3, grids().count())
    m = grid_ok("Bảng item VTN00001722", grids().nth(2)); check("Item đủ 6 dòng", m["rows"] == 6, m)
    grids().nth(2).scroll_into_view_if_needed(); p.screenshot(path=out + "bang_po_item.png")
    click_row(grids().nth(0), 0)
    check("Bỏ tick khách → ẩn hết bảng con", grids().count() == 1, grids().count())
    check("Không lỗi trang", p.locator("[data-testid=stException]").count() == 0)
    b.close()
print("FAIL", len(bad), bad); raise SystemExit(1 if bad else 0)
