import sys; import os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import streamlit as st, pandas as pd, erp_returns as R
CALLS = []
import builtins
if not hasattr(builtins, "_RC"): builtins._RC = []
CALLS = builtins._RC
class Q:
    def __init__(s): s.calls = CALLS
    def table(s, t): return s
    def update(s, d): s.calls.append(("upd", d.get("deleted"))); return s
    def in_(s, c, v): s.calls.append(("in", list(v))); return s
    def insert(s, r): return s
    def execute(s): return s
rows = [{"id": 1, "kind": "sale", "po_no": "AN-1", "amount": 1, "amount_vnd": 1}, {"id": 2, "kind": "sale", "po_no": "AN-2", "amount": 1, "amount_vnd": 1}]
st.write("CALLS", CALLS)
R.render(st, pd, Q(), "gd", rows, [], [], [], True, True, lambda: None, verify=lambda p: p == "pw")
