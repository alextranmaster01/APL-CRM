"""28/11 anh Alex: bấm "Sửa thông tin & Công thức" / gõ End user, Buyer… không chạy lại cả app."""
from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / "streamlit_tab_quote.py").read_text(encoding="utf-8")


def test_toggle_chay_tren_trinh_duyet():
    assert "apl-q-open" in SRC and "stopImmediatePropagation" in SRC
    assert "_q_editor_settings_open" not in SRC


def test_o_chi_phi_va_cong_thuc_trong_form():
    assert '_qh_cost_left.form("q_cost_form"' in SRC and '_qh_formula_right.form("q_formula_form"' in SRC
    for label in ('"✓ Apply chi phí"', '"Apply AP"', '"Apply Unit"', '"🎯 Theo % lãi"', '"↻ Áp mọi dòng"'):
        assert f"form_submit_button({label}" in SRC, label
