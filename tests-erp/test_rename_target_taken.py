"""24/12: đổi PO tạm sang số đã là PO khác của cùng khách → báo rõ (không còn 'PO mới đã có dữ liệu tại crm_quote_outcomes')."""
import ast, pathlib, types, pytest

SRC = pathlib.Path(__file__).resolve().parents[1].joinpath("streamlit_app.py").read_text(encoding="utf-8")
TREE = ast.parse(SRC)


def _fn(name):
    node = next(n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name == name)
    return ast.get_source_segment(SRC, node)


def _load(rows, taken):
    ns = {"safe_str": lambda v: "" if v is None else str(v), "is_customer_po": lambda c, n: taken,
          "fetch_rows": lambda t, cols: rows}
    exec(_fn("rename_target_taken"), ns)
    return ns["rename_target_taken"]


def test_taken_number_gives_clear_message():
    rows = [{"customer": "AJAX", "po_number": "PRE-ORDER 20261223"}] * 6 + [{"customer": "AJAX", "po_number": "TAM-1"}]
    with pytest.raises(ValueError, match=r"PRE-ORDER 20261223 đã là một PO khác của AJAX \(6 item\)"):
        _load(rows, True)("AJAX", "PRE-ORDER 20261223")


def test_free_number_passes():
    assert _load([], False)("AJAX", "PO-MOI") is None


def test_both_rename_paths_check_target():
    assert "rename_target_taken(customer, new)" in _fn("preview_rename_customer_po")
    assert "rename_target_taken(customer, new)" in _fn("rename_customer_po")
