import re
from datetime import date

from crm_quote_history_drive import find_history_files

FOLDER = "application/vnd.google-apps.folder"


class FakeDrive:
    def __init__(self):
        self.rows = []
        self.queries = []
        for parent, pk, name in [
            ("root", "hist", "QUOTATION_HISTORY"), ("hist", "cust", "QA"),
            ("cust", "y", "2026"), ("y", "aug", "AUG"), ("y", "dec", "DEC"),
            ("aug", "q8", "QA-R1"), ("dec", "q12", "QA-R1"),
        ]:
            self.rows.append(dict(id=pk, name=name, parents=[parent], mimeType=FOLDER))
        for parent in ("q8", "q12"):
            self.rows.append(dict(id=parent+"_xlsx", name="QUOTE_QA-R1_QA.xlsx",
                                  parents=[parent], mimeType="xlsx"))

    def files(self):
        return self

    def list(self, q, **_kwargs):
        self.queries.append(q)
        parent = re.search(r"'(\w+)' in parents", q)[1]
        name = re.search(r"name='([^']+)'", q)
        rows = [f for f in self.rows if parent in f["parents"]
                and (not name or name[1] == f["name"])
                and ("mimeType=" not in q or f["mimeType"] == FOLDER)]
        return type("Answer", (), {"execute": lambda _self: {"files": rows}})()


def _lookup(drive, day=None):
    return find_history_files("QA", "QA-R1", get_service=lambda: drive,
                              root_folder_id="root", escape_query=str, sanitize_name=str,
                              export_stem=lambda c,n: f"QUOTE_{n}_{c}", expected_day=day)


def test_chosen_month_opens_only_exact_dossier():
    drive = FakeDrive()
    _, found, error, folder = _lookup(drive, date(2026, 8, 20))
    assert not error and folder == "q8"
    assert [(p, r["id"]) for p, r in found] == [("q8", "q8_xlsx")]
    assert not any("'dec' in parents" in q or "name='DEC'" in q for q in drive.queries)


def test_missing_selected_month_never_falls_back_to_another_month():
    drive = FakeDrive()
    _, found, error, folder = _lookup(drive, date(2026, 9, 20))
    assert not error and folder is None and not found
    assert not any("'aug' in parents" in q or "'dec' in parents" in q for q in drive.queries)


def test_legacy_quote_without_stored_date_still_refuses_ambiguous_dossiers():
    _, found, error, folder = _lookup(FakeDrive())
    assert error and not found and folder is None
