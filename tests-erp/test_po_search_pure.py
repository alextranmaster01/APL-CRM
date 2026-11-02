"""Pure search tests: deliberately avoid importing Streamlit or live Supabase."""
import ast
import re
import unicodedata
import unittest
from pathlib import Path


def pure_api():
    source = (Path(__file__).resolve().parents[1] / "po_search_ui.py").read_text(encoding="utf-8")
    parsed = ast.parse(source)
    wanted = {"fold", "match", "row_text", "related_index"}
    nodes = [
        node for node in parsed.body
        if isinstance(node, ast.FunctionDef) and node.name in wanted
        or isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "FIELDS" for target in node.targets
        )
    ]
    scope = {"re": re, "unicodedata": unicodedata}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "po_search_ui.py", "exec"), scope)
    return scope


class PoInputSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = pure_api()

    def test_accents_and_multiple_terms(self):
        match = self.api["match"]
        self.assertTrue(match("bom chan khong KHD200", "Bơm chân không / KHD200-306-G1"))
        self.assertTrue(match("sMC 75", "SMC / Cylinder 75 tấn"))
        self.assertFalse(match("smc 80", "SMC / Cylinder 75 tấn"))

    def test_punctuation_tolerant_item_and_po(self):
        match = self.api["match"]
        self.assertTrue(match("KHD200306G1", "KHD200-306-G1"))
        self.assertTrue(match("PO123 02", "PO-123/02"))
        self.assertFalse(match("PO999", "PO-123/02"))

    def test_index_uses_customer_and_po_identity(self):
        rows = {
            "crm_purchases": [
                {"customer": "A", "po_no": "PO-001", "item_code": "PART-A", "item_name": "Needle"},
                {"customer": "B", "po_no": "PO-001", "item_code": "PART-B", "item_name": "Cylinder"},
            ],
            "db_supplier_orders": [
                {"customer": "A", "customer_po": "PO-001", "item_code": "S-A", "supplier": "SUP-A"},
            ],
            "crm_documents": [
                {"customer": "B", "po_no": "PO-001", "doc_no": "BILL-B"},
            ],
            "crm_tracking": [
                {"order_type": "NCC", "partner": "A", "po_no": "PO-001", "awb": "MUST-NOT-BE-IN-A"},
                {"order_type": "KH", "partner": "A", "po_no": "PO-001", "awb": "AWB-A"},
            ],
        }
        def fetch(name):
            return rows.get(name, [])
        index = self.api["related_index"]([("A", "PO-001"), ("B", "PO-001")], fetch)
        self.assertIn("PART-A", index[("A", "PO-001")])
        self.assertIn("AWB-A", index[("A", "PO-001")])
        self.assertNotIn("PART-B", index[("A", "PO-001")])
        self.assertNotIn("MUST-NOT-BE-IN-A", index[("A", "PO-001")])
        self.assertIn("PART-B", index[("B", "PO-001")])
        self.assertIn("BILL-B", index[("B", "PO-001")])

    def test_search_excludes_financial_values(self):
        row_text = self.api["row_text"]
        displayed = row_text({"item_name": "Valve", "item_code": "J-20",
                              "buying_price_rmb": 998877, "profit_vnd": 123456,
                              "po_no": "PO-20"})
        self.assertIn("Valve", displayed)
        self.assertIn("PO-20", displayed)
        self.assertNotIn("998877", displayed)
        self.assertNotIn("123456", displayed)


if __name__ == "__main__":
    unittest.main()
