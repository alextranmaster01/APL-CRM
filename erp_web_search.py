"""🌐 Tìm trên Google qua Gemini (tool google_search, cùng GEMINI_API_KEY) – anh Alex 17/11.
Hàm dùng chung: ✨ How to use (câu hỏi ngoài app) + tra spec/cân nặng theo part number (kênh nhập khẩu...).
Nhẹ: chỉ import khi người dùng hỏi; câu hỏi lặp lại dùng cache 1 ngày (không gọi API).
CHỈ gửi câu hỏi người dùng gõ, không gửi dữ liệu DB (khách, giá, PO)."""
import re
from urllib.parse import urlparse
import streamlit as st

MODELS = ("gemini-2.5-flash", "gemini-flash-latest", "gemini-2.5-flash-lite", "gemini-flash-lite-latest")
SYS = ("Bạn là trợ lý của công ty kinh doanh máy móc tự động hoá, bán dẫn tại Việt Nam. Dùng Google Search để trả lời. "
       "Trả lời tiếng Việt, ngắn gọn (tối đa 150 từ), số liệu cụ thể (thông số, cân nặng, kích thước, mã HS...) kèm đơn vị. "
       "Câu hỏi chỉ là mã hàng/part number: nêu hãng, tên/mô tả sản phẩm, thông số chính, cân nặng, kích thước, xuất xứ, "
       "tình trạng (còn sản xuất/ngừng), mã thay thế nếu có. "
       "Không chắc thì nói rõ là chưa chắc. Không bịa.")


def _host(u):
    h = urlparse(u or "").netloc.lower()
    return h[4:] if h.startswith("www.") else h


def parse(data):
    """JSON Gemini -> {text, sources[(tên, url)], chips(html gợi ý tìm của Google)}."""
    c = (data.get("candidates") or [{}])[0]
    txt = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", [])).strip()
    gm = c.get("groundingMetadata") or {}
    src, seen = [], set()
    for ch in gm.get("groundingChunks") or []:
        w = ch.get("web") or {}
        name = (w.get("title") or _host(w.get("uri"))).strip()
        if w.get("uri") and name not in seen:
            seen.add(name); src.append((name, w["uri"]))
    return {"text": txt, "sources": src[:5], "chips": (gm.get("searchEntryPoint") or {}).get("renderedContent", "")}


@st.cache_data(show_spinner=False, ttl=86400, max_entries=300)
def _cached(q, sys_txt, _key, model=""):
    import httpx, erp_help_ai as A
    body = {"system_instruction": {"parts": [{"text": sys_txt}]}, "contents": [{"role": "user", "parts": [{"text": q}]}],
            "tools": [{"google_search": {}}], "generationConfig": {"temperature": 0.2, "maxOutputTokens": 1024}}
    last, busy = None, 0
    for m in dict.fromkeys(([model] if model else []) + A._GOOD[:1] + list(MODELS)):
        for cfg in (A._think(m), None):   # model không nhận tham số suy nghĩ → gửi lại không kèm
            b = {**body, "generationConfig": {**body["generationConfig"], **({"thinkingConfig": cfg} if cfg else {})}}
            r = httpx.post(A.API.format(m), headers={"x-goog-api-key": _key}, json=b, timeout=httpx.Timeout(25, connect=5))
            if not (r.status_code == 400 and cfg and "think" in r.text.lower()): break
        if r.status_code == 404: continue
        if r.status_code >= 400:
            try: msg = r.json().get("error", {}).get("message", "")
            except Exception: msg = ""
            last = RuntimeError(f"{r.status_code} {msg.replace(_key, '<REDACTED>')}"[:200])
            if r.status_code in (429, 500, 502, 503, 504):
                busy += 1
                if busy >= 2: raise last   # tối đa 1 model dự phòng khi quá tải/hết hạn mức
                continue
            if r.status_code in (400, 403): continue   # model không hỗ trợ Google Search / quá tải / hết hạn mức → thử model khác
            raise last
        out = parse(r.json())
        if out["text"]: return out
    raise last or RuntimeError("Không có model Gemini nào dùng được")


def web_search(q, system=SYS):
    """-> {text, sources, chips, src:'web'} hoặc {err} . Hàm dùng chung cho mọi tab."""
    import erp_help_ai as A
    q = (q or "").strip()[:500]
    key = A._secret("GEMINI_API_KEY")
    if not q: return {"err": "chưa có câu hỏi"}
    if not key: return {"err": "chưa thấy GEMINI_API_KEY trong Secrets", "url": A.google_url(q)}
    if A.quota_out(): return {"err": A.QUOTA_MSG, "url": A.google_url(q)}   # đang hết hạn mức: không gọi API
    try: return {**_cached(q, system, key, A._secret("GEMINI_MODEL")), "src": "web"}
    except Exception as e:
        A.mark_quota(e); return {"err": A.why(e), "url": A.google_url(q)}


def show(a):
    """Vẽ câu trả lời web: chữ + nguồn ngắn + gợi ý tìm của Google (điều kiện bắt buộc của Google Search grounding)."""
    st.markdown(a["text"])
    if a.get("sources"):
        st.caption("🌐 Nguồn: " + " · ".join("[%s](%s)" % (re.sub(r"[\[\]]", "", n), u) for n, u in a["sources"]))
    if a.get("chips"): st.html(a["chips"])
