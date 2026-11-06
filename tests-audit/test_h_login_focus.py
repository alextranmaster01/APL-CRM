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


# --- 06/11 tối: đi tay "Việc của tôi" vai Kế toán trên staging thật ---
def test_lh05_row_with_progress_target_opens_form_any_action():
    """'Nhắc thu' (pay_soon) trước mở hồ sơ PO -> 'Không tìm thấy' (ngõ cụt). Nay mọi việc có target tracking/payment/follow mở form."""
    src = ast.unparse(_fn("render_my_work"))
    assert "r['_t'][0] in ('tracking', 'payment', 'follow')" in src
    assert "('Giao hàng', 'Đặt NCC', 'Thu tiền')" not in src


def test_lh06_missing_docs_row_goes_to_po_filtered_doc_tab():
    src = ast.unparse(_fn("render_my_work"))
    assert "r['Làm'] == 'Bổ sung'" in src and "'group': 'doc_review'" in src
    assert 'with st.form("f_doc_focus_add"' in SRC and "doc_link_po([_fr[\"PO\"]]" in SRC


def test_lh07_po_dialog_no_dead_end_when_only_payment_exists():
    src = ast.unparse(_fn("po_dialog"))
    assert "fetch_all_rows('crm_payments')" in src and "'kind': 'payment'" in src


def test_lh08_table_height_follows_real_row_height():
    """Bảng 2 việc chỉ thấy 1 dòng vì row_height tự tăng 68 mà height tính 36/dòng."""
    src = ast.unparse(_fn("_wrap_rows")) if any(isinstance(n, ast.FunctionDef) and n.name == "_wrap_rows" for n in TREE.body) else SRC
    assert "76 + kw['row_height'] * min(len(df), 10)" in src or '76 + kw["row_height"] * min(len(df), 10)' in src


def test_lh09_create_ncc_button_preselects_po():
    src = ast.unparse(_fn("po_dossier"))
    assert "'Quản lý PO': 'po_ncc'" in src and "st.session_state['_po_focus_select']" in src
    assert "_po_focus_select" in ast.unparse(_fn("render_po_register"))
    assert '"po_ncc": ("Quản lý PO › PO đã chọn sẵn"' in SRC


def test_lh10_no_contradicting_tasks():
    """PO hàng kho / đã có hàng về không bị bắt 'Tạo PO NCC'; 1 PO cùng loại việc chỉ hiện 1 lần."""
    q = ast.unparse(_fn("queue_extra"))
    assert "Không theo dõi NCC" in q and "_ready" in q
    m = ast.unparse(_fn("my_work_items"))
    assert "'Nhắc thu': 'thu'" in m and "seen.setdefault(k, r)" in m


def test_lh11_qc_row_opens_qc_section_filtered():
    m = ast.unparse(_fn("render_my_work"))
    assert "r['Làm'] == 'QC'" in m and "'kind': 'qc'" in m
    assert "_qf.get('kind') == 'qc'" in ast.unparse(_fn("render_qc"))
    assert "st.session_state[state_key + '_f'] = _fk" in ast.unparse(_fn("_erp_section_fold"))
