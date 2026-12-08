import ast
from pathlib import Path
from types import SimpleNamespace
import unittest

class FilteredHeader(unittest.TestCase):
    def test_entity_only_header_never_calls_unscoped_shortcuts(self):
        app = ast.parse((Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text())
        n = next(n for n in app.body if isinstance(n, ast.FunctionDef) and n.name == "gsearch_hits")
        def forbidden():
            raise AssertionError("unscoped shortcut")
        hit = {"label":"Quote A", "entity_filter":"APL"}
        ns = dict(st=SimpleNamespace(session_state={"gs_legal_entity":"APL"}), norm_key=lambda q:q,
                  _gs_groups=forbidden, _gs_business_hits=lambda q:{"Báo giá":[hit]})
        exec(compile(ast.Module([n], []),"filtered","exec"), ns)
        self.assertEqual(ns["gsearch_hits"](""), {"🔎 Báo giá":[("Quote A","record",hit)]})
