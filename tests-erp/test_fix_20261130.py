"""30/11: hợp đồng 2 bản vá – Ghi đè báo giá theo winrate_row_id, xác nhận đặt hàng NCC trong khóa PO."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _fn(src, name):
    return next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == name)


def test_confirm_supplier_order_runs_inside_po_lock_and_reads_db():
    fn = _fn((ROOT / "streamlit_app.py").read_text(encoding="utf-8"), "confirm_supplier_order")
    lock = next(n for n in ast.walk(fn) if isinstance(n, ast.With))
    assert "_po_save_lock" in ast.unparse(lock.items[0].context_expr)
    body = ast.unparse(lock)
    assert 'supabase.table("crm_tracking").select' in body.replace("'", '"')
    assert 'fetch_all_rows("crm_tracking")' not in body.replace("'", '"')
    assert ".update(payload)" in body


def test_quote_overwrite_keys_on_winrate_row_id_and_fails_on_zero_rows():
    src = (ROOT / "streamlit_tab_quote.py").read_text(encoding="utf-8")
    i = src.index('key="btn_q_overwrite_yes"')
    block = src[i:i + 3000]
    assert '"winrate_row_id"' in block
    assert '.in_(_hkey,' in block
    assert 'if not _hids: raise ValueError' in block
