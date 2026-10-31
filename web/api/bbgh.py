# Vercel Python: form biên bản giao hàng A4 (đúng build_bbgh_wb app cũ). POST JSON {info, lines} -> .xlsx
import hashlib, json, os, sys
from datetime import date
from http.server import BaseHTTPRequestHandler
sys.path.insert(0, os.path.dirname(__file__))
from _bb import build_bbgh_wb

KEY = hashlib.sha256(os.environ.get("GOOGLE_CLIENT_SECRET", "").encode()).hexdigest()

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if not os.environ.get("GOOGLE_CLIENT_SECRET") or self.headers.get("x-key") != KEY:
            self.send_response(401); self.end_headers(); return
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))))
            info = dict(d["info"]); info["date"] = date.fromisoformat(info["date"])
            out = build_bbgh_wb(info, d["lines"])
            self.send_response(200); self.send_header("content-type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"); self.end_headers(); self.wfile.write(out)
        except Exception as e:
            self.send_response(500); self.end_headers(); self.wfile.write(str(e)[:300].encode())
