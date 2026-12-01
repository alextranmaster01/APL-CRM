"""Chạy: python tests-audit/e2e_sua_nhanh_bg_20261201/apptest_sua_nhanh.py — APP THẬT (Supabase giả RAM), như anh Alex 01/12:
Lịch sử báo giá → ✏️ Sửa nhanh → bảng chi phí phải hiện đúng AP (không '9.5e+06') → ✏️ Áp dụng → bảng soạn thảo giữ đúng AP/giá bán/giá vốn."""
import os, sys, json
S = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(S)); sys.path[:0] = [os.path.dirname(S), R]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
from streamlit.testing.v1 import AppTest
db = fake.create_client().db
Q = "BG-SN-1"; K = f"2026-12-01 | AJAX | Quote: {Q}"
rows = [{"No": "1", "Item code": "", "Item name": "Router Vcut machine", "Specs": "AP-RS3030", "Q'ty": 1, "Buying price(VND)": 451520000,
         "AP price(VND)": 520000000, "Unit price(VND)": 560000000, "Total price(VND)": 560000000, "Transportation": 25000000, "Supplier": "NCC A", "Leadtime": "4W"},
        {"No": "2", "Item code": "", "Item name": "Router Vcut machine", "Specs": "AP-500D", "Q'ty": 1, "Buying price(VND)": 7200000,
         "AP price(VND)": 9500000, "Unit price(VND)": 10250000, "Total price(VND)": 10250000, "Supplier": "NCC A", "Leadtime": "4W"}]
db["crm_quotations_log"] = [{"history_id": "H1", "date": "2026-12-01", "quote_no": Q, "customer": "AJAX", "item_code": "", "item_name": r["Item name"], "specs": r["Specs"],
                             "qty": 1, "unit_price": r["Unit price(VND)"], "total_price_vnd": r["Total price(VND)"], "created_by": "audit_gd",
                             "config_data": json.dumps({"full_data": rows}) if i == 0 else None} for i, r in enumerate(rows)]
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
at = AppTest.from_file(os.path.join(R, "streamlit_app.py"), default_timeout=300)
at.query_params["s"] = "tok-audit_gd"; at.session_state["main_nav"] = "Báo giá"
at.session_state["quote_view_mode"] = "history"; at.session_state["qh_sel"] = K
at.session_state["_q_history_quick_edit"] = K   # = đã bấm ✏️ Sửa nhanh
at.run(timeout=300)
check("không lỗi", not at.exception, [str(e.message)[:300] for e in at.exception])
apply = [b for b in at.button if b.key == "qh_apply_preview"]
check("có nút Áp dụng (đang Sửa nhanh)", bool(apply), [b.key for b in at.button][:40])
info = [i.value for i in at.info]
check("chưa sửa gì -> KHÔNG báo đã thay đổi", not any("đã thay đổi" in v for v in info), info)
if apply:
    apply[0].click(); at.run(timeout=300)
    check("áp dụng không lỗi", not at.exception, [str(e.message)[:300] for e in at.exception])
    qd = at.session_state["quote_df"]
    got = [(float(qd.iloc[i]["Buying price(VND)"]), float(qd.iloc[i]["AP price(VND)"]), float(qd.iloc[i]["Unit price(VND)"])) for i in range(2)]
    check("bảng soạn thảo: giá vốn/AP giữ đúng", got[0][:2] == (451520000, 520000000) and got[1][:2] == (7200000, 9500000), got)
    check("bảng soạn thảo: giá bán không về 9", all(g[2] > 1_000_000 for g in got), got)
print("KẾT QUẢ:", "OK" if not bad else f"{len(bad)} FAIL"); sys.exit(1 if bad else 0)
