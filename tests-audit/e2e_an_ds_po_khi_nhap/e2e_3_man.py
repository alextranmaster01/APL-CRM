"""Playwright 3 màn Quản lý PO (giao diện tối thật): 1) danh sách  2) vừa upload PO mới  3) xem / sửa 1 PO cũ.
Chế độ làm việc phải KHÔNG còn bảng danh sách PO + thanh lọc. Cần serve.py ở cổng 8598. OUT=<thư mục ảnh>."""
import os, io, json
import pandas as pd
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/"); os.makedirs(out, exist_ok=True)
xl = out + "PO-NEW-1.xlsx"
pd.DataFrame([[1, "NZ-20", "Nozzle 2.0/4.5", "2.0/4.5", 4, 300000], [2, "NZ-25", "Nozzle 2.5/5.0", "2.5/5.0", 2, 320000]],
             columns=["No", "Item code", "Item name", "Specs", "Q'ty", "Unit price"]).to_excel(xl, index=False)
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=90000)
    except Exception: pass
    p.wait_for_timeout(ms)
LIST = "[class*='st-key-po_register_table'] [data-testid=stDataFrame]"
def state(p):
    return {"bang_ds_po": p.locator(LIST).count(), "nut_loc": p.get_by_role("button", name="⏷ Lọc").count(),
            "nut_quay_lai": p.get_by_role("button", name="← Quay lại danh sách PO").count()}
res = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")); p = b.new_page(viewport={"width": 1280, "height": 900}, color_scheme="dark")
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p, 6000)
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
    s = state(p); res["1_danh_sach"] = s; ok1 = s["bang_ds_po"] == 1 and s["nut_loc"] >= 1 and s["nut_quay_lai"] == 0
    p.screenshot(path=out + "1_danh_sach_po.png", full_page=True)
    # 2) ＋ Nhập PO mới → Tải file PO → upload → Tải PO
    p.get_by_role("button", name="＋ Nhập PO mới").click(); wait(p)
    p.locator("[data-testid=stPopover] button", has_text="Thông tin PO").first.click(); p.wait_for_timeout(600)
    p.get_by_label("Số PO").fill("PO-NEW-1"); p.keyboard.press("Enter"); wait(p, 1200)
    p.get_by_label("Khách Hàng").first.click(); p.wait_for_timeout(500); p.get_by_role("option", name="NOZCO").first.click(); wait(p, 1200)
    p.keyboard.press("Escape"); p.wait_for_timeout(400)
    p.locator("[data-testid=stPopover] button", has_text="Tải file PO").first.click(); p.wait_for_timeout(600)
    p.locator("input[type=file]").first.set_input_files(xl); wait(p, 1500)
    p.get_by_role("button", name="🚀 Tải PO & Load Lịch Sử").click(); wait(p, 4000)
    p.keyboard.press("Escape"); wait(p, 800)
    s = state(p); s["co_dong_nozzle"] = p.locator("[data-testid=stDataFrame], [data-testid=stDataEditor]").count() > 0 and "Nozzle" in (p.content() or "") or p.get_by_text("Đã load PO").count() > 0
    res["2_vua_upload"] = s; ok2 = s["bang_ds_po"] == 0 and s["nut_loc"] == 0 and s["nut_quay_lai"] == 1
    p.screenshot(path=out + "2_vua_upload_po_moi.png", full_page=True)
    # quay lại → danh sách hiện lại, bản nháp huỷ
    p.get_by_role("button", name="← Quay lại danh sách PO").click(); wait(p)
    s = state(p); res["2b_quay_lai"] = s; ok2b = s["bang_ds_po"] == 1 and s["nut_quay_lai"] == 0 and p.get_by_role("button", name="＋ Nhập PO mới").count() == 1
    # 3) tick 1 PO cũ → xem
    g = p.locator(LIST).first; g.scroll_into_view_if_needed(); bb = g.bounding_box()
    p.mouse.move(bb["x"] + 18, bb["y"] + 55); p.wait_for_timeout(300); p.mouse.click(bb["x"] + 18, bb["y"] + 55); wait(p, 3000)
    s = state(p); s["nut_sua"] = p.get_by_role("button", name="Sửa PO khách").count()
    res["3_xem_po_cu"] = s; ok3 = s["bang_ds_po"] == 0 and s["nut_loc"] == 0 and s["nut_quay_lai"] == 1 and s["nut_sua"] == 1
    p.mouse.move(5, 5); p.wait_for_timeout(400)
    p.screenshot(path=out + "3_xem_po_cu.png", full_page=True)
    p.get_by_role("button", name="Sửa PO khách").first.click(); wait(p, 4000)
    s = state(p); s["nut_luu"] = p.get_by_role("button", name="XÁC NHẬN PO", exact=False).count()
    res["3b_sua_po_cu"] = s; ok3b = s["bang_ds_po"] == 0 and s["nut_loc"] == 0 and s["nut_quay_lai"] == 1
    p.screenshot(path=out + "3b_sua_po_cu.png", full_page=True)
    p.get_by_role("button", name="← Quay lại danh sách PO").click(); wait(p)
    s = state(p); res["4_quay_lai_tu_sua"] = s; ok4 = s["bang_ds_po"] == 1 and s["nut_quay_lai"] == 0
    errs = p.locator("[data-testid=stException]").count(); b.close()
res["ok"] = {"1": ok1, "2": ok2, "2b": ok2b, "3": ok3, "3b": ok3b, "4": ok4, "khong_loi": errs == 0}
print(json.dumps(res, ensure_ascii=False, indent=1)); print("PASS" if all(res["ok"].values()) else "FAIL")
