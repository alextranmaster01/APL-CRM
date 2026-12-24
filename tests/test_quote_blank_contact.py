"""Alex 23/12: khách thiếu địa chỉ / người liên hệ thì để trống, không in địa chỉ và người liên hệ mẫu còn trong form."""
import io

from openpyxl import Workbook, load_workbook

from test_quote_layout_fit import SRC, g


def made(**customer):
    wb = Workbook(); ws = wb.active
    for r, a, b in [(1, "Company Name:", "OLD CO"), (2, "Address :", "Old street 1"), (3, None, "Phố cũ 1"), (4, "Contact Person:", "Anh Trung"), (5, "Phone :", "0909")]:
        ws.cell(r, 1).value = a; ws.cell(r, 2).value = b
    for r, v in enumerate(["QUOTE TO", "OLD CO", "Attn: Mr.Old", "Old street 2"], 6): ws.cell(r, 4).value = v
    for c, h in enumerate(["No", "Item name", "Q'ty", "Unit price", "Amount"], 1): ws.cell(11, c).value = h
    ws["B12"] = "Sample"; ws["A13"] = "TOTAL"
    b = io.BytesIO(); wb.save(b)
    out = g["fill_entity_quote"](b.getvalue(), "CSG", {"quote_no": "Q-1", "customer": {"short": "NEW", "name": "NEW CO", **customer}}, [{"name": "Van", "qty": 1, "price": 5}])
    return load_workbook(io.BytesIO(out)).active


def test_missing_details_stay_blank():
    ws = made()
    assert [ws.cell(r, 2).value for r in range(1, 6)] == ["NEW CO", None, None, None, None]
    assert [ws.cell(r, 1).value for r in range(1, 6)] == ["Company Name:", "Address :", None, "Contact Person:", "Phone :"], "nhãn giữ nguyên"
    assert [ws.cell(r, 4).value for r in range(7, 10)] == ["NEW CO", None, None]


def test_known_details_are_printed():
    ws = made(address="New street", address2="Phố mới", contact="Ms New", phone="0912 345")
    assert [ws.cell(r, 2).value for r in range(1, 6)] == ["NEW CO", "New street", "Phố mới", "Ms New", "0912 345"]


def test_a_label_on_the_right_is_not_wiped():
    wb = Workbook(); ws = wb.active
    ws["A1"], ws["B1"], ws["C1"] = "Address", "Date", "01/01/2020"
    for c, h in enumerate(["No", "Item name", "Q'ty", "Unit price", "Amount"], 1): ws.cell(3, c).value = h
    ws["B4"] = "Sample"; ws["A5"] = "TOTAL"
    b = io.BytesIO(); wb.save(b)
    out = load_workbook(io.BytesIO(g["fill_entity_quote"](b.getvalue(), "CSG", {"quote_no": "Q", "customer": {"name": "N"}}, [{"name": "Van", "qty": 1, "price": 5}]))).active
    assert out["B1"].value == "Date" and out["C1"].value != "01/01/2020"


def test_the_page_tells_what_the_customer_lacks():
    assert "chưa có {', '.join(_lack)} trong Master data" in SRC
