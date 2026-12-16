"""Quotation lead-time printing must not change delivery calculations."""
import io

import pytest
from openpyxl import Workbook, load_workbook

from test_vat_nego import g


@pytest.mark.parametrize(
    "entity, label, sample, column, input_value, expected",
    [
        ("NEXGA", "", "", "Lead Time\n (Days)", "4-6WKS", "30-45"),
        ("CSG", "Lead time( Days)", "25-35 Days", "", "4-6WKS", "30-45"),
        ("APL", "Lead time", "2-4 weeks", "", "4-6WKS", "4-6WKS"),
        ("APL", "Lead time", "2-4WKS", "", "5-7WKS", "5-7WKS"),
        ("CSG", "Lead time", "10-15Days", "", "4-6WKS", "30-45"),
        ("OLP", "Thời hạn giao hàng: 4-6 tuần", "", "", "4-6WKS", "Thời hạn giao hàng: 4-6WKS"),
        ("APL", "", "", "Lead time (Weeks)", "4–6 weeks", "4–6 weeks"),
        ("NEXGA", "", "", "Lead Time (Days)", "12-18 days", "12-18"),
        ("NEXGA", "", "", "Lead Time (Days)", "3 weeks", 25),
        ("NEXGA", "", "", "Lead Time (Days)", "Ex-stock", "Ex-stock"),
        ("NEXGA", "", "", "Lead Time (Days)", "4-6 ngày", "4-6"),
        ("NEXGA", "", "", "Lead Time (Days)", "5", 5),
        ("NEXGA", "", "", "Lead Time (Days)", "=1+1", "=1+1"),
    ],
)
def test_quote_template_units(entity, label, sample, column, input_value, expected):
    wb = Workbook()
    ws = wb.active
    if column:
        ws.append(["No", "Item name", "Qty", "Unit price", "Amount", column])
        ws.append([1, "Sample", 1, 100, "=C2*D2", 28])
        ws.append([None, "TOTAL"])
        cell = "F2"
    else:
        ws.append([label, None, sample])
        ws.merge_cells("A1:B1")
        ws.append(["No", "Item name", "Qty", "Unit price", "Amount"])
        ws.append([1, "Sample", 1, 100, "=C3*D3"])
        ws.append([None, "TOTAL"])
        cell = "A1" if entity == "OLP" else "C1"
    data = io.BytesIO()
    wb.save(data)
    result = g["fill_entity_quote"](
        data.getvalue(), entity, {"quote_no": "QA-LT", "leadtime": input_value, "quote_leadtime_format": True},
        [{"name": "QA", "qty": 2, "price": 100, "leadtime": input_value}],
    )
    value = load_workbook(io.BytesIO(result)).active[cell]
    assert value.value == expected
    if isinstance(expected, str):
        assert value.data_type == "s"


def test_tracking_keeps_calendar_day_upper_bound():
    assert g["leadtime_days"]("4-6WKS") == 42

def test_supplier_po_keeps_legacy_delivery_values():
    wb = Workbook()
    ws = wb.active
    ws.append(["No", "Item name", "Qty", "Unit price", "Amount", "Lead Time (Days)"])
    ws.append([1, "Sample", 1, 100, "=C2*D2", 28])
    ws.append([None, "TOTAL"])
    data = io.BytesIO()
    wb.save(data)
    result = g["fill_supplier_po"](data.getvalue(), "NEXGA", "QA-PO", {},
                                    [{"name": "QA", "qty": 2, "price": 100, "leadtime": "4-6WKS"}])
    assert load_workbook(io.BytesIO(result)).active["F2"].value == 42


def test_customer_export_enables_leadtime_format():
    import ast
    from pathlib import Path

    tree = ast.parse(Path("streamlit_tab_quote.py").read_text(encoding="utf-8"))
    build = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "build_quote_workbook")
    info = next(n.value for n in ast.walk(build) if isinstance(n, ast.Assign) and
                any(isinstance(t, ast.Name) and t.id == "info" for t in n.targets))
    opts = {key.value: value for key, value in zip(info.keys, info.values) if isinstance(key, ast.Constant)}
    assert ast.literal_eval(opts["quote_leadtime_format"]) is True
