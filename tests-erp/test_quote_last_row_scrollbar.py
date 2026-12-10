"""Quotation editor must reserve the horizontal scrollbar band after sizing rows."""
import ast
import re
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
import pandas as pd


def native_options(key, rows=10):
    src = Path("streamlit_app.py").read_text(encoding="utf-8")
    definition = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "_wrap_rows")
    st = SimpleNamespace(
        _main=SimpleNamespace(_get_delta_path_str=lambda: "qa"), session_state={"main_nav": "Báo giá"},
        container=lambda **kw: nullcontext(),
    )
    env = {
        "pd": pd, "st": st, "re": re, "can": lambda permission: False,
        "_is_mobile": lambda: False, "cost_overview_data": lambda *a: (None, [], None),
        "_auto_row_height": lambda *a: 56, "grid_column_pages": lambda df, *a, **k: (
            [list(df.columns)], {c: 120 for c in df.columns}),
        "grid_identity_columns": lambda cols: [],
        "money_column_format": lambda *a: None,
    }
    exec(compile(ast.Module([definition], []), "streamlit_app.py", "exec"), env)
    data = pd.DataFrame({"Item name": ["Tape guide"] * rows, "Specs": ["Line A\nLine B"] * rows, "Q'ty": [2] * rows})
    return env["_wrap_rows"](lambda df, **kw: (df, kw))(data, key=key, height=690)


def test_tenth_quote_row_fits_above_horizontal_scrollbar():
    df, options = native_options("main_editor_qa")
    assert len(df) == 10
    assert options["row_height"] == 68
    # Glide's header is 35 px; the ERP's scrollbar band needs at least 14 px.
    assert options["height"] >= 35 + 10 * 68 + 14
    assert df.iloc[-1]["Specs"] == "Line A\nLine B"


def test_other_editors_keep_the_old_geometry():
    _, options = native_options("po_editor_fix_string_fmt_1")
    assert options["height"] == 720
