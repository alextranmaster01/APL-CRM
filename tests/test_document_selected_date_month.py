"""Document-tab interaction and Drive/DB boundary with synthetic files, no network."""
import ast
from datetime import date, datetime
import io
from pathlib import Path
import re

import pandas as pd
import pytest

from erp_document_dossier import build_dossiers, folder_url

SOURCE = Path(__file__).resolve().parents[1] / "streamlit_app.py"
NAMES = {"safe_str", "safe_fname", "po_key", "parse_date", "is_true", "doc_sha",
         "doc_file_name", "doc_folder", "doc_save", "doc_link_po", "docs_by_po", "doc_pos", "po_entity"}
TREE = ast.parse(SOURCE.read_text(encoding="utf-8"))
STUB_NOW = datetime(2026, 12, 10, 22, 20)


class Upload(io.BytesIO):
    name = "QA.pdf"


def env_with_boundaries(st, uploads, stored):
    def drive(data, path, name):
        uploads.append((data, path, name))
        return "qa-file", "qa-month-folder"

    def insert(table, rows):
        assert table == "crm_documents"
        stored.extend(dict(row, id=len(stored) + i + 1) for i, row in enumerate(rows))

    def update(table, values, field, value):
        assert (table, field) == ("crm_documents", "id")
        for row in stored:
            if row["id"] == value:
                row.update(values)

    env = dict(
        st=st, re=re, datetime=datetime, pd=pd, _PARSE_DATE_MEMO={}, _NULL_STR={"none", "nat", "nan"},
        vn_now=lambda: STUB_NOW, DOC_ROOT="CRM_CHUNG_TU", DOC_TABLE="crm_documents",
        DOC_TYPES={"Hóa đơn GTGT": "HD", "Chứng từ khác": "CT"},
        ENTITIES=["APL"], drive_upload_private=drive, db_insert=insert, db_update=update,
        _read_table=lambda table: stored, fetch_all_rows=lambda table: [],
        audit=lambda *params: None,
    )
    selected = [node for node in TREE.body if isinstance(node, ast.FunctionDef) and node.name in NAMES]
    assert {node.name for node in selected} == NAMES
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(SOURCE), "exec"), env)
    return env


def app(quick=False):
    """Keep Streamlit form/date/submit real; AppTest cannot supply upload bytes."""
    from contextlib import nullcontext
    from types import SimpleNamespace
    import pandas as pd
    import streamlit as st
    from streamlit_tab_documents import render
    from tests.test_document_selected_date_month import env_with_boundaries, Upload
    from erp_document_dossier import dossier_key

    class StubUploader:
        def __init__(self, target=st):
            self.target = target

        def __getattr__(self, key):
            return getattr(self.target, key)

        def columns(self, *args, **kwargs):
            return [StubUploader(col) for col in self.target.columns(*args, **kwargs)]

        def file_uploader(self, *args, **kwargs):
            self.target.file_uploader(*args, **kwargs)
            return [Upload(b"qa fixture")]

    if "uploads" not in st.session_state:
        st.session_state.uploads, st.session_state.stored = [], []
    if "docs_view_mode" not in st.session_state:
        st.session_state.docs_view_mode = "documents" if quick else "add"
        if quick:
            st.session_state._dossier_selected = dossier_key("QA1", "QA/Customer", "APL")
    env = env_with_boundaries(StubUploader(), st.session_state.uploads, st.session_state.stored)
    unused = lambda *args, **kwargs: None
    def grid_row(*indices, n=3):
        columns = st.columns(n)
        return [columns[i] for i in indices] if indices else columns

    def fetch(table):
        if quick and table == "crm_payments":
            return [{"po_no": "QA1", "partner": "QA/Customer", "entity": "APL", "invoice_no": "QA-001"}]
        return []

    render(**{**{k: env[k] for k in ("DOC_ROOT", "DOC_TABLE", "DOC_TYPES", "ENTITIES", "doc_folder",
               "doc_save", "doc_link_po", "docs_by_po", "is_true", "parse_date", "pd", "po_key", "safe_str",
               "vn_now", "st")}, **dict(
        DOC_MOVE_COLS=(), _app_memo=unused, _drive_err="", _recovery_generation=0,
        audit=unused, can=lambda _: False, db_update=unused, doc_filter=lambda rows, *a: rows,
        doc_get=unused, doc_move=unused, doc_purge=unused, doc_trash=unused, doc_zip=unused,
        drive_health=SimpleNamespace(), fetch_all_rows=fetch, grid_row=grid_row,
        load_data=lambda _: pd.DataFrame({"short_name": ["QA/Customer"]}), note=unused,
        po_doc_missing=lambda p, docs: (0, len(docs), [] if docs else ["file hoá đơn"]),
        po_stage_style=unused, pw_button=unused,
        read_table_cached=lambda _: st.session_state.stored, recovery_locked_doc_ids=lambda: [],
        render_fx_fund=unused, render_payments=unused, render_supplier_payments=unused,
        search_box=unused, sec=unused, to_float=float, toolbar=nullcontext, urgent_waiting=unused,
    )})


def test_actual_save_form_uses_selected_august_not_upload_time(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("CRM_TAB_FRAGMENT", "0")
    at = AppTest.from_function(app, default_timeout=20).run()
    assert not at.exception
    at.date_input[0].set_value(date(2026, 8, 20))
    next(w for w in at.selectbox if w.label.startswith("Pháp nhân")).select("APL")
    next(w for w in at.selectbox if w.label.startswith("Khách hàng")).select("QA/Customer")
    next(w for w in at.text_input if w.label.startswith("Số chứng từ")).set_value("QA-001")
    next(w for w in at.button if "Lưu chứng từ" in w.label).click().run()
    assert not at.exception
    assert len(at.session_state.uploads) == len(at.session_state.stored) == 1
    upload = at.session_state.uploads[0]
    row = at.session_state.stored[0]
    assert upload[1] == ["CRM_CHUNG_TU", "APL", "2026", "08", "QA-Customer", "KHONG_PO"]
    assert upload[2] == "20260820_HD_QA-001_QA.pdf"
    assert row["doc_date"] == "20/08/2026"
    assert row["uploaded_at"] == "2026-12-10 22:20"
    assert folder_url(row) == "https://drive.google.com/drive/folders/qa-month-folder"


@pytest.mark.parametrize("selected, expected", [(date(2026, 1, 1), ["2026", "01"]),
                                               (date(2025, 12, 31), ["2025", "12"])])
def test_linked_pos_keep_one_original_and_both_dossiers(selected, expected, monkeypatch):
    from types import SimpleNamespace
    import erp_document_dossier

    uploads, stored = [], []
    env = env_with_boundaries(SimpleNamespace(session_state={}), uploads, stored)
    links = []

    def check_paths(srv, root, row, positions, monthly, make_folder, escape, yearly):
        assert monthly("QA2")[2:4] == expected
        assert yearly("QA2")[2:4] == [expected[0], "QA"]
        links.append(positions)

    monkeypatch.setattr(erp_document_dossier, "ensure_document_po_folders", check_paths)
    env.update(fetch_all_rows=lambda _: [{"po_number": p, "customer": "QA", "quote_ref": "APL-QA"} for p in ("QA1", "QA2")],
               get_drive_service=object, ROOT_FOLDER_ID="qa-root", drive_q=str,
               get_or_create_folder_hierarchy=lambda *args, **kwargs: pytest.fail("unneeded"))
    upload = Upload(b"one original")
    assert env["doc_link_po"](["QA1", "QA2"], [upload], "Hóa đơn GTGT", "QA", "INV", selected, entity="APL") == (True, "")
    assert env["doc_link_po"](["QA2"], [upload], "Hóa đơn GTGT", "QA", "INV", selected, entity="APL") == (True, "")
    assert len(stored) == len(uploads) == 1
    assert links == [["QA1", "QA2"], ["QA1", "QA2"]]
    assert uploads[0][1][2:4] == expected
    assert stored[0]["po_no"] == "QA1; QA2"
    dossiers = {e["po"]: folder_url(e["docs"][0]) for e in build_dossiers([], [], stored, ["APL"])}
    assert dossiers == dict.fromkeys(["QA1", "QA2"], "https://drive.google.com/drive/folders/qa-month-folder")


def test_existing_year_only_record_uses_stored_drive_id_without_rebuilding_path():
    old = {"file_id": "qa-archive-file", "folder_id": "qa-archive-folder", "doc_date": "20/08/2025",
           "po_no": "QA42", "customer": "QA", "entity": "APL"}
    [entry] = build_dossiers([], [], [old], ["APL"])
    assert folder_url(entry["docs"][0]) == "https://drive.google.com/drive/folders/qa-archive-folder"


def test_missing_document_quick_save_uses_selected_date(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("CRM_TAB_FRAGMENT", "0")
    at = AppTest.from_function(app, args=(True,), default_timeout=20).run()
    assert not at.exception
    at.date_input[0].set_value(date(2026, 8, 31))
    next(w for w in at.button if "Lưu vào đúng hồ sơ PO" in w.label).click().run()
    assert not at.exception
    assert at.session_state.uploads[0][1] == ["CRM_CHUNG_TU", "APL", "2026", "08", "QA-Customer", "QA1"]
    [row] = at.session_state.stored
    assert (row["doc_date"], row["doc_no"], row["po_no"]) == ("31/08/2026", "QA-001", "QA1")
