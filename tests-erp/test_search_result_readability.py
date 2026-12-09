"""Regression for full-text search rows and scroll-safe compact viewports."""
import ast
from pathlib import Path

import erp_search_view as view

ROOT = Path(__file__).resolve().parents[1]


def test_grouped_results_keep_full_text_and_do_not_merge_same_prefix():
    common = "Biên bản tiếp nhận thiết bị có mô tả tiếng Việt dài " * 4
    hits = [
        ("Biên bản", "record", {"table": "crm_repair_jobs", "row": {"note": common + suffix}})
        for suffix in ("vết nứt bên trái", "vết nứt bên phải")
    ]
    rows, entries, _ = view.view_table(hits)
    assert len(rows) == len(entries) == 2
    assert "vết nứt bên trái" in rows[0]["Nội dung"]
    assert "vết nứt bên phải" in rows[1]["Nội dung"]


def test_search_viewport_keeps_last_row_above_native_scrollbar():
    assert view.result_height(1, 32, None, scrollbar_budget=18) == 88
    assert view.result_height(2, 68, None, scrollbar_budget=18) == 192
    assert view.result_height(100, 32, None, scrollbar_budget=18) == 376
    assert view.result_height(1, 32, None, scrollbar_budget=0) == 70


def test_all_header_result_grids_use_readable_geometry():
    tree = ast.parse((ROOT / "streamlit_app.py").read_text(encoding="utf-8-sig"))
    for name in ("render_gsearch_results", "render_item_history"):
        func = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
        tables = [n for n in ast.walk(func) if isinstance(n, ast.Call)
                  and isinstance(n.func, ast.Attribute) and n.func.attr == "dataframe"]
        assert tables
        for table in tables:
            assert any(kw.arg == "_crm_fit" and isinstance(kw.value, ast.Constant)
                       and kw.value.value is True for kw in table.keywords)
