"""Regressions for Streamlit staging warehouse row density (no DB access)."""
import ast
from pathlib import Path
import unittest

SOURCE = "\n".join(_p.read_text(encoding="utf-8") for _p in [Path(__file__).resolve().parents[1] / "streamlit_app.py", *sorted((Path(__file__).resolve().parents[1]).glob("streamlit_tab_*.py"))])
TREE = ast.parse(SOURCE)


def get_top_level_function(name):
    return next(n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name == name)


def kho_geometry():
    module = ast.Module(body=[get_top_level_function("kho_grid_geometry")], type_ignores=[])
    namespace = {}
    exec(compile(module, "<kho_grid_geometry>", "exec"), namespace)
    return namespace["kho_grid_geometry"]


class KhoRowDensityTests(unittest.TestCase):
    def test_wrapped_warehouse_fits_about_ten_rows(self):
        g = kho_geometry()
        self.assertEqual(g(True, 4803), (68, 720))
        self.assertEqual(g(True, 10), (68, 720))
        self.assertEqual(g(True, 1), (68, 174))
        self.assertGreaterEqual((720 - 38) // 68, 10)

    def test_nonwrapped_mode_is_very_compact(self):
        g = kho_geometry()
        self.assertEqual(g(False, 4803), (32, 390))
        self.assertEqual(g(False, 1), (36, 110))

    def test_single_oversized_text_must_not_expand_inventory_rows(self):
        wrapper = ast.get_source_segment(SOURCE, get_top_level_function("_wrap_rows"))
        self.assertIn('startswith("data_editor_inventory_")', wrapper)
        self.assertIn('kw["row_height"] = max(32, min(68,', wrapper)
        # Limit applies before the actual Streamlit renderer runs.
        self.assertLess(wrapper.index('kw["row_height"] = max(32, min(68,'),
                        wrapper.index('result = fn(data, *a, **kw)'))

    def test_warehouse_editor_uses_its_explicit_geometry(self):
        self.assertIn('_rh, _grid_height = kho_grid_geometry(inv_wrap, len(df_pur))', SOURCE)
        self.assertIn('height=_grid_height, row_height=_rh,', SOURCE)
        self.assertIn('key=f"data_editor_inventory_', SOURCE)
        self.assertIn('📖 Xem đủ nội dung dòng', SOURCE)


if __name__ == "__main__":
    unittest.main()
