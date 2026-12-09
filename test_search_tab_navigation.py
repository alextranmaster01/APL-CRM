"""The shared header search stays attached to the tab that launched it."""
import ast
from itertools import product
from pathlib import Path

APP = Path(__file__).resolve().parent / "streamlit_app.py"
PAGES = ("quote", "po", "inventory", "dashboard", "control", "today", "projects",
         "tracking", "repair", "docs", "expenses", "master", "users", "issues")


def test_shared_search_is_cancelled_only_when_leaving_its_owner():
    parsed = ast.parse(APP.read_text(encoding="utf-8-sig"))
    name = "_gsearch_cancel_on_page_change"
    helper = next(node for node in parsed.body if isinstance(node, ast.FunctionDef) and node.name == name)
    ns = {}
    exec(compile(ast.Module(body=[helper], type_ignores=[]), str(APP), "exec"), ns)
    assert any(isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
               and isinstance(n.value.func, ast.Name) and n.value.func.id == name for n in parsed.body)
    cancel = ns[name]
    for owner, target in product(PAGES, repeat=2):
        state = {"gsearch": "needle", "_gsearch_page": owner, "_gsearch_origin": (owner, {}),
                 "_page_search_keys": {owner: {"old_widget": "", "independent": ""}},
                 "old_widget": "needle", "independent": "local filter",
                 "target_widget": "local filter", "draft": 23, "_pending_nav": target}
        cancel(state, target)
        assert (state["gsearch"] != "") == (owner == target)
        assert (state["old_widget"] != "") == (owner == target)
        assert ("_gsearch_origin" in state) == (owner == target)
        assert state["target_widget"] == state["independent"] == "local filter"
        assert state["draft"] == 23 and state["_pending_nav"] == target

    # Older sessions with no search owner must never keep their unscoped query.
    legacy = {"gsearch": "needle"}
    cancel(legacy, "quote")
    assert legacy["gsearch"] == ""
