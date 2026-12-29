"""Offline Streamlit widget regression using synthetic records only."""
from pathlib import Path
import sys
from types import ModuleType

import pytest
import streamlit as st
import _ramdb as fake
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def isolate_fake_database(monkeypatch, request):
    # The app deliberately memoizes data/clients across sessions. CI runs many
    # AppTests in one process; each synthetic DB must have an isolated memo.
    monkeypatch.setitem(sys.modules, "_apl_crm_memo", ModuleType("_apl_crm_memo"))
    monkeypatch.setattr(fake, "D", str(ROOT / "tests-audit" / "does-not-exist-demo-data"))
    monkeypatch.setattr(fake, "_CLIENT", None)
    st.cache_data.clear()
    st.cache_resource.clear()
    request.addfinalizer(st.cache_data.clear)
    request.addfinalizer(st.cache_resource.clear)


def start(monkeypatch):
    monkeypatch.setenv("CRM_DEMO", "1")
    db = fake.Client()
    db.db["crm_customers"] = [{"id": 1, "short_name": "QA-NAV-A"}, {"id": 2, "short_name": "QA-NAV-B"}]
    db.db["db_customer_orders"] = [
        dict(id=i, customer=customer, po_number=number, order_date="2026-12-29",
             item_code="QA-PART", item_name="Test part", specs="test", qty=1, unit_price=100,
             total_price=100, entity="NEXGA", created_by="audit_gd")
        for i, (customer, number) in enumerate([("QA-NAV-A", "QA-PO-1"), ("QA-NAV-A", "QA-PO-2"),
                                                ("QA-NAV-B", "QA-PO-3")], 1)
    ]
    monkeypatch.setattr("supabase.create_client", lambda *a, **k: db)
    a = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60)
    a.secrets["supabase"] = {"url": "https://fake.invalid", "key": "test-only"}
    a.secrets["google_oauth"] = {}
    a.query_params["s"] = "tok-audit_gd"
    a.session_state["_pending_nav"] = "Quản lý PO"
    a.run()
    assert not a.exception, [x.message for x in a.exception]
    tile = next(b for b in a.button if b.label == "PO khách đang xử lý")
    tile.click().run()
    assert not a.exception, [x.message for x in a.exception]
    return a


def assert_list(a, expected):
    assert not a.exception, [x.message for x in a.exception]
    tables = [d.value for d in a.dataframe if "Số PO" in d.value.columns]
    assert len(tables) == 1
    assert set(tables[0]["Số PO"]) == set(expected)
    assert any(b.label.startswith("＋ Nhập PO mới") for b in a.button), [b.label for b in a.button]
    assert not any(b.label.startswith("← Quay lại danh sách") for b in a.button)
    assert not any("<b>Chi tiết PO</b>" in m.value for m in a.markdown)


def test_filter_and_back_keep_the_same_customer_and_no_stale_detail(monkeypatch):
    a = start(monkeypatch)
    assert_list(a, ["QA-PO-1", "QA-PO-2", "QA-PO-3"])
    a.selectbox(key="po_f_cust").set_value("QA-NAV-A")
    next(b for b in a.button if b.label == "Áp dụng").click().run()
    assert_list(a, ["QA-PO-1", "QA-PO-2"])
    # AppTest cannot click Glide dataframe selections. Use the exact identity
    # set by the existing choose_po callback and click the real Back widget.
    a.session_state["_po_reg_selected"] = (("qa-nav-a", "qa-po-1"), "")
    a.run()
    assert not a.exception, [x.message for x in a.exception]
    next(b for b in a.button if b.label.startswith("← Quay lại danh sách")).click().run()
    assert_list(a, ["QA-PO-1", "QA-PO-2"])
    # A selected identity from a prior result must not render a detail header
    # after a changing filter or a data refresh invalidates it.
    a.session_state["_po_reg_selected"] = (("qa-nav-b", "qa-po-3"), "")
    a.session_state["_po_reg_signature"] = "stale signature"
    a.run()
    assert_list(a, ["QA-PO-1", "QA-PO-2"])
    assert a.session_state["_po_reg_selected"] is None if "_po_reg_selected" in a.session_state else True


def open_editor(a, number="qa-po-1"):
    a.session_state["_po_reg_selected"] = (("qa-nav-a", number), "")
    a.run()
    assert not a.exception, [x.message for x in a.exception]
    next(b for b in a.button if b.label == "✏️ Sửa PO khách").click().run()
    assert not a.exception, [x.message for x in a.exception]
    assert a.session_state["po_view_mode"] == "create"
    # AppTest retains pre-rerun widgets from the detail tree; render a fresh
    # tree without resending those removed widgets (same session, same app).
    a._run()
    assert not a.exception, [x.message for x in a.exception]


def test_existing_po_exit_returns_to_new_and_does_not_write(monkeypatch):
    a = start(monkeypatch)
    open_editor(a)
    before = list(fake.WRITES)
    a.button(key="hub_back_po").click().run()
    assert not a.exception, [x.message for x in a.exception]
    assert a.button(key="hub_po_new").label.endswith("Nhập PO mới"), [b.label for b in a.button]
    assert not a.button(key="hub_po_new").label.endswith("Tiếp tục PO đang sửa")
    assert fake.WRITES == before
    a.button(key="hub_po_new").click().run()
    assert a.text_input(key="po_no_input_val").value == ""
    assert a.selectbox(key="po_cust_sel").value == ""


def test_editing_business_date_then_back_keeps_draft(monkeypatch):
    from datetime import date
    a = start(monkeypatch)
    open_editor(a)
    a.date_input(key="po_date_val").set_value(date(2026, 8, 15)).run()
    a.button(key="hub_back_po").click().run()
    assert not a.exception, [x.message for x in a.exception]
    assert a.button(key="hub_po_new").label.endswith("Tiếp tục PO đang sửa")
    a.button(key="hub_po_new").click().run()
    assert a.date_input(key="po_date_val").value == date(2026, 8, 15)


def test_new_draft_resume_preserves_header_when_widgets_recreate(monkeypatch):
    from datetime import date
    a = start(monkeypatch)
    a.button(key="hub_back_po").click().run()
    a.button(key="hub_po_new").click().run()
    a.text_input(key="po_no_input_val").set_value("QA-NAV-UNSAVED")
    a.selectbox(key="po_cust_sel").set_value("QA-NAV-A")
    a.date_input(key="po_date_val").set_value(date(2026, 8, 15)).run()
    a.selectbox(key="_po_load_entity_sel").set_value("NEXGA").run()
    a.button(key="hub_back_po").click().run()
    assert a.button(key="hub_po_new").label.endswith("Tiếp tục PO đang sửa")
    # A real Streamlit browser may discard old widget state between screens.
    for key in ("po_no_input_val", "po_cust_sel", "po_date_val", "_po_load_entity_sel"):
        if key in a.session_state:
            del a.session_state[key]
    a.button(key="hub_po_new").click().run()
    assert not a.exception, [x.message for x in a.exception]
    assert a.text_input(key="po_no_input_val").value == "QA-NAV-UNSAVED"
    assert a.selectbox(key="po_cust_sel").value == "QA-NAV-A"
    assert a.date_input(key="po_date_val").value == date(2026, 8, 15)
    assert a.selectbox(key="_po_load_entity_sel").value == "NEXGA"


def test_clear_draft_button_removes_all_headers_and_keeps_new_po(monkeypatch):
    from datetime import date
    a = start(monkeypatch)
    a.button(key="hub_back_po").click().run()
    a.button(key="hub_po_new").click().run()
    a.text_input(key="po_no_input_val").set_value("QA-CLEAR-ONLY")
    a.selectbox(key="po_cust_sel").set_value("QA-NAV-A")
    a.date_input(key="po_date_val").set_value(date(2026, 8, 15)).run()
    a.selectbox(key="_po_load_entity_sel").set_value("NEXGA").run()
    a.button(key="hub_back_po").click().run()
    a.button(key="hub_po_new").click().run()
    assert a.text_input(key="po_no_input_val").value == "QA-CLEAR-ONLY"
    before = list(fake.WRITES)
    a.button(key="btn_reset_po_t4").click().run()
    assert not a.exception, [x.message for x in a.exception]
    assert a.text_input(key="po_no_input_val").value == ""
    assert a.selectbox(key="po_cust_sel").value == ""
    assert a.selectbox(key="_po_load_entity_sel").value == ""
    assert a.date_input(key="po_date_val").value != date(2026, 8, 15)
    assert fake.WRITES == before
    a.button(key="hub_back_po").click().run()
    assert a.button(key="hub_po_new").label.endswith("Nhập PO mới")
