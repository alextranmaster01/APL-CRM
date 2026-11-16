"""16/11 Dashboard 3 tab con: mỗi tab vừa 1 màn hình 1440×900, không lỗi, F5 giữ tab; biên lợi nhuận không bị nhân bản full_data.
Server: tests-audit/e2e_dashboard_ky/serve_dash.py cổng 8598."""
import os, re
from playwright.sync_api import sync_playwright
U = os.environ.get("URL", "http://localhost:8598"); bad = []
TABS = ["Tổng quan", "Điều hành", "Giao dịch theo kỳ"]
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info); (None if ok else bad.append(name))
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=90000)
    except Exception: pass
    p.wait_for_timeout(ms)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1440, "height": 900})
    p.goto(U + "/?s=tok-audit_gd"); wait(p, 8000)
    p.locator("[data-testid=stSidebar]").get_by_role("button", name="Dashboard", exact=True).first.click(); wait(p, 6000)
    for t in TABS:
        p.locator(".st-key-subtab_dash_tab label", has_text=t).first.click(); wait(p, 4000)
        check(f"Tab {t}: không lỗi", p.locator("[data-testid=stException]").count() == 0)
        p.screenshot(path=os.environ.get("OUT", "/tmp/") + f"dash_{TABS.index(t)}.png")
    p.locator(".st-key-subtab_dash_tab label", has_text="Tổng quan").first.click(); wait(p, 4000)
    kpi = " ".join(p.locator(".crm-kpi").all_inner_texts())
    m = re.search(r"Biên lợi nhuận\s+(-?[\d.]+)%", kpi)
    check("Biên lợi nhuận chính = 40.2% theo báo giá (anh Alex chọn 16/11)", m and m.group(1) == "40.2", m and m.group(1))
    sub = re.search(r"sổ sách theo giá khai HQ (-?[\d.]+)%", kpi)
    check("Dòng phụ sổ sách ≈ 5–7% (không trừ End user/Buyer/GAP; trước sửa −172.4%)", sub and 5 <= float(sub.group(1)) <= 7, sub and sub.group(1))
    p.locator(".st-key-subtab_dash_tab label", has_text="Giao dịch theo kỳ").first.click(); wait(p, 3000)
    p.reload(); wait(p, 8000)
    sel = p.locator(".st-key-subtab_dash_tab label:has(input:checked)").first.inner_text().strip()
    check("F5 giữ tab Giao dịch theo kỳ", "Giao dịch" in sel, sel)
    b.close()
print("FAIL:", bad) if bad else print("ALL PASS")
