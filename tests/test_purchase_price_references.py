"""Regression coverage for price references and PO purchase costs."""
import ast
from datetime import date
from pathlib import Path
import re
import unicodedata
import unittest

from erp_price_history import reference_candidates


def po_matcher():
    path = Path(__file__).resolve().parents[1] / "streamlit_tab_po.py"
    source = ast.parse(path.read_text(encoding="utf-8"))
    node = next(n for n in ast.walk(source)
                if isinstance(n, ast.FunctionDef) and n.name == "kho_latest_buy")

    def normalize(value):
        value = unicodedata.normalize("NFKD", str(value or "").casefold())
        return re.sub(r"[^a-z0-9]", "", value)

    scope = {"normalize_match_str": normalize, "to_float": lambda v: float(v or 0),
             "buy_order": lambda row: row["id"]}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec"), scope)
    return scope["kho_latest_buy"]


class PurchaseReferences(unittest.TestCase):
    def test_po_rejects_placeholder_code_with_different_model(self):
        wrong = dict(id=22008, item_code="N/A", item_name="Sửa chữa matching box",
                     specs="iMat1330L-0505-S", buying_price_rmb=6500, exchange_rate=4000)
        self.assertIsNone(po_matcher()([wrong], "N/A", "Dịch vụ sửa chữa matching box",
                                       "iMat1330P-0605-S"))

    def test_po_waits_for_confirmation_when_exact_prices_conflict(self):
        repair = dict(id=1, item_code="R-1", item_name="Repair matching box",
                      specs="iMat1330P-0605-S", buying_price_rmb=500, exchange_rate=4000)
        conflicts = []
        selected = po_matcher()([repair, dict(repair, id=2, buying_price_rmb=6500)],
                                "R-1", repair["item_name"], repair["specs"], conflicts=conflicts)
        self.assertIsNone(selected)
        self.assertEqual([item["id"] for item in conflicts], [2, 1])

    def test_quote_suggestion_retains_source_and_similarity(self):
        origin = dict(id=22, src="BG", ref="BG-OLD", customer="Khách nguồn",
                      texts=["N/A", "Repair matching box", "iMat1330L-0505-S"],
                      date=date(2026, 11, 24), order=0, buy_vnd=26000000)
        candidates = reference_candidates("N/A", "Repair matching box", "iMat1330P-0605-S", [origin])
        self.assertEqual(len(candidates), 1)
        self.assertGreater(candidates[0]["similarity"], 75)
        self.assertLess(candidates[0]["similarity"], 100)
        self.assertEqual((candidates[0]["ref"], candidates[0]["customer"]), ("BG-OLD", "Khách nguồn"))
        self.assertEqual(reference_candidates("N/A", "New matching box", "iMat1330P-0605-S", [origin]), [])


if __name__ == "__main__":
    unittest.main()
