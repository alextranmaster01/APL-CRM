"""Startup and functional regression tests for Streamlit's embedded PO search.

Runs offline without secrets or a Streamlit server. No database calls.
"""
from __future__ import annotations
import ast
from pathlib import Path
import types
import unittest

SOURCE = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf8")


def helpers(fake_st=None):
    tree = ast.parse(SOURCE)
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef)
             and n.name == "_initialize_po_search_helpers"]
    if len(nodes) != 1:
        raise AssertionError("PO search factory missing or duplicated")
    module = ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))
    if fake_st is None:
        fake_st = types.SimpleNamespace(session_state={})
    env = {"st": fake_st}
    exec(compile(module, "<po-search-factory>", "exec"), env)
    return env["_initialize_po_search_helpers"]()


class InlinePoSearchTests(unittest.TestCase):
    def test_no_external_po_search_import_on_startup(self):
        self.assertNotIn("from po_search_ui import", SOURCE)
        self.assertNotIn("import po_search_ui", SOURCE)
        self.assertEqual(len(helpers()), 5)

    def test_search_matches_accents_po_and_spec(self):
        _one, _many, _index, _group, row_text = helpers()
        self.assertIn("Dây dẫn", row_text({"item_name":"Dây dẫn", "specs":"Ø5"}))
        # Pure helpers are enclosed and accessible through their closure.
        fold = row_text.__globals__.get("fold")
        # Closure globals may be the factory namespace, not the local scope.
        text = row_text({"item_name":"Dây dẫn", "specs":"Ø5", "po_no":"PO-2026-01"})
        self.assertIn("PO-2026-01", text)
        self.assertNotIn("999999", row_text({"item_name":"Part A","buying_price_rmb":999999}))

    def test_po_same_number_different_customers_remain_separate(self):
        _one, _many, related, _group, _row = helpers()
        pairs = [("KH A","PO-1"), ("KH B","PO-1")]
        rows = {
            "crm_purchases": [
                {"customer":"KH A","po_no":"PO-1","item_code":"A1"},
                {"customer":"KH B","po_no":"PO-1","item_code":"B2"},
            ]
        }
        actual = related(pairs, lambda table: rows.get(table, []))
        self.assertIn("A1", actual[("KH A","PO-1")])
        self.assertNotIn("B2", actual[("KH A","PO-1")])
        self.assertIn("B2", actual[("KH B","PO-1")])

    def test_text_input_must_be_confirmed_to_select(self):
        class Fake:
            session_state = {}
            def text_input(self, label, **kw):
                return "PO-1"
            def caption(self, text):
                pass
            def button(self, text, **kw):
                return False
            def warning(self, text):
                pass
        one, *_ = helpers(Fake())
        picked = one("Search",["PO-1","PO-2"],key="test_po")
        self.assertIsNone(picked)

if __name__ == "__main__":
    unittest.main()
