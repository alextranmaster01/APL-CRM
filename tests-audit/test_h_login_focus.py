"""06/11 lỗi test thật staging: (1) form đăng nhập mờ còn đè màn chính; (2) "Đi tới Hóa đơn & Chứng từ" không mở đúng PO."""
import ast
from pathlib import Path

SRC = "\n".join(_p.read_text(encoding="utf-8") for _p in [Path(__file__).resolve().parents[1] / "streamlit_app.py", *sorted((Path(__file__).resolve().parents[1]).glob("streamlit_tab_*.py"))])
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
    i = src.index("_owner', type='primary'")
    seg = src[i:i + 600]
    assert "st.session_state['_workflow_focus'] = {'po': po, 'customer': who, 'kind': kind" in seg


def test_lh04_doc_tab_keeps_po_filter_after_payment_tab_pops_focus():
    # The unified dossier now retains a sanitized focus and locks the selected composite dossier.
    # The live widget behavior is covered by AppTest in tests-erp/test_document_dossier_ui.py.
    assert 'state["_dossier_pending_focus"] = dict(focus)' in SRC
    assert 'focus.get("kind") == "payment"' in SRC
    assert 'state["_dossier_selected"] = choices[0]["key"]' in SRC


# --- 06/11 tối: đi tay "Việc của tôi" vai Kế toán trên staging thật ---
def test_lh05_row_with_progress_target_opens_form_any_action():
    """'Nhắc thu' (pay_soon) trước mở hồ sơ PO -> 'Không tìm thấy' (ngõ cụt). Nay mọi việc có target tracking/payment/follow mở form."""
    for lam in ("Nhắc thu", "Thu tiền", "Giao hàng", "Xuất HĐ", "Chuẩn bị giao"):
        assert _route(lam, t=("payment", 3))["_progress_target"] == ("payment", 3), lam


def test_lh06_missing_docs_row_goes_to_po_filtered_doc_tab():
    ss = _route("Bổ sung")
    assert ss["_pending_nav"] == "Hóa đơn & Chứng từ" and ss["_workflow_focus"]["group"] == "doc_review"
    assert 'with st.form("f_dossier_missing_add"' in SRC
    assert 'doc_link_po([selected["po"]], files, kind, selected["customer"],' in SRC
    assert 'no, doc_date=doc_day, entity=selected["entity"]' in SRC


def test_lh07_po_dialog_no_dead_end_when_only_payment_exists():
    src = ast.unparse(_fn("po_dialog"))
    assert "fetch_all_rows('crm_payments')" in src and "'kind': 'payment'" in src


def test_lh08_table_height_follows_real_row_height():
    """Bảng 2 việc chỉ thấy 1 dòng vì row_height tự tăng 68 mà height tính 36/dòng."""
    assert "_crm_grid_height(len(df) + int(add_row), kw[" in ast.unparse(_fn("_wrap_rows"))
    ns = {}
    exec(compile(ast.Module(body=[_fn("_crm_grid_height")], type_ignores=[]), "<height>", "exec"), ns)
    height = ns["_crm_grid_height"]
    assert height(2, 68, None) >= 38 + 2 * 68
    assert height(1, 32, None) == 38 + 32
    assert height(40, 68, None) == 720
    assert height(20, 32, 430) == 38 + 20 * 32   # 23/12: dãn đủ dòng, không dừng ở 10 dòng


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
    assert _route("QC")["_workflow_focus"]["kind"] == "qc"
    assert "_qf.get('kind') == 'qc'" in ast.unparse(_fn("render_qc"))
    assert "st.session_state[state_key + '_f'] = _fk" in ast.unparse(_fn("_erp_section_fold"))


def test_lh12_ncc_not_ordered_goes_to_real_ncc_order_screen():
    """Video 06/11 + anh Alex: 'PO NCC chưa đặt hàng' phải dẫn tới CHỖ ĐẶT HÀNG NCC thật (item, file gửi NCC, rồi mới xác nhận),
    không phải popup Hẹn lại và không có nút 'đã đặt' khi chưa thấy đơn (làm giả)."""
    ss = _route("Đặt NCC", po="TEST-WQ-NCC-003", t=("tracking", 5))
    assert ss["_pending_nav"] == "Quản lý PO" and ss["po_register_mode"] == "PO NCC" and ss["_po_focus_select"] == "TEST-WQ-NCC-003"
    assert "_progress_target" not in ss
    pu = ast.unparse(_fn("render_progress_update"))
    assert "confirm_supplier_order" not in pu and "Mở màn đặt hàng NCC của PO này" in pu
    act = ast.unparse(_fn("render_po_workflow_actions"))
    assert act.index("① Nội dung đặt hàng") < act.index("② File PO NCC") < act.index("③ Xác nhận") < act.index("confirm_supplier_order(po)")
    assert "disabled=not _sent" in act
    reg = ast.unparse(_fn("render_po_register"))
    assert "mode == 'PO NCC'" in reg and "chưa có nội dung đặt hàng" in reg


def test_lh13_supplier_payment_row_opens_tra_ncc():
    ss = _route("Trả NCC", po="TEST-WQ-NCC-003")
    assert ss["_pending_nav"] == "Hóa đơn & Chứng từ" and ss["_workflow_focus"]["kind"] == "supplier_payment"
    assert ss["_workflow_focus"]["po"] == "TEST-WQ-NCC-003" and "_progress_target" not in ss


def test_lh14_quote_follow_opens_quote_history_filtered():
    ss = _route("Gọi hỏi lại", po="BG-1")
    assert ss["_pending_nav"] == "Báo giá" and ss["qh_qno"] == "BG-1" and ss["_panel_q"] == "history"
    assert '"quote_follow": (' in SRC


# ---- Bảng gốc "loại việc → 1 thao tác": chạy thật open_work_item với session giả ----
def _route(lam, po="PO-1", t=None, pages=("Tracking", "Hóa đơn & Chứng từ", "Báo giá", "Quản lý PO")):
    ns = {}
    exec(compile(ast.Module([n for n in TREE.body if (isinstance(n, ast.Assign) and any(getattr(x, "id", "") == "WORK_ACTIONS" for x in n.targets))
                             or (isinstance(n, ast.FunctionDef) and n.name == "open_work_item")], []), "x", "exec"), ns)
    class _St: session_state = {}
    ns["st"] = _St; ns["NAV_PAGES"] = list(pages); ns["po_open"] = lambda p: _St.session_state.update(_dossier=p)
    ns["open_work_item"]({"PO": po, "Đối tác": "X", "Việc": "v", "Làm": lam, "_t": t})
    return _St.session_state


def _all_work_actions():
    acts = {v[2] for v in ast.literal_eval(next(n.value for n in TREE.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "_AL_TXT")).values()}
    m = ast.unparse(_fn("my_work_items"))
    import re
    acts |= set(re.findall(r"'Làm': '([^']+)'", m)) | set(re.findall(r"\('\w+', '\w+', '([^']+)'\)", m))
    return acts


def test_lh15_every_work_type_has_exactly_one_route():
    table = ast.literal_eval(next(n.value for n in TREE.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "WORK_ACTIONS"))
    acts = _all_work_actions()
    assert {"Đặt NCC", "Trả NCC", "Gọi hỏi lại", "QC", "Bổ sung", "Tạo PO NCC", "Thu tiền"} <= acts
    assert acts <= set(table), f"Loại việc chưa có đích: {acts - set(table)}"


def test_lh16_routes_by_work_type_not_by_table():
    # Đặt NCC dù có phiếu theo dõi -> màn đặt hàng NCC, KHÔNG mở form hẹn lại/giao nhận
    ss = _route("Đặt NCC", t=("tracking", 5))
    assert "_progress_target" not in ss and ss["_workflow_focus"]["kind"] == "ncc_order"
    # Trả NCC dù có _t cũng không mở form giao/nhận hàng
    ss = _route("Trả NCC", t=("tracking", 5))
    assert "_progress_target" not in ss and ss["_workflow_focus"]["kind"] == "supplier_payment"
    assert _route("Bổ sung")["_workflow_focus"]["group"] == "doc_review"
    assert _route("Tạo PO NCC")["_dossier"] == "PO-1"
    assert _route("Loại lạ")["_dossier"] == "PO-1"                      # không rõ -> hồ sơ PO, không đoán
    assert _route("Trả NCC", pages=("Tracking",))["_dossier"] == "PO-1"  # thiếu quyền trang -> hồ sơ PO


def test_lh17_bell_and_control_center_route_by_alert_type():
    import importlib, sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    wf = importlib.import_module("erp_workflow")
    exp = {"not_ordered": "Tracking", "order_soon": "Tracking", "late_ncc": "Tracking", "ready": "Tracking", "overdue": "Tracking",
           "pay_overdue": "Hóa đơn & Chứng từ", "supplier_pay_overdue": "Hóa đơn & Chứng từ", "supplier_pay_soon": "Hóa đơn & Chứng từ",
           "supplier_plan_review": "Hóa đơn & Chứng từ", "doc_review": "Hóa đơn & Chứng từ"}
    for g, page in exp.items():
        assert wf.ALERT_TYPES[g][2] == page, g
    g = importlib.import_module("erp_guardrails")
    src = Path(g.__file__).read_text(encoding="utf8")
    assert "r.get('id'), 'supplier_payment'))" in src     # cảnh báo trả NCC mang kind supplier_payment -> tab Trả NCC
