"""Exercise real Streamlit countdown filter widgets against synthetic PO rows."""
import ast
from pathlib import Path

from streamlit.testing.v1 import AppTest
from streamlit.testing.v1.element_tree import ButtonGroup


def test_countdown_filters_and_delivery_use_offline_toolbar(monkeypatch):
    # AppTest treats button groups as multi-select; the real single-select
    # frontend sends one option index, even though session_state is a string.
    original = ButtonGroup.indices.fget
    def indices(widget):
        value = widget.value
        if isinstance(value, str):
            return [next(i for i, option in enumerate(widget.options)
                         if option.content == value)]
        return original(widget)
    monkeypatch.setattr(ButtonGroup, "indices", property(indices))

    app = Path(__file__).resolve().parents[1] / "streamlit_app.py"
    source = app.read_text()
    function = next(node for node in ast.parse(source).body
                    if isinstance(node, ast.FunctionDef) and node.name == "render_po_follow")
    script = """
import collections, datetime, json
import pandas as pd
import streamlit as st
p1 = dict(po_no="QA-OVERDUE", customer="QA A", item_code="QA-1", item_name="Item A", level="overdue")
p2 = dict(po_no="QA-SHIPPED", customer="QA B", item_code="QA-2", item_name="Item B", level="done")
def po_follow_rows():
    return [dict(p1), dict(p2)], ""
def po_follow_groups(rows, today):
    return [dict(key=(r["customer"],r["po_no"]), level=r["level"], items=[r],
                 pending=r["level"] != "done", days=-1, status=r["level"], deadline=today, label="QA") for r in rows]
def follow_status(r, today): return r["level"], r["level"], -1
def search_box(*a, **k): return st.text_input("Tìm PO", key=a[0])
def render_delivery_batch_preview(*a, **k): st.caption("QA_DELIVERY_RENDERED")
def one_job(): return {}
def action_grid(df, *args, **kwargs): st.dataframe(df); return None
def clear_action_grid(*a): pass
def workflow_focus_selection(*a, **k): pass
def safe_str(s): return "" if s is None else str(s)
def norm_key(s): return str(s).lower()
def vn_now(): return datetime.datetime(2026,12,10)
"""
    at = AppTest.from_string(script + "\n" + ast.get_source_segment(source, function)
                             + "\nrender_po_follow(st.container(), st.container())\n").run()
    assert not at.exception
    assert any(x.proto.popover.label == "Đợt giao hàng" for x in at.get("popover"))
    assert any(x.proto.popover.label == "Lọc PO" for x in at.get("popover"))
    assert at.dataframe[0].value["Số PO"].tolist() == ["QA-OVERDUE"]
    at.button(key="pf_bucket_delivered").click().run()
    assert not at.exception
    assert at.dataframe[0].value["Số PO"].tolist() == ["QA-SHIPPED"]
    at.button(key="pf_bucket_clear").click().run()
    assert not at.exception
    assert at.dataframe[0].value["Số PO"].tolist() == ["QA-SHIPPED"]
    at.text_input(key="pf_q").set_value("qa-overdue").run()
    assert not at.exception
    assert at.dataframe[0].value["Số PO"].tolist() == ["QA-OVERDUE"]
