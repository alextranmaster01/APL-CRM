"""Check actual Streamlit call boundaries for the Staging compatibility paths."""
from pathlib import Path

import _ramdb as fake
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def entry(monkeypatch, page):
    monkeypatch.setenv("CRM_DEMO", "1")
    monkeypatch.setattr("supabase.create_client", fake.create_client)
    a = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60)
    a.secrets["supabase"] = {"url": "https://fake.invalid", "key": "test-only"}
    a.secrets["google_oauth"] = {}
    a.query_params["s"] = "tok-audit_gd"
    a.session_state["_pending_nav"] = page
    a.run()
    assert not a.exception, [x.message for x in a.exception]
    assert a.session_state["main_nav"] == page
    return a


def test_work_center_renders_from_main_app(monkeypatch):
    a = entry(monkeypatch, "Trung tâm công việc")
    for tile in ("all", "track", "sales", "money"):
        assert a.button(key=f"hub_ttcv_entry_t_{tile}").key
    a.button(key="hub_ttcv_entry_t_sales").click().run()
    assert not a.exception, [x.message for x in a.exception]
    assert a.button(key="v4_kpi_go_0").key == "v4_kpi_go_0"


def test_supplier_payment_and_currency_fund_render_from_documents(monkeypatch):
    a = entry(monkeypatch, "Hóa đơn & Chứng từ")
    for view in ("documents", "payment_invoice", "lookup", "supplier_pay", "recent"):
        assert a.button(key=f"hub_hoa_don_t_{view}").key
    a.button(key="hub_hoa_don_t_supplier_pay").click().run()
    assert not a.exception, [x.message for x in a.exception]
    a.toggle(key="fx_show").set_value(True).run()
    assert not a.exception, [x.message for x in a.exception]


def test_document_lookup_and_recent_have_distinct_routes(monkeypatch):
    a = entry(monkeypatch, "Hóa đơn & Chứng từ")
    a.button(key="hub_hoa_don_t_lookup").click().run()
    assert not a.exception, [x.message for x in a.exception]
    assert a.session_state["docs_view_mode"] == "lookup"
    a.button(key="dossier_home").click().run()
    a.button(key="hub_hoa_don_t_recent").click().run()
    assert not a.exception, [x.message for x in a.exception]
    assert a.session_state["docs_view_mode"] == "recent"
