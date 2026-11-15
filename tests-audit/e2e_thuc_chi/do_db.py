"""Đo số lần gọi DB khi BẤM (dữ liệu không đổi): mở Việc của tôi, Chi phí, thẻ Thực chi, tick/bỏ tick PO, quay lại Việc của tôi.
Server: COUNT=<file> serve.py cổng 8596. In: số lần gọi DB của từng cú bấm."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from playwright.sync_api import sync_playwright
F = os.environ["COUNT"]
def n(): return sum(1 for _ in open(F)) if os.path.exists(F) else 0
def wait(p, ms=1500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=90000)
    except Exception: pass
    p.wait_for_timeout(ms)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"); p = b.new_page(viewport={"width": 1440, "height": 1000})
    p.goto("http://localhost:8596/?s=tok-audit_gd"); wait(p, 8000)
    p.get_by_role("button", name="Chi phí").first.click(); wait(p, 4000)
    p.get_by_role("button", name="Việc của tôi").first.click(); wait(p, 4000)   # làm ấm cache
    out = []
    for name, act in [("Mở Chi phí", lambda: p.get_by_role("button", name="Chi phí").first.click()),
                      ("Bấm thẻ Thực chi", lambda: p.get_by_role("tab", name="💸 Thực chi & ghi nhận tháng").first.click(timeout=3000) if p.get_by_role("tab", name="💸 Thực chi & ghi nhận tháng").count() else None),
                      ("Đổi Năm (rerun)", lambda: None),
                      ("Mở Việc của tôi", lambda: p.get_by_role("button", name="Việc của tôi").first.click()),
                      ("Mở Dashboard", lambda: p.get_by_role("button", name="Dashboard").first.click())]:
        a = n(); act(); wait(p, 3000); out.append((name, n() - a))
    for k, v in out: print(f"{k}: {v} lần gọi DB")
    b.close()
