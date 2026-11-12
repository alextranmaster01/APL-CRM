"""Static regression: saved customer PO cannot route through unlinked stock RPC."""
import ast
from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf8")
TREE = ast.parse(SOURCE)

def fn(name):
    return next(n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name == name)

def test_stock_and_customer_routes_differ():
    stock = ast.get_source_segment(SOURCE, fn("rename_unlinked_stock_po"))
    saved = ast.get_source_segment(SOURCE, fn("rename_saved_customer_po"))
    assert "crm_rename_unlinked_stock_po" in stock
    assert "crm_rename_unlinked_stock_po" not in saved
    assert "_rename(request" in saved

def test_streamlit_rename_action_uses_customer_path():
    workflow = ast.get_source_segment(SOURCE, fn("render_po_workflow_actions"))
    assert "rename_saved_customer_po(customer,old,new,pw,confirmed)" in workflow
    assert "rename_unlinked_stock_po(customer,old,new)" not in workflow

def test_stock_only_unchanged_for_kho():
    assert 'rename_unlinked_stock_po(customer,old,new); st.toast("Đã đổi PO kho' in SOURCE

def test_no_secret_written_to_rpc():
    adapter = (Path(__file__).resolve().parents[1] / "erp_customer_po_rename.py").read_text()
    assert "p_password" not in adapter and "'p_actor'" in adapter
