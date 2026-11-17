"""16/11 How to use – test như người dùng thật. Server: serve.py cổng 8596 (Gemini giả) và 8595 (NO_GEMINI=1, Gemini lỗi).
Bấm ✨ How to use → gõ câu hỏi → Hỏi → câu trả lời + nút ➡ Mở tab → bấm mở đúng tab. Hộp hỏi dạng cửa sổ (st.dialog). Gemini chỉ nhận câu hỏi + hướng dẫn (không khách/PO/giá)."""
import os, json
from playwright.sync_api import sync_playwright
OUT = os.environ.get("OUT", "/tmp/"); bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info if not ok else ""); (None if ok else bad.append(name))
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
FAB = ".st-key-crm_ask_fab button"
def fab_ok(p, w):
    """Nút nổi: cố định góc dưới phải, mờ + thu về ✨ khi không dùng; rê chuột thì rõ + đủ chữ; 🔔 thanh đầu vẫn còn."""
    p.set_viewport_size({"width": w, "height": 900})
    if w < 600: p.reload(); wait(p, 8000)   # điện thoại: tải lại để menu trái tự thu gọn như máy thật
    p.mouse.move(5, 300); wait(p, 1200)
    f = p.locator(FAB).first
    st0 = f.evaluate("e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return {pos:getComputedStyle(e.closest('.st-key-crm_ask_fab')).position,op:+c.opacity,w:r.width,right:innerWidth-r.right,bottom:innerHeight-r.bottom}}")
    p.screenshot(path=f"{OUT}ask_0_mo_{w}.png"); f.hover(); p.wait_for_timeout(600)
    st1 = f.evaluate("e=>{const t=e.querySelector('p');return {op:+getComputedStyle(e).opacity,full:t.getBoundingClientRect().right<=e.getBoundingClientRect().right&&t.getBoundingClientRect().width>=t.scrollWidth-1}}")
    bell = p.locator(".st-key-crm_header").get_by_role("button", name="🔔").first.is_visible()
    ok = st0["pos"] == "fixed" and st0["op"] < .5 and st0["w"] < 60 and st0["right"] < 40 and st0["bottom"] < 120 and st1["op"] == 1 and st1["full"] and bell
    return ok, (st0, st1, bell)
def ask(p, q):
    p.locator(FAB).first.click(); wait(p, 800)
    box = p.locator("[data-testid=stDialog]").last
    box.get_by_role("textbox").fill(q); box.get_by_role("button", name="Hỏi", exact=True).click(); wait(p, 2500)
    return p.locator("[data-testid=stDialog]").last
if os.path.exists("/tmp/gemini_sent.jsonl"): os.remove("/tmp/gemini_sent.jsonl")
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1440, "height": 900})
    p.goto("http://localhost:8596/?s=tok-audit_gd"); wait(p, 8000)
    for w in (1440, 1100, 390):
        ok, info = fab_ok(p, w); check(f"{w}px: nút nổi góc dưới phải, mờ khi không dùng, rê chuột rõ + đủ chữ, 🔔 còn", ok, info)
        p.screenshot(path=f"{OUT}ask_0_re_chuot_{w}.png")
    p.set_viewport_size({"width": 1440, "height": 900}); wait(p, 800)
    pop = ask(p, "Làm sao đặt hàng NCC?")
    t = pop.inner_text()
    check("Gemini trả lời dạng bước", "🏭 Đặt hàng NCC" in t and "TAB:" not in t, t[:200])
    check("Có nút ➡ Mở tab Quản lý PO", pop.get_by_role("button", name="➡ Mở tab Quản lý PO").count() == 1)
    imgs = pop.locator("[data-testid=stImage] img")
    check("Có 2 ảnh thật hướng dẫn từng bước (Đặt NCC) + chú thích", imgs.count() == 2 and "Ảnh 1:" in pop.inner_text()
          and all(i.evaluate("e=>e.complete&&e.naturalWidth>500") for i in imgs.all()), imgs.count())
    p.screenshot(path=OUT + "ask_1_tra_loi_ai.png")
    sent = [json.loads(l) for l in open("/tmp/gemini_sent.jsonl", encoding="utf-8")]
    blob = json.dumps(sent, ensure_ascii=False)
    check("Gọi Gemini đúng 1 lần, key không nằm trên URL", len(sent) == 1 and "fake-key" not in sent[0]["url"], len(sent))
    check("Không gửi dữ liệu khách/PO/giá lên Gemini", not any(x in blob for x in ("KH AN", "AN-1", "NCC-AN", "1000000", "audit_gd")))
    pop.get_by_role("button", name="➡ Mở tab Quản lý PO").click(); wait(p, 3500)
    check("Bấm nút → mở đúng tab Quản lý PO + hộp hỏi tự đóng", p.locator(".st-key-subtab_po_register_mode").count() == 1 and p.locator("[data-testid=stDialog]").count() == 0)
    n_call = lambda: sum(1 for _ in open("/tmp/gemini_sent.jsonl"))
    pop = ask(p, "Làm sao đặt hàng NCC?"); n1 = n_call()   # tab khác → hỏi lại (Gemini biết đang ở tab nào)
    p.keyboard.press("Escape"); wait(p, 800)
    p.locator(FAB).first.click(); wait(p, 1200); d = p.locator("[data-testid=stDialog]").last
    check("Mở lại: hộp trống, không còn câu hỏi/câu trả lời cũ", d.get_by_role("textbox").input_value() == "" and "Đặt hàng NCC" not in d.inner_text(), d.inner_text()[:120])
    p.keyboard.press("Escape"); wait(p, 800)
    pop = ask(p, "Làm sao đặt hàng NCC?")
    check("Hỏi lại câu cũ cùng tab: dùng lại câu trả lời, không gọi API lần nữa", n1 == 2 and n_call() == 2, (n1, n_call()))
    check("Đang ở đúng tab thì không hiện nút mở tab", pop.get_by_role("button", name="➡ Mở tab Quản lý PO").count() == 0)
    check("Không lỗi trên trang", not p.locator("[data-testid=stException]").count())
    # 17/11 câu hỏi ngoài app → Google Search (cùng key), có nguồn ngắn
    p.keyboard.press("Escape"); wait(p, 800); n0 = n_call()
    pop = ask(p, "Cân nặng xi lanh SMC MXQ12-20?"); t = pop.inner_text()
    web = [json.loads(l) for l in open("/tmp/gemini_sent.jsonl", encoding="utf-8")][n0:]
    check("Câu hỏi ngoài app → tìm Google, hiện câu trả lời + 🌐 Nguồn + gợi ý Google", "0,3 kg" in t and "🌐 Nguồn" in t and "smcworld.com" in t
          and pop.locator("a[href='https://example.com/smc']").count() == 1 and "SMC MXQ12-20 weight" in t, t[:300])
    check("Lượt Google: tools google_search, không gửi file hướng dẫn (có mã hàng → đi thẳng Google, 1 lần gọi)", len(web) == 1 and web[-1]["body"]["tools"] == [{"google_search": {}}]
          and "HƯỚNG DẪN" not in json.dumps(web[-1]["body"], ensure_ascii=False), len(web))
    p.screenshot(path=OUT + "ask_3_google.png")
    p.keyboard.press("Escape"); wait(p, 800); n0 = n_call()
    pop = ask(p, "J70650978C"); t = pop.inner_text()
    web = [json.loads(l) for l in open("/tmp/gemini_sent.jsonl", encoding="utf-8")][n0:]
    check("Gõ part number → đi thẳng Google (1 lần gọi, không 'Chưa tìm thấy')", "🌐 Nguồn" in t and "Chưa tìm thấy" not in t
          and len(web) == 1 and web[0]["body"].get("tools") == [{"google_search": {}}], (len(web), t[:200]))
    p.screenshot(path=OUT + "ask_4_part_number.png")
    p.keyboard.press("Escape"); wait(p, 800)
    pop = ask(p, "xuất hóa đơn cho khách"); n2 = n_call()
    check("Câu trả lời app có nút 🌐 Tìm thêm trên Google", pop.get_by_role("button", name="🌐 Tìm thêm trên Google").count() == 1)
    pop.get_by_role("button", name="🌐 Tìm thêm trên Google").click(); wait(p, 2500)
    check("Bấm 🌐 → hiện kết quả Google trong hộp, không chạy lại cả app", "🌐 Nguồn" in p.locator("[data-testid=stDialog]").last.inner_text() and n_call() == n2 + 1)
    p.keyboard.press("Escape"); wait(p, 800)
    # Gemini lỗi mạng / hết hạn mức → tìm từ khoá
    p.goto("http://localhost:8595/?s=tok-audit_gd"); wait(p, 8000)
    pop = ask(p, "xuất hóa đơn cho khách")
    t = pop.inner_text()
    check("Gemini lỗi → vẫn trả lời bằng tìm từ khoá", "Xuất hóa đơn" in t and "Tìm theo từ khoá" in t, t[:200])
    check("Gemini lỗi → hiện lý do + vẫn có ảnh từng bước", "Gemini chưa chạy:" in t and pop.locator("[data-testid=stImage] img").count() == 3)
    pop.get_by_role("button", name="➡ Mở tab Hóa đơn & Chứng từ").click(); wait(p, 3500)
    check("Bấm → mở tab Hóa đơn & Chứng từ", p.get_by_role("tab", name="💸 Thanh toán & xuất HĐ").count() >= 1)
    p.screenshot(path=OUT + "ask_2_tu_khoa.png")
    pop = ask(p, "qwzx abcd")
    check("Câu hỏi không có trong hướng dẫn → báo chưa tìm thấy", "Chưa tìm thấy" in pop.inner_text())
    check("Không lỗi trên trang (bản lỗi Gemini)", not p.locator("[data-testid=stException]").count())
    # 17/11 hết hạn mức: link 🔎 Mở Google sẵn từ khoá, không gọi API lại
    p.goto("http://localhost:8594/?s=tok-audit_gd"); wait(p, 8000)
    pop = ask(p, "J70650978C"); t = pop.inner_text()
    lk = pop.locator("a[href='https://www.google.com/search?q=J70650978C']")
    check("Hết hạn mức → câu rõ + gợi ý billing + nút 🔎 Mở Google tìm sẵn mã", "Mở Google" in t and "billing" in t and lk.count() == 1, t[:300])
    n_q = sum(1 for _ in open("/tmp/gemini_sent_q.jsonl"))
    p.keyboard.press("Escape"); wait(p, 800); pop = ask(p, "J70650978C xyz")
    check("Đang hết hạn mức → không gọi API lần nữa", sum(1 for _ in open("/tmp/gemini_sent_q.jsonl")) == n_q, n_q)
    p.screenshot(path=OUT + "ask_5_het_han_muc.png")
    b.close()
print("ALL PASS" if not bad else f"{len(bad)} FAIL: {bad}")
