"""Customer quotation preserves the separately entered VAT item name."""
import ast
import io
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
from openpyxl import Workbook, load_workbook
from test_vat_nego import g
from crm_quote_business_date import put_quote_business_date

SRC = Path("streamlit_tab_quote.py").read_text()
EXAMPLE = [
    {"No": 1, "Item code": "QA-1", "Item name": "Air valve", "Specs": "A", "Tên VAT": "Van khí nén",
     "Q'ty": 2, "Unit price(VND)": 100, "Nego price(VND)": 90, "Total price(VND)": 180, "Leadtime": "5 days"},
    {"No": 2, "Item code": "QA-2", "Item name": "Repair", "Tên VAT": "=1+1",
     "Q'ty": 1, "Unit price(VND)": 50, "Total price(VND)": 50},
    {"No": 3, "Item code": "QA-3", "Item name": "Bracket",
     "Q'ty": 1, "Unit price(VND)": 10, "Total price(VND)": 10},
]


def template(kind):
    wb = Workbook()
    ws = wb.active
    row = 10 if kind == "aaa" else 4
    ws["A1"] = "Quotation"
    ws.append([]) if kind == "aaa" else None
    hdr = ["No", "Leadtime", "Item code", "Item name", "Specs", "Q'ty", "Unit price", "Amount"]
    if kind == "entity-existing":
        hdr += ["Tên xuất VAT"]
    for col, name in enumerate(hdr, 1):
        ws.cell(row, col, name)
    ws.cell(row + 1, 4, "SAMPLE")
    ws.cell(row + 2, 5, "TOTAL")
    ws.cell(row + 2, 8, "=SUM(H11:H11)")
    ws.merge_cells(start_row=row + 4, start_column=1, end_row=row + 4, end_column=len(hdr))
    ws.cell(row + 4, 1, "Điều khoản")
    if kind == "aaa":
        ws.print_area = "A1:H20"
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def build(kind, vat=8):
    data = template(kind) if kind != "plain" else None
    ns = dict(g, Workbook=Workbook, Font=__import__("openpyxl.styles", fromlist=["Font"]).Font,
              entity="APL" if kind.startswith("entity") else "", cust_name="QA ONLY",
              cust_db=g["pd"].DataFrame(), CURRENT_USER={}, target_columns=(),
              is_service=False, put_quote_business_date=put_quote_business_date, params={"nego": True, "remark": True}, warranty="12 tháng",
              _img_on=False, vat_out=vat, q_imgs=lambda _: {},
              st=SimpleNamespace(session_state={}, warning=lambda _: None),
              local_parse_money=lambda value: g["to_float"](value),
              load_data=lambda _: g["pd"].DataFrame(
                  [{"template_name": "QUOTE-APL" if kind.startswith("entity") else "AAA-QUOTATION",
                    "file_id": "QA"}] if data else []),
              download_from_drive=lambda _: io.BytesIO(data))
    for name in ("customer_item_rows", "build_quote_workbook"):
        node = next(n for n in ast.walk(ast.parse(SRC)) if isinstance(n, ast.FunctionDef) and n.name == name)
        exec(compile(ast.Module([node], []), "quote-tab", "exec"), ns)
    wb, _ = ns["build_quote_workbook"](g["pd"].DataFrame(EXAMPLE), "QA-1", date(2026, 8, 20))
    b = io.BytesIO()
    wb.save(b)
    return load_workbook(io.BytesIO(b.getvalue())).active


@pytest.mark.parametrize("kind", ["plain", "aaa", "entity", "entity-existing"])
@pytest.mark.parametrize("vat", [0, 8])
def test_export_has_separate_vat_item_name_without_changing_prices_or_tax(kind, vat):
    ws = build(kind, vat)
    header_row = {"plain": 7, "aaa": 10, "entity": 4, "entity-existing": 4}[kind]
    hdr = [c.value for c in ws[header_row]]
    assert hdr.count("Tên VAT") == 1
    pos = hdr.index("Tên VAT") + 1
    assert ws.cell(header_row + 1, pos).value == "Van khí nén"
    assert ws.cell(header_row + 2, pos).value == "=1+1"
    assert ws.cell(header_row + 2, pos).data_type == "s"
    assert ws.cell(header_row + 3, pos).value is None
    item = hdr.index("Item name") + 1
    assert ws.cell(header_row + 1, item).value == "Air valve"
    assert ws.cell(header_row + 2, item).value == "Repair"
    if kind.startswith("entity"):
        assert ws["I5"].value == "=F5*H5"
        assert ws["I8"].value == "=SUM(I5:I7)"
    else:
        amount = hdr.index("Amount (VND)" if kind == "plain" else "Amount") + 1
        assert [ws.cell(r, amount).value for r in range(header_row + 1, header_row + 5)] == [180, 50, 10, 240]
        if vat:
            assert [ws.cell(r, amount).value for r in (header_row + 5, header_row + 6)] == [19, 259]
    if kind != "plain":
        assert any("Điều khoản" == c.value for r in ws.rows for c in r)
        assert next(iter(ws._print_area.ranges)).max_col >= pos


def test_default_quote_print_labels_and_values_use_separate_wide_cells():
    ws = build("plain")
    merges = {str(r) for r in ws.merged_cells.ranges}
    for index, label in enumerate(("Khách hàng:", "Số báo giá:", "Ngày:", "Loại:"), start=2):
        assert ws.cell(index, 1).value == label
        assert f"A{index}:B{index}" in merges
        assert ws.cell(index, 3).value
        assert f"C{index}:{ws.cell(7, ws.max_column).column_letter}{index}" in merges
    assert ws["C3"].value == "QA-1"
    assert ws["C3"].data_type == "s"
    assert ws.page_setup.paperSize == int(ws.PAPERSIZE_A4)
    assert (ws.page_setup.fitToWidth, ws.page_setup.fitToHeight) == (1, 0)
    assert ws.print_title_rows == "$7:$7"


@pytest.mark.parametrize("preexisting", [False, True])
def test_entity_vat_name_precedes_uom_without_shifting_values(preexisting):
    wb = Workbook()
    ws = wb.active
    ws.append(["No", "Item name", "UOM", "Qty", "Unit price", "VAT %", "Amount", "Remark"])
    if preexisting:
        ws["I1"] = "Tên xuất VAT"
    ws.column_dimensions.group("H", "I", hidden=True)
    ws.append([1, "Sample", "EA", 1, 100, 0])
    ws.append([None, "TOTAL"])
    stream = io.BytesIO()
    wb.save(stream)
    out = g["fill_entity_quote"](
        stream.getvalue(), "NEXGA", {"quote_no": "QA-UOM", "include_vat_name": True, "vat_out": 8},
        [{"name": "Dầu tra xích", "unit": "PCS", "qty": 2, "price": 3500, "vat_name": "=VAT-01"}],
    )
    ws = load_workbook(io.BytesIO(out)).active
    headers = [c.value for c in ws[1]]
    assert headers.count("Tên VAT") == 1
    assert headers[headers.index("UOM") - 1] == "Tên VAT"
    pos = headers.index("Tên VAT") + 1
    assert (ws.cell(2, pos).value, ws.cell(2, pos).data_type) == ("=VAT-01", "s")
    assert ws.cell(2, pos + 1).value == "PCS"
    assert ws.cell(2, headers.index("VAT %") + 1).value == 8
    assert ws.cell(2, headers.index("Amount") + 1).value == "=E2*F2"
    assert not ws.column_dimensions["H"].hidden
    assert ws.column_dimensions["I"].hidden
    assert (ws.column_dimensions["I"].min, ws.column_dimensions["I"].max) == (9, 10)


def test_quote_review_fields_put_vat_name_before_unit():
    source = ast.parse(SRC)
    assignment = next(n for n in ast.walk(source) if isinstance(n, ast.Assign) and
                      any(isinstance(t, ast.Name) and t.id == "CUSTOMER_COLS" for t in n.targets))
    ns = dict(g, params={})
    exec(compile(ast.Module([assignment], []), "quote-review-cols", "exec"), ns)
    fields = ns["CUSTOMER_COLS"]
    assert fields[fields.index("Tên VAT") + 1] == "ĐVT"


@pytest.mark.parametrize(("format_code", "stored"), [("0%", 0.08), ("0.0%", 0.08), ('0"%"', 8), ("General", 8)])
def test_entity_vat_percent_respects_template_number_format(format_code, stored):
    wb = Workbook()
    ws = wb.active
    ws.append(["No", "Item name", "UOM", "Qty", "Unit price", "VAT %", "Amount"])
    ws.append([1, "Sample", "EA", 1, 100, 0])
    ws["F2"].number_format = format_code
    ws.append([None, "TOTAL"])
    out = io.BytesIO()
    wb.save(out)
    result = g["fill_entity_quote"](
        out.getvalue(), "NEXGA", {"quote_no": "QA-RATE", "include_vat_name": True, "vat_out": 8},
        [{"name": "Dầu tra xích", "qty": 2, "price": 3500, "vat_name": "Tên hóa đơn"}],
    )
    ws = load_workbook(io.BytesIO(result)).active
    assert ws["G2"].value == pytest.approx(stored)
    assert ws["G2"].number_format == format_code
    assert ws["H4"].value == "=H3*0.08"
    assert ws["H5"].value == "=H3+H4"
