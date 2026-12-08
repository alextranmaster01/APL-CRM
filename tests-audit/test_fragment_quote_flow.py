"""Exercise the current quote-grid component event under Streamlit's fragment wrapper."""
import hashlib
from pathlib import Path
import pandas as pd
import streamlit as st
from streamlit.testing.v1 import AppTest
import crm_speed_grid
import _ramdb as fake


def test_component_delta_updates_quote_total_and_buyer_in_fragment(monkeypatch):
    monkeypatch.setenv("CRM_DEMO","1")
    monkeypatch.setenv("CRM_TAB_FRAGMENT","1")
    monkeypatch.setattr("supabase.create_client", fake.create_client)
    database = fake.create_client().db
    monkeypatch.setitem(database,"crm_customers",[dict(id=1,short_name="TEST-UI",eng_name="TEST UI")])
    monkeypatch.setitem(database,"crm_quotations_log",[])
    original = fake.RPC.execute
    def rpc(self):
        if self.name == "crm_recovery_generation": return fake.Res("test-generation")
        if self.name in ("crm_recovery_locked_documents","crm_company_expense_snapshot"): return fake.Res([])
        return original(self)
    monkeypatch.setattr(fake.RPC,"execute",rpc)
    queued=[]
    received=[]
    original_component=crm_speed_grid._component
    def widget(**kwargs):
        if kwargs["key"] != "quote_speed_grid":
            return original_component(**kwargs)
        if queued:
            edits=queued.pop(0)
            received.append(edits.copy())
            st.session_state[kwargs["key"]]={"widget":kwargs["widget"],"delta":
                {"edited_rows": {"0": edits},"added_rows":[],"deleted_rows":[]}}
            kwargs["on_change"]()
    monkeypatch.setattr(crm_speed_grid,"_component",widget)
    a=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"streamlit_app.py"),default_timeout=65)
    a.secrets["supabase"]={"url":"https://fake.invalid","key":"test-only"}
    a.secrets["google_oauth"]={}
    a.query_params["s"]="tok-audit_gd"
    a.session_state["_pending_nav"]="Báo giá"
    a.session_state["q_cust"]="TEST-UI"
    a.session_state["_pending_q_no"]="QA-FRAGMENT-DELTA"
    a.session_state["quote_view_mode"]="editor"
    a.session_state["q_line_costs"]=True
    a.run()
    assert not a.exception,[e.message for e in a.exception]
    assert a.session_state["main_nav"] == "Báo giá"
    a.session_state["quote_df"]=pd.DataFrame([{
        "Item code":"QA-VALVE","Item name":"Synthetic valve","Q'ty":2,
        "AP price(VND)":100000,"Unit price(VND)":150000,"Buying price(VND)":50000,
        "__row_id":hashlib.sha256(b"qa-row").hexdigest()[:32]}])
    queued.append({"Unit price(VND)":200000,"Buyer %":10})
    a.run()
    assert not a.exception,[e.message for e in a.exception]
    assert not queued and len(received)==1
    row=a.session_state["quote_df"].iloc[0]
    assert row["Total price(VND)"]==400000 and row["Buyer(%)"]==40000,row.to_dict()
    assert not database["crm_quotations_log"]
