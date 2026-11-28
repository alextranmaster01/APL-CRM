"""Trang nhỏ thử component kéo thả thật trên trình duyệt (robot_keo_tha.js): cùng CSS khung rộng + nhãn dài như Báo giá."""
import os, re, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, R)
import streamlit as st, pandas as pd
from crm_sortable import sortable
css = re.search(r'^\[data-testid="stPopoverBody"\]:has\(\[class\*="st-key-crmdrag_"\]\).*$', open(R + "/streamlit_app.py", encoding="utf-8").read(), re.M).group(0)
st.html(f"<style>{css}</style>")
if "df" not in st.session_state:
    st.session_state.df = pd.DataFrame({"No": range(1, 11), "Item code": [f"KLJ-MC{280+i}-01" for i in range(1, 11)],
        "Item name": [f"IT-{i} HANDLE W/ LEVER.TAPE GUIDE R SPRING CLAMP ASSY" for i in range(1, 11)],
        "Specs": ["Tay cầm dẫn băng / Thanh dẫn hướng, dùng cho máy cắm linh kiện"] * 10, "Q'ty": [2] * 10})
df = st.session_state.df
with st.popover("↕ Kéo thả"), st.container(key="crmdrag_q_drag"):
    order = sortable(st, [(i, [r["Item code"], r["Item name"], r["Specs"], str(r["Q'ty"])]) for i, r in enumerate(df.to_dict("records"))],
                     "drag", ["Mã", "Tên hàng", "Specs", "SL"])
    if order:
        out = df.iloc[order].reset_index(drop=True); out["No"] = range(1, len(out) + 1)
        st.session_state.df = out; st.rerun()
st.write("ORDER=" + ",".join(x.split()[0] for x in st.session_state.df["Item name"]) + "|NO=" + ",".join(map(str, st.session_state.df["No"])))
