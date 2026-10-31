# Vercel Python: 1 hàm duy nhất cho mọi xử lý Python (Hobby giới hạn 12 Serverless Functions/deploy).
# POST /api/py?f=<tên> -> chạy handler trong api/_fn_<tên>.py (code cũ giữ nguyên, chỉ đổi tên file).
import importlib, os, sys
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
NAMES = {"bbgh", "ecus", "kho", "mail", "md", "po_form", "po_read", "quote_form", "quote_match"}

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        f = (parse_qs(urlparse(self.path).query).get("f") or [""])[0]
        if f not in NAMES:
            self.send_response(404); self.end_headers(); self.wfile.write(b"unknown f"); return
        self.__class__ = importlib.import_module("_fn_" + f).handler
        self.do_POST()
