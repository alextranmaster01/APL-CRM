"""Price history stays faithful to its import and never borrows another transaction."""
import ast
import json
from pathlib import Path

import pytest

from erp_quote_import_cost import history_import_cost_fields, matched_import_costs

ROOT = Path(__file__).resolve().parents[1]
QUOTE = dict(history_id="IMP-KHO-fixture", date="2026-09-22", customer="Fixture",
             quote_no="TEST-1", item_code="CODE-5\nDescription", specs="Spec A", qty=5,
             unit_price=480000, buying_price_rmb=0, buying_price_vnd=0)
STOCK = dict(po_date=QUOTE["date"], customer="fixture", po_no="test-1", hev_code="CODE-5 Description",
             specs="spec a", qty=5, po_unit_price_vnd=480000, buying_price_rmb=60,
             buying_price_vnd=240000, exchange_rate=4000)


def test_keeps_both_cost_currencies_and_does_not_infer_a_rate():
    assert history_import_cost_fields(STOCK)["buying_price_vnd"] == 240000
    only_rmb = history_import_cost_fields({"buying_price_rmb": 60})
    assert only_rmb["buying_price_rmb"] == 60
    assert only_rmb["buying_price_vnd"] == only_rmb["exchange_rate"] == 0


@pytest.mark.parametrize(("field", "wrong"), [
    ("customer", "Other"), ("po_no", "Other"), ("po_date", "2026-09-23"),
    ("hev_code", "CODE-5"), ("specs", "Wrong"), ("qty", 2), ("po_unit_price_vnd", 132)
])
def test_never_takes_a_price_from_another_transaction(field, wrong):
    assert matched_import_costs([QUOTE], [dict(STOCK, **{field: wrong})]) == [{}]


def test_exact_unique_legacy_match_is_only_a_reference():
    assert matched_import_costs([QUOTE], [STOCK])[0]["buying_price_vnd"] == 240000
    assert QUOTE["buying_price_vnd"] == 0
    assert matched_import_costs([QUOTE], [STOCK, dict(STOCK, buying_price_rmb=1)]) == [{}]
    assert matched_import_costs([dict(QUOTE, buying_price_vnd=123)], [STOCK]) == [{}]
    assert matched_import_costs([dict(QUOTE, history_id="actual-quote")], [STOCK]) == [{}]


def test_inventory_price_history_serialization_preserves_costs_but_other_imports_do_not_change():
    tree = ast.parse((ROOT / "streamlit_app.py").read_text(encoding="utf-8-sig"))
    func = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "price_history_records")
    namespace = dict(safe_str=lambda v: str(v or ""), norm_key=lambda v: str(v or "").lower(),
                     to_float=lambda v: float(v or 0), json=json)
    exec(compile(ast.Module(body=[func], type_ignores=[]), "<test>", "exec"), namespace)
    raw = dict(STOCK, code="CODE-5", name="Item", date="2026-09-22", quote_no="TEST-1",
               unit_price=480000)
    args = ([dict(sheet="KHO", rows=[raw, dict(raw, code="CODE-6", buying_price_rmb=None)])],
            {"fixture": "Fixture"}, [])
    serialize = namespace["price_history_records"]
    imported, _, _ = serialize(*args, "IMP-KHO-fixture")
    assert [r["buying_price_rmb"] for r in imported] == [60, 0]
    assert all(set(r) == set(imported[0]) for r in imported)
    other, _, _ = serialize(*args, "IMP-SHEET-fixture")
    assert "buying_price_rmb" not in other[0]
