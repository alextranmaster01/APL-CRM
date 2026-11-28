"""Server giả (DB RAM) + mở sẵn popup 🔎 Kết quả tìm kiếm (?gsrec=1) để robot trình duyệt bấm "Mở Báo giá" như người dùng.
Chạy: streamlit run tests-audit/e2e_mo_ket_qua_tim_20261128/serve.py --server.port 8598 --server.headless true"""
import os, sys, runpy
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import _ramdb as fake, supabase, streamlit as st
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db
if not getattr(c, "_seeded", False):
    c._seeded = True
    IMP = {"history_id": "IMP-KHO-1793631731", "date": "2026-09-26", "quote_no": "VTN00001461", "customer": "NEXGA", "qty": 5,
           "config_data": '{"source": "import", "sheet": "KHO"}', "supplier_name": None}
    db["crm_quotations_log"] = [dict(IMP, item_code=n, item_name=n, specs=s, unit_price=p, total_price_vnd=5 * p) for n, s, p in (
        ("LEVER F 1216/ KLJ-MC245-00 / Thanh gạt F (MC245)", "LEVER F (MC245)", 120000),
        ("SPRING,CLAMP/ KHJ-MC18A-00 / Lò xo MC18A", "SPRING MC18A", 560000))]
    db["crm_purchases"] = [{"id": 1, "item_code": "KLJ-MC245-00", "item_name": "LEVER F", "supplier_name": "AP TC", "buying_price_rmb": 15,
                            "exchange_rate": 3600, "qty": 5, "buying_price_vnd": 54000, "total_buying_price_rmb": 75, "total_buying_price_vnd": 270000,
                            "created_at": "2026-11-10T04:06:38"}]
    import json as _j
    db["crm_customers"] = [{"id": 1, "short_name": "AJAX", "cust_code": "AJX"}, {"id": 2, "short_name": "NEXGA", "cust_code": "NXG"}]
    db["crm_quote_drafts"] = [{"id": 1, "draft_key": "266db5999eca", "customer": "AJAX", "quote_no": "AJAX-SPARE PART-20260910", "quote_mode": "📦 BÁO GIÁ MỚI",
        "updated_at": "2026-11-28 07:50:00", "data": _j.dumps({"rows": [{"No": "1", "Item code": "KLJ-MC245-00", "Item name": "LEVER F 1216", "Specs": "LEVER F (MC245)", "Q'ty": 2},
        {"No": "2", "Item code": "KHJ-MC18A-00", "Item name": "SPRING,CLAMP", "Specs": "SPRING MC18A", "Q'ty": 1}], "customer": "AJAX",
        "quote_no": "AJAX-SPARE PART-20260910", "mode": "📦 BÁO GIÁ MỚI", "owner": "audit_gd"}, ensure_ascii=False)}]
    _rpc = fake.RPC.execute
    def rpc(self):
        if self.name == "crm_recovery_generation": return fake.Res("ram-0")
        if self.name in ("crm_recovery_locked_documents", "crm_company_expense_snapshot"): return fake.Res([])
        return _rpc(self)
    fake.RPC.execute = rpc
if st.query_params.get("gsrec") and not st.session_state.get("_t_gsrec"):
    from erp_global_search import search
    st.session_state["_t_gsrec"] = True
    st.session_state["main_nav"] = "Kho hàng"
    _h = search("KLJ-MC245-00", lambda t: db.get(t, []), {"Báo giá"})
    st.session_state["_gs_record"] = (_h["Báo giá đang soạn"] if st.query_params.get("gsrec") == "draft" else _h["Báo giá"])[0]
runpy.run_path(os.path.join(R, "streamlit_app.py"), run_name="__main__")
