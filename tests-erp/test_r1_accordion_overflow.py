"""R1 staging: accordion navigation and unclipped operational tables.

These tests intentionally do not touch Supabase, Drive or live business data.
They check the real Python source/AST and the actual section-fold callback.
"""
import ast
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = "\n".join(_p.read_text(encoding="utf-8") for _p in [ROOT / "streamlit_app.py", *sorted((ROOT).glob("streamlit_tab_*.py"))])
STYLE = (ROOT / "erp_v4_style.py").read_text(encoding="utf-8")
TREE = ast.parse(APP)


class _Rerun(Exception):
    pass


class _FakeStreamlit:
    def __init__(self):
        self.session_state = {}
        self.pressed = None
        self.calls = []
    def button(self, label, *, key, **kwargs):
        self.calls.append((label, key))
        return self.pressed == key
    def rerun(self):
        raise _Rerun()


def _fold():
    func = next(n for n in TREE.body
                if isinstance(n, ast.FunctionDef) and n.name == "_erp_section_fold")
    fake = _FakeStreamlit()
    namespace = {"st": fake}
    exec(compile(ast.Module(body=[func], type_ignores=[]), "<erp-fold>", "exec"), namespace)
    return namespace["_erp_section_fold"], fake


def test_real_section_fold_opens_and_closes_independently():
    fold, st = _fold()
    assert fold("Kiện", "tracking_shipments") is False
    assert fold("ECUS", "tracking_ecus") is False
    assert st.session_state["_erp_section_tracking_ecus"] is False
    st.pressed = "erp_section_btn_tracking_ecus"
    with pytest.raises(_Rerun):
        fold("ECUS", "tracking_ecus")
    st.pressed = None
    assert fold("ECUS", "tracking_ecus") is True
    assert fold("Kiện", "tracking_shipments") is False
    st.pressed = "erp_section_btn_tracking_ecus"
    with pytest.raises(_Rerun):
        fold("ECUS", "tracking_ecus")
    st.pressed = None
    assert fold("ECUS", "tracking_ecus") is False


def test_tracking_sections_are_role_gated_and_lazily_rendered():
    from textwrap import dedent
    from types import SimpleNamespace

    area = APP.split('    if mode == "customs":', 1)[1].split('    if mode == "countdown":', 1)[0]
    selector = compile(dedent(area.split("        if _o_ship: render_shipments()", 1)[0]),
                       "tracking-section-selector", "exec")

    def pick(role_pages, focus, state=None):
        state = {} if state is None else state
        seen = []
        def segment(_label, values, *, key, label_visibility):
            seen.extend(values)
            return state[key]
        context = dict(_focus=focus, _role_pages=role_pages, st=SimpleNamespace(session_state=state),
                       options=SimpleNamespace(segmented_control=segment))
        exec(selector, context)
        return tuple(context[name] for name in ("_o_ship", "_o_ecus", "_o_val", "_o_hs", "_o_qc")), seen

    assert pick([], {"kind": "customs"}) == ((True, False, False, False, False), ["📦 Kiện hàng", "🧪 QC"])
    assert pick(["Invoice(HQ)"], {"kind": "customs"})[0] == (False, True, False, False, False)
    assert pick([], {"kind": "qc"})[0] == (False, False, False, False, True)
    assert pick(["Invoice(HQ)"], {}, {"trk_hq_view": "🧮 Giá khai HQ"})[0] == (False, False, True, False, False)
    assert pick([], {}, {"trk_hq_view": "🔎 Mã HS & thuế"})[0] == (True, False, False, False, False)
    assert "if _o_ship: render_shipments()" in area
    assert "if _o_ecus: render_customs_decl()" in area
    assert "if _o_qc: render_qc()" in area
    assert "with st.expander(" not in area


def test_inert_top_search_is_removed_but_global_search_still_exists():
    assert "v4_top_po_search" not in APP
    # UX A 06/11: ô tìm header là tìm THẬT (global_search -> hồ sơ PO), không còn ô giả
    assert 'key="gsearch"' in APP and "on_change=_gsearch_go" in APP and "def global_search(q):" in APP
    # 14/11: bỏ ô "Tìm nhanh" trùng trên Trung tâm công việc - chỉ còn ô tìm chung ở thanh đầu
    assert "v4_home_global_search" not in (ROOT / "erp_v4_home.py").read_text(encoding="utf-8")
    assert "with _h_bell:" in APP
    assert "with _h_user:" in APP


def _shipment_grid_height_ast():
    func = next(n for n in TREE.body if isinstance(n, ast.FunctionDef)
                and n.name == "render_shipments")
    for node in ast.walk(func):
        if not isinstance(node, ast.Call):
            continue
        # 18/11 (ef26c49): bảng tổng quan kiện là action_grid(..., prefix+'_overview_grid', height=...) để tick mở thao tác
        if not isinstance(node.func, ast.Name) or node.func.id != "action_grid" or len(node.args) < 4:
            continue
        kw = {k.arg: k.value for k in node.keywords}
        if "_overview_grid" in ast.unparse(node.args[3]) and "height" in kw:
            return kw["height"]
    raise AssertionError("Missing explicit row-aware shipment summary height")


@pytest.mark.parametrize("rows", range(121))
def test_actual_shipment_table_height_keeps_rows_visible(rows):
    expression = compile(ast.Expression(_shipment_grid_height_ast()), "<shipment-height>", "eval")
    height = eval(expression, {"min": min, "max": max, "len": len}, {"summary": [{}] * rows})
    assert 178 <= height <= 440
    assert height >= min(440, 43 + 36 * rows)
    assert height == 178 if rows == 0 else height >= 178


def test_shipments_offer_compact_summary_and_complete_detail():
    start = APP.index("def render_shipments(customs=False):")
    end = APP.index("def render_qc():", start)
    code = APP[start:end]
    for item in ("Mã kiện / Bill", "PO khách", "Khách",
                 "Ngày gửi", "Dự kiến nhận", "Tiến độ"):
        assert item in code
    assert "shipments_complete_grid" in code
    assert "prefix+'_overview_grid'" in code   # tick kiện mở thao tác (action_grid, ef26c49)
    assert "height=min(520, max(190, 44 + len(detail) * 36))" in code
    assert "column_order=" in code
    assert "shipment_save(" in code  # existing receiving workflow still present


def test_priority_cards_are_auto_height_equal_column_siblings():
    for token in (
        ".st-key-v4_priority",
        '[data-testid="stHorizontalBlock"]:has([class*="st-key-v4_kanban_"])',
        "align-items:stretch !important",
        "height:auto !important;max-height:none !important",
        "overflow-wrap:anywhere !important",
        "min-height:192px !important",
    ):
        assert token in STYLE
    assert "v4_kb_{gi}_{j}" in (ROOT / "erp_v4_home.py").read_text(encoding="utf-8")   # 14/11: việc ưu tiên theo mức, ▸ thu gọn


def test_no_business_schema_or_form_writes_in_new_ui_controls():
    section = ast.get_source_segment(APP, next(n for n in TREE.body
        if isinstance(n, ast.FunctionDef) and n.name == "_erp_section_fold"))
    for operation in ("db_update(", "db_insert(", "db_delete(", ".rpc(", ".upsert("):
        assert operation not in section
    assert 'if mode == "customs":' in APP
