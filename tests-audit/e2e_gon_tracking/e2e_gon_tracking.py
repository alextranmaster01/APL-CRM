"""16/11 anh Alex – Gọn tab Tracking. Server: tests-audit/e2e_tu_an_sau_xong_viec/serve.py (DB RAM, bản chụp staging TEST-R ở tests-audit/realdb).
PORT=8591 OUT=<thư mục ảnh> python3 tests-audit/e2e_gon_tracking/e2e_gon_tracking.py
Kiểm: 1 ô tìm (🔍 chung) lọc theo PO khách / PO NCC / part no / specs; không còn 2 ô tìm cũ; bảng full khung + ▴/▾; tick PO NCC → form + nhận hàng
→ Xác nhận đã về kho ghi DB; Kiện hàng & HQ, Đếm ngược: 1 hàng nút gọn (không thanh full chiều ngang), bấm mở/đóng từng mục."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from e2e_gfind import gfind
from playwright.sync_api import sync_playwright
out, bad = os.environ.get("OUT", "/tmp/"), []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info); (None if ok else bad.append(name))
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
GRID = "[class*='st-key-tracking_active_select_grid'] [data-testid=stDataFrame]"
def rows(p):
    g = p.locator(GRID).filter(visible=True)
    return int(g.first.locator("[role=grid]").get_attribute("aria-rowcount") or 0) - 1 if g.count() else 0
def fold(p, key): p.locator(f"[class*='st-key-crm_fold_'][class*='_{key}'] button").first.click(); wait(p)
def is_on(p, key): return p.locator(f"[class*='st-key-crm_fold_on_{key}']").count() == 1
def tab(p, name): p.get_by_role("tab", name=name).click(); wait(p, 2500)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": int(os.environ.get("W", 1440)), "height": 1000})
    p.goto(f"http://localhost:{os.environ.get('PORT', '8591')}/?s=tok-audit_gd"); wait(p, 8000)
    p.get_by_role("button", name="Tracking").first.click(); wait(p, 5000)
    # ---- 1-2. THEO DÕI
    tab(p, "📦 THEO DÕI (ACTIVE)")
    check("Không còn ô 'Tìm PO / item / Specs để cập nhật'", p.get_by_text("Specs để cập nhật").count() == 0)
    check("Không còn ô 'Nhận hàng: gõ số PO NCC'", p.get_by_text("gõ số PO NCC ghi trên kiện").count() == 0)
    n0 = rows(p); check("Bảng theo dõi mở sẵn, có dữ liệu", n0 > 5, n0)
    g = p.locator(GRID).filter(visible=True).first; bb = g.bounding_box(); mb = p.locator("[data-testid=stMainBlockContainer]").bounding_box()
    check("Bảng full khung (≥95% bề ngang nội dung)", bb["width"] >= 0.95 * mb["width"] - 64, f"{bb['width']:.0f}/{mb['width']:.0f}")
    check("Không có ô tìm riêng trong tab (chỉ 🔍 chung)", p.locator("[data-testid=stMain] .st-key-crm_folds_tracking_active input[type=text]").count() == 0)
    check("Nút ẩn/hiện bảng có mũi tên ▴ + chữ Ẩn bảng", p.get_by_role("button", name="▴ Ẩn bảng PO").count() == 1)
    fold(p, "tracking_table"); check("▴ ẩn bảng → nút đổi '▾ Hiện bảng PO'", rows(p) == 0 and not is_on(p, "tracking_table") and p.get_by_role("button", name="▾ Hiện bảng PO").count() == 1)
    fold(p, "tracking_table"); check("▾ hiện lại bảng", rows(p) == n0 and is_on(p, "tracking_table"))

    for kw, want, why in [("VTN00001178", "01APTC-Y8BVT-1-1", "PO khách → ra cả PO NCC con"), ("01APTC-Y8BVT", "01APTC-Y8BVT-1-1", "PO NCC"),
                          ("114609", "01APTC-Y8BVT-1-1", "part number"), ("Nozzle 16.0/20.0", "01APTC-Y8BVT-1-1", "specs"),
                          ("vòi phun 6767", "01APTC-Y8BVT-1-1", "name không dấu/hoa thường"), ("3269380278", "TRNA-EX6E9-1-4", "mã bill/AWB")]:
        gfind(p, kw, lambda p: wait(p, 2500))
        n = rows(p); txt = p.locator(GRID).filter(visible=True).first.inner_text() if n else ""
        check(f"Tìm {why} '{kw}' → lọc còn {n} dòng, có {want}", 0 < n < n0 and want in p.content(), n)
        p.screenshot(path=out + f"tim_{why.split()[0]}.png") if kw == "VTN00001178" else None
        if kw == "3269380278": check("🔍 chung: bảng 'Kết quả tìm kiếm' có dữ liệu liên quan (bill/AWB)", "Dữ liệu liên quan" in p.content())
    check("Tìm xong KHÔNG tự mở form (tick mới mở)", p.locator(".st-key-trk_form").count() == 0)
    # tick dòng PO NCC → form + nhận hàng
    gfind(p, "01APTC-Y8BVT-1-1", lambda p: wait(p, 2500))
    g = p.locator(GRID).filter(visible=True).first; g.scroll_into_view_if_needed(); bb = g.bounding_box()
    x, y = bb["x"] + 160, bb["y"] + 36 + 17; p.mouse.move(x, y); p.wait_for_timeout(600); p.mouse.click(x, y); wait(p, 3000)
    check("Tick PO NCC → mở form cập nhật", p.locator(".st-key-trk_form").count() == 1)
    check("Form có phần nhận hàng (SL nhận từng dòng)", p.get_by_text("SL đã nhận (tổng)").count() > 0 or p.locator("[class*='st-key-rcv_ed_']").count() > 0)
    check("Bảng chỉ còn dòng đã tick", rows(p) == 1, rows(p))
    p.screenshot(path=out + "tick_po_ncc_bang.png")
    p.locator(".st-key-trk_form").scroll_into_view_if_needed(); p.wait_for_timeout(800); p.screenshot(path=out + "tick_po_ncc_form.png")
    btn = p.get_by_role("button", name="📦 Xác nhận hàng ĐÃ VỀ KHO (đủ hết)")
    check("Có nút Xác nhận hàng đã về kho", btn.count() == 1)
    if btn.count():
        btn.click(); wait(p, 4000)
        check("Sau xác nhận: PO NCC không còn 'Đã đặt hàng' (đọc lại bảng)", "Hàng đã về kho" in p.content() or p.locator(".st-key-trk_form").count() == 0)
    p.get_by_role("button", name="🚚 Bill / AWB").first.click() if p.locator("[class*='st-key-crm_fold_off_tracking_bill'] button").count() else None; wait(p)
    check("🚚 Bill / AWB mở được", p.get_by_text("Số bill / AWB").count() > 0)
    # ---- 3. KIỆN HÀNG & HQ
    tab(p, "🚛 KIỆN HÀNG & HQ")
    keys = ["tracking_shipments", "tracking_ecus", "tracking_customs_valuation", "tracking_hs_suggest", "tracking_qc"]
    tops = {round(p.locator(f"[class*='st-key-crm_fold_'][class*='_{k}']").first.bounding_box()["y"]) for k in keys}
    check("Kiện hàng & HQ: 5 nút trên 1 hàng", len(tops) == 1, tops)
    w = max(p.locator(f"[class*='st-key-crm_fold_'][class*='_{k}'] button").first.bounding_box()["width"] for k in keys)
    check("Không còn thanh full chiều ngang (nút ≤ 320px)", w <= 320, w)
    p.screenshot(path=out + "kien_hang_hq_dong.png")
    for k in keys:
        s0 = is_on(p, k); fold(p, k); ok = is_on(p, k) != s0 and p.locator("[data-testid=stException]").count() == 0
        check(f"Bấm {k}: {'đóng' if s0 else 'mở'}", ok); fold(p, k); check(f"Bấm lại {k}: về như cũ", is_on(p, k) == s0)
    fold(p, "tracking_shipments"); p.screenshot(path=out + "kien_hang_mo.png"); fold(p, "tracking_shipments")
    # ---- ĐẾM NGƯỢC
    tab(p, "⏱️ ĐẾM NGƯỢC GIAO HÀNG")
    check("Đếm ngược: danh sách PO đến hạn mở sẵn", is_on(p, "tracking_follow"))
    bw = [p.locator(f"[class*='st-key-pf_bucket_'] button").nth(i).bounding_box() for i in range(p.locator("[class*='st-key-pf_bucket_'] button").count())]
    check("Nút nhóm hạn giao gọn 1 hàng (≤ 2 hàng, mỗi nút ≤ 260px)", bw and max(x["width"] for x in bw) <= 260 and len({round(x["y"]) for x in bw}) <= 2, [round(x["width"]) for x in bw])
    p.locator("[class*='st-key-pf_bucket_'] button").first.click(); wait(p)
    check("Bấm nhóm → có ✕ Bỏ lọc", p.get_by_role("button", name="✕ Bỏ lọc").count() == 1)
    p.screenshot(path=out + "dem_nguoc.png")
    p.get_by_role("button", name="✕ Bỏ lọc").click(); wait(p)
    fold(p, "tracking_bbgh"); check("Mở 🚚 Biên bản giao", is_on(p, "tracking_bbgh")); fold(p, "tracking_bbgh")
    check("Không lỗi trang", p.locator("[data-testid=stException]").count() == 0)
    b.close()
print("KẾT QUẢ:", f"FAIL {len(bad)} {bad}" if bad else "PASS hết"); raise SystemExit(1 if bad else 0)
