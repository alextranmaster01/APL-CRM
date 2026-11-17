"""E2E 17/11 nút 🗑 Reset data dùng chung (cuối menu trái): chọn tab + mật khẩu; Reset all = mật khẩu tối thượng (secrets reset_all_password).
Cần serve tests-audit/e2e_xoa_po_tick/serve.py cổng 8598 + .streamlit/secrets.toml có reset_all_password="TOI-THUONG-123"."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/"); res = {}
def wait(p, ms=1500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
def open_reset(p):
    if p.locator("[data-testid=stPopoverBody]").count() and p.locator("[data-testid=stPopoverBody]").first.is_visible(): return
    p.locator("[data-testid=stSidebar]").get_by_role("button", name="🗑 Reset data").click(); wait(p, 800)
def pw_fill(p, v):
    box = p.locator("[data-testid=stPopoverBody] input[type=password]").first; box.fill(v); box.press("Enter"); wait(p, 600)
def body(p): return p.locator("[data-testid=stPopoverBody]")
def check(p): body(p).get_by_role("button", name="Kiểm tra dữ liệu liên quan").click(); wait(p)
def tick(p): body(p).get_by_text("Tôi hiểu sẽ xoá").click(); wait(p, 500)
def go(p): body(p).get_by_role("button", name="🗑 Xoá toàn bộ phạm vi trên và lưu backup").click(); wait(p, 2500)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")); p = b.new_page(viewport={"width": 1280, "height": 900})
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p, 6000)
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
    res["1_nut_chung_o_menu_trai"] = p.locator("[data-testid=stSidebar]").get_by_role("button", name="🗑 Reset data").count() == 1
    p.get_by_role("button", name="Kho hàng").first.click(); wait(p)
    res["co_o_tab_khac"] = p.locator("[data-testid=stSidebar]").get_by_role("button", name="🗑 Reset data").count() == 1
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
    open_reset(p); p.screenshot(path=out + "reset_1_mo.png")
    res["mac_dinh_chon_tab_dang_mo"] = body(p).get_by_text("Quản lý PO").count() > 0
    check(p); tick(p); pw_fill(p, "sai"); go(p)
    res["sai_mk_chua_xoa"] = body(p).get_by_text("Chưa xoá dữ liệu").count() > 0
    p.screenshot(path=out + "reset_2_sai_mk.png")
    pw_fill(p, "pw123"); go(p)
    res["xoa_tab_PO_ok"] = p.get_by_text("Đã lưu bản chụp và xoá đầy đủ").count() > 0
    p.screenshot(path=out + "reset_3_da_xoa_tab.png")
    # Khôi phục
    open_reset(p); body(p).get_by_text("↩ Khôi phục từ backup").click(); wait(p, 800)
    body(p).locator("input[type=password]").last.fill("pw123"); body(p).locator("input[type=password]").last.press("Enter"); wait(p, 500)
    body(p).get_by_role("button", name="↩ Khôi phục toàn bộ bản chụp").click(); wait(p, 2500)
    res["khoi_phuc_ok"] = p.get_by_text("Đã khôi phục toàn bộ bản chụp").count() > 0
    # Reset all
    open_reset(p); body(p).get_by_text("Reset all", exact=True).click(); wait(p)
    res["reset_all_giu_master_mac_dinh"] = body(p).get_by_text("Master data", exact=False).count() >= 1 and "Master data" not in (body(p).get_by_text("Xoá sạch:").inner_text())
    check(p); tick(p); p.screenshot(path=out + "reset_4_all.png")
    res["o_mk_toi_thuong"] = body(p).get_by_text("Mật khẩu tối thượng").count() > 0
    pw_fill(p, "pw123"); go(p)
    res["mk_thuong_khong_reset_all"] = body(p).get_by_text("Chưa xoá dữ liệu").count() > 0
    pw_fill(p, "TOI-THUONG-123"); go(p)
    res["reset_all_ok"] = p.get_by_text("Đã lưu bản chụp và xoá đầy đủ").count() > 0
    p.screenshot(path=out + "reset_5_da_reset_all.png")
    res["loi"] = p.locator("[data-testid=stException]").count()
    b.close()
print(json.dumps(res, ensure_ascii=False, indent=1))
