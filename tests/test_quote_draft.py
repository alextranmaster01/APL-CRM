import json

import pandas as pd

import crm_quote_draft as drafts


def test_ordered_grid_recovery_keeps_hidden_row_ids():
    base = pd.DataFrame({"__row_id": ["keep", "remove"], "Item code": ["A", "B"]})
    delta = {
        "edited_rows": {"0": {"Item code": "A1", "__row_id": "forged"}},
        "added_rows": [{"Item code": "C"}],
        "deleted_rows": [1],
    }
    recovered = drafts.apply_grid_edits(base, delta, {"Item code"}, dynamic=True)
    assert recovered["Item code"].tolist() == ["A1", "C"]
    assert recovered.iloc[0]["__row_id"] == "keep"
    assert pd.isna(recovered.iloc[1]["__row_id"])
    assert base["Item code"].tolist() == ["A", "B"]


def test_browser_recovery_checks_database_writer_and_version():
    entry = {"writer": "w1", "widget": "ed", "delta": {"edited_rows": {"0": {"Item code": "A"}}}, "revision": "r1"}
    marker = {"writer": "w1", "edit": drafts.edit_digest(entry["widget"], entry["delta"])}
    assert drafts.recovery_status(entry, {"data": "{}", "updated_at": "r1"}) == "restore"
    assert drafts.recovery_status(entry, {"data": "{}", "updated_at": "r2"}) == "conflict"
    assert drafts.recovery_status(entry, {"data": json.dumps({"_grid": marker}), "updated_at": "r2"}) == "saved"
    newer = {**entry, "delta": {"edited_rows": {"0": {"Item code": "AB"}}}}
    assert drafts.recovery_status(newer, {"data": json.dumps({"_grid": marker}), "updated_at": "r2"}) == "restore"


def test_debounce_uses_last_edit_and_drops_pending_on_delete(monkeypatch):
    now = 10
    monkeypatch.setattr(drafts, "monotonic", lambda: now)
    queue = drafts.DraftQueue()
    writes = []
    monkeypatch.setattr(queue, "_write", lambda _client, key, payload: writes.append((key, json.loads(payload))) or True)
    bumps = []
    queue.queue("key", {"rows": ["first"]})
    now = 13
    queue.queue("key", {"rows": ["second"]})
    now = 15
    queue.queue("key", {"rows": ["second"]})
    queue.flush(None, bumps.append)
    assert writes == []
    now = 17
    queue.flush(None, bumps.append)
    assert writes == [("key", {"rows": ["second"]})]
    assert bumps == ["crm_quote_drafts"]
    queue.queue("key", {"rows": ["third"]})
    queue.forget("key")
    now = 30
    queue.flush(None, bumps.append)
    assert len(writes) == 1
