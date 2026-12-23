"""Alex 23/12: báo giá có số tiền VAT thì bỏ 'VAT not included' của form; không có VAT thì giữ nguyên."""
import io

import pytest
from openpyxl import Workbook, load_workbook

from test_quote_layout_fit import g


def quote(terms, vat=8, total=("Subtotal", "VAT", "TOTAL")):
    """terms: các dòng (cột A, cột C) nằm liền nhau dưới phần tổng."""
    wb = Workbook(); ws = wb.active
    for c, h in enumerate(["#", "Item name", "Item code", "Specs", "Q'ty", "Unit price", "Amount"], 1): ws.cell(3, c).value = h
    for c, v in enumerate([1, "Sample", "S-1", "S-1", 1, 100, "=E4*F4"], 1): ws.cell(4, c).value = v
    for i, t in enumerate(total): ws.cell(5 + i, 6).value = t; ws.cell(5 + i, 7).value = "=G4"
    for i, (a, c) in enumerate(terms): ws.cell(11 + i, 1).value = a; ws.cell(11 + i, 3).value = c
    ws["A10"] = "TERMS & CONDITIONS"; ws["F12"] = "Signed by"
    b = io.BytesIO(); wb.save(b)
    line = {"name": "Van VAT not included", "code": "V-1", "specs": "", "qty": 2, "price": 100, "unit": "EA"}
    out = load_workbook(io.BytesIO(g["fill_entity_quote"](b.getvalue(), "APL", {"quote_no": "Q-1", "vat_out": vat, "customer": {"name": "KHÁCH A"}}, [line]))).active
    top = next(r for r in range(1, 40) if out.cell(r, 1).value == "TERMS & CONDITIONS")
    assert any(c.value == "Signed by" for row in out.iter_rows() for c in row) and out.cell(4, 2).value == "Van VAT not included"
    return [(out.cell(r, 1).value, out.cell(r, 3).value) for r in range(top + 1, top + 1 + len(terms))]


APL = [("Payment", "30 days"), ("Delivery", "DAP"), ("Invoice", "VAT not included"), ("Warranty", "12 months")]
CSG = [("1. VAT is not excluded ", None), ("2. Terms of payment : 30 days", None), ("3. Shipping mode: DAP", None), ("4. Warranty:", None)]


def test_the_term_goes_when_the_vat_amount_is_shown():
    assert quote(APL) == [("Payment", "30 days"), ("Delivery", "DAP"), ("Warranty", "12 months"), (None, None)]
    assert quote(CSG) == [("1. Terms of payment : 30 days", None), ("2. Shipping mode: DAP", None), ("3. Warranty:", None), (None, None)]
    assert quote(APL, total=("TOTAL",))[2] == ("Warranty", "12 months"), "form không có dòng VAT: hai dòng được thêm"


def test_the_term_stays_without_vat():
    assert quote(APL, vat=0) == APL
    assert quote(CSG, vat=0)[0][0].strip() == "1. VAT excluded"


@pytest.mark.parametrize("text,left", [
    ("DAP Hà Nội, VAT not included", "DAP Hà Nội"), ("1. Prices exclude VAT; DAP", "1. DAP"), ("Đơn giá chưa bao gồm thuế GTGT (VAT) / VAT excluded", None), ("Chưa bao gồm VAT 8%", None),
    ("VAT invoice within 3 days", "VAT invoice within 3 days"), ("Hoá đơn VAT gửi 01/02", "Hoá đơn VAT gửi 01/02"), ("VAT included", "VAT included"), ("Giá trên đã bao gồm VAT", "Giá trên đã bao gồm VAT")])
def test_only_that_meaning_is_removed(text, left):
    assert quote([(text, None), (None, None)])[0][0] == left
