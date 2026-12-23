"""23/12: pháp nhân của PO khách – tự nhận theo báo giá, file PO, tên khách; mâu thuẫn hoặc không rõ thì để trống cho người dùng chọn."""
import io
import zipfile

import pandas as pd
import pytest

import erp_po_entity as PE
from erp_document_dossier import order_entity, resolve_document_entity, supplier_document_orders

ALL = ["APL", "CSG", "OLP", "NEXGA"]


@pytest.mark.parametrize("text,want", [
    ("Vendor: APOLLO HITECH VIETNAM CO., LTD", ["APL"]),
    ("Bên bán: Công ty TNHH Công nghệ cao Apollo Việt Nam", ["APL"]),
    ("To: CREATIVE SOLUTION GLOBAL CO.,LTD", ["CSG"]),
    ("CÔNG TY TNHH PHÁT TRIỂN KỸ THUẬT OLYMPUS", ["OLP"]),
    ("Supplier name: Nexga Co.,ltd", ["NEXGA"]),
    ("Dự án Apollo · Olympus lens BX53 · PO HP-APOLLO-2611-59", []),   # tên dự án / hãng, không phải công ty mình
    ("", []),
])
def test_company_name_in_po_file(text, want):
    assert PE.from_text(text, ALL) == want


def test_customer_name_is_not_our_entity():
    assert PE.from_text("Buyer: NEXGA CO., LTD · Vendor: Apollo Hitech Vietnam", ALL, "NEXGA") == ["APL"]
    assert PE.from_customer("NEXGA-AJAX", ALL) == ["NEXGA"] and PE.from_customer("NEXGA", ALL) == [] and PE.from_customer("APLUS", ALL) == []


def test_conflict_or_unknown_is_left_to_the_user():
    assert PE.decide(["APL"], None, []) == ("APL", [])
    assert PE.decide(["APL"], ["APL"]) == ("APL", [])
    assert PE.decide(["APL"], ["CSG"]) == ("", ["APL", "CSG"])
    assert PE.decide([], None) == ("", [])
    assert PE.from_quotes(["NEXGA-BG261101-01", "QUOTE_AJAX", "", None], ALL) == ["NEXGA"]


def test_file_text_reads_excel_and_split_word_runs():
    b = io.BytesIO(); pd.DataFrame([["Vendor", "APOLLO HITECH VIETNAM"]]).to_excel(b, index=False, header=False)
    assert PE.from_text(PE.file_text("PO.XLSX", b.getvalue()), ALL) == ["APL"]
    d = io.BytesIO()
    with zipfile.ZipFile(d, "w") as z: z.writestr("word/document.xml", "<w:p><w:t>CREATIVE SOL</w:t><w:t>UTION GLOBAL</w:t></w:p>")
    assert PE.from_text(PE.file_text("po.docx", d.getvalue()), ALL) == ["CSG"]
    assert PE.file_text("po.pdf", b"hong") == ""


def test_saved_entity_wins_then_quote_prefix():
    assert order_entity({"entity": "CSG", "quote_ref": "APL-1"}, ALL) == "CSG"
    assert order_entity({"entity": None, "quote_ref": "APL-1"}, ALL) == "APL"
    assert order_entity({"entity": "XYZ", "quote_ref": "BG-1"}, ALL) == ""
    orders = [{"po_number": "P1", "customer": "K", "quote_ref": "", "entity": "OLP"}]
    assert resolve_document_entity(["P1"], "K", "", orders, ALL) == "OLP"
    assert resolve_document_entity(["P1"], "K", "APL", orders, ALL) == ""
    ncc = supplier_document_orders([{"po_number": "N1", "customer_po": "P1", "customer": "K"}], orders)
    assert resolve_document_entity(["N1"], "K", "", ncc, ALL) == "OLP"
