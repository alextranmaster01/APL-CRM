"""15/11 Thanh tiến độ 8 bước dùng chung: màu/%, bấm bước mở đúng màn, Bỏ qua + Hoàn tác, bước tiền chỉ ghi chênh lệch, Đóng PO chưa đủ → ✅ Hoàn tất 🟡 x/8,
bước Cần bù hiện ở Việc của tôi. Server: serve.py cổng 8597 (DB giả RAM, chạy lại server để làm sạch)."""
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
    err = lambda: p.locator("[data-testid=stException]").count()
    def open_an1():
        nav("Quản lý PO"); p.locator(".st-key-subtab_po_register_mode label", has_text="PO khách").click(); wait(p, 2500)
        for r in range(3):
            df = p.locator("[data-testid=stDataFrame]").first; bx = df.bounding_box(); p.mouse.click(bx["x"] + 18, bx["y"] + 35 * (r + 1) + 17); wait(p, 3000)
            if "PO AN-1 · KH AN" in main() and pills().count() == 8: return
            p.keyboard.press("Escape"); wait(p, 1500)
    pills = lambda: p.locator(".st-key-flow_reg [data-testid=stButtonGroup] button")
    def tab(i):
        if not p.locator("[data-testid=stPopoverBody]:visible").count(): p.get_by_role("button", name="⋯ Bỏ qua bước / Đóng PO").click(); wait(p, 1200)
        p.locator("[data-testid=stPopoverBody]:visible [data-testid=stTab]").nth(i).click(); wait(p, 900)
        return p.locator("[data-testid=stPopoverBody]:visible")
    p.goto(U + "/?s=tok-audit_gd"); wait(p, 8000)
    open_an1()
    names = [t.inner_text() for t in pills().all()]
    check("Tick PO AN-1 → thanh 8 bước", len(names) == 8 and "Tiến độ" in main(), names)
    bg = p.evaluate("[...document.querySelectorAll('.st-key-flow_reg [data-testid=stButtonGroup] button')].map(b=>getComputedStyle(b).backgroundColor)")
    check("Các bước có màu khác nhau theo trạng thái", len(set(bg)) >= 2, bg)
    p.screenshot(path=OUT + "5_thanh_8_buoc.png")
    pills().nth(4).click(); wait(p, 4000)
    check("Bấm bước Giao khách → mở Tracking", sb().locator("[data-testid=stBaseButton-primary]").first.inner_text().strip() == "Tracking" and not err())
    check("Thanh việc 🎯 hiện đúng PO + bước vừa bấm", "AN-1" in main() and "Giao khách" in main())
    p.locator(".st-key-focus_close button").first.click(); wait(p, 2500)
    open_an1()
    p.get_by_role("button", name="⋯ Bỏ qua bước / Đóng PO").click(); wait(p, 1200)
    pop = p.locator("[data-testid=stPopoverBody]:visible")
    pop.locator("[data-testid=stSelectbox]").first.click(); wait(p, 600); p.get_by_role("option", name="Biên bản").click(); wait(p, 1500)
    pop.get_by_role("button", name="💾 Lưu bỏ qua").click(); wait(p, 3500)
    check("Bỏ qua Biên bản → bước có ⏭ (tím) + ghi chú lý do", any("⏭" in t and "Biên bản" in t for t in [x.inner_text() for x in pills().all()]) and "Bỏ qua:" in main(),
          [x.inner_text() for x in pills().all()])
    p.get_by_role("button", name="⋯ Bỏ qua bước / Đóng PO").click(); wait(p, 1200)
    pop = p.locator("[data-testid=stPopoverBody]:visible")
    check("Có nút Hoàn tác bỏ qua", pop.get_by_role("button", name="↩ Hoàn tác bỏ qua Biên bản", exact=False).count() == 1)
    pop = tab(1)
    check("Đóng PO khi chưa thu tiền → bị chặn, chỉ ghi chênh lệch", "Còn bước tiền" in pop.inner_text())
    pop = tab(0)
    pop.locator("[data-testid=stSelectbox]").first.click(); wait(p, 600); p.get_by_role("option", name="Thu tiền / Trả NCC").click(); wait(p, 1500)
    pop = p.locator("[data-testid=stPopoverBody]:visible")
    check("Bước tiền: không có 'Lưu bỏ qua', chỉ 'Ghi chênh lệch'", pop.get_by_role("button", name="💾 Ghi chênh lệch").count() == 1 and pop.get_by_role("button", name="💾 Lưu bỏ qua").count() == 0)
    wait(p, 2000); pop.get_by_role("button", name="💾 Ghi chênh lệch").click(); wait(p, 4000)
    p.get_by_role("button", name="⋯ Bỏ qua bước / Đóng PO").click(); wait(p, 1200)
    pop = p.locator("[data-testid=stPopoverBody]:visible"); pop = tab(1)
    n_in = pop.locator("[data-testid=stTextInput] input").count()
    for i in range(n_in):
        pop = tab(1); inp = pop.locator("[data-testid=stTextInput] input").nth(i); inp.fill("hàng mẫu, khách lấy luôn"); inp.press("Enter"); wait(p, 1500)
    pop = tab(1); p.screenshot(path=OUT + "7_dong_po.png")
    pop.locator("button", has_text="Đóng PO (chưa đủ").click(); wait(p, 4000)
    p.locator(".st-key-subtab_po_register_mode label", has_text="Hoàn tất").click(); wait(p, 3000)
    check("PO đóng chưa đủ → vào ✅ Hoàn tất (2), bảng có 2 PO", "Hoàn tất (2)" in p.locator(".st-key-subtab_po_register_mode").inner_text() and "2 PO đã xong" in main())
    p.locator(".st-key-subtab_po_register_mode label", has_text="PO khách").click(); wait(p, 3000)
    check("PO khách (đang làm) còn 2 PO (AN-1 vừa đóng đã rời danh sách; 16/11 mặc định hiện đủ)", "2 PO · Tổng giá trị" in main())
    p.locator(".st-key-subtab_po_register_mode label", has_text="Hoàn tất").click(); wait(p, 3000)
    p.screenshot(path=OUT + "6_hoan_tat_chua_du.png")
    nav("Việc của tôi")
    check("Bước 'Cần bù' hiện ở Việc của tôi", "Bước cần làm bù" in main() and not err())
    b.close()
print("FAIL:", bad) if bad else print("ALL PASS")
