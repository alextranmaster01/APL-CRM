"""16/11 Gợi ý mã HS + thuế NK: server giả = e2e_sap_xep_workflow/serve.py + tờ khai ECUS/IMPORT DATA mẫu + Gemini giả.
Gemini giả: lần 1 hỏi lại ("Có hộp số không?"), lần 2 trả HS 85014019. Ghi body gửi đi vào /tmp/gemini_hs_sent.jsonl.
Chạy: .streamlit/secrets.toml giả có GEMINI_API_KEY; TZ=ICT-7 streamlit run tests-audit/e2e_goi_y_hs/serve.py --server.port 8594 --server.headless true"""
import os, json, runpy, httpx
_real = httpx.post
LOG = "/tmp/gemini_hs_sent.jsonl"
REPLY = [{"hs_code": "", "confidence": "thấp", "reason": "Chưa rõ có hộp số hay không.", "questions": ["Động cơ có hộp số giảm tốc không?"]},
         {"hs_code": "8501.40.19", "tax_pct": 3, "tax_form_e_pct": 0, "confidence": "cao", "reason": "Động cơ điện xoay chiều 1 pha kèm hộp số – nhóm 85.01.", "questions": []}]
class _R:
    status_code = 200
    def __init__(self, n): self.n = n
    def json(self): return {"candidates": [{"content": {"parts": [{"text": json.dumps(REPLY[min(self.n, 1)], ensure_ascii=False)}]}}]}
def post(url, *a, **k):
    if "generativelanguage" not in str(url): return _real(url, *a, **k)
    n = sum(1 for _ in open(LOG)) if os.path.exists(LOG) else 0
    with open(LOG, "a", encoding="utf-8") as f: f.write(json.dumps({"url": url, "body": k.get("json")}, ensure_ascii=False) + "\n")
    return _R(n)
httpx.post = post
_run = runpy.run_path
def run_path(path, *a, **k):
    if path.endswith("streamlit_app.py"):
        fake = __import__("_ramdb"); db = fake.create_client().db
        if not db.get("crm_customs_lines"):
            db["crm_customs_lines"] = [{"id": 1, "decl_no": "105000000001", "line_no": 1, "hs_code": "85014019", "description": "Động cơ điện AC motor 1 pha 220V 90W kèm hộp số", "import_tax_rate": 3}]
            db["crm_import_data"] = [{"id": 1, "no": "1", "hscode": "40103900", "clearance_custom_info": "Dây curoa cao su", "name_in_forwarder": "belt", "import_tax_percent": "3"}]
            for r in db.get("db_supplier_orders", []):
                if r.get("item_code") == "IT0": r.update(item_name="AC motor 220V 90W", specs="1 phase, 90W")
            _exec = fake.Q.execute
            def execute(self):   # crm_customs_names.item_key là khoá chính: upsert = gộp vào dòng cùng khoá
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
runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "e2e_sap_xep_workflow", "serve.py"), run_name="__main__")
