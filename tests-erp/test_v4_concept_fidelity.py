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


def test_r1_home_has_six_actual_or_explicitly_unverified_kpis():
    tree=ast.parse(HOME)
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="render_v4_home")
    assignments=[n for n in ast.walk(fn) if isinstance(n,ast.Assign) and
                 any(isinstance(t,ast.Name) and t.id=="kpis" for t in n.targets)]
    assert len(assignments)==1
    items=assignments[0].value
    assert isinstance(items,ast.List) and len(items.elts)==6
    kinds=[el.elts[-1].value for el in items.elts]
    assert kinds==["sales","profit","profit","ar","ap","gap"]
    assert '"Tiền mặt", "—"' in HOME


def test_r2_home_puts_critical_work_above_analytics_and_hides_secondary_navigation():
    assert 'priority_col, tracking_col = st.columns([1.72, 1], gap="small")' in HOME
    assert 'analytics_col, customer_col = st.columns([1.72, 1], gap="small")' in HOME
    assert HOME.index("priority_col, tracking_col") < HOME.index("analytics_col, customer_col")
    assert 'with nav_col:' in HOME
    assert 'with st.popover("🧭 Lối tắt ↗", use_container_width=True):' in HOME
    assert 'with st.expander("🔗 Luồng xử lý PO", expanded=False):' in HOME
    assert 'with st.expander("📋 PO gần đây", expanded=False):' in HOME
    assert 'with st.expander("⚡ Thao tác nhanh", expanded=False):' in HOME
    assert 'row = st.columns(len(subset), gap="small")' in HOME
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
    r1 = STYLE.split("R1 / HARMONIZED OVERVIEW", 1)[1]
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", r1)


def test_approved_visual_uses_existing_business_actions():
    for key in ("v4_kpi_go_", "v4_kb_", "v4_flow_go_", "v4_track_group_",
                "v4_customer_", "v4_notice_", "v4_quick_", "v4_my_task_",
                "v4_dossier_hub"):
        assert key in HOME
    render = HOME.split("def render_v4_home(", 1)[1]
    assert "_render_drilldown(" not in render
    assert "_render_dossier(" not in render
    assert "po_key(" in (ROOT / "erp_v4_drilldown.py").read_text(encoding="utf-8")
    assert "st.html(V4_STYLE)" in APP
    assert "st.html(STAGING_GLASS_CSS)" in APP


def test_approved_responsive_header_keeps_core_actions():
    assert "APPROVED 10-COLUMN HEADER RESPONSIVE OVERRIDE" in STYLE
    for css in ("nth-child(10)", "max-width:1190px","max-width:600px"):
        assert css in STYLE
    assert "v4_menu_toggle" not in APP
    assert "v4_top_po_search" in APP
    assert "notice_progress_" in APP
    assert "btn_logout" in APP
