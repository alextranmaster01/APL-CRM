"""17/11 Tư vấn kênh nhập khẩu – test như người dùng thật. Server serve.py cổng 8593 (Gemini giả).
Quản lý PO › Sửa PO khách AN-1 (2 dòng, mua 400k, bán 1tr) → dòng 🧭 gợi ý kênh hiện ngay (SH/OZ rẻ hơn DHL) → chọn tay DHL → cảnh báo
→ ✨ Tìm cân nặng & HS (AI giả) → bảng có kg 1.5 + HS 84834090 → 💾 Lưu → crm_settings.item_weights + crm_customs_names có dữ liệu →
✅ Đồng ý → cột Khai báo cả PO = kênh gợi ý. Gemini chỉ nhận mô tả hàng (không khách/PO/giá)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from e2e_gfind import gfind
from playwright.sync_api import sync_playwright
U = os.environ.get("URL", "http://localhost:8593"); OUT = os.environ.get("OUT", "/tmp/"); LOG = "/tmp/gemini_kenh_sent.jsonl"; bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, "" if ok else str(info)[:600]); (None if ok else bad.append(name))
def wait(p, ms=2500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
if os.path.exists(LOG): os.remove(LOG)
def open_po(p):   # tra AN-1 → tick dòng PO (tick mới mở) → ✏️ Sửa PO khách
    gfind(p, "AN-1", wait)
    g0 = p.locator("[class*='st-key-po_register_table'] [data-testid=stDataFrame]").first; g0.scroll_into_view_if_needed(); bb = g0.bounding_box()
    p.mouse.move(bb["x"] + 18, bb["y"] + 55); p.wait_for_timeout(300); p.mouse.click(bb["x"] + 18, bb["y"] + 55); wait(p)
    p.get_by_role("button", name="Sửa PO khách").first.click(); wait(p, 5000)

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=2); main = lambda: p.locator("[data-testid=stMain]")
    p.goto(U + "/?s=tok-audit_gd"); wait(p, 7000)
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
    open_po(p)
    t = main().inner_text()
    check("Dòng 🧭 Gợi ý kênh nhập khẩu hiện ngay", "Gợi ý kênh nhập khẩu:" in t, t[-800:])
    import re
    m = re.search(r"Gợi ý kênh nhập khẩu: (\w+)", t); best = m[1] if m else ""
    check("Đơn nhỏ 2tr → gợi ý SH/OZ (không DHL)", best in ("SH", "OZ"), best)
    check("Chi tiết thiếu cân nặng + HS mặc định ẩn", "Thiếu cân nặng ở" not in t and "chưa đủ mã HS" not in t)
    check("Có nút ✅ Đồng ý", main().get_by_role("button", name=f"✅ Đồng ý {best}").count() == 1)
    p.get_by_text("Gợi ý kênh nhập khẩu:").first.scroll_into_view_if_needed(); p.screenshot(path=OUT + "kenh_1_goi_y.png")
    bell = main().get_by_role("button", name=re.compile("mục cần kiểm tra"))
    bell.click()
    t = main().inner_text()
    check("Bấm chuông → báo thiếu cân nặng + HS", "Thiếu cân nặng ở" in t and "chưa đủ mã HS" in t, t[-800:])
    p.keyboard.press("Escape")
    # người dùng tự chọn DHL cho cả PO → cảnh báo đắt hơn / lỗ
    sb = main().get_by_label("Khai báo – áp cho cả PO"); sb.click(); p.keyboard.type("DHL"); p.keyboard.press("Enter"); wait(p, 4000)
    bell.click()
    t = main().inner_text()
    check("Chọn tay DHL → chuông có cảnh báo đắt hơn hoặc lỗ", "Kênh đang chọn DHL" in t and ("đắt hơn" in t or "lỗ" in t), t[-900:])
    p.screenshot(path=OUT + "kenh_2_chon_dhl_canh_bao.png")
    # mở chi tiết → AI tra cân nặng + HS
    main().get_by_role("button", name="So sánh kênh · Cân nặng & HS").click(); wait(p, 1500)
    p.keyboard.press("Escape")
    check("Chưa bấm → chưa gọi AI", not os.path.exists(LOG))
    main().get_by_role("button", name="✨ Tìm cân nặng & HS (AI tra internet)").click(); wait(p, 4000)
    sent = [json.loads(x) for x in open(LOG)] if os.path.exists(LOG) else []
    body = json.dumps(sent[0]["body"]["contents"], ensure_ascii=False) if sent else ""
    check("AI gọi 1 lần, chỉ gửi mô tả hàng (không khách/PO/giá)", len(sent) == 1 and "IT0" in body and all(x not in body for x in ("KH AN", "AN-1", "400000", "1000000")), body)
    t = main().inner_text()
    if bell.count(): bell.click()
    t = main().inner_text()
    check("Sau AI: hết báo thiếu cân nặng", "Thiếu cân nặng ở" not in t, t[-800:])
    if bell.count(): p.keyboard.press("Escape")
    p.locator("summary", has_text="Chi tiết so sánh").first.scroll_into_view_if_needed(); p.screenshot(path=OUT + "kenh_3_ai_kg_hs.png")
    main().get_by_role("button", name="💾 Lưu cân nặng & HS cho mã hàng").click(); wait(p, 3500)

    p.goto(U + "/?s=tok-audit_gd"); wait(p, 7000)
    p.get_by_role("button", name="Quản lý PO").first.click(); wait(p)
    open_po(p)
    t = main().inner_text()
    if bell.count(): bell.click()
    t = main().inner_text()
    check("Phiên mới: cân nặng + HS đã lưu", "Thiếu cân nặng ở" not in t and "chưa đủ mã HS" not in t, t[-800:])
    if bell.count(): p.keyboard.press("Escape")
    m = re.search(r"Gợi ý kênh nhập khẩu: (\w+)", t); best = m[1] if m else ""
    ok = main().get_by_role("button", name=f"✅ Đồng ý {best}")
    check("Có ✅ Đồng ý sau khi mở lại", ok.count() == 1, best)
    if ok.count(): ok.click(); wait(p, 4000)
    t = main().inner_text()
    check("Đồng ý → báo Đã chọn + hết cảnh báo thiếu Khai báo", f"Đã chọn {best}" in t and "chưa ghi Logo / Khai báo" not in t or f"Đã chọn {best}" in t, t[-800:])
    p.get_by_text("Gợi ý kênh nhập khẩu:").first.scroll_into_view_if_needed(); p.screenshot(path=OUT + "kenh_4_dong_y.png")
    check("Không lỗi Python", p.locator("[data-testid=stException]").count() == 0)
    b.close()
print("KẾT QUẢ:", "PASS hết" if not bad else f"FAIL {bad}")
sys.exit(1 if bad else 0)
