"""The real review route replaces the composer and returns to the same draft."""
import ast
from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_review_replaces_composer_and_closing_restores_draft():
    source = (Path(__file__).resolve().parents[1] / "streamlit_tab_quote.py").read_text()
    render = next(n for n in ast.parse(source).body
                  if isinstance(n, ast.FunctionDef) and n.name == "_render")
    gate = next((n for n in render.body if isinstance(n, ast.If)
                 and "_q_review_snapshot" in ast.unparse(n.test)), None)
    assert gate is not None, "quote must route into Review before drawing the composer"
    assert isinstance(gate.body[-1], ast.Return)
    assert gate.lineno < next(n.lineno for n in render.body if isinstance(n, ast.If)
                   and ast.unparse(n.test) == "view_mode == 'editor'")
    review = next(n for n in render.body
                  if isinstance(n, ast.FunctionDef) and n.name == "render_customer_review")
    helper = next(n for n in render.body
                  if isinstance(n, ast.FunctionDef) and n.name == "customer_item_rows")
    entry = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text()
    fields = next(n for n in ast.parse(entry).body
                  if isinstance(n, ast.FunctionDef) and n.name == "quote_item_fields")
    dataframe_base = next(n for n in ast.parse(entry).body
                          if isinstance(n, ast.FunctionDef) and n.name == "_st_base")
    quote_rows = [{"No": 1, "Item name": "QA · QA", "Q'ty": 2, "Unit price(VND)": 50000,
                   "Total price(VND)": 100000, "Buying price(VND)": 30000, "Tên VAT": "Van khí nén"}]
    script = f"""
import pandas as pd
import re
from types import SimpleNamespace
import streamlit as st
state = st.session_state
view_mode = "editor"
state.setdefault("quote_df", pd.DataFrame({quote_rows!r}))
draft_queue = SimpleNamespace(pending=False)
safe_str = lambda v: "" if pd.isna(v) else str(v)
local_parse_money = float
local_fmt_vnd = lambda n: f"{{float(n):,.0f}}"
fmt_num = lambda n: f"{{float(n):g}}"
NEGO_COL = "Nego price"
IMAGE_COL = "Image"
VAT_NAME_COL = "Tên VAT"
def review():
    state.update(show_review=True, _q_review_snapshot=("12 tháng", "APL",
        ("No", "Item name", "Q'ty", "Unit price(VND)", "Total price(VND)"), 8))
"""
    script += ast.get_source_segment(entry, fields) + "\n"
    script += ast.get_source_segment(entry, dataframe_base) + "\ndef demo():\n"
    # Mirror the real early route: dependencies below the gate are not initialized.
    if helper.lineno < gate.lineno:
        script += "    " + ast.get_source_segment(source, helper) + "\n"
    script += "    " + ast.get_source_segment(source, review) + "\n"
    script += "    " + ast.get_source_segment(source, gate) + """
    st.data_editor(state.quote_df)
    st.button("Review", on_click=review)
demo()
"""
    at = AppTest.from_string(script).run()
    assert len(at.dataframe) == 1
    assert "Buying price(VND)" in at.dataframe[0].value.columns
    at.button[0].click().run()
    assert not at.exception
    assert [b.key for b in at.button] == ["q_close_review"]
    assert len(at.dataframe) == 1
    preview = at.dataframe[0].value
    assert "Buying price(VND)" not in preview.columns
    assert preview["Item name"].iloc[0] == "QA"
    assert preview["Tên VAT"].tolist() == ["Van khí nén", ""]
    assert preview["Total price(VND)"].tolist() == ["100,000", "100,000"]
    assert any("108,000 VND" in m.value for m in at.markdown)
    at.button(key="q_close_review").click().run()
    assert not at.exception
    assert at.dataframe[0].value.to_dict("records") == quote_rows
    assert not at.session_state["show_review"]


def test_escape_dispatches_close_only_in_review():
    import shutil
    import subprocess
    import re
    import pytest

    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    source = (Path(__file__).resolve().parents[1] / "streamlit_tab_quote.py").read_text()
    script = re.search(r'_review_html\(r"""<script>\s*(.*?)\s*</script>"""', source, re.S).group(1)
    harness = """
const assert = require('node:assert/strict');
let marker = true, clicks = 0, cb;
const win = {
  document: {querySelector: s => s === ".q-review-on" ? marker : {disabled: false, click() {clicks++}}},
  addEventListener: (name, handler, capture) => {assert.equal(name,"keydown"); assert.equal(capture,true); cb=handler},
  removeEventListener: () => null,
};
global.window = {parent: win};
""" + script + """
function event(key, repeat=false) {
  let stopped = 0;
  cb({key, repeat, preventDefault() {stopped++}, stopImmediatePropagation() {stopped++}});
  return stopped;
}
assert.equal(event('Enter'),0);
assert.equal(event('Escape',true),0);
assert.equal(event('Escape'),2);
assert.equal(clicks,1);
marker=false;
assert.equal(event('Escape'),0);
assert.equal(clicks,1);
"""
    subprocess.run([node, "-e", harness], check=True, timeout=10)
