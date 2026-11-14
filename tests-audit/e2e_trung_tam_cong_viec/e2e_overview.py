"""E2E Trung tâm công việc (Overview, 14/11): menu có tab · không còn 5 nút trùng · 4 ô số · 1 danh sách việc gấp (bấm mở đúng PO)
· biểu đồ đúng thứ tự tháng · chuông 'Đã xem hết' về 0 và giữ khi đổi trang.
Chạy: serve tests-audit/e2e_hien_thi_du/serve.py cổng 8598 (dữ liệu: tests-audit/realdb từ seed TEST-S, xem handoff)."""
import os, re
from playwright.sync_api import sync_playwright
OUT = os.environ.get("OUT", "/tmp/")
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
ok = []
def check(c, m): assert c, m; ok.append(m); print("PASS", m)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1100, "height": 900})
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p, 9000)
    side = p.locator("[data-testid=stSidebar]")
    check(side.get_by_role("button", name="Trung tâm công việc").count() == 1, "menu trái có Trung tâm công việc khi đang ở trang khác")
    side.get_by_role("button", name="Trung tâm công việc").click(); wait(p, 5000)
    main = p.locator("[data-testid=stMain]")
    t = main.inner_text()
    for x in ("Tìm nhanh PO", "Lối tắt", "Tiền mặt", "Biên lợi nhuận", "Hôm nay\n0", "nguồn bị lỗi"):
        check(x not in t, f"không còn '{x.strip()}'")
    check(p.locator("[class*=st-key-v4_kpi_card_]").count() == 4, "4 ô số")
    exp = p.locator(".st-key-v4_urgent_list [data-testid=stExpander]")
    check(1 <= exp.count() <= 4, f"việc ưu tiên gom {exp.count()} dòng thu gọn")
    check(p.locator(".st-key-v4_urgent_list [class*=st-key-v4_kb_]:not([class*=v4_kb_more]) button").filter(visible=True).count() == 0, "mặc định thu gọn, không bày việc")
    check(exp.first.inner_text().startswith("🔴") or "Quá hạn" in exp.first.inner_text(), "dòng đầu là Quá hạn")
    exp.first.locator("summary").click(); wait(p, 1500)
    items = exp.first.locator("[class*=st-key-v4_kb_]:not([class*=v4_kb_more]) button")
    check(1 <= items.count() <= 5, f"mở ra {items.count()} việc (≤5)")
    first = items.first.inner_text(); po = re.search(r"(TEST-S-[\w-]+)", first).group(1)
    xs = [e.text_content() for e in p.locator("[data-testid=stVegaLiteChart] text, [data-testid=stArrowVegaLiteChart] text").all()]
    ms = [x for x in xs if re.fullmatch(r"T\d\d", x)]
    check(ms == sorted(ms) and len(ms) >= 2, f"trục tháng đúng thứ tự {ms[:3]}…")
    check(p.get_by_role("button", name="Xử lý ↗").count() == 0, "bỏ nút 'Xử lý' chỉ chuyển tab")
    dw = p.locator(".st-key-v4_drive_warn summary")
    if dw.count():
        dw.click(); wait(p, 1200); check("Cách sửa" in p.locator(".st-key-v4_drive_warn").inner_text(), "bấm cảnh báo Drive mở cách sửa tại chỗ")
        dw.click(); wait(p, 800)
    p.screenshot(path=OUT + "ttcv_1_overview.png")
    # chuông
    bell = p.locator(".st-key-crm_header button").filter(has_text="🔔").first
    n0 = bell.inner_text(); check(re.search(r"\d", n0), f"chuông có số ({n0.strip()})")
    bell.click(); wait(p, 1200)
    p.get_by_role("button", name="✓ Đã xem hết").click(); wait(p, 3000)
    n1 = p.locator(".st-key-crm_header button").filter(has_text="🔔").first.inner_text()
    check(not re.search(r"\d", n1), f"bấm Đã xem hết → chuông về 0 ({n1.strip()})")
    p.keyboard.press("Escape"); wait(p, 800)
    side.get_by_role("button", name="Dashboard").click(); wait(p, 4000)
    n2 = p.locator(".st-key-crm_header button").filter(has_text="🔔").first.inner_text()
    check(not re.search(r"\d", n2), "đổi trang vẫn giữ Đã xem")
    side.get_by_role("button", name="Trung tâm công việc").click(); wait(p, 5000)
    # Trạng thái đơn hàng: mở nhóm -> bấm PO -> Tracking đúng PO
    tg = p.locator(".st-key-v4_tracking [data-testid=stExpander]").filter(has_text="Quá hạn")
    tg.locator("summary").click(); wait(p, 1200)
    btn = tg.locator("button").first; tpo = btn.inner_text().split(" · ")[0].strip()
    btn.click(); wait(p, 6000)
    t3 = p.locator("[data-testid=stMain]").inner_text()
    check(side.get_by_role("button", name="Tracking").get_attribute("kind") == "primary" or "Tracking" in t3[:400], "chuyển sang Tracking")
    check(tpo in t3, f"Tracking mở đúng PO {tpo}")
    p.screenshot(path=OUT + "ttcv_3_tracking_po.png")
    side.get_by_role("button", name="Trung tâm công việc").click(); wait(p, 5000)
    # bấm việc gấp -> mở đúng PO đó
    p.locator(".st-key-v4_urgent_list [data-testid=stExpander] summary").first.click(); wait(p, 1500)
    p.locator(".st-key-v4_urgent_list [class*=st-key-v4_kb_]:not([class*=v4_kb_more]) button").first.click(); wait(p, 5000)
    t2 = p.locator("[data-testid=stMain]").inner_text()
    check(po in t2, f"bấm việc gấp mở đúng {po}")
    p.screenshot(path=OUT + "ttcv_2_mo_viec.png")
    b.close()
print(f"{len(ok)} PASS")
