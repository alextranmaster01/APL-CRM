"""Robot đo vị trí (anh Alex 15/11: ô tìm mọi tab phải cùng 1 chỗ). Cần serve.py e2e_tu_an_sau_xong_viec ở cổng 8599 (bản mới)
và 8598 (APP=bản cũ, chỉ để chụp ảnh trước). Đo: 🔍 + ↻ cùng toạ độ ở 13 tab; không còn ô tìm riêng trong trang;
ô "có thì mở, chưa có thì tạo" (Dự án, Giao nhận) cùng x, cùng độ rộng. Ảnh ghép trước|sau từng tab: OUT/vi_tri_truoc_sau.png"""
import os
from playwright.sync_api import sync_playwright
out = os.environ.get("OUT", "/tmp/")
PAGES = ["Trung tâm công việc", "Việc của tôi", "Dashboard", "Báo giá", "Quản lý PO", "Dự án", "Tracking", "Giao nhận & sửa chữa",
         "Hóa đơn & Chứng từ", "Chi phí", "Kho hàng", "Master data", "Người dùng"]
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
bad = []
def check(n, ok, info=""): print(("PASS " if ok else "FAIL ") + n, "" if ok else info); (None if ok else bad.append(n))
def box(loc): b = loc.bounding_box(); return (round(b["x"]), round(b["y"]), round(b["width"])) if b else None
shots = {}
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
    for tag, port in (("truoc", 8598), ("sau", 8599)):
        p = br.new_page(viewport={"width": 1100, "height": 700}); p.goto(f"http://localhost:{port}/?s=tok-audit_gd"); wait(p, 7000)
        pos, opennew = {}, {}
        for pg in PAGES:
            p.locator("[data-testid=stSidebar]").get_by_role("button", name=pg, exact=True).first.click(); wait(p, 3000)
            f = f"{out}_vt_{tag}_{PAGES.index(pg):02d}.png"; p.screenshot(path=f, clip={"x": 220, "y": 50, "width": 880, "height": 260}); shots.setdefault(pg, {})[tag] = f
            if tag == "truoc": continue
            check(f"{pg}: không lỗi", p.locator("[data-testid=stException]").count() == 0)
            p.evaluate("document.querySelectorAll('section[data-testid=stMain], [data-testid=stAppViewContainer], [data-testid=stMain]').forEach(e => e.scrollTop = 0); window.scrollTo(0, 0)"); p.wait_for_timeout(300)
            cw = p.evaluate("document.querySelector('.st-key-crm_header').getBoundingClientRect().right")   # đo từ mép phải thanh đầu (bỏ lệch do thanh cuộn)
            rel = lambda b: (round(cw - b[0]), b[2]) if b else None
            pos[pg] = tuple(map(rel, (box(p.locator(".st-key-hdr_refresh button").first), box(p.locator(".st-key-crm_hdr_tools [data-testid=stPopover] button").first))))
            main_inputs = p.locator("section[data-testid=stMain] input[type=text]:visible")
            names = [main_inputs.nth(i).get_attribute("placeholder") or "" for i in range(main_inputs.count())]
            check(f"{pg}: không còn ô tìm riêng", not [n for n in names if n.startswith("🔍")], names)
            on = p.locator("[class*=st-key-crm_opennew_] input:visible")
            if on.count(): opennew[pg] = box(on.first)
        if tag == "sau":
            ref = pos[PAGES[0]]
            for pg in PAGES: check(f"{pg}: 🔍 + ↻ đúng 1 chỗ như mọi tab (lệch ≤2px)", all(a and abs(a[0] - b[0]) <= 2 and abs(a[1] - b[1]) <= 2 for a, b in zip(pos[pg], ref)), (pos[pg], ref))
            check("Ô có thì mở/chưa có thì tạo có ở Dự án + Giao nhận", set(opennew) == {"Dự án", "Giao nhận & sửa chữa"}, opennew)
            v = list(opennew.values()); check("Ô đó cùng x, cùng độ rộng", max(x for x, y, w in v) - min(x for x, y, w in v) <= 2 and len({w for x, y, w in v}) == 1, opennew)
        p.close()
    br.close()
from PIL import Image, ImageDraw
W, H = 880, 260
im = Image.new("RGB", (W * 2 + 30, (H + 30) * len(PAGES)), "white"); d = ImageDraw.Draw(im)
for i, pg in enumerate(PAGES):
    y = i * (H + 30); d.text((5, y + 8), f"{pg}   (trái: TRƯỚC · phải: SAU)", fill="black")
    for j, tag in enumerate(("truoc", "sau")): im.paste(Image.open(shots[pg][tag]).convert("RGB"), (j * (W + 30), y + 28))
im.save(out + "vi_tri_truoc_sau.png")
print("\nKẾT QUẢ:", "ĐẠT HẾT" if not bad else f"{len(bad)} LỖI {bad}")
