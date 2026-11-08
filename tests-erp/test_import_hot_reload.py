"""Regression tests for a transient Streamlit Cloud file-watcher import race."""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace


def load_retry(importer):
    source = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf-8")
    node = next(n for n in ast.parse(source).body
                if isinstance(n, ast.FunctionDef) and n.name == "_import_po_hub_once_after_hot_reload")
    ns = {"_po_importlib": SimpleNamespace(import_module=importer)}
    exec(compile(ast.Module(body=[node], type_ignores=[]), "streamlit_app.py", "exec"), ns)
    return ns[node.name]


class PoModuleImportRetryTest(unittest.TestCase):
    def test_normal_import_once(self):
        calls = []
        def importer(name):
            calls.append(name)
            return object_sentinel
        object_sentinel = object()
        self.assertIs(load_retry(importer)(), object_sentinel)
        self.assertEqual(calls, ["erp_po_hub"])

    def test_one_time_keyerror_retries_once(self):
        calls = []
        def importer(name):
            calls.append(name)
            if len(calls) == 1:
                raise KeyError("erp_po_hub")
            return "module"
        self.assertEqual(load_retry(importer)(), "module")
        self.assertEqual(calls, ["erp_po_hub", "erp_po_hub"])

    def test_persistent_keyerror_surfaces(self):
        calls = []
        def importer(name):
            calls.append(name)
            raise KeyError("erp_po_hub")
        with self.assertRaises(KeyError):
            load_retry(importer)()
        self.assertEqual(len(calls), 2)

    def test_importerror_surfaces_without_retry(self):
        calls = []
        def importer(name):
            calls.append(name)
            raise ImportError("real missing dependency")
        with self.assertRaises(ImportError):
            load_retry(importer)()
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
