import os
"""Quản lý PO: tra PO → ✏️ Sửa PO khách → ✏️ Đổi số PO → Lưu. Ca A (python e2e_quan_ly_po.py): bảng PO + form phải ẨN.
Ca B (thêm đối số dirty): bảng đang sửa dở phải GIỮ, mang số mới + cảnh báo. Cần serve.py chạy ở cổng 8599."""
import sys, time
import sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from e2e_gfind import gfind
from playwright.sync_api import sync_playwright
dirty = len(sys.argv) > 1
OLD, NEW = ("AN-2", "AN-2-SUA") if dirty else ("AN-1", "AN-1-SUA")
out = os.environ.get("OUT", "/tmp/")
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")); p = b.new_page(viewport={"width": 1600, "height": 1000})
    p.goto("http://localhost:8599/?s=tok-audit_gd"); wait(p, 6000)
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
    gfind(p, OLD, wait)
    g0 = p.locator("[class*='st-key-po_register_table'] [data-testid=stDataFrame]").first; g0.scroll_into_view_if_needed(); bb0 = g0.bounding_box()   # 15/11: tick mới mở
    p.mouse.move(bb0["x"] + 18, bb0["y"] + 55); p.wait_for_timeout(300); p.mouse.click(bb0["x"] + 18, bb0["y"] + 55); wait(p)
    p.get_by_role("button", name="Sửa PO khách").first.click(); wait(p, 4000)
    assert p.get_by_role("button", name="XÁC NHẬN PO (Lưu tất cả)").count(), "chưa mở bảng PO"
    p.screenshot(path=out + f"1_mo_{OLD}.png", full_page=True)
    if dirty:   # sửa dở: gõ vào ô Item name dòng 1 của bảng PO (glide grid) - dùng phím
        g = p.locator("[data-testid=stDataFrame]").filter(visible=True).filter(has=p.locator("[role=columnheader]", has_text="Cảnh báo")).first   # 16/11: lưới bảng PO đang sửa (chữ ô là canvas)
        g.scroll_into_view_if_needed(); bb = g.bounding_box()
        p.wait_for_timeout(800); bb = g.bounding_box()   # ô Item name dòng 1: cột thứ 4, ngay dưới tiêu đề
        p.mouse.dblclick(bb["x"] + 270, bb["y"] + 100); p.wait_for_timeout(800); p.keyboard.press("Control+a"); p.keyboard.type("SUA DO"); p.keyboard.press("Enter"); p.mouse.click(5, 500); wait(p, 4000)
        p.screenshot(path=out + "1b_sua_do.png")
    p.get_by_role("button", name="🔢 Đổi số PO").first.click(); wait(p)   # 16/11 (#298): nút ngay hàng thao tác của PO đang chọn
    p.get_by_label("Số PO final").fill(NEW); p.get_by_label("Số PO final").press("Enter"); wait(p)
    p.get_by_label("Mật khẩu xác nhận").fill("pw123"); p.get_by_label("Mật khẩu xác nhận").press("Enter"); wait(p)
    p.get_by_text("Xác nhận đổi số PO khách và đồng bộ").click(); wait(p)
    p.get_by_role("button", name="Kiểm tra liên kết trước khi đổi").click(); wait(p)
    p.get_by_role("button", name="Lưu số PO final").click(); wait(p, 5000)
    p.screenshot(path=out + f"2_sau_doi_{OLD}.png", full_page=True)
    editor = p.get_by_role("button", name="XÁC NHẬN PO (Lưu tất cả)").count()
    form = p.get_by_label("Số PO final").count()
    exc = p.locator("[data-testid=stException]").count()
    txt = p.inner_text("body")
    r = dict(ca="B sửa dở" if dirty else "A chưa sửa", con_bang_PO=editor, con_form_doi_so=form, loi=exc,
             canh_bao_giu=("sửa dở chưa lưu" in txt), so_moi_tren_bang=(NEW in p.locator("input").evaluate_all("e=>e.map(x=>x.value).join(' ')")))
    print(r)
    ok = (not form and not exc) and ((editor and r["canh_bao_giu"] and r["so_moi_tren_bang"]) if dirty else not editor)
    print("KẾT QUẢ:", "PASS" if ok else "FAIL")
    b.close(); raise SystemExit(0 if ok else 1)
    b.close()
