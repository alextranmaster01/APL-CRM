"""06/11 lỗi test thật staging: (1) form đăng nhập mờ còn đè màn chính; (2) "Đi tới Hóa đơn & Chứng từ" không mở đúng PO."""
import ast
from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf-8")
TREE = ast.parse(SRC)


def _fn(name):
    return next(n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name == name)


def test_lh01_login_slot_created_before_auth_check():
    """Ô giữ chỗ phải được tạo ở MỌI lượt chạy, trước khi trả về user đã đăng nhập."""
    body = _fn("require_login").body
    first = next(s for s in body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant)))
    assert isinstance(first, ast.Assign) and first.targets[0].id == "_login_box"
    assert ast.unparse(first.value) == "st.empty()"


def test_lh02_login_form_inside_slot():
    src = ast.unparse(_fn("require_login"))
    assert "with _login_box.container():" in src
    assert src.index("with _login_box.container():") < src.index("st.form('f_login')")


def test_lh03_owner_button_carries_po_focus():
    src = ast.unparse(_fn("render_progress_update"))
    i = src.index("_owner'")
    seg = src[i:i + 600]
    assert "st.session_state['_workflow_focus'] = {'po': po, 'customer': who, 'kind': kind" in seg


def test_lh04_doc_tab_keeps_po_filter_after_payment_tab_pops_focus():
    assert 'st.session_state["_doc_po_focus"] = dict(_focus_fin)' in SRC
    assert '_focus_fin.get("kind") == "payment"' in SRC
    assert 'st.session_state.pop("_doc_po_focus", None)' in SRC
