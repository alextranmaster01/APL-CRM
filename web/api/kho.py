# Vercel Python: đọc file Kho Excel bằng đúng read_kho_file của app cũ. POST JSON {file(b64), rate} -> {recs (kèm _sig = kho_sig), kinfo}
import base64, hashlib, json, os, sys
from http.server import BaseHTTPRequestHandler
sys.path.insert(0, os.path.dirname(__file__))
from _kho import read_kho_file, kho_sig

KEY = hashlib.sha256(os.environ.get("GOOGLE_CLIENT_SECRET", "").encode()).hexdigest()

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if not os.environ.get("GOOGLE_CLIENT_SECRET") or self.headers.get("x-key") != KEY:
            self.send_response(401); self.end_headers(); return
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))))
            if d.get("op") in ("find", "fetch", "count"):   # 🖼 Tự tìm ảnh (gộp vào đây cho đỡ 1 hàm)
                from _khoimg import run
                out = json.dumps(run(d), ensure_ascii=False, default=str).encode()
                self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(out); return
            recs, kinfo = read_kho_file(base64.b64decode(d["file"]), float(d.get("rate") or 0))
            sig = lambda r: json.dumps(kho_sig(r), ensure_ascii=False, default=str)
            old = {}
            for o in d.get("old") or []: old.setdefault(sig(o), o.get("id"))
            for r in recs: r["_sig"] = sig(r); r["_dup"] = old.get(r["_sig"])
            out = json.dumps({"recs": recs, "kinfo": {k: v for k, v in kinfo.items() if k in ("format", "header_row")}}, ensure_ascii=False, default=str).encode()
            self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(out)
        except Exception as e:
            self.send_response(422); self.end_headers(); self.wfile.write(str(e)[:300].encode())
