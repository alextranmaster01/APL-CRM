from copy import deepcopy
from erp_stock import crm_inventory_rows, stock_balance
from delivery_batch import prepare, stock_out_lines

def test_delivered_quantity_changes_the_canonical_crm_balance_not_history():
    normal=lambda code, party="":str(code or "").upper()
    original_history=[dict(item_code="X",qty=5,customer="A")]
    snapshot=dict(crm_po_follow=[dict(id=1,customer="A",po_no="P",item_code="X",qty=5,amount=500,status="open")],
                  crm_tracking=[],crm_payments=[])
    after,_=prepare(snapshot,"A",{1:3},"2026-12-08","QA","folder","proof")
    def calculate(state):
        bal=stock_balance([], [dict(item_code="X",supplier="S",qty=5,qty_received=5)], [], [], normal, str)
        for r in stock_out_lines([],state["crm_tracking"],state["crm_po_follow"]):
            qty=r["qty"]
            k=normal(r["item_code"],r["customer"])
            bal[k]["out"]+=qty; bal[k]["qty"]=bal[k]["in"]-bal[k]["out"]+bal[k]["adj"]
        return crm_inventory_rows(bal)
    before, current=calculate(snapshot),calculate(after)
    assert before[0]["Tồn thực tế CRM"] == 5
    assert current[0]["Tồn thực tế CRM"] == 2 and current[0]["Đã xuất"] == 3
    assert original_history[0]["qty"]==5 and snapshot["crm_po_follow"][0]["status"]=="open"

def test_inventory_rows_are_read_only_one_per_canonical_code_and_no_fake_zero():
    bal={"X1":dict(name="Vòi phun",in_=5,out=5,adj=0,qty=0), "Y1":dict(name="Bản lề",qty=-2)}
    bal["X1"]["in"]=5
    before=deepcopy(bal)
    assert {r["Tồn thực tế CRM"] for r in crm_inventory_rows(bal)} == {0,-2}
    assert [r["Mã kho"] for r in crm_inventory_rows(bal,"voi phun")] == ["X1"]
    assert [r["Mã kho"] for r in crm_inventory_rows(bal,"mã khách",("X1","X1","NOT-TRACKED"))] == ["X1"]
    assert crm_inventory_rows(bal,"missing") == []
    assert bal == before

def test_crm_balance_widget_uses_read_only_stock_callback_and_hides_incomplete_numbers():
    from streamlit.testing.v1 import AppTest
    src = """
import pandas as pd
import streamlit as st
from streamlit_tab_inventory import _render_crm_balance
def stock():
    return {"X":{"name":"Test item","in":5,"out":3,"adj":0,"qty":2}}, lambda code, party: code
_render_crm_balance(st,pd,stock,st.session_state.get("fail",{}),"",[])
"""
    app=AppTest.from_string(src).run()
    assert not app.exception
    assert app.dataframe[0].value.iloc[0]["Tồn thực tế CRM"]==2
    app.session_state["fail"]={"_err_crm_po_follow":True}
    app.run()
    assert not app.exception
    assert not app.dataframe and len(app.warning)==1
