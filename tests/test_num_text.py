"""01/12 Sửa nhanh báo giá: AP 9,500,000 hiện '9.5e+06' rồi đọc lại thành 9 -> giá bán 9, lãi âm."""
import re, ast, pathlib
import numpy as np

_src = pathlib.Path(__file__).resolve().parents[1].joinpath("streamlit_app.py").read_text(encoding="utf-8")
_ns = {"re": re, "np": np, "safe_str": lambda v: "" if v is None else str(v)}
for _n in ("parse_number", "num_text"):
    _fn = next(n for n in ast.parse(_src).body if isinstance(n, ast.FunctionDef) and n.name == _n)
    exec(compile(ast.Module([_fn], []), "streamlit_app.py", "exec"), _ns)
parse_number, num_text = _ns["parse_number"], _ns["num_text"]


def test_round_trip_lon_nho():
    for v in (0, 5, 12.5, 0.75, 3550, 9_500_000, 25_000_000, 451_520_000, 12_345_678, 1_234_567.5, -2_000_000, "9,500,000"):
        assert parse_number(num_text(v)) == parse_number(v), v
        assert "e" not in num_text(v)


def test_hien_thi():
    assert num_text(9_500_000) == "9,500,000" and num_text(12.5) == "12.5" and num_text(5.0) == "5"


def test_khong_con_dinh_dang_g_o_bang_chi_phi_sua_nhanh():
    q = pathlib.Path(__file__).resolve().parents[1].joinpath("streamlit_tab_quote.py").read_text(encoding="utf-8")
    assert 'map(lambda v: f"{float(v):g}")' not in q
