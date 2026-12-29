"""Exercise the real PO hub transition, not an imitation of its decision."""
import ast
from pathlib import Path
from types import SimpleNamespace

SOURCE = Path(__file__).resolve().parents[1] / "streamlit_tab_po.py"
TREE = ast.parse(SOURCE.read_text(encoding="utf-8"))
RENDER = next(node for node in TREE.body if isinstance(node, ast.FunctionDef) and node.name == "_render")


class State(dict):
    __getattr__ = dict.__getitem__
    __setattr__ = dict.__setitem__


def run_back(change=None, *, from_view="create", target="hub", feedback="ok"):
    state = State(po_view_mode=from_view, _po_hub_seen=from_view, po_main_df="two saved rows",
                  po_no_input_val="QA-PO", po_cust_sel="QA-CUSTOMER",
                  po_date_val="2026-12-29", _po_load_entity_sel="NEXGA",
                  po_upload_ver=2, po_upload_2=[SimpleNamespace(file_id="f1", name="PO.pdf")],
                  _po_save_feedback=(("QA-CUSTOMER", "QA-PO"), feedback, "message", "", ""))
    calls = []

    def reset():
        calls.append("reset")
        for key in ("po_main_df", "po_no_input_val", "po_cust_sel", "_po_load_saved_exit_snapshot"):
            state.pop(key, None)

    env = dict(po_state=state, hub_go=lambda *a: calls.append(a), reset_po_workspace=reset,
               bump_po_editor=lambda: calls.append("bump"), po_editor_sig=lambda x: x)
    names = {"po_exit_snapshot", "open_po_view"}
    exec(compile(ast.Module(body=[n for n in RENDER.body if isinstance(n, ast.FunctionDef)
                                   and n.name in names], type_ignores=[]), str(SOURCE), "exec"), env)
    # Legacy code has no snapshot and is expected to fail the clean-return assertion.
    capture = env.get("po_exit_snapshot", lambda: "old implementation")
    state["_po_load_saved_exit_snapshot"] = capture()
    if change:
        change(state)
    env["open_po_view"](target)
    return state, calls


def test_successful_save_back_clears_editor_and_offers_new_po():
    state, calls = run_back()
    assert calls == ["reset", "bump", ("po", None)]
    assert state.po_view_mode == "hub"
    assert not any(state.get(k) for k in ("po_main_df", "po_no_input_val", "po_cust_sel"))


def test_changed_rows_after_save_are_retained():
    state, calls = run_back(lambda s: s.update(po_main_df="unsaved changed qty"))
    assert "reset" not in calls
    assert state["po_main_df"] == "unsaved changed qty"


def test_changed_business_date_after_save_is_retained():
    state, calls = run_back(lambda s: s.update(po_date_val="2026-08-15"))
    assert "reset" not in calls


def test_changed_entity_after_save_is_retained():
    state, calls = run_back(lambda s: s.update(_po_load_entity_sel="APL"))
    assert "reset" not in calls


def test_changed_attachment_after_save_is_retained():
    state, calls = run_back(lambda s: s.update(po_upload_2=[SimpleNamespace(file_id="f2", name="PO.pdf")]))
    assert "reset" not in calls


def test_failed_save_or_new_unsaved_draft_not_cleared():
    state, calls = run_back(feedback="error")
    assert "reset" not in calls
    state, calls = run_back(lambda s: s.pop("_po_load_saved_exit_snapshot"))
    assert "reset" not in calls


def test_non_editor_navigation_cannot_discard_draft():
    state, calls = run_back(from_view="list_customer")
    assert "reset" not in calls

def test_existing_po_opened_but_not_changed_can_exit_cleanly():
    def opened(state):
        state.pop("_po_save_feedback")
        state["_po_edit_identity"] = ("QA-CUSTOMER", "QA-PO")
    state, calls = run_back(opened)
    assert "reset" in calls


def test_unsaved_header_survives_widget_instance_cleanup():
    def draft(s):
        s.pop("_po_load_saved_exit_snapshot")
        s.pop("_po_save_feedback")
        s.update(po_main_df=None, po_no_input_val="QA-NAV-UNSAVED")
    state, calls = run_back(draft)
    assert "reset" not in calls
    # Streamlit can remove widget-owned keys when a screen is absent.
    for key in ("po_no_input_val", "po_cust_sel", "po_date_val", "_po_load_entity_sel", "po_upload_2"):
        state.pop(key, None)
    snapshot = state.get("_po_load_nav_snapshot", {})
    assert snapshot.get("po_no_input_val") == "QA-NAV-UNSAVED"
    assert snapshot.get("po_cust_sel") == "QA-CUSTOMER"
    assert snapshot.get("po_date_val") == "2026-12-29"
    assert snapshot.get("_po_load_entity_sel") == "NEXGA"
    assert tuple(f.file_id for f in state.get("_po_load_nav_uploads", ())) == ("f1",)


def test_clear_button_runs_before_widget_render_and_sets_blank_header():
    button = next(node for node in ast.walk(RENDER) if isinstance(node, ast.Call)
                  and any(kw.arg == "key" and isinstance(kw.value, ast.Constant)
                          and kw.value.value == "btn_reset_po_t4" for kw in node.keywords))
    callback = next((kw.value for kw in button.keywords if kw.arg == "on_click"), None)
    assert isinstance(callback, ast.Name), "reset must run as a widget callback before fields are rebuilt"
    node = next(n for n in RENDER.body if isinstance(n, ast.FunctionDef) and n.name == callback.id)
    from datetime import date
    state = State(po_no_input_val="QA-NAV-UNSAVED", po_cust_sel="QA-CUSTOMER",
                  po_date_val=date(2026, 8, 15), _po_load_entity_sel="NEXGA")
    calls = []
    def reset():
        calls.append("reset")
        state.clear()
    env = dict(po_state=state, reset_po_workspace=reset, bump_po_editor=lambda: calls.append("bump"),
               vn_now=lambda: SimpleNamespace(date=lambda: date(2026, 12, 29)))
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(SOURCE), "exec"), env)
    env[callback.id]()
    assert calls == ["reset", "bump"]
    assert state.get("po_no_input_val") == ""
    assert state.get("po_cust_sel") == ""
    assert state.get("po_date_val") == date(2026, 12, 29)
    assert state.get("_po_load_entity_sel") == ""
