"""16/11 Gợi ý mã HS + thuế NK – test như người dùng thật. Server: serve.py cổng 8594 (Gemini giả).
Tracking › Kiện hàng & HQ › 🔎 Gợi ý mã HS → chọn hàng → mã đã khai (tờ khai ECUS) hiện ngay, chưa gọi AI → ✨ Hỏi AI → AI hỏi lại →
trả lời → ✨ Trả lời & hỏi lại → HS 85014019 → 💾 Lưu → đọc lại DB → Bảng giá khai NK hiện cột Mã HS. Không gửi khách/PO/giá lên Gemini."""
import os, json, glob
from playwright.sync_api import sync_playwright
U = os.environ.get("URL", "http://localhost:8594"); OUT = os.environ.get("OUT", "/tmp/"); LOG = "/tmp/gemini_hs_sent.jsonl"; bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, "" if ok else info); (None if ok else bad.append(name))
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
n_sent = lambda: sum(1 for _ in open(LOG)) if os.path.exists(LOG) else 0
if os.path.exists(LOG): os.remove(LOG)
CH = os.environ.get("CHROME") or (glob.glob("/opt/pw-browsers/chromium*/chrome-linux*/chrome") or [None])[0]
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CH); p = b.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=2)
    main = lambda: p.locator("[data-testid=stMain]")
    p.goto(U + "/?s=tok-audit_gd"); wait(p, 8000)
    p.locator("[data-testid=stSidebar]").get_by_role("button", name="Tracking", exact=True).first.click(); wait(p, 3000)
    p.get_by_role("tab", name="🚛 KIỆN HÀNG & HQ").click(); wait(p, 1500)
    sec = main().get_by_role("button", name="🔎 Gợi ý mã HS", exact=False)
    check("Có mục 🔎 Gợi ý mã HS & thuế NK (thu gọn)", sec.count() == 1 and not p.locator(".st-key-hs_item").count())
    sec.click(); wait(p, 2000)
    sb = p.locator(".st-key-hs_item")
    sb.click(); p.keyboard.type("AC motor"); wait(p, 600); p.keyboard.press("Enter"); wait(p, 2500)
    t = main().inner_text()   # bảng vẽ canvas → kiểm ô Mã HS điền sẵn từ tờ khai (bảng xem ảnh hs_1)
    check("Chọn hàng → mã HS đã khai trên tờ khai hiện ngay + điền sẵn", "Mã HS đã khai trước đây" in t
          and main().get_by_label("Mã HS ✎").input_value() == "85014019" and main().get_by_label("Thuế NK % ✎").input_value() == "3", t[-300:])
    check("Chưa bấm → chưa gọi AI", n_sent() == 0, n_sent())
    p.screenshot(path=OUT + "hs_1_lich_su.png", full_page=False)
    main().get_by_role("button", name="✨ Hỏi AI mã HS & thuế").click(); wait(p, 2500)
    t = main().inner_text()
    check("AI chưa rõ → hỏi lại", "Động cơ có hộp số giảm tốc không?" in t and n_sent() == 1, t[-500:])
    main().get_by_label("Động cơ có hộp số giảm tốc không?").fill("Có, hộp số 1:30"); p.keyboard.press("Tab"); wait(p, 1200)
    p.screenshot(path=OUT + "hs_2_ai_hoi_lai.png")
    main().get_by_role("button", name="✨ Trả lời & hỏi lại AI").click(); wait(p, 2500)
    t = main().inner_text()
    check("Trả lời → AI ra HS 85014019 · thuế 3%", "AI gợi ý 85014019" in t and "thuế NK 3%" in t and n_sent() == 2, t[-500:])
    sent = [json.loads(l) for l in open(LOG, encoding="utf-8")]; blob = json.dumps(sent, ensure_ascii=False)
    check("Lần 2 gửi kèm câu trả lời + mã đã khai", "hộp số 1:30" in json.dumps(sent[1], ensure_ascii=False) and "85014019" in json.dumps(sent[0], ensure_ascii=False))
    check("Không gửi khách/PO/giá/user lên Gemini, key không trên URL", not any(x in blob for x in ("KH AN", "AN-3", "NCC-AN3", "350000", "audit_gd", "fake-key")))
    hs = main().get_by_label("Mã HS ✎")
    check("Ô Mã HS điền sẵn theo AI, chờ xác nhận", hs.input_value() == "85014019", hs.input_value())
    p.screenshot(path=OUT + "hs_3_ai_goi_y.png")
    main().get_by_role("button", name="💾 Lưu cho mã hàng").click(); wait(p, 2500)
    import urllib.request
    check("Không lỗi trên trang", not p.locator("[data-testid=stException]").count())
    # Đọc lại: chọn lại cùng hàng → dòng 'Đã lưu cho mã hàng này' đứng đầu
    sb.click(); p.keyboard.type("AC motor"); wait(p, 600); p.keyboard.press("Enter"); wait(p, 2500)
    check("Đọc lại: ô Mã HS = 85014019, ghi chú = lý do AI đã lưu", main().get_by_label("Mã HS ✎").input_value() == "85014019"
          and "nhóm 85.01" in main().get_by_label("Ghi chú").input_value(), main().get_by_label("Ghi chú").input_value())
    check("Mở lại không gọi AI thêm", n_sent() == 2, n_sent())
    p.screenshot(path=OUT + "hs_4_da_luu.png")
    # Bảng giá khai NK: cột Mã HS tự hiện
    main().get_by_role("button", name="🔎 Gợi ý mã HS", exact=False).click(); wait(p, 1500)
    main().get_by_role("button", name="🧮 Giá khai hải quan", exact=False).click(); wait(p, 2000)
    p.locator(".st-key-cv_quick_po").click(); p.keyboard.type("NCC-AN3"); wait(p, 600); p.keyboard.press("Enter"); wait(p, 3000)
    p.screenshot(path=OUT + "hs_5_bang_gia_khai.png")
    check("Bảng giá khai NK mở được, không lỗi (cột Mã HS xem ảnh hs_5; số kiểm ở tests/test_hs_suggest.py)", not p.locator("[data-testid=stException]").count())
    b.close()
print("KẾT QUẢ:", "PASS hết" if not bad else f"{len(bad)} FAIL: {bad}")
