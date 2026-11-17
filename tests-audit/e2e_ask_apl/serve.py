"""16/11 How to use: server giả = e2e_sap_xep_workflow/serve.py + Gemini giả (không gọi Google).
NO_GEMINI=1 → Gemini lỗi mạng (kiểm tự chuyển sang tìm từ khoá). Ghi mọi body gửi Gemini vào /tmp/gemini_sent.jsonl để kiểm không lộ dữ liệu.
Chạy: .streamlit/secrets.toml giả có GEMINI_API_KEY; TZ=ICT-7 streamlit run tests-audit/e2e_ask_apl/serve.py --server.port 8596 --server.headless true"""
import os, json, runpy, httpx
_real = httpx.post
class _R:
    status_code = 200
    def raise_for_status(self): pass
    body = {}
    text = ""
    def json(self):
        if self.body.get("_quota"): return {"error": {"message": "Quota exceeded for GenerateRequestsPerDayPerProjectPerModel-FreeTier"}}
        if self.body.get("tools"):   # 17/11 Google Search giả: câu trả lời + nguồn + chip gợi ý tìm
            return {"candidates": [{"content": {"parts": [{"text": "Xi lanh SMC MXQ12-20 nặng khoảng **0,3 kg**."}]},
                    "groundingMetadata": {"groundingChunks": [{"web": {"uri": "https://example.com/smc", "title": "smcworld.com"}}],
                                          "searchEntryPoint": {"renderedContent": "<div class='gs-chip'>Google: SMC MXQ12-20 weight</div>"}}}]}
        if "cân nặng" in json.dumps(self.body, ensure_ascii=False).split("(Đang ở tab:")[-1].lower():
            return {"candidates": [{"content": {"parts": [{"text": "WEB"}]}}]}
        return {"candidates": [{"content": {"parts": [{"text": "1. Vào Quản lý PO › PO khách, tick PO\n2. Bấm 🏭 Đặt hàng NCC\n3. NCC xác nhận → ✅ Đã đặt hàng với NCC\nMỤC: Đặt hàng nhà cung cấp (PO NCC)\nTAB: Quản lý PO"}]}}]}
def post(url, *a, **k):
    if "generativelanguage" not in str(url): return _real(url, *a, **k)
    with open("/tmp/gemini_sent.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps({"url": url, "body": k.get("json")}, ensure_ascii=False) + "\n")
    if os.environ.get("NO_GEMINI"): raise httpx.ConnectError("offline")
    if os.environ.get("QUOTA"):   # 17/11: giả hết hạn mức ngày
        with open("/tmp/gemini_sent_q.jsonl", "a") as f: f.write("1\n")
        r = _R(); r.status_code = 429; r.body = {"_quota": 1}; return r
    r = _R(); r.body = k.get("json") or {}; return r
httpx.post = post
_run = runpy.run_path
def run_path(path, *a, **k):   # trước khi chạy app: thêm AN-1 đã giao, chờ xuất HĐ (để ảnh hướng dẫn Thanh toán có dòng)
    db = __import__("_ramdb").create_client().db if path.endswith("streamlit_app.py") else {}
    if db and not any(r.get("id") == 9202 for r in db.get("crm_payments", [])):   # mỗi lần chạy lại chỉ thêm 1 lần
        db.setdefault("crm_tracking", []).append({"id": 9102, "order_type": "KH", "partner": "KH AN", "po_no": "AN-1", "status": "Delivered", "eta": "2026-11-14"})
        db.setdefault("crm_payments", []).append({"id": 9202, "po_no": "AN-1", "partner": "KH AN", "amount": 2000000, "invoice_no": "",
            "payment_status": "Đợi xuất hóa đơn", "delivered_date": "14/11/2026", "eta_payment": "14/12/2026"})
    return _run(path, *a, **k)
runpy.run_path = run_path
runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "e2e_sap_xep_workflow", "serve.py"), run_name="__main__")
