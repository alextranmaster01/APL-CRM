from datetime import date

import pytest

from quote_revision_choice import (
    bind_save_confirmation, check_save_confirmation, overwrite_rows, quote_revision_choice,
)

HIST = [
    {"customer": "QA", "quote_no": "Q-R1", "history_id": "h1", "qty": 4, "date": "2026-08-01",
     "created_by": "sales1", "winrate_row_id": 81, "item_code": "part-A", "item_name": "Test", "specs": "Synthetic"},
    {"customer": "QA", "quote_no": "Q-R2", "history_id": "h2", "qty": 6, "date": "2026-08-03"},
]
PAYLOAD = [{"qty": 6,"config_data": "qty, notes, all fields"}]

def test_confirmation_binds_draft_snapshot_owner_and_intent():
    candidate = quote_revision_choice(HIST, "QA", "Q-R1")
    pending = bind_save_confirmation(candidate, PAYLOAD, "sales1", False)
    assert check_save_confirmation(pending, PAYLOAD, "sales1", "version") == (candidate.token, False)
    for altered, actor in [([{"qty": 7, "config_data": PAYLOAD[0]["config_data"]}], "sales1"),
                           (PAYLOAD, "anybody"), ([{"qty": 6, "config_data": "edited notes"}], "sales1")]:
        with pytest.raises(ValueError, match="đã thay đổi"):
            check_save_confirmation(pending, altered, actor, "overwrite")


def test_overwrite_preserves_existing_history_identity_and_date_rejects_locked():
    d = quote_revision_choice(HIST,"QA","Q-R1")
    d = quote_revision_choice(HIST,"QA","Q-R1","overwrite",d.token)
    candidate = dict(HIST[0], history_id="new", date="2026-12-10", created_by="sales2", qty=6)
    prepared, expected = overwrite_rows(d, [candidate], HIST, lock=date(2026, 7, 31))
    assert prepared[0]["history_id"] == "h1" and prepared[0]["quote_no"] == "Q-R1"
    assert prepared[0]["qty"] == 6 and prepared[0]["date"] == "2026-08-01"
    assert prepared[0]["created_by"] == "sales1" and "winrate_row_id" not in prepared[0]
    assert expected == [HIST[0]]
    with pytest.raises(ValueError, match="khóa"):
        overwrite_rows(d, [candidate], HIST, lock=date(2026, 8, 1))


def test_quote_ui_does_not_auto_version_and_guards_all_persistence():
    from pathlib import Path
    code = Path("streamlit_tab_quote.py").read_text()
    save = code[code.index("# Nhiều người dùng: số BG"):code.index("    if not _q_panel and not show_quote_grid:",code.index("# Nhiều người dùng: số BG"))]
    assert "Tạo phiên bản mới" in save and "Ghi đè bản này" in save
    assert "cancel" in save and "_q_confirm_save" in save
    assert save.index("quote_revision_choice(_fresh") < save.index("crm_quote_overwrite_v1") < save.index("_n_kho, _no_ncc = _q_save_stock(_q_rows")
    assert "st.session_state.pop(\"_q_confirm_save\", None)" in save
    assert "app sẽ tạo phiên bản mới" not in save


def test_changed_date_cannot_overwrite_and_cannot_reuse_old_confirmation():
    old = quote_revision_choice(HIST, "QA", "Q-R1")
    draft = [{**PAYLOAD[0], "date": "2026-08-01"}]
    pending = bind_save_confirmation(old, draft, "sales1", True)
    moved = [{**draft[0], "date": "2026-09-01"}]
    with pytest.raises(ValueError, match="đã thay đổi"):
        check_save_confirmation(pending, moved, "sales1", "version")
    d = quote_revision_choice(HIST, "QA", "Q-R1", "overwrite", old.token)
    assert d.business_date == "2026-08-01"
    with pytest.raises(ValueError, match="Tạo phiên bản mới"):
        overwrite_rows(d, moved, HIST, selected_day=date(2026, 9, 1))
