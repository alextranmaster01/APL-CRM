"""Full Streamlit entry point with test-only RAM Supabase; nothing contacts a real service."""
from datetime import date
import json
from pathlib import Path

import pytest


def test_existing_draft_carries_issue_date_into_editor_and_review(monkeypatch, request):
    import sys
    from types import ModuleType

    import supabase
    import streamlit as st
    # The production memo deliberately survives reruns. Each fake database must
    # get its own memo so the next AppTest cannot see our synthetic customers.
    monkeypatch.setitem(sys.modules, "_apl_crm_memo", ModuleType("_apl_crm_memo"))
    st.cache_resource.clear()
    st.cache_data.clear()
    request.addfinalizer(st.cache_resource.clear)
    request.addfinalizer(st.cache_data.clear)
    from streamlit.proto.WidgetStates_pb2 import WidgetStates
    from streamlit.testing.v1 import AppTest
    import _ramdb as fake

    root = Path(__file__).resolve().parents[1]
    monkeypatch.setenv("CRM_DEMO", "1")
    monkeypatch.setattr(fake, "D", str(root / "tests-audit" / "does-not-exist-demo-data"))
    monkeypatch.setattr(fake, "_CLIENT", None)
    monkeypatch.setattr(supabase, "create_client", fake.create_client)
    client = fake.create_client()
    client.db["crm_customers"] = [{"id": 1, "short_name": "QA-QUOTE-DATE", "cust_code": "QA"}]
    draft = dict(mode="🆕 HÀNG MỚI", customer="QA-QUOTE-DATE", quote_no="Material",
                 owner="audit_gd", quote_date="2026-08-20", rows=[
                    {"Item name": "QA Valve", "Item code": "QA-PN", "Specs": "5 mm",
                     "Q'ty": 1, "Unit price(VND)": 50000, "Buying price(VND)": 30000}])
    client.db["crm_quote_drafts"] = [{"id": 1, "draft_key": "synthetic-date", "customer": draft["customer"],
                                    "quote_no": "Material", "quote_mode": draft["mode"], "data": json.dumps(draft)}]

    at = AppTest.from_file(str(root / "streamlit_app.py"), default_timeout=45)
    at.secrets["supabase"] = {"url": "https://fake.invalid", "key": "test-only"}
    at.secrets["google_oauth"] = {}
    at.query_params["s"] = "tok-audit_gd"
    at.session_state["main_nav"] = "Báo giá"
    at.session_state["quote_view_mode"] = "drafts"
    at.run()
    assert not at.exception, [x.message for x in at.exception]
    at.button(key="btn_open_draft").click().run()
    assert not at.exception, [x.message for x in at.exception]
    assert at.date_input(key="q_issue_date").value == date(2026, 8, 20)
    at.button(key="q_btn_review").click().run()
    at._run(WidgetStates())
    assert not at.exception, [x.message for x in at.exception]
    assert any("20/08/2026" in c.value for c in at.caption)
    at.button(key="q_close_review").click().run()
    assert not at.exception
    assert at.date_input(key="q_issue_date").value == date(2026, 8, 20)
    assert client.db.get("crm_quotations_log", []) == []
