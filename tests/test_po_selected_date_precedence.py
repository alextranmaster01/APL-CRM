"""Test the actual Streamlit PO date callback and imported-date branch."""
import ast
from datetime import date
from pathlib import Path
from types import SimpleNamespace

APP = ast.parse((Path(__file__).resolve().parents[1] / "streamlit_tab_po.py").read_text())


def run_date_branch(state, form_date, file_date, user_changed=False):
    nodes = list(ast.walk(APP))
    callback = next(n for n in nodes if isinstance(n, ast.FunctionDef) and n.name == "remember_po_date_choice")
    for_decl = next(n for n in nodes if isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Attribute) and n.func.attr == "date_input"
                    and any(kw.arg == "key" and isinstance(kw.value, ast.Constant) and kw.value.value == "po_date_val"
                            for kw in n.keywords))
    assert any(kw.arg == "on_change" and ast.unparse(kw.value) == callback.name for kw in for_decl.keywords)
    block = next(n for n in nodes if isinstance(n, ast.If) and isinstance(n.test, ast.BoolOp)
                 and ast.unparse(n.test).startswith("file_date and ")
                 and "_po_manual_date_upload_ver" in ast.unparse(n.test))
    scope = {"st": SimpleNamespace(session_state=state), "po_date": form_date, "file_date": file_date, "msgs": []}
    exec(compile(ast.Module([callback], []), "<po date callback>", "exec"), scope)
    if user_changed:
        scope[callback.name]()
    exec(compile(ast.Module([block], []), "<po file date match>", "exec"), scope)
    return state, scope["msgs"]


def test_dated_upload_does_not_replace_manually_selected_date():
    state, notes = run_date_branch({"po_upload_ver": 4}, date(2026, 8, 17), date(2026, 12, 2), True)
    assert "_pending_po_date" not in state
    assert notes and "17/08/2026" in notes[0] and "02/12/2026" in notes[0]


def test_untouched_picker_accepts_file_date():
    state, notes = run_date_branch({}, date(2026, 12, 10), date(2026, 8, 17))
    assert state["_pending_po_date"] == date(2026, 8, 17)
    assert not notes


def test_reset_draft_releases_manual_date_lock():
    state, notes = run_date_branch({"po_upload_ver": 5, "_po_manual_date_upload_ver": 4},
                                   date(2026, 12, 10), date(2026, 8, 17))
    assert state["_pending_po_date"] == date(2026, 8, 17)
    assert not notes


def test_undated_upload_does_not_queue_or_warn():
    state, notes = run_date_branch({"po_upload_ver": 4}, date(2026, 8, 17), None, True)
    assert "_pending_po_date" not in state and not notes
