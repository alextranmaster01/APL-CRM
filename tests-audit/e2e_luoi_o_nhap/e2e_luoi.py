"""16/11 anh Alex: ô nhập dài ngắn lệch nhau -> lưới chuẩn grid_row. Robot: mép trái/phải mọi hàng lưới trong 1 form trùng nhau
(Sửa chữa & bảo hành, Chi phí › Nhập chi phí) ở 1440/1100 + lưu phiếu sửa chữa thật vẫn chạy.
Cần serve ở cổng 8599: TZ=ICT-7 streamlit run tests-audit/e2e_luoi_o_nhap/serve.py --server.port 8599 --server.headless true"""
import os, urllib.parse
from playwright.sync_api import sync_playwright
U = os.environ.get("URL", "http://localhost:8599") + "/?s=tok-audit_gd&p="
OUT = os.environ.get("OUT", "/tmp/")
JS = """()=>[...document.querySelectorAll('[data-testid=stHorizontalBlock]')].filter(h=>h.querySelector('.grm')&&h.offsetParent)
  .map(h=>[...h.children].map(c=>{const r=c.getBoundingClientRect();return [Math.round(r.left),Math.round(r.right)]}))"""
def wait(p, ms=2500):
    p.wait_for_timeout(500)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
def aligned(rows):   # mọi mép (trái/phải) của hàng lưới phải nằm trên mép của hàng đủ cột đầu tiên
    full = max(rows, key=len); L = {a for a, _ in full}; R = {b for _, b in full}
    return len(rows) > 1 and all(abs(min(L, key=lambda x: abs(x - a)) - a) <= 1 and abs(min(R, key=lambda x: abs(x - b)) - b) <= 1 for r in rows for a, b in r)
res = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    for W in (1440, 1100):
        p = b.new_page(viewport={"width": W, "height": 1200})
        p.goto(U + urllib.parse.quote("Giao nhận & sửa chữa")); wait(p, 5000)
        p.get_by_text("Nhận hàng mới").first.click(); wait(p)
        rows = p.evaluate(JS); res[f"sua_chua_{W}"] = aligned(rows) and len(rows) == 5
        p.screenshot(path=f"{OUT}sua_chua_{W}.png", full_page=True)
        p.goto(U + urllib.parse.quote("Chi phí")); wait(p, 5000)
        p.get_by_role("tab", name="Nhập chi phí").first.click(); wait(p)
        rows = p.evaluate(JS); res[f"chi_phi_{W}"] = aligned(rows) and len(rows) == 3
        p.close()
    p = b.new_page(viewport={"width": 1440, "height": 1200})   # lưu phiếu như người dùng
    p.goto(U + urllib.parse.quote("Giao nhận & sửa chữa")); wait(p, 5000)
    p.get_by_text("Nhận hàng mới").first.click(); wait(p)
    p.get_by_label("Name").fill("Servo test lưới"); p.get_by_label("Serial No").fill("SN-LUOI-01")
    p.locator("[data-testid=stSelectbox]").filter(has_text="Khách hàng").first.click(); p.wait_for_timeout(600)
    p.get_by_role("option").nth(1).click(); p.wait_for_timeout(600)
    p.get_by_role("button", name="Lưu phiếu giao nhận").click(); wait(p, 4000)
    res["luu_phieu"] = p.get_by_role("button", name="Tải lại phiếu").count() > 0 and p.get_by_label("Serial No").input_value() == "SN-LUOI-01"   # đã lưu -> phiếu mở lại từ DB
    res["khong_loi"] = p.locator("[data-testid=stException]").count() == 0
    p.screenshot(path=f"{OUT}sua_chua_sau_luu.png", full_page=True)
    b.close()
print(res); assert all(res.values()), res; print("PASS")
