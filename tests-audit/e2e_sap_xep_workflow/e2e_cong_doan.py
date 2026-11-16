"""15/11 Mỗi tab = 1 công đoạn: Quản lý PO mặc định chỉ hiện PO còn việc ở đây (chưa đặt đủ NCC); 16/11: mặc định hiện đủ, bật công tắc mới chỉ còn PO chưa đặt đủ NCC.
Hàng nhập khẩu (NCC giá RMB) tính cả tờ khai trong bước Hàng về / HQ. Server: serve.py cổng 8597."""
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
    sb = lambda: p.locator("[data-testid=stSidebar]")
    def nav(n): sb().get_by_role("button", name=n, exact=True).first.click(); wait(p, 3000)
    main = lambda: p.locator("[data-testid=stMain]").inner_text()
    p.goto(U + "/?s=tok-audit_gd"); wait(p, 8000)
    nav("Quản lý PO")
    # 16/11 anh Alex: mặc định HIỆN ĐỦ mọi PO đã lưu (ẩn PO đã đặt đủ NCC làm tưởng mất PO); công tắc mới lọc
    check("Mặc định hiện đủ 3 PO (cả AN-3 đã đặt đủ NCC)", "3 PO · Tổng giá trị" in main(), main()[:300])
    check("Có thang màu trạng thái trên bảng PO (Đặt NCC… Hoàn tất)", "Đặt NCC" in main() and "Thu tiền" in main() and "Hoàn tất" in main())
    check("Không còn cột chữ trạng thái / _stage", p.get_by_text("_stage").count() == 0)
    tg = p.locator(".st-key-po_reg_only_stage")
    check("Có công tắc 'Chỉ PO chưa đặt đủ NCC (2)'", tg.count() == 1 and "Chỉ PO chưa đặt đủ NCC (2)" in tg.inner_text())
    p.screenshot(path=OUT + "9_cong_doan_mac_dinh.png")
    tg.locator("label").first.click(); wait(p, 3000)
    check("Bật công tắc → chỉ còn 2 PO", "2 PO · Tổng giá trị" in main())
    tg.locator("label").first.click(); wait(p, 3000)
    pills = lambda: p.locator(".st-key-flow_reg [data-testid=stButtonGroup] button")
    for r in range(3):
        df = p.locator("[data-testid=stDataFrame]").first; bx = df.bounding_box(); p.mouse.click(bx["x"] + 18, bx["y"] + 35 * (r + 1) + 17); wait(p, 3000)
        if "PO AN-3 · KH AN" in main(): break
        p.keyboard.press("Escape"); wait(p, 1500)
    names = [x.inner_text().replace("\n", "") for x in pills().all()]
    check("Tick AN-3 → thanh 8 bước: Đặt NCC xong, Hàng về / HQ chưa", len(names) == 8 and names[2].startswith("✓") and not names[3].startswith("✓"), names)
    check("Hàng nhập khẩu: ghi rõ tờ khai 0/1", "Nhập khẩu · tờ khai 0/1" in main())
    p.screenshot(path=OUT + "10_nhap_khau_to_khai.png")
    check("Không lỗi", p.locator("[data-testid=stException]").count() == 0)
    p.keyboard.press("Escape"); wait(p, 1500)
    p.get_by_text("PO NCC", exact=True).first.click(); wait(p, 3000)
    check("PO NCC: có thang màu + bảng, không lỗi", "Đặt NCC" in main() and "Hoàn tất" in main() and p.locator("[data-testid=stException]").count() == 0)
    p.screenshot(path=OUT + "11_po_ncc_mau.png")
    b.close()
print("FAIL:", bad) if bad else print("ALL PASS")
