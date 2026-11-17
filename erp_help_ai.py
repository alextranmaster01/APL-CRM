"""❓ Hỏi cách dùng (16/11 anh Alex): trả lời từ docs/HUONG_DAN_SU_DUNG.md.
Có GEMINI_API_KEY (Streamlit Secrets) → hỏi Gemini Flash qua HTTP; không có key / lỗi mạng → tìm từ khoá trong file hướng dẫn.
CHỈ gửi câu hỏi + file hướng dẫn lên Gemini (bản miễn phí Google được dùng dữ liệu): không gửi khách, giá, PO hay dữ liệu DB."""
import math, re, unicodedata, time
from pathlib import Path
import httpx
import streamlit as st

GUIDE = Path(__file__).with_name("docs") / "HUONG_DAN_SU_DUNG.md"
IMG_DIR = Path(__file__).with_name("static") / "huong_dan"   # ảnh chụp bằng tests-audit/e2e_ask_apl/chup_anh_huong_dan.py
# Flash trước (lite + suy nghĩ tối thiểu hay trả "chưa có trong hướng dẫn" dù có – anh Alex 16/11), lite để dự phòng
MODELS = ("gemini-2.5-flash", "gemini-flash-latest", "gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite")
API = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
MAX_Q = 300
_STOP = {"lam", "sao", "the", "nao", "cach", "o", "dau", "toi", "muon", "can", "duoc", "khong", "co", "va", "cho", "cua", "la", "de", "thi",
         "mot", "nhung", "cac", "nay", "do", "khi", "gi", "bao", "nhieu", "minh", "em", "anh", "chi", "ban", "hoi", "voi", "tren", "trong"}

def fold(s):
    s = unicodedata.normalize("NFD", str(s or "").lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")

def _words(s):
    return [w for w in re.findall(r"[a-z0-9]+", fold(s)) if len(w) > 1 and w not in _STOP]

@st.cache_data(show_spinner=False)
def load_guide(path=str(GUIDE), mtime=0.0):
    """-> (toàn văn gửi Gemini – đã bỏ dòng ảnh, [{page, title, text, imgs}]). Cache theo mtime: sửa file hướng dẫn là tự đọc lại.
    Ảnh: dòng ![chú thích](tên.jpg) trong mục → static/huong_dan/tên.jpg (ảnh chỉ hiện trong app, không gửi lên Gemini)."""
    raw = Path(path).read_text(encoding="utf-8")
    raw = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
    img = re.compile(r"^!\[(.*?)\]\((.+?)\)\s*$", re.M)
    secs = []
    for m in re.finditer(r"^## *([^|\n]+?) *\| *(.+?)\n(.*?)(?=^## |\Z)", raw, flags=re.M | re.S):
        secs.append({"page": m[1].strip(), "title": m[2].strip(), "text": img.sub("", m[3]).strip(),
                     "imgs": [(str(IMG_DIR / f), c) for c, f in img.findall(m[3]) if (IMG_DIR / f).is_file()]})
    return re.sub(r"\n{3,}", "\n\n", img.sub("", raw)).strip(), secs

def guide():
    try: return load_guide(str(GUIDE), GUIDE.stat().st_mtime)
    except Exception: return "", []

def search(q, secs, k=2):
    """Tìm mục hợp nhất: từ trùng (bỏ dấu) nhân độ hiếm (từ có ở ít mục nặng hơn); tên trang ×2, tiêu đề ×3, thân ×1; cặp từ liền nhau +1."""
    qw = list(dict.fromkeys(_words(q)))
    if not qw: return []
    docs = [(set(_words(x["page"])), set(_words(x["title"])), " ".join(_words(x["text"]))) for x in secs]
    full = [p | t | set(b.split()) for p, t, b in docs]
    idf = {w: math.log(1 + len(secs) / (1 + sum(w in f for f in full))) for w in qw}
    pairs = [" ".join(p) for p in zip(qw, qw[1:])]
    out = []
    for x, (pw, tw, btxt), f in zip(secs, docs, full):
        bset = set(btxt.split())
        title_text = " ".join(_words(x["title"]))
        # Vietnamese compounds such as 'thanh toán' must outrank an isolated
        # 'thanh' in 'thanh đầu app'. Apply to every topic, not one FAQ.
        sc = sum(idf[w] * (2 * (w in pw) + 3 * (w in tw) + (w in bset)) for w in qw) + 4 * sum(p in btxt or p in title_text for p in pairs)
        if sc: out.append((sc, x))
    return [x for _, x in sorted(out, key=lambda t: -t[0])[:k]]

PROMPT = ("Bạn là trợ lý hướng dẫn dùng phần mềm APL CRM (công ty bán máy móc tự động hoá, bán dẫn). "
          "Chỉ dựa vào HƯỚNG DẪN bên dưới. Trả lời tiếng Việt, ngắn gọn (tối đa 120 từ), dạng các bước đánh số 1. 2. 3., "
          "ghi rõ tab › tab con › tên nút. Không bịa nút hay tab không có trong hướng dẫn; không biết thì nói chưa có trong hướng dẫn và gợi ý hỏi Giám đốc/Admin. "
          "Câu hỏi KHÔNG phải cách dùng app (kiến thức bên ngoài: thông số/cân nặng part number, mã HS, thuế, tỷ giá, hãng, tin tức...) "
          "= chỉ trả đúng 1 chữ WEB, không gì khác. "
          "Câu hỏi dạng tình huống (vd 'chưa có biên bản giao hàng', 'PO bị trễ') = hỏi cách làm việc đó: tìm mục liên quan và hướng dẫn. "
          "Chưa rõ đối tượng hoặc thao tác thì hỏi một câu làm rõ, không trả hướng dẫn của một trang không liên quan. "
          "Hai dòng cuối cùng ghi đúng dạng 'MỤC: <tiêu đề>' (phần sau dấu | của mục '## <khoá trang> | <tiêu đề>' "
          "hợp nhất, chép y nguyên) và 'TAB: <khoá trang>' của mục đó (không có thì 'MỤC: -' và 'TAB: -').\n\nHƯỚNG DẪN:\n")

def _think(model):
    """Tắt/giảm 'suy nghĩ' cho nhanh (anh Alex 16/11: bị ngắt 25s). 2.x: budget 0; 3.x/latest: mức thấp nhất."""
    if re.search(r"2\.5", model): return {"thinkingBudget": 0}
    return {"thinkingLevel": "minimal" if "flash" in model else "low"}

_REPLACEMENTS = {}  # server-advertised replacements for retired model IDs


def _post(key, model, body, timeout):
    """None = model không có (404). Tham số suy nghĩ không hợp model (400) → gửi lại không kèm."""
    for cfg in (_think(model), None):
        b = {**body, "generationConfig": {**body["generationConfig"], **({"thinkingConfig": cfg} if cfg else {})}}
        r = httpx.post(API.format(model), headers={"x-goog-api-key": key}, json=b, timeout=timeout)
        if r.status_code == 400 and cfg and "API key" not in r.text and "think" in r.text.lower(): continue
        break
    if r.status_code == 404:
        try:
            message = r.json().get("error", {}).get("message", "")
            replacement = re.search(r"(?:use|switch to)\s+models/(gemini-[a-zA-Z0-9._-]+)", message, re.I)
            if replacement and replacement[1] != model:
                _REPLACEMENTS[model] = replacement[1]
        except (ValueError, TypeError): pass
        return None
    if r.status_code >= 400:   # giữ lời Google để báo lý do (không chứa key)
        try: msg = r.json().get("error", {}).get("message", "")
        except Exception: msg = ""
        raise RuntimeError(f"{r.status_code} {msg.replace(key, '<REDACTED>')}"[:200])
    return "".join(p.get("text", "") for p in (r.json().get("candidates") or [{}])[0].get("content", {}).get("parts", []))

@st.cache_data(show_spinner=False, ttl=86400)
def flash_models(_key, kh=""):
    """Google hay đổi/bỏ tên model → hỏi danh sách model của key (1 lần/ngày), lấy các bản Flash chat được, mới nhất trước.
    kh = vài ký tự cuối key chỉ để đổi key là hỏi lại."""
    r = httpx.get(API.rsplit("/models/", 1)[0] + "/models", headers={"x-goog-api-key": _key}, params={"pageSize": 1000}, timeout=5)
    if r.status_code >= 400:
        try: msg = r.json().get("error", {}).get("message", "")
        except Exception: msg = ""
        raise RuntimeError(f"{r.status_code} {msg}"[:200])
    bad = ("image", "tts", "audio", "live", "embed", "vision", "exp", "preview", "thinking", "computer")
    names = [m["name"].split("/", 1)[-1] for m in r.json().get("models", [])
             if "generateContent" in (m.get("supportedGenerationMethods") or []) and "gemini" in m.get("name", "")]
    ok = [n for n in names if not any(b in n for b in bad)] or names
    ver = lambda n: tuple(float(x) for x in re.findall(r"\d+(?:\.\d+)?", n)[:1] or [0])
    return sorted(ok, key=lambda n: ("flash" in n, "lite" in n, ver(n), "latest" in n), reverse=True)


def model_diagnostics():
    """Admin-only service metadata; never returns keys, headers, or customer data."""
    key = _secret("GEMINI_API_KEY")
    if not key: return {"status": "missing_key"}
    try:
        r = httpx.get(API.rsplit("/models/", 1)[0] + "/models",
                      headers={"x-goog-api-key": key}, params={"pageSize": 1000}, timeout=5)
        if r.status_code != 200: return {"status": r.status_code}
        models = r.json().get("models", [])
        result = {"status": 200, "listed": len(models), "cached_unavailable": len(_DEAD),
                  "chat_models": [m.get("name", "") for m in models if "generateContent" in (m.get("supportedGenerationMethods") or [])][:15]}
        probes = {}   # 17/11: thử đúng các model app dùng + Google Search, ghi lỗi thật của Google
        for name, m, extra in (("hoi_dap", MODELS[0], {}), ("du_phong", "gemini-flash-lite-latest", {}),
                               ("google_search", MODELS[0], {"tools": [{"google_search": {}}]})):
            pr = httpx.post(API.format(m), headers={"x-goog-api-key": key}, timeout=15,
                            json={"contents": [{"parts": [{"text": "Reply with one word: OK"}]}],
                                  "generationConfig": {"maxOutputTokens": 64, "thinkingConfig": _think(m)}, **extra})
            try: d = pr.json()
            except Exception: d = {"error": {"message": str(getattr(pr, "text", ""))[:200]}}
            probes[name] = {"model": m, "status": pr.status_code} | (
                {"error": str(d.get("error", {}).get("message", "")).replace(key, "<REDACTED>")[:240]} if pr.status_code != 200 else {})
        result["probes"] = probes
        result["generate_status"] = probes["hoi_dap"]["status"]
        if "error" in probes["hoi_dap"]: result["generate_error"] = probes["hoi_dap"]["error"]
        return result
    except httpx.TimeoutException: return {"status": "timeout"}
    except Exception: return {"status": "connection_failed"}

_GOOD, _DEAD = [], set()   # last working model / observed 404s (diagnostics only)

@st.cache_data(show_spinner=False, ttl=7 * 86400, max_entries=300)
def ask_gemini(q, page_now, guide_txt, _key, model="", timeout=None):
    """Câu hỏi giống nhau dùng lại câu trả lời (đỡ gọi API). -> (chữ, khoá trang | None, tiêu đề mục | None). Lỗi → ném lỗi cho nơi gọi tự fallback."""
    timeout = timeout or httpx.Timeout(30, connect=5, write=5, pool=5)
    deadline = time.monotonic() + 60
    body = {"system_instruction": {"parts": [{"text": PROMPT + guide_txt}]},
            "contents": [{"role": "user", "parts": [{"text": f"(Đang ở tab: {page_now})\n{q}"}]}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 1024}}
    txt, timed_out, seen = None, 0, set()
    busy = []
    last_timeout = None
    def _try(ms):
        nonlocal txt, timed_out, last_timeout
        pending = list(ms)
        while pending and len(seen) < 8:
            m = pending.pop(0)
            m = str(m).strip().removeprefix("models/")
            # A prior 404 is not permanent: aliases, API permissions and service
            # availability can change between questions. Only dedupe this request.
            if m in seen: continue
            remaining = deadline - time.monotonic()
            if remaining <= 1: raise httpx.ReadTimeout("Gemini request budget exhausted")
            seen.add(m)
            base = timeout if isinstance(timeout, httpx.Timeout) else httpx.Timeout(timeout)
            phase = min(5.0, remaining / 4)
            request_timeout = httpx.Timeout(min(base.read or 30, max(.1, remaining - 3 * phase)),
                                           connect=min(base.connect or 5, phase),
                                           write=min(base.write or 5, phase), pool=min(base.pool or 5, phase))
            try: txt = _post(_key, m, body, request_timeout)
            except RuntimeError as exc:   # 17/11: 503 quá tải / 429 hết hạn mức của 1 model → thử model khác, không bỏ cuộc ngay
                if not str(exc)[:3] in ("429", "500", "502", "503", "504"): raise
                busy.append(exc); _GOOD[:] = [n for n in _GOOD if n != m]
                if len(busy) >= 2: raise exc   # tối đa 1 model dự phòng: không đốt thêm hạn mức
                recovery = next((n for n in ("gemini-flash-lite-latest", "gemini-2.5-flash-lite", "gemini-flash-latest") if n not in seen and n not in pending), None)
                if recovery: pending.insert(0, recovery)
                continue
            except httpx.TimeoutException as exc:
                timed_out += 1
                last_timeout = exc
                _GOOD[:] = [name for name in _GOOD if name != m]
                if timed_out >= 2: raise
                # One recovery only; do not make the user repeat the same question.
                recovery = next((n for n in ("gemini-3.5-flash-lite", "gemini-flash-lite-latest") if n not in seen), None)
                if recovery: pending.insert(0, recovery)
                continue
            if txt is not None:
                _DEAD.discard(m)
                _GOOD[:] = [m]
                return True
            _DEAD.add(m)   # 404 → nhớ, lần sau bỏ qua
            replacement = _REPLACEMENTS.get(m)
            if replacement and replacement not in seen: pending.insert(0, replacement)
        return False
    if not _try(dict.fromkeys(([model] if model else []) + _GOOD[:1] + list(MODELS))):
        if deadline - time.monotonic() <= 6:
            raise last_timeout or httpx.ReadTimeout("Gemini request budget exhausted")
        if not busy: _try(flash_models(_key, _key[-4:])[:3])   # tên đặt sẵn không còn → hỏi Google danh sách model
    if txt is None:
        if busy: raise busy[-1]
        if last_timeout: raise last_timeout
        raise RuntimeError("Không có model Gemini nào dùng được")
    tags = {}
    def _tag(mm):
        tags[fold(mm[1])[:2]] = mm[2].strip(" *`'\"")
        return ""
    body_txt = re.sub(r"(?im)^\s*\**\s*(MỤC|MUC|TAB)\s*:\s*(.+?)\s*$", _tag, txt).strip()
    page, title = tags.get("ta"), tags.get("mu")
    return body_txt, (None if page in (None, "-") else page), (None if title in (None, "-") else title)

def _page(hits):
    """Mục chung ("-") không có tab → lấy tab của mục kế tiếp để vẫn có nút mở tab."""
    if not hits: return None
    if hits[0]["page"] != "-": return hits[0]["page"]
    named = fold(hits[0]["text"])   # ưu tiên tab được nhắc tên trong mục chung đó
    return next((h["page"] for h in hits if h["page"] != "-" and fold(h["page"]) in named), None) or \
           next((h["page"] for h in hits if h["page"] != "-"), None)

def _secret(name):
    """Tìm ở cấp ngoài cùng, không thấy thì tìm trong các mục [..] (dán key ở cuối file Secrets là rơi vào mục cuối)."""
    try:
        v = st.secrets.get(name, "")
        if not v:
            v = next((sec.get(name) for sec in st.secrets.values() if hasattr(sec, "get") and sec.get(name)), "")
        return str(v or "").strip().strip('"').strip()
    except Exception: return ""

_QUOTA = {"until": 0.0}   # 17/11: hết hạn mức → nhớ trong tiến trình, không gọi Gemini lại cho tới khi hết hạn chờ

def quota_out():
    return time.time() < _QUOTA["until"]

def mark_quota(err):
    """429: hạn mức theo phút → nghỉ 60s; theo ngày → nghỉ 1 giờ."""
    e = str(err)
    if e.startswith("429"): _QUOTA["until"] = time.time() + (3600 if re.search(r"per ?day|daily|PerDay", e, re.I) else 60)

def google_url(q):
    from urllib.parse import quote_plus
    return "https://www.google.com/search?q=" + quote_plus((q or "").strip())

QUOTA_MSG = "Gemini hết hạn mức miễn phí – Admin bật thanh toán (billing) cho key ở aistudio.google.com để dùng không giới hạn"

def why(err):
    """Lý do Gemini chưa chạy, bằng chữ dễ hiểu (hiện nhỏ dưới câu trả lời)."""
    e = str(err)
    if isinstance(err, httpx.TimeoutException): return "Gemini trả lời quá chậm (vượt thời gian chờ sau khi thử model dự phòng); đang hiển thị hướng dẫn có sẵn"
    if not e: return ""
    if "API key not valid" in e or e.startswith("400"): return "key Gemini sai – dán lại đúng key trong Secrets rồi Reboot app"
    if e.startswith("429"): return QUOTA_MSG
    if e.startswith("403"): return "key Gemini bị chặn hoặc chưa bật Gemini API cho project của key"
    if e.startswith("timeout"): return "Gemini trả lời quá chậm, thử hỏi lại"
    if e.startswith(("500", "502", "503", "504")): return "dịch vụ Gemini tạm thời lỗi hoặc quá tải; đang hiển thị hướng dẫn có sẵn"
    if "Không có model Gemini" in e: return "không có model Gemini dùng được"
    return "không kết nối được Gemini (" + e[:80] + ")"

def _no_info(a):
    f = fold(a or "")
    return "chua co trong huong dan" in f or "khong co trong huong dan" in f

_CODE = re.compile(r"^(?=[A-Za-z0-9._/#-]*\d)(?=[A-Za-z0-9._/#-]*[A-Za-z])[A-Za-z0-9][A-Za-z0-9._/#-]{3,}$")

def is_code(q):
    """Câu hỏi là (hoặc chứa) mã hàng/part number: chuỗi ≥4 ký tự có cả chữ lẫn số (J70650978C, 6ES7214-1AG40-0XB0, MXQ12-20)."""
    toks = re.findall(r"\S+", q or "")
    return 0 < len(toks) <= 8 and any(_CODE.match(t.strip(",.;:?!()\"'")) for t in toks)

def _strong(q, hits):
    """Có mục hướng dẫn khớp rõ (≥2 từ của câu hỏi nằm trong mục) → vẫn là câu hỏi cách dùng app."""
    if not hits: return False
    w = set(_words(q)); h = hits[0]
    return len(w & set(_words(h["page"] + " " + h["title"] + " " + h["text"]))) >= 2

def _web(q, page_now=""):
    import erp_web_search as W   # import lười: không nặng lúc tải app
    return W.web_search(q)

def answer(q, page_now=""):
    """-> {text, page, src: 'ai'|'kw'|'none'}."""
    q = (q or "").strip()[:MAX_Q]
    txt, secs = guide()
    hits = search(q, secs, 4)
    key = _secret("GEMINI_API_KEY")
    err = "" if key else "chưa thấy GEMINI_API_KEY trong Secrets"
    if key and quota_out(): key, err = "", QUOTA_MSG   # đang hết hạn mức: 0 lần gọi API, trả từ khoá + link Google
    if key and is_code(q) and not _strong(q, hits):   # 17/11 anh Alex: gõ mã hàng/part number → đi thẳng Google, không hỏi hướng dẫn
        r = _web(q, page_now)
        if r.get("src") == "web": return r
        err = r["err"]
    elif key and txt:
        try:
            rel = "".join(f"## {h['page']} | {h['title']}\n{h['text']}\n\n" for h in hits[:3])
            ctx = (f"MỤC LIÊN QUAN NHẤT (tìm theo từ khoá):\n{rel}TOÀN BỘ HƯỚNG DẪN:\n" if rel else "") + txt
            a, pg, ti = ask_gemini(q, page_now, ctx, key, _secret("GEMINI_MODEL"))
            if re.fullmatch(r"\W*WEB\W*", a or "", re.I) or (_no_info(a) and not hits):   # câu hỏi ngoài app → Google Search
                w = _web(q, page_now)
                if "err" not in w: return w
                err, a = w["err"], ""
            if hits and _no_info(a): a = ""   # Gemini nói "chưa có" nhưng hướng dẫn có mục khớp → hiện mục đó
            sec = next((x for x in secs if ti and fold(ti) in (fold(x["title"]), fold(x["page"] + " | " + x["title"]))), None) or \
                  next((x for x in secs if ti and fold(ti)[:20] in fold(x["title"])), None) or (hits[0] if hits else None)
            if a: return {"text": a, "page": pg or (sec["page"] if sec and sec["page"] != "-" else _page(hits)), "src": "ai",
                          "imgs": sec["imgs"] if sec else []}
        except Exception as e:
            mark_quota(e); err = why(e)   # hết hạn mức / mạng lỗi / key sai → tìm từ khoá + báo lý do
            if not hits and not quota_out():   # hướng dẫn không có gì → thử Google (model khác, có thể còn chạy)
                r = _web(q, page_now)
                if r.get("src") == "web": return r
    if not hits:
        t = ("Mã hàng này không có trong hướng dẫn app – bấm 🔎 Mở Google bên dưới để tra." if is_code(q) else
             "Chưa tìm thấy trong hướng dẫn. Thử gõ khác (vd: \"đặt hàng NCC\", \"xuất hóa đơn\"), bấm 🔎 Mở Google, hoặc hỏi Giám đốc/Admin.")
        return {"text": t, "page": None, "src": "none", "err": err}
    h = hits[0]
    return {"text": f"**{h['title']}**\n\n{h['text']}", "page": _page(hits), "src": "kw", "err": err, "imgs": h["imgs"]}

# Nút nổi góc dưới phải (anh Alex 16/11): bình thường mờ + thu về ✨, rê chuột / bấm thì hiện rõ chữ. Không nhảy (chỉ đổi mờ/rộng).
CSS = """<style>
.st-key-crm_ask_fab{position:fixed;right:18px;bottom:72px;z-index:999;width:auto!important}
.st-key-crm_ask_fab button{border-radius:999px!important;height:44px;min-height:44px;min-width:44px;padding:0 12px;gap:0;white-space:nowrap;
  opacity:.38;box-shadow:0 4px 16px rgba(0,0,0,.18);transition:opacity .2s}
.st-key-crm_ask_fab button [data-testid=stMarkdownContainer]{max-width:0;overflow:hidden;transition:max-width .25s,margin .25s}
.st-key-crm_ask_fab button p{white-space:nowrap;font-weight:600}
.st-key-crm_ask_fab:hover button,.st-key-crm_ask_fab button:focus-visible{opacity:1}
.st-key-crm_ask_fab:hover button [data-testid=stMarkdownContainer],.st-key-crm_ask_fab button:focus-visible [data-testid=stMarkdownContainer]{max-width:160px;margin-left:6px}
@media print{.st-key-crm_ask_fab{display:none}}
</style>"""

@st.dialog("✨ How to use", width="large")
def _ask_dialog(nav_pages, labels, page_now):
    """Hộp hỏi = fragment: bấm Hỏi chỉ chạy lại hộp này, không chạy lại cả app."""
    with st.form("help_ask_f", border=False, enter_to_submit=True):
        q = st.text_input("Hỏi", key=f"help_q{st.session_state.get('_help_open', 0)}", max_chars=MAX_Q, placeholder="Vd: Làm sao đặt hàng NCC?", label_visibility="collapsed")
        if st.form_submit_button("Hỏi", type="primary") and q.strip():
            with st.spinner("Đang tìm câu trả lời…"):
                st.session_state["_help_ans"] = {**answer(q, labels.get(page_now, page_now)), "q": q}
    a = st.session_state.get("_help_ans")
    if not a:
        st.caption("Hỏi cách dùng app, hoặc hỏi kiến thức ngoài (spec, cân nặng part number…) – tự tìm trên Google. Không gõ tên khách, giá hay số liệu."); return
    if a["src"] == "web":
        import erp_web_search as W
        W.show(a); return
    st.markdown(a["text"])
    pg = a.get("page")
    if pg in nav_pages and pg != page_now and st.button(f"➡ Mở tab {labels.get(pg, pg)}", key="help_go", type="primary"):
        st.session_state["_pending_nav"] = pg; st.rerun()   # chạy lại cả app → hộp tự đóng, sang đúng tab
    if a["src"] != "ai": st.caption("Tìm theo từ khoá trong hướng dẫn" + (f" · Gemini chưa chạy: {a['err']}" if a.get("err") else "."))
    if a.get("q") and (quota_out() or not _secret("GEMINI_API_KEY")):   # hết hạn mức: mở Google sẵn từ khoá, 0 lần gọi API
        st.link_button("🔎 Mở Google tìm: " + a["q"][:40], google_url(a["q"]))
    elif a.get("q") and st.button("🌐 Tìm thêm trên Google", key="help_web", type="tertiary"):
        import erp_web_search as W
        with st.spinner("Đang tìm trên Google…"):
            w = W.web_search(a["q"])
        if "err" in w:
            st.caption("Chưa tìm được trên Google: " + w["err"]); st.link_button("🔎 Mở Google tìm: " + a["q"][:40], google_url(a["q"]))
        else: st.session_state["_help_ans"] = {**w, "q": a["q"]}; st.rerun(scope="fragment")
    if a["src"] != "ai" and "Người dùng" in nav_pages:
        if st.button("Kiểm tra kết nối Gemini", key="help_check_gemini"):
            st.json(model_diagnostics(), expanded=True)
    for i, (path, cap) in enumerate(a.get("imgs") or [], 1):   # ảnh thật từng bước, số đỏ trên ảnh = thứ tự bấm
        st.image(path, caption=(f"Ảnh {i}: " if len(a["imgs"]) > 1 else "") + cap)

def render(nav_pages, labels=None, page_now=""):
    """Nút nổi ✨ How to use. Không gọi DB; chỉ gọi API khi bấm Hỏi."""
    labels = labels or {}
    st.markdown(CSS, unsafe_allow_html=True)
    with st.container(key="crm_ask_fab"):
        if st.button("How to use", icon="✨", key="ask_fab_btn"):
            # anh Alex 16/11: mỗi lần mở là hộp trống, không hiện lại câu hỏi/câu trả lời cũ (cache API vẫn giữ để đỡ gọi Gemini)
            st.session_state.pop("_help_ans", None)
            st.session_state["_help_open"] = st.session_state.get("_help_open", 0) + 1   # ô hỏi key mới → trống thật
            _ask_dialog(nav_pages, labels, page_now)


