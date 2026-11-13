# Vercel Python: đọc tờ khai ECUS (.xls/.xlsx) bằng đúng code app cũ. POST JSON {file(b64), freight} -> {h, lines} (đã chia cước theo kg ước tính).
import base64, hashlib, json, os, sys
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler
sys.path.insert(0, os.path.dirname(__file__))
from _ecus import parse_ecus_declaration, allocate_freight

KEY = hashlib.sha256(os.environ.get("GOOGLE_CLIENT_SECRET", "").encode()).hexdigest()
iso = lambda o: o.isoformat() if isinstance(o, (date, datetime)) else str(o)

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if not os.environ.get("GOOGLE_CLIENT_SECRET") or self.headers.get("x-key") != KEY:
            self.send_response(401); self.end_headers(); return
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))))
            h, lines = parse_ecus_declaration(base64.b64decode(d["file"]))
            if not d.get("preview"):
                allocate_freight(lines, d.get("freight") or 0, h.get("gross_kg") or 0,
                                 d.get("method", "kg"), d.get("manual_values"), d.get("manual_unit", "amount"))
            out = json.dumps({"h": h, "lines": lines}, default=iso).encode()
            self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(out)
        except Exception as e:
            self.send_response(422); self.end_headers(); self.wfile.write(str(e)[:300].encode())
