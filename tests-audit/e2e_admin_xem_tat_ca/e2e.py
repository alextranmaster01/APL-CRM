"""E2E "Giám đốc xem dữ liệu mọi user" (16/11): PO david lưu 'chỉ doanh số' + báo giá martin hiện cho alex (Giám đốc) ở Quản lý PO /
Lịch sử báo giá kèm cột Người lưu; 'Khách của tôi' mặc định TẮT với Giám đốc, BẬT với Sales. Cần serve.py ở cổng 8597."""
import os, sys, json; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from e2e_gfind import gfind
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/"); res = {}
def wait(p, ms=1500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
def nav(p, name): p.get_by_role("button", name=name).first.click(); wait(p)
def grid_text(p): return " ".join(p.locator("[data-testid=stDataFrame]").all_inner_texts())
def toggle_on(p, label):
    t = p.get_by_label(label, exact=False)
    return None if not t.count() else t.first.is_checked()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    for u in ("alex", "martin"):
        p = b.new_page(viewport={"width": 1500, "height": 1000}); p.goto(f"http://localhost:8597/?s=tok-{u}"); wait(p, 6000)
        nav(p, "Quản lý PO")
        if u == "alex":
            res["alex_QLPO_thay_PO_david"] = p.get_by_text("2026100127/MRO/HE", exact=False).count() > 0
            res["alex_QLPO_cot_nguoi_luu"] = p.locator("[data-testid=stDataFrame]").get_by_text("Người lưu").count() > 0 or "Người lưu" in grid_text(p)
            p.screenshot(path=out + "admin_1_quan_ly_po.png")
            gfind(p, "david", wait); res["alex_tim_theo_nguoi_luu_david"] = p.get_by_text("2026100127/MRO/HE", exact=False).count() > 0 and p.get_by_text("AJ-ALEX-1").count() == 0
            g = p.locator("[data-testid=stDataFrame]").first; g.scroll_into_view_if_needed(); bb = g.bounding_box()
            p.mouse.move(bb["x"] + 18, bb["y"] + 55); p.wait_for_timeout(300); p.mouse.click(bb["x"] + 18, bb["y"] + 55); wait(p, 2500)
            res["alex_mo_PO_david_co_nut_sua"] = p.get_by_role("button", name="Sửa", exact=False).count() > 0 or p.get_by_text("Sửa PO", exact=False).count() > 0
            p.screenshot(path=out + "admin_1b_mo_po_david.png", full_page=True)
            gfind(p, "", wait)
            nav(p, "Báo giá"); p.get_by_role("button", name="🗂 Lịch sử báo giá").first.click(); wait(p)
            res["alex_LSBG_thay_BG_martin"] = p.get_by_text("BG-MARTIN-HANSOL-01").count() > 0
            p.screenshot(path=out + "admin_2_lich_su_bao_gia.png", full_page=True)
        nav(p, "Tracking")
        dn = p.get_by_text("Danh sách PO đến hạn", exact=False)
        if dn.count(): dn.first.click(); wait(p)
        res[f"{u}_tracking_khach_cua_toi_bat"] = toggle_on(p, "Khách của tôi")
        p.screenshot(path=out + f"admin_3_tracking_{u}.png", full_page=True)
        p.close()
    b.close()
print(json.dumps(res, ensure_ascii=False, indent=1))
