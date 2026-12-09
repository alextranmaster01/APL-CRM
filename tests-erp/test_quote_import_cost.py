"""Price history stays faithful to its import and never borrows another transaction."""
import ast
from pathlib import Path

import pytest

from erp_quote_import_cost import carry_inventory_history_costs, history_import_cost_fields, matched_import_costs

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


def test_inventory_serialization_preserves_matching_amounts_and_refuses_conflicting_duplicates():
    source = dict(STOCK, code="CODE-5", name="Item", date="2026-09-22", quote_no="TEST-1", unit_price=480000)
    entry = dict(QUOTE, item_code="CODE-5", item_name="Item")
    actual = carry_inventory_history_costs([entry], [source], {"fixture": "Fixture"})
    assert actual[0]["buying_price_rmb"] == 60
    assert actual[0]["buying_price_vnd"] == 240000
    assert entry["buying_price_rmb"] == 0
    conflict = carry_inventory_history_costs([entry], [source, dict(source, buying_price_rmb=12)], {"fixture": "Fixture"})
    assert conflict[0]["buying_price_rmb"] == 0


def test_inventory_history_applies_cost_copy_before_inserting():
    tree = ast.parse((ROOT / "streamlit_tab_inventory.py").read_text(encoding="utf-8-sig"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    copy = next(n for n in calls if n.func.id == "carry_inventory_history_costs")
    push = next(n for n in calls if n.func.id == "db_insert" and n.args and isinstance(n.args[0], ast.Constant)
                and n.args[0].value == "crm_quotations_log")
    assert copy.lineno < push.lineno
