# Vercel Python: điền form QUOTE-APL thành PO NCC (dùng lại đúng code app cũ). POST JSON {template(b64), entity, po_no, supplier, lines, currency, leadtime} -> .xlsx
import base64, hashlib, json, os, sys
from http.server import BaseHTTPRequestHandler
sys.path.insert(0, os.path.dirname(__file__))
from _qf import fill_supplier_po

KEY = hashlib.sha256(os.environ.get("GOOGLE_CLIENT_SECRET", "").encode()).hexdigest()

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if not os.environ.get("GOOGLE_CLIENT_SECRET") or self.headers.get("x-key") != KEY:
            self.send_response(401); self.end_headers(); return
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))))
            out = fill_supplier_po(base64.b64decode(d["template"]), d.get("entity", "APL"), d["po_no"], d["supplier"], d["lines"], d.get("currency", "CNY"), leadtime=d.get("leadtime", ""))
            self.send_response(200); self.send_header("content-type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"); self.end_headers(); self.wfile.write(out)
        except Exception as e:
            self.send_response(500); self.end_headers(); self.wfile.write(str(e)[:300].encode())
