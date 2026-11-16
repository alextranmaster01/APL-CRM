"""16/11 anh Alex: import danh sách NCC vào Master data. Cần serve.py ở cổng 8597 (APP=bản cần thử). Chạy: python tests-audit/e2e_import_ncc/e2e_import_ncc.py"""
import os, subprocess, sys
from playwright.sync_api import sync_playwright
here = os.path.dirname(os.path.abspath(__file__)); out = os.environ.get("OUT", "/tmp/")
f = out + "ncc_wps.xlsx"; subprocess.run([sys.executable, here + "/mk_file.py", f], check=True)
fa = out + "SUPPLIER_LIST.xlsx"; subprocess.run([sys.executable, here + "/mk_alex_form.py", fa], check=True)
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
res = {}
def open_import(p):
    imp = p.locator("button:visible", has_text="Import danh sách nhà cung cấp")
    if not imp.count(): p.locator("button:visible", has_text="⋯ Công cụ").first.click(); wait(p, 1000)
    imp.first.click(); wait(p)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME") or None); p = b.new_page(viewport={"width": 1600, "height": 1000})
    p.goto("http://localhost:8597/?s=tok-audit_gd"); wait(p, 8000)
    p.get_by_role("button", name="Master data").first.click(); wait(p)
    p.get_by_role("tab", name="NHÀ CUNG CẤP").first.click(); wait(p)
    open_import(p)
    p.locator(".st-key-card_panel_supp input[type=file]").first.set_input_files(f); wait(p, 4000)
    body = p.inner_text("body"); p.screenshot(path=out + "ncc_import_1_xem_truoc.png", full_page=True)
    res["xem_truoc_ghep_cot"] = "'Điện thoại' → Điện thoại" in body and "'Tên công ty (tiếng Anh)' → Tên tiếng Anh" in body
    res["xem_truoc_19_moi_1_cap_nhat"] = "thêm mới 19" in body and "cập nhật 1" in body
    p.locator("button:visible", has_text="Import (19 mới, 1 cập nhật)").first.click(); wait(p, 4000)
    body = p.inner_text("body"); p.screenshot(path=out + "ncc_import_2_sau.png", full_page=True)
    res["sau_import_20_ncc"] = "20 nhà cung cấp" in body
    open_import(p)
    p.locator(".st-key-card_panel_supp input[type=file]").first.set_input_files(f); wait(p, 4000)
    res["import_lai_khong_trung"] = "không có gì mới" in p.inner_text("body")
    # File thật anh Alex (sheet ẩn đứng đầu, cột Supplier, short_name toàn N/A) -> 23 NCC đúng tên trên PO/Kho
    open_import(p)
    p.locator(".st-key-card_panel_supp input[type=file]").first.set_input_files(fa); wait(p, 4000)
    body = p.inner_text("body"); p.screenshot(path=out + "ncc_import_3_file_anh_alex.png", full_page=True)
    res["file_alex_doc_sheet_that"] = "Sheet **Sheet1**" in body or "Sheet Sheet1" in body
    res["file_alex_23_moi"] = "thêm mới 23" in body
    p.locator("button:visible", has_text="Import (23 mới, 0 cập nhật)").first.click(); wait(p, 4000)
    p.screenshot(path=out + "ncc_import_4_sau_file_alex.png", full_page=True)
    res["sau_file_alex_43_ncc"] = "43 nhà cung cấp" in p.inner_text("body")
    res["khong_loi"] = p.locator("[data-testid=stException]").count() == 0
    b.close()
print(res); assert all(res.values()), res; print("PASS")
