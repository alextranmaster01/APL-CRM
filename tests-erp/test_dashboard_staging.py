"""Read-only staged dashboard regressions: mathematical basis and UI routing.

These are unit/static checks, NOT live browser E2E. Cross-tab tests live in
test_1000_cross_tab_regressions.py. No database or external services required.
"""
import ast
import math
import unittest
from pathlib import Path

SRC = "\n".join(_p.read_text(encoding="utf-8") for _p in [Path(__file__).resolve().parents[1] / "streamlit_app.py", *sorted((Path(__file__).resolve().parents[1]).glob("streamlit_tab_*.py"))])
TREE = ast.parse(SRC)
DASH = (Path(__file__).resolve().parents[1] / "streamlit_tab_dashboard.py").read_text(encoding="utf-8")   # 20/11: khối if t1 tách ra module

def assign(name):
    matches = [
        node for node in ast.walk(TREE)
        if isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)
    ]
    if len(matches) != 1:
        raise AssertionError(f"Expected one assignment for {name}; found {len(matches)}")
    return matches[0]

MARGIN = compile(ast.Expression(assign("margin_pct").value), "<dashboard-margin>", "eval")

def margin(profit_total, margin_base):
    return eval(MARGIN, {"__builtins__": {}}, {"profit_total": profit_total, "margin_base": margin_base})

class DashboardMarginTests(unittest.TestCase):
    def test_1200_mathematical_scenarios(self):
        # Run 1,200 actual evaluations of the production-expression AST.
        for i in range(1200):
            with self.subTest(i=i):
                denominator = 0 if i % 13 == 0 else (i + 1) * 137.5
                profit = None if i % 17 == 0 else (i - 600) * 11.25
                expected = profit / denominator * 100 if profit is not None and denominator > 0 else None
                result = margin(profit, denominator)
                if expected is None:
                    self.assertIsNone(result)
                else:
                    self.assertTrue(math.isclose(result, expected, rel_tol=1e-12))

    def test_real_staging_aggregates_do_not_use_stock_sales_as_denominator(self):
        # Financial aggregates verified by a read-only staging query on 2026-11-03.
        self.assertAlmostEqual(margin(17900800, 77600000), 23.068041237, places=6)
        self.assertAlmostEqual(margin(17900800, 77600000), 23.1, places=1)

    def test_denominator_expression_is_not_total_business_revenue(self):
        names = {n.id for n in ast.walk(assign("margin_pct").value) if isinstance(n, ast.Name)}
        self.assertIn("margin_base", names)
        self.assertNotIn("revenue_total", names)
        self.assertIn('profit_base = _prep(_valid_hist, "date", "total_price_vnd", "customer")', DASH)
        self.assertIn('prof = _prep(_valid_hist, "date", "profit_vnd", "customer")', DASH)
        self.assertNotIn('revenue_total - cost_total', DASH)

    def test_missing_financial_evidence_is_unknown_not_zero_margin(self):
        self.assertIsNone(margin(None, 0))
        self.assertIsNone(margin(None, 1250000))
        self.assertIsNone(margin(100000, 0))
        self.assertEqual(margin(0, 100000), 0)

    def test_poor_date_is_not_allocated_to_current_month(self):
        self.assertNotIn('d or datetime.now().date()', DASH)
        self.assertIn('if d else "Chưa rõ"', DASH)
        self.assertIn('if y.isdigit() and len(y) == 4', DASH)

class DashboardNavigationTests(unittest.TestCase):
    def test_three_independent_collapsible_sections(self):
        for name, key in (
            ("KHU VỰC & LOẠI HÀNG", "territory"),
            ("TỶ LỆ TRÚNG BÁO GIÁ", "winrate"),
            ("DOANH SỐ THEO SALES", "sales"),
        ):
            with self.subTest(section=name):
                self.assertIn(name, DASH)
                self.assertIn(f'_dashboard_fold("', DASH)
                self.assertIn(f', "{key}"):', DASH)
        self.assertEqual(DASH.count('if _dashboard_fold("'), 4)   # 16/11: + 01 Mục tiêu doanh số (gọn 1 màn hình)

    def test_fold_is_lazily_rendered_and_uses_streamlit_session_state(self):
        fn = next(node for node in TREE.body if isinstance(node, ast.FunctionDef) and node.name == "_dashboard_fold")
        block = ast.get_source_segment(SRC, fn)
        self.assertIn('st.session_state.get(state_key, False)', block)
        self.assertIn('st.rerun()', block)
        self.assertIn('st.button(', block)
        self.assertIn('▴', block)
        self.assertIn('▾', block)
        self.assertIn('if _dashboard_fold("05', DASH)
        self.assertNotIn('with st.expander("05', DASH)

    def test_existing_tab_navigation_preserved(self):
        for name in ("Kho hàng", "Báo giá", "Quản lý PO", "Tracking",
                     "Giao nhận & sửa chữa", "Hóa đơn & Chứng từ",
                     "Dự án", "Master data", "Người dùng", "Issue"):
            self.assertIn(f'"{name}"', SRC)
        # 27/11 tab phụ kiểu Chrome: khối trang chạy qua _page_slot (trang chính hoặc khung phụ) thay `if tX:`
        for page in ("Kho hàng", "Báo giá", "Quản lý PO", "Tracking", "Master data", "Dự án"):
            self.assertIn(f'for _ in _page_slot("{page}"):', SRC)


class DashboardFoldBehaviorTests(unittest.TestCase):
    def test_toggle_open_close_and_keep_sections_independent(self):
        function_node = next(n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name == "_dashboard_fold")
        program = ast.Module(body=[function_node], type_ignores=[])

        class RerunSignal(Exception):
            pass

        class FakeStreamlit:
            def __init__(self):
                self.session_state = {}
                self.clicked = set()
                self.labels = []
            def button(self, label, *, key, **kwargs):
                self.labels.append((label, key))
                return key in self.clicked
            def rerun(self):
                raise RerunSignal()

        fake = FakeStreamlit()
        env = {"st": fake}
        exec(compile(program, "<dashboard-fold>", "exec"), env)
        fold = env["_dashboard_fold"]
        self.assertFalse(fold("03 · KHU VỰC", "territory"))
        self.assertFalse(fold("05 · TỶ LỆ TRÚNG", "winrate"))
        self.assertIn("▾", fake.labels[-1][0])

        fake.clicked = {"dash_fold_btn_winrate"}
        with self.assertRaises(RerunSignal):
            fold("05 · TỶ LỆ TRÚNG", "winrate")
        fake.clicked.clear()
        self.assertTrue(fold("05 · TỶ LỆ TRÚNG", "winrate"))
        self.assertIn("▴", fake.labels[-1][0])
        self.assertFalse(fold("03 · KHU VỰC", "territory"))
        self.assertFalse(fold("06 · SALES", "sales"))

        fake.clicked = {"dash_fold_btn_winrate"}
        with self.assertRaises(RerunSignal):
            fold("05 · TỶ LỆ TRÚNG", "winrate")
        fake.clicked.clear()
        self.assertFalse(fold("05 · TỶ LỆ TRÚNG", "winrate"))
        self.assertFalse(fake.session_state["_dash_fold_winrate"])

if __name__ == "__main__":
    unittest.main()
