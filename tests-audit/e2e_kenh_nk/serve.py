"""17/11 Tư vấn kênh NK: server giả = e2e_sua_po_chi_phi/serve.py (PO AN-1, 2 dòng mua 400k bán 1tr) + Gemini giả (cân nặng + HS).
Ghi body gửi Gemini vào /tmp/gemini_kenh_sent.jsonl. Chạy: .streamlit/secrets.toml giả có GEMINI_API_KEY;
TZ=ICT-7 streamlit run tests-audit/e2e_kenh_nk/serve.py --server.port 8593 --server.headless true"""
import os, json, runpy, httpx
_real = httpx.post; LOG = "/tmp/gemini_kenh_sent.jsonl"
REPLY = [{"i": 1, "kg": 1.5, "hs_code": "8483.40.90", "tax_pct": 10, "source": "test"}, {"i": 2, "kg": 0.5, "hs_code": "", "tax_pct": None, "source": "test"}]
class _R:
    status_code = 200
    def json(self): return {"candidates": [{"content": {"parts": [{"text": json.dumps(REPLY)}]}}]}
def post(url, *a, **k):
    if "generativelanguage" not in str(url): return _real(url, *a, **k)
    with open(LOG, "a", encoding="utf-8") as f: f.write(json.dumps({"url": url, "body": k.get("json")}, ensure_ascii=False) + "\n")
    return _R()
httpx.post = post
_run = runpy.run_path
def run_path(path, *a, **k):
    if path.endswith("streamlit_app.py"):
        fake = __import__("_ramdb"); db = fake.create_client().db
        _exec = fake.Q.execute
        if not getattr(fake.Q, "_kenh", False):
            fake.Q._kenh = True
            def execute(self):   # crm_customs_names.item_key là khoá chính: upsert = gộp
                if self.op == "upsert" and self.t == "crm_customs_names":
                    rows = db.setdefault(self.t, [])
                    for r in (self.payload if isinstance(self.payload, list) else [self.payload]):
                        old = next((x for x in rows if x.get("item_key") == r["item_key"]), None)
                        old.update(r) if old else rows.append(dict(r))
                    fake.WRITES.append(("upsert", self.t, 1)); return fake.Res([])
                return _exec(self)
            fake.Q.execute = execute
    return _run(path, *a, **k)
runpy.run_path = run_path
runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "e2e_sua_po_chi_phi", "serve.py"), run_name="__main__")
