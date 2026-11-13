import os
"""Trả NCC: chọn đợt → nhập VND + ngày → Ghi nhận ĐÃ TRẢ → form phải ẩn, không trượt sang đợt khác. Cần serve.py chạy ở cổng 8599."""
import re
from playwright.sync_api import sync_playwright
out=os.environ.get("OUT", "/tmp/")
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")); p=b.new_page(viewport={"width":1600,"height":1000})
    p.goto("http://localhost:8599/?s=tok-audit_gd"); wait(p,6000)
    p.get_by_role("button", name="Hóa đơn & Chứng").first.click(); wait(p)
    p.get_by_role("tab", name="Trả NCC").first.click(); wait(p)
    g=p.locator("[data-testid=stDataFrame]").filter(has_text="NCC-AN-1").first
    if not g.count(): g=p.locator("[data-testid=stDataFrame]").last
    bb=g.bounding_box(); p.mouse.click(bb["x"]+18, bb["y"]+55); wait(p)   # tick dòng 1
    t=p.inner_text("body"); print("mở form:", "Đợt đang xử lý: NCC-AN-1" in t)
    p.get_by_label("① VND THỰC TRẢ *").fill("1000000")
    d=p.locator("input[aria-label=\"Select a date.\"]:visible").first; d.click(); d.fill("13/11/2026"); d.press("Enter"); p.wait_for_timeout(500)
    p.get_by_role("button", name="Ghi nhận ĐÃ TRẢ").click(); wait(p,4000)
    p.screenshot(path=out+"3_tra_ncc_sau.png")
    t=p.inner_text("body")
    print(dict(form_con="Đợt đang xử lý" in t, truot_sang_dot_khac=("Đợt đang xử lý: NCC-AN-2" in t), nhac_chon="Nhấn một dòng" in t, da_ghi="Đã ghi NCC-AN-1" in t))
    b.close()
