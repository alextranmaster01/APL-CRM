"""15/11 Sắp xếp tab theo workflow – test như người dùng thật. Server: serve.py cổng 8597 (TZ=ICT-7, .streamlit/secrets.toml giả).
PO AN-2 giao đủ + thu đủ: phải rời Tracking/PO khách, hiện ở Quản lý PO › ✅ Hoàn tất (tick → hồ sơ có HĐ), tiền ở Hóa đơn › ✅ Đã thu xong."""
import os
from playwright.sync_api import sync_playwright
U = os.environ.get("URL", "http://localhost:8597"); OUT = os.environ.get("OUT", "/tmp/"); bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info); (None if ok else bad.append(name))
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")); p = b.new_page(viewport={"width": 1440, "height": 1000})
    def nav(n): p.locator("[data-testid=stSidebar]").get_by_role("button", name=n, exact=True).first.click(); wait(p, 3000)
    main = lambda: p.locator("[data-testid=stMain]").inner_text()
    p.goto(U + "/?s=tok-audit_gd"); wait(p, 8000)
    nav("Tracking")
    tabs = [t.inner_text() for t in p.get_by_role("tab").all()]
    check("Tracking không còn tab Lịch sử", not any("LỊCH SỬ" in t for t in tabs), tabs)
    check("Tracking không còn 'Thanh toán đã hoàn tất'", "THANH TOÁN ĐÃ HOÀN TẤT" not in main().upper())
    p.screenshot(path=OUT + "1_tracking.png")
    nav("Quản lý PO")
    bar = p.locator(".st-key-subtab_po_register_mode").inner_text()
    check("Tab con có ✅ Hoàn tất (1) và 🗑 Đã xoá", "Hoàn tất (1)" in bar and "Đã xoá" in bar and "Lưu trữ" not in bar, bar)
    grid = lambda: p.locator("[data-testid=stDataFrame]").first.inner_text() if p.locator("[data-testid=stDataFrame]").count() else ""
    check("PO khách: hiện đủ 3 PO đang làm (AN-2 đã xong không còn; 16/11 danh sách mặc định hiện đủ)", "3 PO · Tổng giá trị" in main())
    p.locator(".st-key-subtab_po_register_mode label", has_text="Hoàn tất").click(); wait(p, 3000)
    check("✅ Hoàn tất chỉ có 1 PO đã xong", "1 PO đã xong" in main())
    check("✅ Hoàn tất có nút Xuất Excel", p.get_by_role("button", name="⬇ Xuất Excel").count() == 1)
    check("Chưa tick thì chưa mở hồ sơ", "Hóa đơn · thu tiền" not in main())
    df = p.locator("[data-testid=stDataFrame]").first; bx = df.bounding_box()
    p.mouse.click(bx["x"] + 18, bx["y"] + 35 + 17); wait(p, 3000)
    check("Tick AN-2 → hồ sơ PO AN-2 có Hóa đơn · thu tiền + chứng từ", "PO AN-2" in main() and "Hóa đơn · thu tiền" in main() and "File PO và chứng từ" in main())
    p.screenshot(path=OUT + "2_hoan_tat.png", full_page=True)
    p.locator(".st-key-subtab_po_register_mode label", has_text="Đã xoá").click(); wait(p, 3000)
    check("🗑 Đã xoá mở trang PO đã xoá (không lỗi)", "Đã xoá" in p.locator(".st-key-subtab_po_register_mode label:has(input:checked)").inner_text() and not p.locator("[data-testid=stException]").count())
    nav("Hóa đơn & Chứng từ"); p.get_by_role("tab", name="💸 Thanh toán & xuất HĐ").click(); wait(p, 2500)
    exp = p.get_by_text("✅ Đã thu xong (1 PO)")
    check("Hóa đơn › Thanh toán có ✅ Đã thu xong (1 PO)", exp.count() >= 1)
    if exp.count(): exp.first.click(); wait(p, 2000)
    check("Mở ra có bảng + nút sửa trạng thái", "Sửa trạng thái thu tiền" in main())
    p.screenshot(path=OUT + "3_da_thu_xong.png", full_page=True)
    b.close()
print("FAIL:", bad) if bad else print("ALL PASS")
