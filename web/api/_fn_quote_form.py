# Vercel Python: báo giá theo form QUOTE-<pháp nhân> (fill_entity_quote của app cũ). POST {template(b64), entity, info, lines, fmt?} -> .xlsx (fmt="html": HTML để Xem / In)
import base64, hashlib, json, os, sys
from http.server import BaseHTTPRequestHandler
sys.path.insert(0, os.path.dirname(__file__))
from _qf import fill_entity_quote
from _xl2html import sheet_html
import datetime as dt

KEY = hashlib.sha256(os.environ.get("GOOGLE_CLIENT_SECRET", "").encode()).hexdigest()

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if not os.environ.get("GOOGLE_CLIENT_SECRET") or self.headers.get("x-key") != KEY:
            self.send_response(401); self.end_headers(); return
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))))
            info = d.get("info") or {}
            try: info["date"] = dt.date.fromisoformat(str(info.get("date"))[:10])   # ngày lập báo giá
            except Exception: info["date"] = dt.date.today()
            out = fill_entity_quote(base64.b64decode(d["template"]), d.get("entity", "APL"), info, d["lines"])
            if d.get("fmt") == "html":                                              # tờ Xem / In trên web = đúng form Excel
                self.send_response(200); self.send_header("content-type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(sheet_html(out).encode()); return
            self.send_response(200); self.send_header("content-type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"); self.end_headers(); self.wfile.write(out)
        except Exception as e:
            self.send_response(500); self.end_headers(); self.wfile.write(str(e)[:300].encode())
