"""Keep the operational stock balance unchanged when adding the PO-only view."""
import ast
from pathlib import Path


def test_po_only_stock_preserves_actual_outbound_but_excludes_adjustment():
    source = Path(__file__).resolve().parents[1] / "streamlit_app.py"
    tree = ast.parse(source.read_text(encoding="utf-8-sig"))
    fn = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "stock_now")
    rows = {
        "db_supplier_orders": [
            dict(po_number="NCC-1", item_code="X", qty=5, qty_received=5),
            dict(po_number="NCC-2", item_code="Y", qty=7),
        ],
        "db_customer_orders": [],
        "crm_tracking": [dict(po_no="NCC-2", order_type="NCC", status="Arrived")],
        "crm_po_follow": [dict(customer="QA", po_no="PO-1", item_code="X", qty=5, delivered_qty=3)],
        "crm_stock_moves": [dict(item_code="X", qty=2)],
    }
    env = dict(stock_key_fn=lambda alias: lambda code, owner: str(code or ""),
               _stock_table_ok=lambda table: True, fetch_all_rows=rows.__getitem__,
               read_table_cached=rows.__getitem__, po_key=str, safe_str=lambda value: str(value or ""),
               to_float=lambda value: float(value or 0))
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "<stock_now>", "exec"), env)
    stock = env["stock_now"]
    full, _ = stock()
    po, _ = stock(po_only=True)
    assert (full["X"]["in"], full["X"]["out"], full["X"]["adj"], full["X"]["qty"]) == (5, 3, 2, 4)
    assert (po["X"]["in"], po["X"]["out"], po["X"]["adj"], po["X"]["qty"]) == (5, 3, 0, 2)
    assert full["Y"]["qty"] == 7 and "Y" not in po
