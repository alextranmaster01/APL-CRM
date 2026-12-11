import pytest
from quote_revision_choice import quote_revision_choice

ROWS = [
    {"customer": "QA", "quote_no": "QUOTE_QA-R1", "history_id": "h1", "qty": 2},
    {"customer": "QA", "quote_no": "QUOTE_QA-R2", "history_id": "h2", "qty": 7},
]

def test_no_implicit_version_and_target_is_the_version_opened():
    wait = quote_revision_choice(ROWS, "QA", "QUOTE_QA-R1")
    assert wait.action == "confirm"
    assert (wait.quote_no, wait.history_id) == ("QUOTE_QA-R1", "h1")
    assert quote_revision_choice(ROWS, "QA", "QUOTE_QA-R1", "overwrite", wait.token).quote_no == "QUOTE_QA-R1"
    new = quote_revision_choice(ROWS, "QA", "QUOTE_QA-R1", "version", wait.token)
    assert new.quote_no == "QUOTE_QA-R3"
    assert quote_revision_choice(ROWS, "QA", "QUOTE_QA-R1", "cancel", wait.token).action == "cancel"

def test_confirmed_choice_becomes_stale_on_concurrent_data_change():
    old = quote_revision_choice(ROWS, "QA", "QUOTE_QA-R1")
    replaced = [dict(r, qty=99) if r["history_id"] == "h1" else r for r in ROWS]
    with pytest.raises(ValueError, match="đã thay đổi"):
        quote_revision_choice(replaced, "QA", "QUOTE_QA-R1", "overwrite", old.token)

def test_new_name_is_r1_but_conflicting_customers_and_ambiguous_records_block():
    assert quote_revision_choice([], "QA", "QUOTE_QA-NEW").quote_no == "QUOTE_QA-NEW-R1"
    with pytest.raises(ValueError, match="khách"):
        quote_revision_choice(ROWS, "QA unrelated", "QUOTE_QA-R1")
    with pytest.raises(ValueError, match="duy nhất"):
        quote_revision_choice([*ROWS, dict(ROWS[0], history_id="duplicate")], "QA", "QUOTE_QA-R1")
