"""Drive-boundary tests for monthly paths and older year-only PO shortcuts."""
from functools import partial
from types import SimpleNamespace

import pytest

from erp_document_dossier import (SHORTCUT_MIME, ensure_document_po_folders,
                                  verified_document_folder)


class Drive:
    def __init__(self, entries):
        self.entries = entries
        self.created = []

    def files(self):
        return self

    def list(self, q, **kwargs):
        parent = q.split("'")[1]
        candidates = [x for x in self.entries.values() if parent in x.get("parents", [])]
        if SHORTCUT_MIME in q:
            files = [x for x in candidates if "shortcutDetails" in x]
        else:
            name = q.split("name='")[1].split("'")[0]
            files = [x for x in candidates if x.get("name") == name and "shortcutDetails" not in x]
        return SimpleNamespace(execute=lambda: {"files": files})

    def create(self, body, **kwargs):
        assert body["mimeType"] == SHORTCUT_MIME
        row = {"id": "new-shortcut", **body}
        self.entries["new-shortcut"] = row
        self.created.append(row)
        return SimpleNamespace(execute=lambda: row)

    def get(self, fileId, **kwargs):
        return SimpleNamespace(execute=lambda: self.entries[fileId])


def fixture(is_old):
    parents = {"year": ("root", "2026"), "month": ("year", "08"), "old-customer": ("year", "Acme"),
               "new-customer": ("month", "Acme"), "old-a": ("old-customer", "PO-A"),
               "new-a": ("new-customer", "PO-A"), "old-b": ("old-customer", "PO-B"),
               "new-b": ("new-customer", "PO-B")}
    rows = {i: dict(id=i, parents=[p], name=name) for i, (p, name) in parents.items()}
    original = "old-a" if is_old else "new-a"
    rows["original"] = dict(id="original", parents=[original], name="Invoice.pdf")
    d = Drive(rows)
    row = dict(file_id="original", folder_id=original, file_name="Invoice.pdf", po_no="PO-A")
    return d, row


def path_for(po, include_month=True):
    return ["2026"] + (["08"] if include_month else []) + ["Acme", po]


@pytest.mark.parametrize("is_old", [False, True])
def test_shortcut_is_created_within_verified_original_year_or_month(is_old):
    d, row = fixture(is_old)
    legacy = partial(path_for, include_month=False)
    create = lambda _: pytest.fail("fixture folders all exist; should not create a folder")
    target = ensure_document_po_folders(d, "root", row, ["PO-A", "PO-B"], path_for, create, str, legacy)
    assert target == {"PO-A": row["folder_id"], "PO-B": "old-b" if is_old else "new-b"}
    assert len(d.created) == 1
    assert d.created[0]["shortcutDetails"] == {"targetId": "original"}
    assert d.entries["original"]["parents"] == [row["folder_id"]]


def test_read_falls_back_to_verified_legacy_shortcut_not_unrelated_new_month():
    d, row = fixture(True)
    d.entries["old-short"] = dict(id="old-short", parents=["old-b"], shortcutDetails={"targetId": "original"})
    d.entries["new-short"] = dict(id="new-short", parents=["new-b"], shortcutDetails={"targetId": "other"})
    paths = [path_for("PO-B"), path_for("PO-B", False)]
    assert verified_document_folder(d, "root", paths, row, str, {}) == "old-b"
    assert not d.created
