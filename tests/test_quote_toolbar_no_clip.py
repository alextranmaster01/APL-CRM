"""Guard the toolbar layout without changing Streamlit widget IDs or handlers."""
from pathlib import Path
import re

SRC = (Path(__file__).resolve().parents[1] / "streamlit_tab_quote.py").read_text(encoding="utf-8")
DESKTOP = SRC.split("/* FOCUS (04/12): trang Soạn thảo báo giá.", 1)[1].split("/* Phone only:", 1)[0]

def rule(selector):
    return re.search(re.escape(selector) + r"\s*\{([^}]*)\}", DESKTOP)[1]

def test_toolbar_wraps_groups_instead_of_clipping_source_controls():
    assert "flex-wrap: wrap !important" in rule(".st-key-q_focus_top")
    mid = rule(".st-key-q_focus_top > div:has(> .st-key-q_focus_mid)")
    assert "min-width: max-content !important" in mid
    assert "overflow: visible" in mid
    assert "overflow: hidden" not in mid

def test_individual_action_group_stays_horizontal():
    assert "flex-wrap: nowrap !important" in rule(".st-key-q_focus_actions")
    for key in ("q_btn_review", "q_btn_save", "q_btn_export", "q_issue_date"):
        assert f'key="{key}"' in SRC
