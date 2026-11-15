"""E2E 2: Sales chọn PO -> KHÔNG có nút xoá; GĐ ở PO NCC chọn NCC-AN-1 -> 🗑 Xoá PO -> chỉ mất PO NCC, PO khách AN-1 còn;
Tracking chọn PO AN-2 -> có 🗑 Xoá PO. Server mới (serve.py cổng 8598)."""
import os
import sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from e2e_gfind import gfind
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/"); res = {}
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
def search(p, kw):
    gfind(p, kw, wait)
def xoa_btn(p): return p.get_by_role("button", name="🗑 Xoá PO")
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1500, "height": 1000})
    p.goto("http://localhost:8598/?s=tok-audit_sales"); wait(p, 6000)
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p); search(p, "AN-1")
    res["sales_khong_co_nut"] = xoa_btn(p).count() == 0 and p.get_by_text("PO AN-1 · KH AN").count() > 0
    p = b.new_page(viewport={"width": 1500, "height": 1000})
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p, 6000)
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
    p.get_by_text("PO NCC", exact=True).first.click(); wait(p); search(p, "NCC-AN-1")
    res["ncc_chon_hien_nut"] = xoa_btn(p).count() == 1
    xoa_btn(p).first.click(); wait(p, 800)
    res["nhan_PO_NCC"] = p.get_by_text("Xoá PO NCC NCC-AN-1?").count() > 0
    pwbox = p.get_by_label("Mật khẩu của bạn").last; pwbox.fill("pw123"); pwbox.press("Enter"); wait(p, 800)
    p.get_by_role("button", name="🗑 Xoá", exact=True).last.click(); wait(p, 3000)
    res["bao_da_xoa_ncc"] = p.get_by_text("Đã xoá PO NCC NCC-AN-1").count() > 0
    p.get_by_text("PO khách", exact=True).first.click(); wait(p); search(p, "AN-1")
    res["PO_khach_AN-1_con"] = p.get_by_text("PO AN-1 · KH AN").count() > 0
    res["ncc_het_khoi_PO_khach"] = p.get_by_text("PO NCC liên kết").count() == 0
    p.get_by_role("button", name="Tracking").first.click(); wait(p, 3000)
    p.get_by_text("THEO DÕI (ACTIVE)").first.click(); wait(p)
    res["tracking_chua_chon_khong_nut"] = xoa_btn(p).count() == 0
    g = p.locator("[data-testid=stDataFrame]").first; bb = g.bounding_box()
    p.mouse.click(bb["x"] + 100, bb["y"] + 65); wait(p, 3000)
    res["tracking_chon_hien_nut"] = xoa_btn(p).count() == 1
    p.screenshot(path=out + "ncc_tracking.png", full_page=True)
    res["loi"] = p.locator("[data-testid=stException]").count()
    print(res); b.close()
