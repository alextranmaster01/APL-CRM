# Vercel Python: Kho › 🖼 Tự tìm ảnh hàng tiêu chuẩn – đúng find_item_image / fetch_image_jpeg của app cũ.
# POST {op:"find", rows, codes, budget} -> {hits:[{id, hit|null, sug:[...]}], left}; {op:"fetch", urls, row, pn} -> {jpeg(b64), name} | {}
import base64, hashlib, json, os, sys, time
from http.server import BaseHTTPRequestHandler
sys.path.insert(0, os.path.dirname(__file__))
from _img import find_item_image, fetch_image_jpeg, item_image_name, is_standard_item, loose_image_candidates, image_search, image_search_cfg, _pn_norm

KEY = hashlib.sha256(os.environ.get("GOOGLE_CLIENT_SECRET", "").encode()).hexdigest()

def _bing(q, n=15):
    """Tìm ảnh miễn phí qua Bing (như backend 'bing' của ddgs) – không cài ddgs vì vượt giới hạn 250 MB hàm Python của Vercel."""
    import html, re, httpx
    r = httpx.get("https://www.bing.com/images/async", params={"q": q, "first": 0, "count": 35, "mmasync": 1, "adlt": "strict"}, timeout=20,
                  headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"})
    r.raise_for_status()
    out = []
    for m in re.findall(r'\bm="([^"]+)"', r.text):
        try: j = json.loads(html.unescape(m))
        except Exception: continue
        if j.get("murl"): out.append({"img": j["murl"], "title": j.get("t") or "", "page": j.get("purl") or "", "w": 0, "h": 0})
        if len(out) >= n: break
    return out

def _search(q):
    free = image_search_cfg()[0] == "free"
    for attempt in range(3):          # máy tìm kiếm miễn phí giới hạn tốc độ -> chờ rồi thử lại
        try: return _bing(q) if free else image_search(q)
        except Exception:
            if attempt == 2: raise
            time.sleep(3 * (attempt + 1))

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if not os.environ.get("GOOGLE_CLIENT_SECRET") or self.headers.get("x-key") != KEY:
            self.send_response(401); self.end_headers(); return
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))))
            if d.get("op") == "fetch":
                jpg = None
                for u in d.get("urls") or []:
                    try: jpg = fetch_image_jpeg(u)
                    except Exception: jpg = None
                    if jpg: break
                out = {"jpeg": base64.b64encode(jpg).decode(), "name": item_image_name(d.get("row") or {}, d.get("pn") or "")} if jpg else {}
            elif d.get("op") == "count":
                rows = d.get("rows") or []
                out = {"std": [r.get("id") for r in rows if is_standard_item(r)], "prov": image_search_cfg()[0]}
            else:
                codes = {_pn_norm(c) for c in d.get("codes") or []}
                prov = image_search_cfg()[0]
                t0, budget, res, err = time.time(), float(d.get("budget") or 45), [], ""
                for r in d.get("rows") or []:
                    if time.time() - t0 > budget: break
                    seen = []
                    try: hit = find_item_image(r, _search, 1.0 if prov == "free" else 0, codes, collect=seen)
                    except Exception as e: err = str(e)[:200]; break
                    res.append({"id": r.get("id"), "hit": hit, "sug": [] if hit else loose_image_candidates(r, seen)})
                out = {"hits": res, "err": err}
            body = json.dumps(out, ensure_ascii=False, default=str).encode()
            self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(body)
        except Exception as e:
            self.send_response(422); self.end_headers(); self.wfile.write(str(e)[:300].encode())
