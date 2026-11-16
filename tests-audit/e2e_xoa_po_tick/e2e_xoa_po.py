"""E2E "Xoá PO bằng tick": chưa chọn PO -> không có nút xoá; chọn PO -> 🗑 Xoá PO -> sai mk chưa xoá -> đúng mk xoá cả PO NCC con
-> Lưu trữ khôi phục -> Tracking chọn PO cũng có 🗑 Xoá PO. Cần serve.py ở cổng 8598."""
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
def search(p, kw, tick=True):
    gfind(p, kw, wait)
    if tick and kw: tick_row(p, "po_register_table")   # 15/11 #257: tìm ra chỉ lọc, tick dòng mới mở PO
def tick_row(p, key):
    g = p.locator(f"[class*='st-key-{key}'] [data-testid=stDataFrame]").first
    if not g.count(): return
    g.scroll_into_view_if_needed(); p.wait_for_timeout(300); bb = g.bounding_box()
    p.mouse.click(bb["x"] + 160, bb["y"] + 36 + 17); wait(p)
def xoa_btn(p): return p.get_by_role("button", name="🗑 Xoá PO")
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")); p = b.new_page(viewport={"width": 1500, "height": 1000})
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p, 6000)
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
    res["khong_con_khung_xoa_cung"] = p.get_by_text("Xoá PO khách / PO NCC và toàn bộ").count() == 0
    res["chua_chon_khong_co_nut"] = xoa_btn(p).count() == 0
    search(p, "AN-1")
    res["chon_PO_hien_nut"] = xoa_btn(p).count() == 1
    xoa_btn(p).first.click(); wait(p, 800); p.screenshot(path=out + "xoa0_popover.png")
    pwbox = p.locator("input[type=password]:visible").last
    pwbox.fill("sai"); pwbox.press("Enter"); wait(p, 800)
    p.get_by_role("button", name="🗑 Xoá", exact=True).last.click(); wait(p)
    res["sai_mk_chua_xoa"] = p.get_by_text("Sai mật khẩu – chưa xoá.").count() > 0
    p.screenshot(path=out + "xoa1_sai_mk.png")
    pwbox = p.locator("input[type=password]:visible").last; pwbox.fill("pw123"); pwbox.press("Enter"); wait(p, 800)
    p.get_by_role("button", name="🗑 Xoá", exact=True).last.click(); wait(p, 3000)
    res["bao_da_xoa"] = p.get_by_text("Đã xoá PO AN-1").count() > 0
    p.screenshot(path=out + "xoa2_da_xoa.png", full_page=True)
    search(p, "AN-1"); res["AN-1_het_trong_ds"] = xoa_btn(p).count() == 0 and p.get_by_text("1 PO · Tổng").count() > 0
    search(p, "NCC-AN-1"); res["PO_NCC_con_cung_het"] = p.get_by_text("Không có PO phù hợp").count() > 0
    search(p, "AN-2"); res["AN-2_van_con"] = xoa_btn(p).count() == 1
    search(p, "")
    p.get_by_text("🗑 Đã xoá", exact=True).first.click(); wait(p)
    # 16/11: Đã xoá = 1 bảng, KHÔNG ô tìm riêng; tick PO mới hiện mật khẩu + ↩ Khôi phục
    res["da_xoa_khong_o_tim_rieng"] = p.get_by_text("Tìm khách hàng quản lý PO").count() == 0 and p.get_by_text("Tìm PO đã lưu trữ").count() == 0 and p.get_by_text("Tìm PO để sửa").count() == 0
    res["chua_tick_chua_hien_khoi_phuc"] = p.get_by_role("button", name="↩ Khôi phục PO").count() == 0
    p.screenshot(path=out + "da_xoa_1_bang.png", full_page=True)
    tick_row(p, "po_del_table")
    res["tick_hien_khoi_phuc"] = p.get_by_role("button", name="↩ Khôi phục PO").count() == 1
    p.locator("input[type=password]:visible").last.fill("pw123"); p.locator("input[type=password]:visible").last.press("Enter"); wait(p, 800)
    p.screenshot(path=out + "da_xoa_2_tick.png", full_page=True)
    p.get_by_role("button", name="↩ Khôi phục PO").click(); wait(p, 3000)
    res["sau_khoi_phuc_het_trong_da_xoa"] = p.get_by_text("Chưa có PO nào bị xoá").count() > 0
    p.get_by_text("PO khách", exact=True).first.click(); wait(p)
    search(p, "AN-1"); res["khoi_phuc_AN-1_ve"] = xoa_btn(p).count() == 1
    p.get_by_role("button", name="Tracking").first.click(); wait(p, 3000)
    res["tracking_chua_chon_khong_nut"] = xoa_btn(p).count() == 0
    p.screenshot(path=out + "xoa3_tracking.png", full_page=True)
    res["loi"] = p.locator("[data-testid=stException]").count()
    print(res); b.close()
