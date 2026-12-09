"""Existing payment handlers must stay available one at a time."""
import ast
from pathlib import Path


def test_payment_workspace_selects_only_active_read_only_section():
    # Extract the routing block: no actual payment release, database call or writes.
    src = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf-8-sig")
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "render_payments")
    selected = next(n for n in ast.walk(fn) if isinstance(n, ast.If) and isinstance(n.test, ast.BoolOp)
                    and any(isinstance(v, ast.Compare) and isinstance(v.left, ast.Name) and v.left.id == "section"
                            and any(isinstance(c, ast.Constant) and c.value == "payment_invoice" for c in v.comparators)
                            for v in n.test.values))
    parameters = ast.arguments(posonlyargs=[], args=[ast.arg(arg='section'), ast.arg(arg='one')], kwonlyargs=[], kw_defaults=[], defaults=[])
    # The actual block is exercised with only the functions it should use.
    wrap = ast.FunctionDef(name="route", args=parameters, decorator_list=[], body=[selected], returns=None, type_comment=None)
    code = compile(ast.fix_missing_locations(ast.Module(body=[wrap], type_ignores=[])), "<payment workspace>", "exec")
    from types import SimpleNamespace
    from datetime import datetime
    class Empty:
        empty = True
        def __len__(self): return 0
    for mode in ("aging", "rcp", "done"):
        seen = []
        st = SimpleNamespace(session_state={"pay_stage_view":mode}, segmented_control=lambda *a,**kw:mode)
        env = dict(section="payment_invoice", one=False, df_pay=Empty(), df_pay_active=Empty(),
                   st=st, urgent_waiting=lambda row:False, is_paid_row=lambda row:False,
                   INVOICE_REMIND_DAY=25, datetime=datetime,
                   receipt_rows=lambda:[], pays_net=lambda rows, receipts:rows,
                   render_aging=lambda *args:seen.append("aging"), render_receipts=lambda *args:seen.append("rcp"),
                   render_urgent_wait=lambda *args:seen.append("urg"), render_paid_done=lambda *args:seen.append("done"))
        exec(code,env)
        env["route"]("payment_invoice", False)
        assert seen == [mode]
