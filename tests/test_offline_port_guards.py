"""Behavior contracts for intentional Offline-to-Staging adapters."""
import ast
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

TREE = ast.parse((Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf-8"))


def load_functions(names, **state):
    nodes = [n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes} == set(names)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "<offline port>", "exec"), state)
    return state


@pytest.mark.parametrize("can_see_price", [False, True])
def test_tracking_items_cannot_show_prices_without_permission(can_see_price):
    f = load_functions(
        {"po_item_table"}, pd=pd, CUSTOMS_EN_COL="Customs", VAT_NAME_COL="VAT",
        customs_name_of=lambda *_: "", vat_name_of=lambda *_: "",
        po_tint=lambda frame, _: frame, can=lambda flag: flag == "see_price" and can_see_price,
    )["po_item_table"]
    rows = [{"item_code": "ITEM", "qty": 2, "qty_received": 1, "unit_price": 123, "total_price": 246, "buying_price": 10}]
    customer = f(rows, "LOCAL-QA")
    supplier = f(rows, "LOCAL-QA", supplier=True)
    assert ("unit_price" in customer and "total_price" in customer) == can_see_price
    assert "unit_price" not in supplier and "buying_price" not in supplier
    assert supplier["qty_received"].tolist() == [1]


def test_po_preview_version_is_scoped_to_customer_and_guards_stale_save():
    orders = [{"id": 1, "customer": "A", "po_number": "DUP"}]
    preview = {"db_customer_orders": [dict(orders[0])]}
    live = {"db_customer_orders": orders}
    f = load_functions(
        {"_po_ident", "po_doc_version", "po_base_note", "po_guard"},
        safe_str=lambda x: str(x or "").strip(), st=SimpleNamespace(session_state={}),
        fetch_all_rows=lambda table: preview.get(table, ()), _read_table=lambda table: live.get(table, ()),
    )
    f["po_base_note"]("A", "DUP")
    orders.insert(0, {"id": 2, "customer": "B", "po_number": "DUP"})
    f["po_guard"]("A", "DUP")
    orders[-1]["id"] = 3
    with pytest.raises(ValueError, match="CHƯA GHI GÌ"):
        f["po_guard"]("A", "DUP")
    f["po_base_note"]("A", "DUP", version=f["po_doc_version"]("A", "DUP", fresh=True), force=True)
    f["po_guard"]("A", "DUP")
