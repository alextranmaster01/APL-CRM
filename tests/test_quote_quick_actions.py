from pathlib import Path
from types import ModuleType
import sys

import pandas as pd
from streamlit.testing.v1 import AppTest

def test_outside_menu_preview_preserves_rows_and_clear_leaves_history(monkeypatch, request):
    import supabase
    import streamlit as st
    root = Path(__file__).resolve().parents[1]
    monkeypatch.setitem(sys.modules, "_apl_crm_memo", ModuleType("_apl_crm_memo"))
    st.cache_resource.clear()
    st.cache_data.clear()
    request.addfinalizer(st.cache_resource.clear)
    request.addfinalizer(st.cache_data.clear)
    monkeypatch.syspath_prepend(str(root))
    monkeypatch.syspath_prepend(str(root / "tests-audit"))
    import _ramdb as fake
    monkeypatch.setattr(fake, "D", "/no-synthetic-fixture-dir")
    monkeypatch.setattr(fake, "_CLIENT", None)
    monkeypatch.setattr(supabase, "create_client", fake.create_client)
    monkeypatch.setenv("CRM_DEMO", "1")
    monkeypatch.setenv("CRM_TAB_FRAGMENT", "0")
    db = fake.create_client().db
    db["crm_customers"] = [{"id": 777, "short_name": "QA-QUICK", "cust_code": "QAQ"}]
    original = {"history_id": "qa-quick-saved", "winrate_row_id": 100, "quote_no": "QUOTE_QA-QUICK-R1",
                "date": "2026-08-01", "customer": "QA-QUICK", "created_by": "audit_gd", "item_code": "QA-A", "qty": 4}
    db["crm_quotations_log"] = [original.copy()]
    a = AppTest.from_file(str(root / "streamlit_app.py"), default_timeout=35)
    a.secrets["supabase"] = {"url": "https://fake.invalid", "key": "test-only"}
    a.secrets["google_oauth"] = {}
    a.query_params.update({"s": "tok-audit_gd", "p": "Báo giá"})
    a.session_state["quote_view_mode"] = "editor"
    a.session_state["_pending_nav"] = "Báo giá"
    a.session_state["_pending_q_cust"] = "QA-QUICK"
    a.session_state["_pending_q_no"] = "QA-QUICK-DRAFT"
    def run():
        a.run()
        assert not a.exception, [e.message for e in a.exception]
    def click(key):
        a.button(key=key).click()
        run()
    run()
    for b in a.button:
        if str(b.label).startswith("+ Tạo mới báo giá"):
            b.click()
            run()
            break
    for b in a.button:
        if str(b.label).endswith("Báo giá hàng mới"):
            b.click()
            run()
            break
    assert a.button(key="q_btn_review").proto.disabled
    for key in ("tool_q_hist", "tool_q_drafts"):
        assert not a.button(key=key).proto.disabled
    rows = [{"Select": False, "No": 1, "Item code": "QA-A",
        "Item name": "QA synthetic item", "Specs": "1 mm", "Q'ty": 2,
        "Buying price(VND)": 10000, "Unit price(VND)": 100000}]
    def fill():
        a.session_state["quote_df"] = pd.DataFrame(rows)
        run()
    fill()
    assert not a.button(key="q_btn_review").proto.disabled
    click("q_clear_working_confirm")
    assert a.session_state["quote_df"].empty
    assert a.button(key="q_btn_review").proto.disabled
    assert db["crm_quotations_log"] == [original]
    fill()
    click("q_btn_review")
    assert a.session_state["show_review"]
    assert a.session_state["quote_df"]["Item code"].tolist() == ["QA-A"]
    assert a.button(key="q_close_review")
    assert {b.key for b in a.button}.isdisjoint({"tool_q_hist", "tool_q_drafts", "q_clear_working_confirm"})
    # Back on this branch is exercised by test_quote_review_single_view.py.
