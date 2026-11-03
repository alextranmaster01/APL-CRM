"""V4 approved screenshot architecture and interaction regression.
These assert only properties testable without logged-in screenshot comparison.
"""
from pathlib import Path
import ast
import re
import pytest

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "erp_v4_home.py").read_text(encoding="utf-8")
STYLE = (ROOT / "erp_v4_style.py").read_text(encoding="utf-8")
APP = (ROOT / "streamlit_app.py").read_text(encoding="utf-8")
THEME = (ROOT / "streamlit_glass_theme.py").read_text(encoding="utf-8")


def test_approved_home_has_seven_actual_or_explicitly_unverified_kpis():
    tree=ast.parse(HOME)
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="render_v4_home")
    assignments=[n for n in ast.walk(fn) if isinstance(n,ast.Assign) and
                 any(isinstance(t,ast.Name) and t.id=="kpis" for t in n.targets)]
    assert len(assignments)==1
    items=assignments[0].value
    assert isinstance(items,ast.List) and len(items.elts)==7
    kinds=[el.elts[-1].value for el in items.elts]
    assert kinds==["sales","profit","profit","ar","ap","gap","gap"]
    assert '"Tiền mặt", "—"' in HOME
    assert '"Cash Gap 30 ngày", "—"' in HOME


def test_approved_home_grid_is_two_then_three_then_four_with_workflow_in_one_row():
    assert 'left, right = st.columns([1.15, 1], gap="small")' in HOME
    assert 'track_col, revenue_col, forecast_col = st.columns([1.12, 1.12, 1.42], gap="small")' in HOME
    assert 'sys_col, activity_col, risk_col, quick_col = st.columns([1.03, 1.22, 1.07, 1.08], gap="small")' in HOME
    assert 'row = st.columns(len(active), gap="small")' in HOME
    assert 'for start in range(0,len(permitted_quick),3):' in HOME


def test_approved_navigation_is_permission_gated_and_sidebar_visible():
    assert 'initial_sidebar_state="expanded"' in APP
    assert 'v4_nav_home' in APP
    for word in ('"🛒 Sales"','"▤ Finance"','"🚚 Ops"','"▥ Báo cáo"','"⚙ Hệ thống"'):
        assert word in APP
    assert '_permitted = [p for p in _group_pages if p in NAV_PAGES]' in APP
    assert 'with st.sidebar:' in APP
    assert 'with st.container(key="v4_sidebar_status"):' in APP


@pytest.mark.parametrize("position,tone",[
    (0,"--v4-aqua"),(1,"--v4-magenta"),(2,"--sti-ok"),
    (3,"--sti-electric"),(4,"--v4-violet"),(5,"--sti-cyan"),
    (6,"--sti-bad"),
])
def test_approved_kpi_color_semantics(position,tone):
    assert f".st-key-v4_kpi_card_{position}" in STYLE
    assert re.search(rf"\.st-key-v4_kpi_card_{position}\{{--v4-accent:var\({re.escape(tone)}\)",STYLE)


def test_approved_visual_has_neon_gradients_not_uniform_blue():
    assert "V4 APPROVED IMAGE FIDELITY" in STYLE
    for token in ("--v4-magenta","--v4-violet","--v4-aqua","--v4-green",
                  "--v4-yellow","--v4-crimson","--sti-cyan","--sti-bad"):
        assert token in STYLE
    assert "color-mix(" in STYLE and "radial-gradient(" in STYLE
    assert "v4-workflow-progress" in STYLE
    assert "v4-donut" in STYLE
    assert "v4-kanban-title" in STYLE
    # No custom external palette or guessed visual source image added.
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b",STYLE)


def test_approved_visual_uses_existing_business_actions():
    for key in ("v4_kpi_go_", "v4_kb_", "v4_flow_go_", "v4_track_group_",
                "v4_customer_", "v4_risk_", "v4_quick_", "v4_quote_po_",
                "v4_dossier_hub"):
        assert key in HOME
    assert "fetch_related=fetch_related" in HOME
    assert "po_key(" in (ROOT / "erp_v4_drilldown.py").read_text(encoding="utf-8")
    assert "st.html(V4_STYLE)" in APP
    assert "st.html(STAGING_GLASS_CSS)" in APP


def test_approved_responsive_header_keeps_core_actions():
    assert "APPROVED 11-COLUMN HEADER RESPONSIVE OVERRIDE" in STYLE
    for css in ("nth-child(11)", "max-width:1190px","max-width:600px"):
        assert css in STYLE
    assert "v4_top_po_search" in APP
    assert "notice_progress_" in APP
    assert "btn_logout" in APP
