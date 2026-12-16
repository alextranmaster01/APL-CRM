import hashlib
from types import SimpleNamespace

import pytest

from crm_quote_overwrite_drive import QuoteDriveWriter, confirm_overwrite_export

HIST = "HIST_Q-R1_QA_"
SHEET = "Q-R1.xlsx"
DOC = "Q-R1.pdf"
DATA = b"fresh workbook, 2 x 2800000"


class Drive:
    def __init__(self):
        self.entries = {}
        self.writes = []
        self.next = 0
        self.wrong_digest = False

    def files(self):
        return self

    def list(self, **kw):
        q = kw["q"]
        parent = q.split("'")[1]
        matches = [m for m in self.entries.values()
                   if parent in m["parents"] and not m.get("trashed")]
        return SimpleNamespace(execute=lambda: {"files": matches})

    def create(self, *, body, media_body, fields):
        self.next += 1
        key = f"new{self.next}"
        self.entries[key] = {**body, "id": key, "content": media_body, "trashed": False,
                             "mimeType": "application/pdf" if body["name"].endswith(".pdf") else
                             "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
        self.writes.append(("create", key))
        return SimpleNamespace(execute=lambda: {"id": key})

    def update(self, *, fileId, media_body, fields):
        self.entries[fileId]["content"] = media_body
        self.writes.append(("update", fileId))
        return SimpleNamespace(execute=lambda: {"id": fileId})

    def get(self, *, fileId, fields):
        def check():
            record = self.entries[fileId]
            return {**record, "sha256Checksum": ("0" * 64 if self.wrong_digest else
                    hashlib.sha256(record["content"]).hexdigest())}
        return SimpleNamespace(execute=check)


def writer(srv):
    return QuoteDriveWriter(srv, "safe-folder", escape_query=lambda s: s, make_media=lambda data, _: data)


def old(id, name, *, trashed=False, folder="safe-folder", mime=None):
    return {"id": id, "name": name, "parents": [folder], "trashed": trashed, "content": b"old",
            "mimeType": mime or ("application/pdf" if name.endswith(".pdf") else
                     "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}


def test_overwrite_recreates_deleted_history_pdf_and_excel_in_exact_folder():
    drive = Drive()
    drive.entries = {"trash": old("trash", HIST+"1234567890.xlsx", trashed=True),
                     "foreign": old("foreign", DOC, folder="someone-elses-folder")}
    w = writer(drive)
    ref = w.restore_history(HIST, HIST+"1234567891.xlsx", DATA)
    new = w.publish_pair(SHEET, DATA, DOC, b"%PDF-new")
    assert {drive.entries[k]["parents"][0] for k in [ref, *new]} == {"safe-folder"}
    assert [drive.entries[k]["content"] for k in [ref, *new]] == [DATA, DATA, b"%PDF-new"]
    assert drive.entries["trash"]["trashed"] and drive.entries["foreign"]["content"] == b"old"


def test_existing_files_update_exact_ids_and_partial_ack_raises():
    d = Drive()
    d.entries = {"xlsx": old("xlsx", SHEET), "pdf": old("pdf", DOC)}
    assert writer(d).publish_pair(SHEET, DATA, DOC, b"%PDF-new") == ("xlsx", "pdf")
    assert d.writes == [("update", "xlsx"), ("update", "pdf")]
    d.wrong_digest = True
    with pytest.raises(ValueError, match="khớp"):
        writer(d).publish_pair(SHEET, DATA, DOC, b"%PDF-new")
    assert d.writes[-1] == ("update", "xlsx")


def test_duplicate_or_shortcut_stops_without_writes():
    d = Drive()
    d.entries = {"h1": old("h1", HIST+"1234567890.xlsx"), "h2": old("h2", HIST+"1234567891.xlsx")}
    with pytest.raises(ValueError, match="trùng"):
        writer(d).restore_history(HIST, HIST+"1234567892.xlsx", DATA)
    assert not d.writes
    d.entries = {"pdf": old("pdf", DOC, mime="application/vnd.google-apps.shortcut")}
    with pytest.raises(ValueError, match="loại"):
        writer(d).publish_pair(SHEET, DATA, DOC, b"%PDF-new")
    assert not d.writes


@pytest.mark.parametrize("saved_at", ["published-15:00", "second-save"])
def test_only_latest_committed_snapshot_can_publish(saved_at):
    rows = [{"quote_no": "Q-R1", "customer": "QA", "history_id": "h1", "date": "2026-08-01",
             "config_data": '{"quote_saved_at": "' + saved_at + '"}'}]
    if saved_at == "published-15:00":
        confirm_overwrite_export(rows, "QA", "Q-R1", "h1", "2026-08-01", "published-15:00")
    else:
        with pytest.raises(ValueError, match="mới hơn"):
            confirm_overwrite_export(rows, "QA", "Q-R1", "h1", "2026-08-01", "published-15:00")


def test_history_excludes_file_from_previous_saved_snapshot():
    from crm_quote_history_drive import export_is_current
    saved = "2026-12-16T15:00:25.636514"
    assert not export_is_current("2026-12-16T08:00:25.600Z", saved)
    assert export_is_current("2026-12-16T08:00:26Z", saved)
    assert not export_is_current(None, saved)
    assert export_is_current(None, None)


def test_history_selects_newest_exports_not_old_numeric_batch():
    from crm_quote_history_drive import latest_export_batch
    matched = [
        ("folder", {"id":"old-xlsx", "name":"Quote_123.xlsx", "modifiedTime":"2026-12-16T07:00:00Z"}),
        ("folder", {"id":"old-pdf", "name":"Quote_123.pdf", "modifiedTime":"2026-12-16T07:00:00Z"}),
        ("folder", {"id":"new-xlsx", "name":"Quote.xlsx", "modifiedTime":"2026-12-16T08:02:00Z"}),
        ("folder", {"id":"new-pdf", "name":"Quote.pdf", "modifiedTime":"2026-12-16T08:02:01Z"}),
    ]
    assert latest_export_batch(matched)["pdf"]["id"] == "new-pdf"
    matched.append(("folder",dict(matched[-1][1], id="duplicate")))
    assert "pdf" not in latest_export_batch(matched)
