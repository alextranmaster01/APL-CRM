"""RFQ picker and production parser checks without connecting any ERP data."""
import ast
import io
import re
import shutil
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZipFile

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest


def _ast(path):
    return ast.parse(Path(path).read_text(encoding="utf-8"))


@pytest.fixture
def quote_io():
    funcs = {
        "safe_str", "norm_key", "parse_number", "to_float", "_norm_header", "_cjk_hdr",
        "hdr_keys", "qty_col_loose", "_map_header_row", "is_terms_line", "table_to_po_lines",
        "read_po_file", "quote_read_file", "office_po_pdf", "find_soffice", "wrap_join",
        "wrap_cell", "_pdf_words_rows", "rfq_auto_header",
    }
    bindings = {
        "_NULL_STR", "PO_FIELD_KEYS", "_CJK_HDR", "_QTY_LOOSE", "TERMS_RE", "HDR_WORDS",
        "PO_TOTAL_RE", "QUOTE_SHEET_LABELS", "TARGET_TYPE_COL", "TARGET_PRICE_COL",
    }
    nodes = [
        node for node in _ast("streamlit_app.py").body
        if (isinstance(node, ast.FunctionDef) and node.name in funcs) or
        (isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) in bindings)
    ]
    env = dict(io=io, re=re, pd=pd, np=np, _NORM_KEY_MEMO={},
               entity_quote_no=lambda entity, stem: (entity, stem))
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "streamlit_app.py", "exec"), env)
    return env


def _file(name, data):
    source = io.BytesIO(data)
    source.name = name
    return source


@pytest.fixture
def docx_path(tmp_path):
    rows = (("Item code", "Item name", "Qty", "Unit price"),
            ("QA-RFQ-901", "Valve", "3", "12500"),
            ("QA-RFQ-902", "Bearing", "2", "7800"))
    table = "".join(
        "<w:tr>" + "".join(f"<w:tc><w:tcPr><w:tcW w:w='1800' w:type='dxa'/></w:tcPr>"
                           f"<w:p><w:r><w:t>{escape(value)}</w:t></w:r></w:p></w:tc>"
                           for value in row) + "</w:tr>"
        for row in rows
    )
    borders = "".join(f"<w:{where} w:val='single' w:sz='4'/>"
                      for where in ("top", "left", "bottom", "right", "insideH", "insideV"))
    path = tmp_path / "RFQ-TEST.docx"
    with ZipFile(path, "w") as doc:
        doc.writestr("[Content_Types].xml",
            "<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'>"
            "<Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/>"
            "<Override PartName='/word/document.xml' "
            "ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'/></Types>")
        doc.writestr("_rels/.rels",
            "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
            "<Relationship Id='rId1' Target='word/document.xml' "
            "Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument'/></Relationships>")
        doc.writestr("word/document.xml",
            "<w:document xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'><w:body>"
            "<w:p><w:r><w:t>Synthetic RFQ</w:t></w:r></w:p>"
            f"<w:tbl><w:tblPr><w:tblW w:w='7200' w:type='dxa'/><w:tblBorders>{borders}</w:tblBorders>"
            "</w:tblPr><w:tblGrid>" + "<w:gridCol w:w='1800'/>" * 4 + "</w:tblGrid>"
            + table + "</w:tbl><w:sectPr/></w:body></w:document>")
    return path


def _projection(frame):
    return list(frame[["code", "name", "qty", "unit_price"]].itertuples(index=False, name=None))


ROWS = [("QA-RFQ-901", "Valve", 3.0, 12500.0), ("QA-RFQ-902", "Bearing", 2.0, 7800.0)]


def test_real_rfq_uploader_advertises_word_and_preserves_existing_types():
    tab = _ast("streamlit_tab_quote.py")
    assign = next(
        n for n in ast.walk(tab)
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and
        getattr(n.targets[0], "id", None) == "rfq" and isinstance(n.value, ast.Call) and
        getattr(n.value.func, "attr", None) == "file_uploader"
    )
    script = ("import streamlit as st\ncf2=st.container()\n_rfq_key='rfq-contract'\n"
              "def _remember_rfq(): pass\n" + ast.unparse(assign))
    app = AppTest.from_string(script).run()
    assert not app.exception
    uploader = app.get("file_uploader")[0].proto
    assert set(uploader.type) == {
        ".xlsx", ".xls", ".csv", ".pdf", ".docx", ".doc",
        ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff",
    }
    assert "Word" in uploader.label
    assert any(isinstance(n, ast.Call) and getattr(n.func, "id", None) == "quote_read_file"
               and getattr(n.args[0], "id", None) == "rfq" for n in ast.walk(tab))


@pytest.mark.parametrize("suffix", ["docx", "doc", "xlsx", "pdf"])
def test_auto_quote_number_uses_file_stem(quote_io, suffix):
    source = _file(f"RFQ-TEST.{suffix}", b"")
    assert quote_io["rfq_auto_header"](source, [], entity="NEXGA")["quote_no"] == ("NEXGA", "TEST")
    assert quote_io["rfq_auto_header"](source, [], quote_no="ENTERED", entity="NEXGA") == {}


def test_docx_reads_exact_two_rows_without_libreoffice(quote_io, docx_path, monkeypatch):
    def unexpected(*_args):
        pytest.fail("A DOCX with recognized tables must not need conversion")
    monkeypatch.setitem(quote_io, "office_po_pdf", unexpected)
    frame, msg = quote_io["quote_read_file"](_file(docx_path.name, docx_path.read_bytes()))
    assert _projection(frame) == ROWS
    assert msg == ""


def test_valid_binary_doc_uses_real_pdf_conversion(quote_io, docx_path, tmp_path):
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        pytest.skip("LibreOffice required for binary DOC fixture conversion")
    # Export through Writer's native format; some LibreOffice versions flatten a
    # directly cross-converted DOCX table into one paragraph in the DOC fixture.
    def convert(input_path, target):
        subprocess.run([exe, "--headless", "--norestore",
                        "-env:UserInstallation=" + (tmp_path / "fixture-lo-profile").as_uri(),
                        "--convert-to", target, "--outdir", str(tmp_path), str(input_path)],
                       check=True, capture_output=True, timeout=45)

    convert(docx_path, "odt")
    convert(docx_path.with_suffix(".odt"), "doc:MS Word 97")
    doc_path = docx_path.with_suffix(".doc")
    assert doc_path.read_bytes().startswith(bytes.fromhex("d0cf11e0a1b11ae1"))
    frame, msg = quote_io["quote_read_file"](_file(doc_path.name, doc_path.read_bytes()))
    assert not frame.empty, msg
    assert _projection(frame) == ROWS
    assert msg == ""


def test_unavailable_doc_converter_fails_without_rows(quote_io, monkeypatch):
    monkeypatch.setitem(quote_io, "find_soffice", lambda: None)
    frame, msg = quote_io["quote_read_file"](_file("RFQ-TEST.doc", b"synthetic"))
    assert frame.empty
    assert "Chưa đọc được Word" in msg
