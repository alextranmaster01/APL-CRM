"""PA1/P5: paged_df chia trang bảng chỉ xem; ít dòng thì giữ nguyên; lọc lại ít dòng hơn thì về trang 1."""
import ast, pathlib
from streamlit.testing.v1 import AppTest

SRC = pathlib.Path("streamlit_app.py").read_text(encoding="utf-8")
FN = next(ast.get_source_segment(SRC, n) for n in ast.parse(SRC).body if isinstance(n, ast.FunctionDef) and n.name == "paged_df")


def _app(fn_src):
    import streamlit as st, pandas as pd
    ns = {"st": st}; exec(fn_src, ns); paged_df = ns["paged_df"]
    n = st.session_state.get("n", 450)
    paged_df(pd.DataFrame({"i": range(n)}), "t", page_size=200, hide_index=True)


def _run(n, page=None, at=None):
    at = at or AppTest.from_function(_app, args=(FN,))
    at.session_state["n"] = n
    if page is not None: at.number_input(key="_pg_t").set_value(page)
    at.run(); assert not at.exception
    return at


def test_small_table_not_paged():
    at = _run(150)
    assert len(at.number_input) == 0 and len(at.dataframe[0].value) == 150


def test_pages_and_last_page():
    at = _run(450)
    assert at.number_input(key="_pg_t").max == 3 and list(at.dataframe[0].value["i"])[:1] == [0] and len(at.dataframe[0].value) == 200
    at = _run(450, page=3, at=at)
    assert list(at.dataframe[0].value["i"]) == list(range(400, 450))


def test_filter_shrinks_resets_to_page_1():
    at = _run(450); at = _run(450, page=3, at=at)
    at = _run(250, at=at)
    assert at.number_input(key="_pg_t").value == 1 and len(at.dataframe[0].value) == 200
