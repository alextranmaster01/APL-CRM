"""Staging ports a subset of Offline workflow improvements without live writes."""
import ast
from datetime import datetime
from pathlib import Path
from threading import RLock
from types import SimpleNamespace


def app_source():
    return ast.parse((Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf-8-sig"))


def test_confirm_order_ignores_stale_cached_not_ordered_state():
    fn = next(n for n in app_source().body if isinstance(n, ast.FunctionDef) and n.name == "confirm_supplier_order")
    row = dict(po_no="NCC-1", order_type="NCC", partner="QA", status="Waiting", ordered_at="")
    stale = dict(row)
    events, payplan, changes = [], [], []

    class Query:
        fields = None
        def select(self, *a): return self
        def eq(self, *a): return self
        def update(self, fields):
            self.fields = fields
            return self
        def execute(self):
            if self.fields is not None:
                row.update(self.fields)
                changes.append(self.fields)
            return SimpleNamespace(data=[dict(row)])

    lock = RLock()
    env = dict(_po_save_lock=lambda: lock, _RUN_CACHE={}, supabase=SimpleNamespace(table=lambda t:Query()),
               ORDER_WAIT="Waiting", CURRENT_USER={"username":"qa","full_name":"QA"},
               fetch_all_rows=lambda _: [stale], safe_str=lambda v:str(v or ""), vn_now=lambda:datetime(2026,12,9),
               tg_event=lambda *args:events.append(args), tg_esc=str, supplier_pay_create=lambda v:payplan.append(v))
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "<confirm>", "exec"), env)
    confirm = env["confirm_supplier_order"]
    assert confirm("NCC-1") is True
    assert confirm("NCC-1") is False
    assert row["status"] == "Ordered" and len(changes) == len(events) == len(payplan) == 1


def test_print_preview_draft_uses_unchanged_lines_without_save_or_delivery():
    fn = next(n for n in app_source().body if isinstance(n, ast.FunctionDef) and n.name == "render_po_print_preview")
    draft = next(n for n in ast.walk(fn) if isinstance(n, ast.If) and "Chuẩn bị Excel nháp" in ast.unparse(n.test))
    export_calls = []
    env = dict(key="qa", draft_key="qa_draft", sig="fixture", lines=[{"SL":3}],
               info={"po":"PO-5"}, st=SimpleNamespace(button=lambda *a,**kw:True, session_state={}),
               build_bbgh_wb=lambda info, lines: export_calls.append((info, lines)) or b"excel")
    exec(compile(ast.Module(body=[draft], type_ignores=[]), "<draft>", "exec"), env)
    assert env["st"].session_state["qa_draft"] == ("fixture", b"excel")
    assert export_calls == [({"po":"PO-5","no":"BẢN NHÁP"}, [{"SL":3}])]
