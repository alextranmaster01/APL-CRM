# Vercel Python: đọc file Master data bằng đúng code app cũ. POST {op, file(b64), ...}
#   partners -> {rows:[{misa_code,name,address,tax_code,debt,short}]} · stock -> {as_of, rows} · price {customers, logs, batch} -> {recs, dup, nocust, bad}
import base64, hashlib, json, os, sys
from http.server import BaseHTTPRequestHandler
sys.path.insert(0, os.path.dirname(__file__))
from _codes import read_code_file, plan_partner_codes
from _md import read_misa_partner_list, read_misa_stock, derive_short_name, read_price_history, match_customer_name, price_history_records

KEY = hashlib.sha256(os.environ.get("GOOGLE_CLIENT_SECRET", "").encode()).hexdigest()

def run(d):
    data = base64.b64decode(d["file"])
    if d["op"] == "partners":
        df = read_misa_partner_list(data)
        return {"rows": [dict(r, short=derive_short_name(r["name"])) for r in df.to_dict("records")]}
    if d["op"] == "codes":
        plan, errors, notes = plan_partner_codes(read_code_file(data), d["rows"], d["kind"], set(d["taken"]), d["owners"], d.get("ow", False), d.get("cr", True))
        return {"plan": plan, "errors": errors, "notes": notes}
    if d["op"] == "stock":
        as_of, df = read_misa_stock(data)
        return {"as_of": as_of, "rows": df.to_dict("records")}
    sheets = [s for s in read_price_history(data) if s["rows"]]
    cust = d.get("customers") or []
    names = {r["customer"] or s["sheet"] for s in sheets for r in s["rows"]}
    ov = d.get("override") or {}
    cmap = {n: ov.get(n) or match_customer_name(n, cust) for n in names}
    recs, dup, nocust = price_history_records(sheets, cmap, d.get("logs") or [], d["batch"])
    return {"recs": recs, "dup": dup, "nocust": nocust, "skip": sorted(n for n, v in cmap.items() if not v)}

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if not os.environ.get("GOOGLE_CLIENT_SECRET") or self.headers.get("x-key") != KEY:
            self.send_response(401); self.end_headers(); return
        try:
            out = json.dumps(run(json.loads(self.rfile.read(int(self.headers.get("content-length", 0))))), ensure_ascii=False, default=str).encode()
            self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(out)
        except Exception as e:
            self.send_response(422); self.end_headers(); self.wfile.write(str(e)[:300].encode())
