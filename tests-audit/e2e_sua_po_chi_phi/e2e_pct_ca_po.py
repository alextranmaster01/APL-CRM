"""Quản lý PO › ✏️ Sửa PO khách AN-1 → thẻ CHI PHÍ › 8 khoản → ô End user (%) đang 5 → nhập 10 → tổng End user nhảy 90,000 → 180,000
(AP 900,000 × 10% × 2 dòng, đúng công thức Báo giá), Buyer giữ 160,000. Cần serve.py cổng 8598. OUT=<thư mục ảnh>."""
import os
import sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from e2e_gfind import gfind
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/")
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
def card(p):   # chữ trong thẻ CHI PHÍ (tổng từng khoản)
    return p.locator("[data-testid=stExpander]:visible").filter(has_text="khoản chi phí").last.inner_text()
def open_card(p):
    if not p.locator("input[aria-label='End user (%)']").last.is_visible(): p.locator("summary:visible", has_text="khoản chi phí").last.click(); wait(p, 1500)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1600, "height": 1000})
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p, 6000)
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
    gfind(p, "AN-1", wait)
    g0 = p.locator("[data-testid=stDataFrame]:visible").filter(has_text="AN-1").first; bb0 = g0.bounding_box()   # quy tắc 15/11: tick PO mới hiện nút Sửa
    p.mouse.move(bb0["x"] + 18, bb0["y"] + 55); p.wait_for_timeout(300); p.mouse.click(bb0["x"] + 18, bb0["y"] + 55); wait(p)
    p.get_by_role("button", name="Sửa PO khách").first.click(); wait(p, 5000)
    open_card(p)
    before = card(p); p.get_by_text("khoản chi phí").first.scroll_into_view_if_needed(); p.screenshot(path=out + "p1_truoc.png")
    inp = p.locator("input[aria-label='End user (%)']").last; start = inp.input_value()
    inp.fill("10"); inp.press("Enter"); wait(p, 4000)
    open_card(p)
    after = card(p); p.get_by_text("khoản chi phí").first.scroll_into_view_if_needed(); p.screenshot(path=out + "p2_sau.png")
    res = dict(o_end_user_ban_dau=start, end_truoc="90,000" in before, end_sau="180,000" in after, buyer_giu="160,000" in after,
               o_sau=p.locator("input[aria-label='End user (%)']").last.input_value(), loi=p.locator("[data-testid=stException]").count())
    # 💾 Lưu chi phí rồi mở lại PO: số mới phải nằm trong dữ liệu gốc (crm_shared_history.full_data = nguồn Chi phí/Dashboard)
    p.get_by_role("button", name="Lưu chi phí").first.click()
    try: p.locator("[data-testid=stToast]").filter(has_text="Đã cập nhật chi phí").first.wait_for(timeout=20000); msg = 1   # 15/11: báo đã lưu = toast tự tắt
    except Exception: msg = 0
    wait(p, 3000)
    p.screenshot(path=out + "p3_luu.png", full_page=True)
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p, 6000)   # phiên mới: đọc lại từ DB
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
    gfind(p, "AN-1", wait)
    g0 = p.locator("[data-testid=stDataFrame]:visible").filter(has_text="AN-1").first; bb0 = g0.bounding_box()   # quy tắc 15/11: tick PO mới hiện nút Sửa
    p.mouse.move(bb0["x"] + 18, bb0["y"] + 55); p.wait_for_timeout(300); p.mouse.click(bb0["x"] + 18, bb0["y"] + 55); wait(p)
    p.get_by_role("button", name="Sửa PO khách").first.click(); wait(p, 5000)
    open_card(p); reopened = card(p); p.screenshot(path=out + "p4_mo_lai.png")
    res.update(bao_luu=msg, mo_lai_end="180,000" in reopened, mo_lai_o=p.locator("input[aria-label='End user (%)']").last.input_value(),
               loi2=p.locator("[data-testid=stException]").count())
    print(res); b.close()
    assert res["end_truoc"] and res["end_sau"] and res["buyer_giu"] and res["mo_lai_end"] and res["mo_lai_o"] == "10" and res["bao_luu"] \
        and not res["loi"] and not res["loi2"], (res, before, after, reopened)
