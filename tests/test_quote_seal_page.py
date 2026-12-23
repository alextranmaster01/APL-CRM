"""Con dấu + chữ ký trên báo giá (form pháp nhân) luôn nằm trọn 1 trang khi in / xuất PDF."""
import ast, io, re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as XLImage
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = "\n".join(p.read_text(encoding="utf-8") for p in [ROOT / "streamlit_app.py", *sorted(ROOT.glob("streamlit_tab_*.py"))])
g = {"pd": pd, "np": np, "re": re, "io": io, "load_workbook": load_workbook}
exec("import json, math, datetime\nfrom datetime import datetime, timedelta", g)
for node in ast.parse(SRC).body:   # hàm/hằng cấp cao chạy độc lập được
    if isinstance(node, (ast.FunctionDef, ast.Assign)):
        try: exec(compile(ast.Module([node], []), "app", "exec"), g)
        except Exception: pass


def quote(n, seal=True):
    """Form mẫu có con dấu sẵn dưới bảng, điền n dòng hàng."""
    wb = Workbook(); ws = wb.active
    ws["A3"] = "Quotation No.: 1"
    for c, h in enumerate(["No", "Item name", "Specs", "Q'ty", "Unit price", "Amount", "Note"], 1): ws.cell(7, c, h)
    ws.append([1, "S", "x", 1, 1, "=D8*E8"]); ws.append([None, "TOTAL", None, None, None, "=SUM(F8:F8)"])
    for i in range(6): ws.append([None, f"Term {i + 1}"])
    ws["E18"] = "Authorized Signature & Company Seal"
    for col, width in zip("ABCDEFG", (6, 34, 22, 8, 15, 16, 18)): ws.column_dimensions[col].width = width
    if seal:
        png = io.BytesIO(); Image.new("RGB", (170, 170), "red").save(png, "PNG"); png.seek(0)
        ws.add_image(XLImage(png), "E12")
    data = io.BytesIO(); wb.save(data)
    lines = [{"name": f"Nozzle {i}", "specs": "SUS304", "qty": 1, "price": 1000} for i in range(n)]
    return load_workbook(io.BytesIO(g["fill_entity_quote"](data.getvalue(), "APL", {"quote_no": "Q"}, lines))).active


def pages(ws):
    """[(dòng đầu, dòng cuối)] theo các chỗ ngắt trang."""
    cuts = [b.id for b in ws.row_breaks.brk]
    return list(zip([1] + [c + 1 for c in cuts], cuts + [ws.max_row]))


@pytest.mark.parametrize("n", [1, 5, 15])
def test_short_quote_prints_as_before(n):
    ws = quote(n)
    assert not ws.row_breaks.brk
    assert ws.page_setup.fitToWidth == 1 and ws.sheet_properties.pageSetUpPr.fitToPage


@pytest.mark.parametrize("n", [*range(28, 40), 73, 74, 112, 113, 200])
def test_seal_and_signature_stay_on_one_page(n):
    ws = quote(n)
    first = ws._images[0].anchor._from.row + 1
    label = next(c.row for row in ws.iter_rows() for c in row if str(c.value).startswith("Authorized Signature"))
    parts = pages(ws)
    page = next(p for p in parts if p[0] <= first <= p[1])
    assert page[0] <= label <= page[1]
    scale = g["print_scale"](sum(ws.column_dimensions[c].width for c in "ABCDEFG"), "portrait")
    limit = (11.69 - 1) * 72 / scale
    for a, b in parts:   # mỗi trang tự ngắt đều vừa khổ giấy -> máy in không tự cắt thêm
        assert sum(ws.row_dimensions[r].height or 15 for r in range(a, b + 1)) <= limit


def test_form_without_seal_is_untouched():
    assert not quote(40, seal=False).row_breaks.brk
