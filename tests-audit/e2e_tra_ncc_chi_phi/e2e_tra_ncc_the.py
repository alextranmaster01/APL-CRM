"""E2E anh Alex 21/11 tối: PO 3 NCC – hôm nay trả 1 nhà kèm bill ở thẻ "🏦 Trả NCC thực tế" (tab Chi phí), 2 nhà hôm sau.
Báo giá = dự kiến, thẻ này = tiền thực trả. Cần serve.py cổng 8599 (khởi động lại trước mỗi lần chạy)."""
import os
from e2e_tra_ncc_lib import *
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1440, "height": 1000})
    def open_tab():
        p.goto("http://localhost:8599/?s=tok-audit_gd"); wait(p, 8000)
        p.get_by_role("button", name="Chi phí").first.click(); wait(p, 5000); tab(p, "🏦 Trả NCC thực tế")
    def pick(po):
        p.locator("[data-testid=stSelectbox]:visible").filter(has_text="PO khách cần trả NCC").first.click(); p.wait_for_timeout(500)
        p.keyboard.type(po); p.wait_for_timeout(500); p.keyboard.press("Enter"); wait(p, 3000)
    open_tab()
    t = body(p)
    check("Thẻ 🏦 Trả NCC thực tế có trong Chi phí, hướng dẫn 1 dòng", "Bước tiếp: chọn PO" in t, t[:1200])
    pick("P-3NCC"); t = body(p)
    check("Chọn PO 3 NCC → bảng 3 NCC, 0/3 NCC · 0%", "0/3 NCC đã trả xong" in t and all(x in " ".join(rows(grid_with(p, "N-OMR-1"))) for x in ("Omron", "Festo", "Keyence")), t[-1500:])
    tick(p, "N-OMR-1", "Festo")
    check("Tick Festo → form trả riêng Festo + ô bill", p.get_by_role("button", name="💾 Ghi đã trả Festo").count() == 1)
    pay(p, "Festo"); t = body(p)
    check("Ghi Festo (tự tạo lịch theo điều khoản) → báo đã ghi, ở lại thẻ, 1/3 NCC", "Đã ghi trả Festo" in t and "1/3 NCC đã trả xong" in t, t[:1500])
    open_tab(); pick("P-3NCC"); t = body(p)   # "hôm sau" quay lại
    r = " ".join(rows(grid_with(p, "N-OMR-1")))
    check("Hôm sau: Festo ✅ đã trả xong, Omron/Keyence chưa có lịch", "✅ Đã trả xong" in r and r.count("Chưa có lịch trả") == 2, r)
    for s in ("Omron", "Keyence"):
        tick(p, "N-OMR-1", s); pay(p, s); open_tab(); pick("P-3NCC")
    t = body(p)
    check("Trả nốt 2 nhà → 3/3 NCC · 100%", "3/3 NCC đã trả xong" in t and "100%" in t, t[-1500:])
    p.get_by_role("tab", name="Nhập chi phí").first.click(); wait(p, 1500)
    check("Thẻ Nhập chi phí chỉ sang thẻ Trả NCC (không nhập 2 lần)", "Trả tiền thực tế cho NCC" in body(p))
    p.get_by_role("button", name="Hóa đơn & Chứng từ").first.click(); wait(p, 5000)
    for n in ("🏦 Trả NCC", "Trả NCC"):
        if p.get_by_role("tab", name=n).count(): tab(p, n); break
    t = body(p)
    check("Trả NCC gốc có 3 đợt PO 3 NCC đã trả (1 dữ liệu)", all(x in t for x in ("N-OMR-1", "N-FES-1", "N-KEY-1")) or "Đã trả (3 đợt)" in t, t[:1500])
    p.screenshot(path=os.path.join(out, "tra_ncc_the.png")); b.close()
print("FAIL:", bad) if bad else print("ALL PASS")
