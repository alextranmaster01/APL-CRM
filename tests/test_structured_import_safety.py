from pathlib import Path
import ast
from types import SimpleNamespace

import pytest

from tracking_bill_import import office_confirmation_key, save_office_pair


class RecordingTable:
    def __init__(self, current, updated):
        self.current = current
        self.updated = updated
        self.actions = []
        self.operation = "read"

    def select(self, columns):
        self.actions.append(("select", columns))
        return self

    def ilike(self, key, value):
        self.actions.append(("ilike", key, value))
        return self

    def update(self, payload):
        self.operation = "write"
        self.actions.append(("update", dict(payload)))
        return self

    def eq(self, key, value):
        self.actions.append(("eq", key, value))
        return self

    def is_(self, key, value):
        self.actions.append(("is", key, value))
        return self

    def limit(self, n):
        self.actions.append(("limit", n))
        return self

    def execute(self):
        return SimpleNamespace(data=self.updated if self.operation == "write" else self.current)

    def table(self, name):
        assert name == "crm_tracking"
        return self


PO = "P26-K7M3X-D"
SYNTH = dict(id=17, order_type="NCC", po_no=PO, awb=None, status="Waiting", carrier=None)


def test_same_file_name_replacement_invalidates_the_actual_confirmation():
    from erp_expenses import document_confirmation_key
    assert office_confirmation_key(b"v1", "bill.xlsx", SYNTH, "DHL") != office_confirmation_key(
        b"v2", "bill.xlsx", SYNTH, "DHL")
    assert office_confirmation_key(b"v1", "bill.xlsx", SYNTH, "DHL") != office_confirmation_key(
        b"v1", "bill.xlsx", {**SYNTH, "awb": "0012345678"}, "DHL")
    assert document_confirmation_key(b"v1", "expense.pdf", [{"amount": "1"}]) != document_confirmation_key(
        b"v1", "expense.pdf", [{"amount": "2"}])


def test_revalidation_and_optimistic_row_filter_prevent_stale_writes():
    table = RecordingTable([{**SYNTH, "awb": "OTHER-SCAN"}], [])
    with pytest.raises(ValueError, match="thay đổi"):
        save_office_pair(table, SYNTH, ("P26-K7M3X-D", "00000001"), "DHL",
                         "2026-12-11 12:00", "11/12/2026", {"Waiting"}, set())
    assert not any(x[0] == "update" for x in table.actions)
    table = RecordingTable([SYNTH], [])
    with pytest.raises(ValueError, match="xác nhận"):
        save_office_pair(table, SYNTH, (PO, "00000001"), "DHL",
                         "2026-12-11 12:00", "11/12/2026", {"Waiting"}, set())
    assert ("eq", "id", 17) in table.actions
    assert ("eq", "order_type", "NCC") in table.actions
    assert ("eq", "po_no", PO) in table.actions
    assert ("eq", "status", "Waiting") in table.actions
    assert ("is", "awb", "null") in table.actions
    assert ("is", "carrier", "null") in table.actions
    table = RecordingTable([SYNTH], [{**SYNTH, "awb": "00000001", "status": "Shipping", "carrier": "DHL"}])
    assert save_office_pair(table, SYNTH, (PO, "00000001"), "DHL",
                            "2026-12-11 12:00", "11/12/2026", {"Waiting"}, set()) == 17


def test_legacy_upload_no_longer_depends_on_local_structured_hashlib_import():
    app = ast.parse(Path("streamlit_tab_tracking.py").read_text(encoding="utf8"))
    assert any(isinstance(n, ast.ImportFrom) and n.module == "hashlib"
               and any(a.name == "sha256" for a in n.names) for n in app.body)
    assert not any(isinstance(n, ast.Import) and any(a.name == "hashlib" for a in n.names) for n in ast.walk(app))


def test_amount_change_requires_new_ocr_confirmation_and_locked_period_cannot_write():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_string("""
from datetime import date
from types import SimpleNamespace
import pandas as pd
import streamlit as st
import expense_document_import as parser
from erp_expenses import _document_entry

class Streamlit:
    def __getattr__(self, name):
        return getattr(st, name)

    def file_uploader(self, *args, **kwargs):
        return SimpleNamespace(name='expense.png',
                               getvalue=lambda: st.session_state.get('upload', b'version1'))

    def data_editor(self, frame, **kwargs):
        frame.loc[0, 'Số tiền'] = st.session_state.get('qa_amount', '125')
        return frame

class TestDB:
    def table(self, _): return self
    def select(self, _): return self
    def eq(self, *args): return self
    def execute(self):
        lock = st.session_state.get('qa_lock', '')
        return SimpleNamespace(data=[{'key': 'period_locked_until', 'value': lock}])

def fake_document(raw, name):
    return ([{'Phân loại': 'Taxi', 'Chi tiết': 'QA synthetic expense', 'Số tiền': '125',
              'Số lượng': '2', 'Ngày chi': '2026-12-11'}], True)

def insert(table, rows):
    assert table == 'crm_company_expenses'
    st.session_state['saved'] = st.session_state.get('saved', []) + rows

original = parser.read_document
try:
    parser.read_document = fake_document
    _document_entry(Streamlit(), pd, TestDB(), insert, lambda: None, 'qa',
                    date(2026, 12, 11), [], {})
finally:
    parser.read_document = original
""")
    app.run()
    assert not app.exception and app.button[0].proto.disabled
    app.checkbox[0].check().run()
    assert not app.exception and not app.button[0].proto.disabled
    old_key = app.button[0].key
    app.session_state["qa_amount"] = "128"
    app.button[0].click().run()
    assert not app.exception and app.button[0].key != old_key
    assert app.button[0].proto.disabled and not app.session_state.filtered_state.get("saved")
    app.checkbox[0].check().run()
    app.session_state["qa_lock"] = "2026-12-11"
    app.button[0].click().run()
    assert not app.exception and not app.session_state.filtered_state.get("saved")
    assert any("đã khóa" in str(msg.value) for msg in app.error)
    app.session_state["qa_lock"] = ""
    app.button[0].click().run()
    assert not app.exception
    assert [row["unit_amount"] for row in app.session_state["saved"]] == ["128"]
    app.run()
    assert len(app.session_state["saved"]) == 1 and not app.button
