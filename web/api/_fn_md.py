# Vercel Python: đọc file Master data bằng đúng code app cũ. POST {op, file(b64), ...}
#   partners -> {rows:[{misa_code,name,address,tax_code,debt,short}]} · stock -> {as_of, rows} · price {customers, logs, batch} -> {recs, dup, nocust, bad}
import base64, hashlib, json, os, sys
from http.server import BaseHTTPRequestHandler
sys.path.insert(0, os.path.dirname(__file__))
from _codes import read_code_file, plan_partner_codes
import datetime, difflib
from _tg import tg_digest
from _md import norm_key, safe_str
from _md import read_misa_partner_list, read_misa_stock, derive_short_name, read_price_history, match_customer_name, price_history_records

KEY = hashlib.sha256(os.environ.get("GOOGLE_CLIENT_SECRET", "").encode()).hexdigest()

def run(d):
    if d["op"] == "digest":
        return {"text": tg_digest(d["data"], datetime.date.today() if not d.get("today") else datetime.date.fromisoformat(d["today"]))[0]}
    if d["op"] == "sugg":   # = GẮN MÃ MISA CHO BẢNG GIÁ MUA của app cũ (gợi ý SKU giống nhất theo tên + specs)
        keys = [(norm_key(safe_str(i.get("item_name")) + safe_str(i.get("specs"))), norm_key(i.get("item_name")), i) for i in d["items"]]
        out = []
        for b in d["buys"][:300]:
            t1 = norm_key(safe_str(b.get("item_name")) + safe_str(b.get("specs"))); t2 = norm_key(b.get("item_name") or b.get("item_code"))
            best, bs = None, 0.0
            for k1, k2, it in keys:
                s = max(difflib.SequenceMatcher(None, t1, k1).ratio(), difflib.SequenceMatcher(None, t2, k2).ratio())
                if s > bs: best, bs = it, s
            out.append({"id": b["id"], "ok": bs >= 0.92, "buy": f"{safe_str(b.get('item_code'))} | {safe_str(b.get('item_name'))}"[:80], "specs": safe_str(b.get("specs"))[:50],
                        "sku": safe_str(best.get("sku")) if best and bs >= 0.6 else "", "name": safe_str(best.get("item_name"))[:60] if best and bs >= 0.6 else "", "score": round(bs * 100)})
        return {"rows": out}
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
