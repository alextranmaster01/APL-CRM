"""Server giả (DB RAM) dựng đúng ca anh Alex 04/12: 🔍 HEL-3R9GS ra PO khách/PO NCC/File PO/Chứng từ/Trả NCC/Tracking.
Chạy: streamlit run tests-audit/e2e_ket_qua_tim_gon_20261204/serve.py --server.port 8599 --server.headless true"""
import os, sys, runpy
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import _ramdb as fake, supabase, streamlit as st
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db
if not getattr(c, "_seeded", False):
    c._seeded = True
    PO, NCC, CUS, SUP = "HMV2-261123-02", "HEL-3R9GS-1-1", "HANA", "06 APL-HELLER"
    db["db_customer_orders"] = [{"id": 1, "po_number": PO, "customer": CUS, "item_code": "K41MYABK-1036", "item_name": "Động cơ K41MYABK-1036",
                                 "specs": "K41MYABK-1036", "qty": 1, "unit_price": 4500000, "order_date": "25/11/2026", "status": "Đã đặt NCC"}]
    db["db_supplier_orders"] = [{"id": 1, "po_number": NCC, "supplier": SUP, "customer": CUS, "customer_po": PO, "item_code": "K41MYABK-1036",
                                 "item_name": "Động cơ K41MYABK-1036", "qty": 1, "unit_price": 3040000, "order_date": "25/11/2026"}]
    db["crm_po_files"] = [{"id": 54, "customer": CUS, "supplier": SUP, "customer_po": PO, "file_name": "HEL-3R9GS-1-1.xlsx", "file_id": "f1"}]
    db["crm_documents"] = [{"id": 24, "customer": CUS, "po_no": PO, "doc_no": "", "doc_type": "Ủy nhiệm chi (trả NCC)", "note": "PO NCC: HEL-3R9GS-1-1",
                            "amount": 3040000, "doc_date": "25/11/2026", "deleted": False, "purged": False, "file_name": "unc.pdf"}]
    db["crm_supplier_payments"] = [{"id": 22, "customer": CUS, "supplier": SUP, "customer_po": PO, "supplier_po": NCC, "stage": "Trả 100%",
                                    "status": "Đã trả", "currency": "RMB", "amount_fc": 760, "paid_date": "25/11/2026", "due_date": "25/11/2026"}]
    db["crm_tracking"] = [{"id": 1, "po_number": NCC, "customer": SUP, "partner": SUP, "status": "Đang vận chuyển"}]
    _rpc = fake.RPC.execute
    def rpc(self):
        if self.name == "crm_recovery_generation": return fake.Res("ram-0")
        if self.name in ("crm_recovery_locked_documents", "crm_company_expense_snapshot"): return fake.Res([])
        return _rpc(self)
    fake.RPC.execute = rpc
if st.query_params.get("q") and not st.session_state.get("_t_q"):
    st.session_state.update(_t_q=True, gsearch=st.query_params["q"], main_nav=st.query_params.get("nav", "Dashboard"))
runpy.run_path(os.path.join(R, "streamlit_app.py"), run_name="__main__")
