"""16/11 Ask APL CRM: server giả = e2e_sap_xep_workflow/serve.py + Gemini giả (không gọi Google).
NO_GEMINI=1 → Gemini lỗi mạng (kiểm tự chuyển sang tìm từ khoá). Ghi mọi body gửi Gemini vào /tmp/gemini_sent.jsonl để kiểm không lộ dữ liệu.
Chạy: .streamlit/secrets.toml giả có GEMINI_API_KEY; TZ=ICT-7 streamlit run tests-audit/e2e_ask_apl/serve.py --server.port 8596 --server.headless true"""
import os, json, runpy, httpx
_real = httpx.post
class _R:
    status_code = 200
    def raise_for_status(self): pass
    def json(self): return {"candidates": [{"content": {"parts": [{"text": "1. Vào Quản lý PO › PO khách, tick PO\n2. Bấm 🏭 Đặt hàng NCC\n3. NCC xác nhận → ✅ Đã đặt hàng với NCC\nTAB: Quản lý PO"}]}}]}
def post(url, *a, **k):
    if "generativelanguage" not in str(url): return _real(url, *a, **k)
    with open("/tmp/gemini_sent.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps({"url": url, "body": k.get("json")}, ensure_ascii=False) + "\n")
    if os.environ.get("NO_GEMINI"): raise httpx.ConnectError("offline")
    return _R()
httpx.post = post
runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "e2e_sap_xep_workflow", "serve.py"), run_name="__main__")
