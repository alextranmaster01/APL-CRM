"""Streamlit quote identity startup must not depend on hot-reload module state."""
import ast
import inspect
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "streamlit_app.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)

def load_helpers():
    ns = {}
    factory = next((n for n in TREE.body if isinstance(n, ast.FunctionDef)
                    and n.name == "_initialize_po_quote_identity"), None)
    if factory is None:
        node = next(n for n in TREE.body if isinstance(n, ast.ImportFrom)
                    and n.module == "po_quote_identity")
        exec(compile(ast.Module(body=[node], type_ignores=[]), "streamlit_app.py", "exec"), ns)
        return ns["match_quote_line"], ns["match_stock_line"]
    exec(compile(ast.Module(body=[factory], type_ignores=[]), "streamlit_app.py", "exec"), ns)
    return ns[factory.name]()

class QuoteIdentityStartupTest(unittest.TestCase):
    def test_partial_module_does_not_break_startup(self):
        stale = types.ModuleType("po_quote_identity")
        with patch.dict(sys.modules, {"po_quote_identity": stale}):
            quote, stock = load_helpers()
            self.assertEqual(quote([], "", "", ""), (None, "missing"))
            self.assertEqual(stock([], "", "", ""), (None, "missing"))
            self.assertIs(sys.modules["po_quote_identity"], stale)

    def test_missing_module_does_not_break_startup(self):
        with patch.dict(sys.modules, {"po_quote_identity": None}):
            quote, stock = load_helpers()
            self.assertTrue(callable(quote) and callable(stock))

    def test_embedded_algorithm_matches_canonical_module(self):
        factory = next(n for n in TREE.body if isinstance(n, ast.FunctionDef)
                       and n.name == "_initialize_po_quote_identity")
        canonical = ast.parse((ROOT / "po_quote_identity.py").read_text(encoding="utf-8"))
        embedded = ast.Module(body=factory.body[:-1], type_ignores=[])
        # Indenting the verbatim source changes docstring whitespace only.
        for tree in (embedded, canonical):
            for node in ast.walk(tree):
                if isinstance(node, (ast.Module, ast.FunctionDef)) and node.body:
                    first = node.body[0]
                    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                        first.value.value = inspect.cleandoc(first.value.value)
        self.assertEqual(ast.dump(embedded), ast.dump(canonical))

    def test_quote_and_stock_matching_keep_identity_guards(self):
        quote, stock = load_helpers()
        row = {"item_code": "PA-G3565", "item_name": "Valve NEW", "specs": "10mm",
               "history_id": 1, "quote_no": "Q1"}
        for fn in (quote, stock):
            with self.subTest(fn=fn.__name__):
                self.assertEqual(fn([row], "PA-G3565", "Valve NEW", "10mm"), (row, "matched"))
                self.assertEqual(fn([row], "PA-G3566", "Valve NEW", "10mm"), (None, "missing"))
                self.assertEqual(fn([row], "PA-G3565", "Valve USED", "10mm"), (None, "missing"))
                self.assertEqual(fn([row], "PA-G3565", "Valve NEW", "20mm"), (None, "missing"))
        self.assertEqual(quote([row, dict(row)], "PA-G3565", "Valve NEW", "10mm"), (None, "ambiguous"))

if __name__ == "__main__":
    unittest.main()
