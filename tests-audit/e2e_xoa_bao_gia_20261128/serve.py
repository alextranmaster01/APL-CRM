"""Server DB RAM: 2 BG (BG-XOA-1 chưa trúng, BG-TRUNG-1 đã trúng). Chạy: streamlit run tests-audit/e2e_xoa_bao_gia_20261128/serve.py --server.port 8599 --server.headless true"""
import os, sys, json, runpy
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import _ramdb as fake, supabase, streamlit as st
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db
if not getattr(c, "_seeded", False):
    c._seeded = True
    fd = lambda n: json.dumps({"full_data": [{"No": "1", "Item code": n, "Item name": n, "Specs": n, "Q'ty": 2, "Unit price(VND)": 100000,
                                              "Total price(VND)": 200000, "Supplier": "NCC A", "Leadtime": "2W"}]})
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
q = st.query_params.get("bg")
if q and st.session_state.get("_t_bg") != q:
    st.session_state["_t_bg"] = q; st.session_state["main_nav"] = "Báo giá"; st.session_state["quote_view_mode"] = "history"
    st.session_state["qh_sel"] = f"2026-11-28 | AJAX | Quote: {q}"
runpy.run_path(os.path.join(R, "streamlit_app.py"), run_name="__main__")
