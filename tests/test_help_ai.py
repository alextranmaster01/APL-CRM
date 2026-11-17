"""❓ Hỏi cách dùng: file hướng dẫn đúng khoá trang, tìm từ khoá ra đúng tab, Gemini chỉ nhận câu hỏi + hướng dẫn, lỗi API thì tự tìm từ khoá."""
import re, json
from pathlib import Path
import pytest
import erp_help_ai as H

ROOT = Path(__file__).resolve().parents[1]
ALL_PAGES = json.loads(re.search(r"^ALL_PAGES = (\[.*?\])", (ROOT / "streamlit_app.py").read_text(encoding="utf-8"), re.M)[1])

def secs(): return H.guide()[1]

@pytest.fixture(autouse=True)
def _reset_quota(): H._QUOTA["until"] = 0.0; yield; H._QUOTA["until"] = 0.0

def test_images_exist_and_not_sent_to_gemini():
    """Mọi dòng ảnh trỏ đúng file trong static/huong_dan; ảnh không nằm trong chữ gửi Gemini; ảnh nhỏ (<200KB)."""
    raw = (ROOT / "docs" / "HUONG_DAN_SU_DUNG.md").read_text(encoding="utf-8")
    raw = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
    files = re.findall(r"^!\[.*?\]\((.+?)\)\s*$", raw, re.M)
    assert len(files) >= 25
    for f in files:
        p = ROOT / "static" / "huong_dan" / f
        assert p.is_file() and p.stat().st_size < 200_000, f
    assert ".jpg" not in H.guide()[0]
    assert sum(len(x["imgs"]) for x in secs()) == len(files)

def test_guide_sections_use_real_pages():
    s = secs(); assert len(s) >= 15
    assert {x["page"] for x in s} - {"-"} <= set(ALL_PAGES)
    assert len(H.guide()[0]) < 30000   # gửi kèm mỗi câu hỏi: giữ gọn

MERGED = {"Báo cáo quản trị", "Invoice(HQ)", "Issue"}   # trang gộp vào trang khác (NAV_MERGED), hướng dẫn nằm ở trang chính
def test_every_page_has_guide():
    """Thêm tab mới mà quên viết hướng dẫn → đỏ (How to use không trả lời được)."""
    assert set(ALL_PAGES) - MERGED - {x["page"] for x in secs()} == set()

@pytest.mark.parametrize("q,page", [
    ("làm sao đặt hàng NCC", "Quản lý PO"), ("xuat hoa don cho khach", "Hóa đơn & Chứng từ"), ("trả tiền nhà cung cấp", "Hóa đơn & Chứng từ"),
    ("tạo báo giá mới", "Báo giá"), ("gắn tờ khai hải quan", "Tracking"), ("tạo biên bản giao hàng", "Tracking"),
    ("nhập chi phí", "Chi phí"), ("đổi mật khẩu", "-"), ("phân quyền người dùng", "Người dùng"), ("thêm khách hàng mới", "Master data"),
    ("ngân sách dự án", "Dự án"), ("khôi phục PO đã xoá", "Quản lý PO"), ("tồn kho", "Kho hàng")])
def test_keyword_search(q, page, monkeypatch):
    monkeypatch.setattr(H, "_secret", lambda n: "")
    hits = H.search(q, secs())
    assert (hits[0]["page"] if page == "-" else H.answer(q)["page"]) == page

def test_no_key_falls_back(monkeypatch):
    monkeypatch.setattr(H, "_secret", lambda n: "")
    a = H.answer("đặt hàng NCC", "Dashboard"); assert a["src"] == "kw" and a["page"] == "Quản lý PO"
    assert H.answer("xyzqw", "")["src"] == "none"

class R:
    def __init__(s, code, js): s.status_code, s._js, s.text = code, js, str(js)
    def json(s): return s._js
    def raise_for_status(s):
        if s.status_code >= 400: raise RuntimeError(s.status_code)

def test_gemini_payload_and_parse(monkeypatch):
    H.ask_gemini.clear(); H._GOOD.clear(); H._DEAD.clear(); sent = []
    def post(url, headers, json, timeout):
        sent.append((url, headers, json))
        if f"/models/{H.MODELS[0]}:" in url: return R(404, {})
        return R(200, {"candidates": [{"content": {"parts": [{"text": "1. Vào Quản lý PO\n2. Bấm 🏭 Đặt hàng NCC\nMỤC: Đặt hàng nhà cung cấp (PO NCC)\nTAB: Quản lý PO"}]}}]})
    monkeypatch.setattr(H.httpx, "post", post); monkeypatch.setattr(H, "_secret", lambda n: "K123" if n == "GEMINI_API_KEY" else "")
    a = H.answer("Làm sao đặt NCC?", "Việc của tôi")
    assert {k: a[k] for k in ("text", "page", "src")} == {"text": "1. Vào Quản lý PO\n2. Bấm 🏭 Đặt hàng NCC", "page": "Quản lý PO", "src": "ai"}
    assert [Path(f).name for f, _ in a["imgs"]] == ["dat_ncc_1.jpg", "dat_ncc_2.jpg"]   # ảnh đúng mục Gemini chọn
    assert [u.split("/models/")[1] for u, *_ in sent] == [f"{m}:generateContent" for m in H.MODELS[:2]]
    url, hd, body = sent[-1]
    assert hd == {"x-goog-api-key": "K123"} and "K123" not in url   # key không nằm trên URL
    assert body["contents"][0]["parts"][0]["text"] == "(Đang ở tab: Việc của tôi)\nLàm sao đặt NCC?"
    assert body["system_instruction"]["parts"][0]["text"].endswith(H.guide()[0])
    n = len(sent); H.answer("Làm sao đặt NCC?", "Việc của tôi"); assert len(sent) == n   # câu hỏi lặp lại: không gọi API lần 2

def test_gemini_error_falls_back(monkeypatch):
    H.ask_gemini.clear(); H._GOOD.clear(); H._DEAD.clear()
    monkeypatch.setattr(H.httpx, "post", lambda *a, **k: R(429, {}))
    monkeypatch.setattr(H, "_secret", lambda n: "K" if n == "GEMINI_API_KEY" else "")
    a = H.answer("xuất hóa đơn", ""); assert a["src"] == "kw" and a["page"] == "Hóa đơn & Chứng từ"

def test_secret_found_inside_section_and_reason(monkeypatch):
    """Dán key ở cuối file Secrets (rơi vào mục [..] cuối) vẫn đọc được; lỗi Google đổi thành lý do dễ hiểu."""
    class Sec(dict): pass
    monkeypatch.setattr(H.st, "secrets", Sec(supabase=Sec(url="u"), google_oauth=Sec(GEMINI_API_KEY=' "K9" ')))
    assert H._secret("GEMINI_API_KEY") == "K9"
    assert "key Gemini sai" in H.why("400 API key not valid. Please pass a valid API key.")
    assert "hết hạn mức" in H.why("429 Resource exhausted")
    H.ask_gemini.clear(); H._GOOD.clear(); H._DEAD.clear()
    monkeypatch.setattr(H.httpx, "post", lambda *a, **k: R(400, {"error": {"message": "API key not valid."}}))
    a = H.answer("xuất hóa đơn", ""); assert a["src"] == "kw" and "key Gemini sai" in a["err"]


def test_unknown_model_names_fall_back_to_listed_flash(monkeypatch):
    """Google bỏ tên model đặt sẵn (404) → hỏi danh sách model, dùng bản Flash mới nhất (bỏ image/tts/preview)."""
    H.ask_gemini.clear(); H._GOOD.clear(); H._DEAD.clear(); H.flash_models.clear(); urls = []
    listing = {"models": [{"name": "models/gemini-3.0-flash", "supportedGenerationMethods": ["generateContent"]},
                          {"name": "models/gemini-3.0-flash-image", "supportedGenerationMethods": ["generateContent"]},
                          {"name": "models/gemini-3.5-flash-preview-tts", "supportedGenerationMethods": ["generateContent"]},
                          {"name": "models/gemini-2.0-flash", "supportedGenerationMethods": ["generateContent"]},
                          {"name": "models/text-embedding-004", "supportedGenerationMethods": ["embedContent"]}]}
    def post(url, headers, json, timeout):
        urls.append(url)
        if "gemini-3.0-flash:" in url: return R(200, {"candidates": [{"content": {"parts": [{"text": "1. Bấm\nMỤC: Kho hàng và giá mua kho\nTAB: Kho hàng"}]}}]})
        return R(404, {})
    monkeypatch.setattr(H.httpx, "post", post)
    monkeypatch.setattr(H.httpx, "get", lambda *a, **k: R(200, listing))
    monkeypatch.setattr(H, "_secret", lambda n: "KEY1" if n == "GEMINI_API_KEY" else "")
    a = H.answer("tồn kho", "")
    assert a["src"] == "ai" and a["page"] == "Kho hàng" and "gemini-3.0-flash:" in urls[-1], urls
    assert H.flash_models("KEY1", "KEY1")[0] == "gemini-3.0-flash"


def test_thinking_off_retry_and_timeout(monkeypatch):
    """Anh Alex 16/11 'read operation timed out': tắt suy nghĩ cho nhanh; model không nhận tham số → gửi lại không kèm; quá chậm → báo rõ."""
    H.ask_gemini.clear(); H._GOOD.clear(); H._DEAD.clear(); sent = []
    ok = R(200, {"candidates": [{"content": {"parts": [{"text": "1. Bấm\nMỤC: -\nTAB: -"}]}}]})
    def post(url, headers, json, timeout):
        sent.append(json["generationConfig"].get("thinkingConfig"))
        return R(400, {"error": {"message": "thinking_level is not supported"}}) if sent[-1] else ok
    monkeypatch.setattr(H.httpx, "post", post)
    monkeypatch.setattr(H, "_secret", lambda n: "K" if n == "GEMINI_API_KEY" else "")
    assert H.answer("xuất hóa đơn", "")["src"] == "ai"
    assert sent == [{"thinkingBudget": 0}, None]
    assert H._think("gemini-3.5-flash-lite") == {"thinkingLevel": "minimal"}
    assert H._think("gemini-2.5-flash") == {"thinkingBudget": 0}
    H.ask_gemini.clear()
    def slow(*a, **k): raise H.httpx.ReadTimeout("The read operation timed out")
    monkeypatch.setattr(H.httpx, "post", slow)
    a = H.answer("xuất hóa đơn", ""); assert a["src"] == "kw" and "quá chậm" in a["err"]


def test_gemini_says_no_info_but_guide_has_it(monkeypatch):
    """Anh Alex 16/11: hỏi 'chưa có biên bản giao hàng cần làm gì?' → Gemini nói 'Chưa có trong hướng dẫn' dù có mục → hiện mục đó.
    Mục khớp từ khoá được đưa lên đầu prompt cho Gemini."""
    H.ask_gemini.clear(); H._GOOD.clear(); H._DEAD.clear(); sent = []
    def post(url, headers, json, timeout):
        sent.append(json["system_instruction"]["parts"][0]["text"])
        return R(200, {"candidates": [{"content": {"parts": [{"text": "Chưa có trong hướng dẫn. Bạn vui lòng hỏi Giám đốc hoặc Admin.\nMỤC: -\nTAB: -"}]}}]})
    monkeypatch.setattr(H.httpx, "post", post)
    monkeypatch.setattr(H, "_secret", lambda n: "K" if n == "GEMINI_API_KEY" else "")
    a = H.answer("chưa có biên bản giao hàng cần làm gì?", "")
    assert a["src"] == "kw" and a["page"] == "Tracking" and "biên bản" in a["text"] and not a["err"] and a["imgs"]
    assert "MỤC LIÊN QUAN NHẤT" in sent[0] and sent[0].index("Giao hàng cho khách và biên bản giao") < sent[0].index("TOÀN BỘ HƯỚNG DẪN")

def test_outside_question_uses_google_search(monkeypatch):
    import erp_web_search as W
    H.ask_gemini.clear(); W._cached.clear(); H._GOOD.clear(); sent = []
    web = {"candidates": [{"content": {"parts": [{"text": "SMC MXQ12-20 nặng khoảng 0,3 kg."}]},
            "groundingMetadata": {"groundingChunks": [{"web": {"uri": "https://x/r1", "title": "smcworld.com"}}, {"web": {"uri": "https://x/r2", "title": "smcworld.com"}}],
                                  "searchEntryPoint": {"renderedContent": "<div>chip</div>"}}}]}
    def post(url, headers, json, timeout):
        sent.append(json)
        return R(200, web if json.get("tools") else {"candidates": [{"content": {"parts": [{"text": "WEB"}]}}]})
    monkeypatch.setattr(H.httpx, "post", post); monkeypatch.setattr(H, "_secret", lambda n: "K" if n == "GEMINI_API_KEY" else "")
    a = H.answer("Cân nặng xi lanh SMC MXQ12-20?", "Báo giá")
    assert a["src"] == "web" and "0,3 kg" in a["text"] and a["sources"] == [("smcworld.com", "https://x/r1")] and a["chips"]
    wb = sent[-1]
    assert wb["tools"] == [{"google_search": {}}] and wb["contents"][0]["parts"][0]["text"] == "Cân nặng xi lanh SMC MXQ12-20?"
    assert H.guide()[0][:200] not in str(wb)   # không gửi cả file hướng dẫn lên lượt tìm web
    n = len(sent); H.answer("Cân nặng xi lanh SMC MXQ12-20?", "Báo giá"); assert len(sent) == n   # lặp lại: cache, 0 gọi API

def test_app_question_does_not_search_web(monkeypatch):
    H.ask_gemini.clear(); sent = []
    def post(url, headers, json, timeout):
        sent.append(json); return R(200, {"candidates": [{"content": {"parts": [{"text": "1. Bấm 🏭 Đặt hàng NCC\nMỤC: -\nTAB: Quản lý PO"}]}}]})
    monkeypatch.setattr(H.httpx, "post", post); monkeypatch.setattr(H, "_secret", lambda n: "K" if n == "GEMINI_API_KEY" else "")
    assert H.answer("Làm sao đặt NCC?", "Việc của tôi")["src"] == "ai" and not any(j.get("tools") for j in sent)

def test_web_error_falls_back_to_keywords(monkeypatch):
    import erp_web_search as W
    H.ask_gemini.clear(); W._cached.clear()
    def post(url, headers, json, timeout):
        return R(429, {"error": {"message": "quota"}}) if json.get("tools") else R(200, {"candidates": [{"content": {"parts": [{"text": "WEB"}]}}]})
    monkeypatch.setattr(H.httpx, "post", post); monkeypatch.setattr(H, "_secret", lambda n: "K" if n == "GEMINI_API_KEY" else "")
    a = H.answer("Làm sao đặt hàng NCC tỷ giá?", "")
    assert a["src"] == "kw" and "hạn mức" in a["err"]

def test_web_module_lazy():
    import subprocess, sys
    out = subprocess.run([sys.executable, "-c", "import sys, erp_help_ai; print('erp_web_search' in sys.modules)"], capture_output=True, text=True, cwd=str(Path(H.__file__).parent))
    assert out.stdout.strip() == "False"   # không import lúc tải app

GROUND = {"candidates": [{"content": {"parts": [{"text": "J70650978C: linh kiện hãng X, nặng 0,1 kg."}]},
          "groundingMetadata": {"groundingChunks": [{"web": {"uri": "https://x/p", "title": "maker.com"}}]}}]}

@pytest.mark.parametrize("q,code", [("J70650978C", True), ("6ES7214-1AG40-0XB0 cân nặng?", True), ("tìm MXQ12-20", True),
                                    ("Làm sao đặt hàng NCC?", False), ("xuất hóa đơn cho khách", False), ("PO", False)])
def test_is_code(q, code): assert H.is_code(q) == code

def test_part_number_goes_straight_to_google(monkeypatch):
    import erp_web_search as W
    H.ask_gemini.clear(); W._cached.clear(); sent = []
    def post(url, headers, json, timeout): sent.append(json); return R(200, GROUND)
    monkeypatch.setattr(H.httpx, "post", post); monkeypatch.setattr(H, "_secret", lambda n: "K" if n == "GEMINI_API_KEY" else "")
    a = H.answer("J70650978C", "Báo giá")
    assert a["src"] == "web" and "0,1 kg" in a["text"] and len(sent) == 1 and sent[0]["tools"] == [{"google_search": {}}]

def test_overloaded_model_tries_next(monkeypatch):
    H.ask_gemini.clear(); H._GOOD.clear(); seen = []
    def post(url, headers, json, timeout):
        m = url.split("/models/")[1].split(":")[0]; seen.append(m)
        if m == H.MODELS[0]: return R(503, {"error": {"message": "The model is overloaded."}})
        return R(200, {"candidates": [{"content": {"parts": [{"text": "1. Bấm 🏭 Đặt hàng NCC\nMỤC: -\nTAB: Quản lý PO"}]}}]})
    monkeypatch.setattr(H.httpx, "post", post); monkeypatch.setattr(H, "_secret", lambda n: "K" if n == "GEMINI_API_KEY" else "")
    a = H.answer("Làm sao đặt NCC?", "")
    assert a["src"] == "ai" and seen[0] == H.MODELS[0] and len(seen) == 2

def test_web_overloaded_tries_next_model(monkeypatch):
    import erp_web_search as W
    H.ask_gemini.clear(); W._cached.clear(); H._GOOD.clear(); seen = []
    def post(url, headers, json, timeout):
        m = url.split("/models/")[1].split(":")[0]; seen.append(m)
        return R(503, {"error": {"message": "overloaded"}}) if m == W.MODELS[0] else R(200, GROUND)
    monkeypatch.setattr(H.httpx, "post", post); monkeypatch.setattr(H, "_secret", lambda n: "K" if n == "GEMINI_API_KEY" else "")
    assert H.answer("J70650978C", "")["src"] == "web" and seen[:2] == list(W.MODELS[:2])

def test_all_busy_falls_back_with_reason(monkeypatch):
    import erp_web_search as W
    H.ask_gemini.clear(); W._cached.clear()
    monkeypatch.setattr(H.httpx, "post", lambda *a, **k: R(503, {"error": {"message": "overloaded"}}))
    monkeypatch.setattr(H, "_secret", lambda n: "K" if n == "GEMINI_API_KEY" else "")
    a = H.answer("xuất hóa đơn cho khách", "")
    assert a["src"] == "kw" and "quá tải" in a["err"]

def test_quota_out_stops_calls_and_gives_google_link(monkeypatch):
    import erp_web_search as W
    H.ask_gemini.clear(); W._cached.clear(); H._GOOD.clear(); n = []
    def post(*a, **k): n.append(1); return R(429, {"error": {"message": "Quota exceeded for GenerateRequestsPerDayPerProjectPerModel-FreeTier"}})
    monkeypatch.setattr(H.httpx, "post", post); monkeypatch.setattr(H, "_secret", lambda n_: "K" if n_ == "GEMINI_API_KEY" else "")
    a = H.answer("J70650978C", "")
    assert len(n) == 2 and a["src"] == "none" and "billing" in a["err"] and "Mở Google" in a["text"]   # 1 model + 1 dự phòng rồi dừng
    assert H.quota_out() and H._QUOTA["until"] - __import__("time").time() > 3000   # hết hạn mức ngày → nghỉ 1 giờ
    H.answer("xuất hóa đơn cho khách", ""); w = W.web_search("J70650978C")
    assert len(n) == 2 and w["url"] == "https://www.google.com/search?q=J70650978C"   # đang hết hạn mức: 0 lần gọi thêm

def test_quota_per_minute_short_pause():
    H.mark_quota(RuntimeError("429 Resource exhausted")); import time
    assert 0 < H._QUOTA["until"] - time.time() <= 60
