"""Trang nhỏ thử component kéo thả thật trên trình duyệt (robot_keo_tha.js)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import streamlit as st, pandas as pd
from crm_sortable import sortable
if "df" not in st.session_state:
    st.session_state.df = pd.DataFrame({"No": range(1, 9), "Item": [f"IT-{i}" for i in range(1, 9)]})
df = st.session_state.df
with st.popover("↕ Kéo thả"):
    order = sortable(st, [(i, r) for i, r in enumerate(df["Item"])], "drag")
    if order:
        out = df.iloc[order].reset_index(drop=True); out["No"] = range(1, len(out) + 1)
        st.session_state.df = out; st.rerun()
st.write("ORDER=" + ",".join(st.session_state.df["Item"]) + "|NO=" + ",".join(map(str, st.session_state.df["No"])))
