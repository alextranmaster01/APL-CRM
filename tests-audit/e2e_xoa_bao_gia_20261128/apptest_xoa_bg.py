"""Chạy: python tests-audit/e2e_xoa_bao_gia_20261128/apptest_xoa_bg.py — APP THẬT (Supabase giả RAM), như người dùng (anh Alex 28/11):
Lịch sử báo giá → bấm 1 báo giá → ⋯ phải có ô mật khẩu + 🗑 Xoá (BG chưa trúng) / dòng 🔒 lý do (BG đã trúng PO)."""
import os, sys, json
S = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(S)); sys.path[:0] = [os.path.dirname(S), R]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
from streamlit.testing.v1 import AppTest
db = fake.create_client().db
fd = lambda n: json.dumps({"full_data": [{"No": "1", "Item code": n, "Item name": n, "Specs": n, "Q'ty": 2, "Unit price(VND)": 100000, "Total price(VND)": 200000, "Supplier": "NCC A", "Leadtime": "2W"}]})
db["crm_quotations_log"] = [{"history_id": f"H{i}", "date": "2026-11-28", "quote_no": q, "customer": "AJAX", "item_code": q + "-IT", "item_name": q + "-IT",
                             "specs": q + "-IT", "qty": 2, "unit_price": 100000, "total_price_vnd": 200000, "created_by": "audit_gd", "config_data": fd(q + "-IT")}
                            for i, q in enumerate(("BG-XOA-1", "BG-TRUNG-1"))]
db["crm_quote_outcomes"] = [{"customer": "AJAX", "quote_no": "BG-TRUNG-1", "status": "won", "po_no": "PO-T1", "item_code": "BG-TRUNG-1-IT"}]
db["crm_customers"] = [{"id": 1, "short_name": "AJAX", "cust_code": "AJX"}]
_rpc = fake.RPC.execute
def rpc(self):
    if self.name == "crm_recovery_generation": return fake.Res("ram-0")
    if self.name in ("crm_recovery_locked_documents", "crm_company_expense_snapshot"): return fake.Res([])
    return _rpc(self)
fake.RPC.execute = rpc
bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, "" if ok else info); (None if ok else bad.append(name))
def open_q(q):
    at = AppTest.from_file(os.path.join(R, "streamlit_app.py"), default_timeout=300)
    at.query_params["s"] = "tok-audit_gd"; at.session_state["main_nav"] = "Báo giá"
    at.session_state["quote_view_mode"] = "history"; at.session_state["qh_sel"] = f"2026-11-28 | AJAX | Quote: {q}"
    return at.run(timeout=300)
for q, won in (("BG-XOA-1", False), ("BG-TRUNG-1", True)):
    at = open_q(q)
    check(f"{q}: không lỗi", not at.exception, [str(e.message)[:300] for e in at.exception])
    keys = [b.key for b in at.button]; tk = [t.key for t in at.text_input]
    check(f"{q}: mở chi tiết (có Sửa nhanh)", "qh_quick_edit" in keys, keys[:30])
    if won:
        check(f"{q}: ⋯ có 🗑 Xoá báo giá (mờ) + lý do 🔒", any(b.key == f"qh_delete_locked_2026-11-28 | AJAX | Quote: {q}" and b.disabled for b in at.button) and any("Không xoá được" in c.value for c in at.caption), [c.value[:80] for c in at.caption])
    else:
        check(f"{q}: ⋯ có ô mật khẩu + 🗑 Xoá", any(k and k.endswith("_qpw") for k in tk) and any(k and k.endswith("_qdel") for k in keys), (tk, keys))
print("KẾT QUẢ:", "OK" if not bad else f"{len(bad)} FAIL"); sys.exit(1 if bad else 0)
