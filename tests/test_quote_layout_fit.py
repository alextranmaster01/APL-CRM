"""23/12 anh Alex: file báo giá – số báo giá dài đè chữ, thêm cột Tên VAT làm bảng thò ra ngoài lề, dòng hàng cao thừa."""
import ast, io, re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter as L
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = "\n".join(p.read_text(encoding="utf-8") for p in [ROOT / "streamlit_app.py", *sorted(ROOT.glob("streamlit_tab_*.py"))])
g = {"pd": pd, "np": np, "re": re, "io": io, "load_workbook": load_workbook}
exec("import json, math, datetime\nfrom datetime import datetime, timedelta", g)
for node in ast.parse(SRC).body:   # hàm/hằng cấp cao chạy độc lập được
    if isinstance(node, (ast.FunctionDef, ast.Assign)):
        try: exec(compile(ast.Module([node], []), "app", "exec"), g)
        except Exception: pass

LONG = "QUOTE_YUSUNG ELECTRONICS-SPARE PARTS LIST-2026120801-R1"
SHORT = "HS-2026112901"
WRAP = dict(wrap_text=True, vertical="center")


def png(w=165, h=130):
    b = io.BytesIO(); Image.new("RGB", (w, h), "red").save(b, "PNG"); b.seek(0); return b


def form():
    """Form cùng bố cục với form báo giá thật: đầu trang ô gộp F:H, bảng 8 cột A..H, dòng mẫu cao 52.5, con dấu ở cột G."""
    wb = Workbook(); ws = wb.active
    for c, w in zip("ABCDEFGH", (4, 21, 25, 14, 6, 14, 18, 10)): ws.column_dimensions[c].width = w
    for r, h in {1: 28, 2: 32.1, 3: 32.1, 4: 8, 6: 21, 7: 21, 11: 28, 12: 52.5, 13: 23, 14: 23, 15: 30}.items(): ws.row_dimensions[r].height = h
    def put(at, v, size=10.5, bold=False, h="left"):
        ws[at] = v; ws[at].font = Font(name="Segoe UI", sz=size, b=bold); ws[at].alignment = Alignment(horizontal=h, **WRAP)
    put("C1", "MY COMPANY CO., LTD", 14, True); put("F1", "QUOTATION", 25.5, True, "right")
    put("C2", "No. 2, Residential Group No. 6, Le Quang Dao St., Phu Do Ward, Hanoi, Vietnam", 10)
    put("F2", "Quote No.", h="right"); put("G2", "OLD-1", bold=True, h="right")
    put("F3", "Date", h="right"); put("G3", "=TODAY()", bold=True, h="right")
    put("A6", "QUOTE TO", bold=True); put("F6", "QUOTE DETAILS", bold=True); put("A7", "OLD CUSTOMER", 11, True)
    put("F8", "Lead time"); put("G8", "2-4 weeks", bold=True, h="right")
    for c, h in enumerate(["#", "Item name", "Item code", "Specs", "Q'ty", "Unit price", "Amount", "Note"], 1): put(f"{L(c)}11", h, bold=True)
    for c, v in enumerate([1, "Sample", "S-1", "S-1", 1, 100, "=E12*F12"], 1): put(f"{L(c)}12", v, 11)
    put("F13", "Subtotal", h="right"); put("G13", "=SUM(G12:G12)", 11, h="right"); put("F14", "VAT", h="right"); put("G14", "Not included", h="right")
    put("E15", "TOTAL (VND)", 11.5, True, "right"); put("G15", "=G13", 12.5, True, "right")
    put("A17", "TERMS & CONDITIONS", bold=True); put("A18", "Invoice"); put("C18", "VAT not included")
    put("F24", "Authorized signature & company seal", 9, h="center"); put("A26", "Thank you for your business!", h="center")
    for m in ("C1:E1", "F1:H1", "C2:E2", "G2:H2", "G3:H3", "A6:D6", "F6:H6", "A7:D7", "G8:H8", "E15:F15", "A17:D17", "F24:H24", "A26:H26"): ws.merge_cells(m)
    for c in range(1, 9): ws.cell(4, c).border = Border(bottom=Side("medium", color="C00000"))
    ws["G13"].number_format = "#,##0"
    ws.add_image(XLImage(png()), "G18")
    b = io.BytesIO(); wb.save(b); return b.getvalue()


NAMES = [("Cảm biến xy lanh\nSWITCH, REED D-A93", "D-A93", 20, 120000), ("ROTARY ENCODER", "E40H12-3600-3-N-24", 3, 3060000), ("CYLINDER", "CDQ2A25-30DZ", 3, 506000)]


def fill(n=3, number=LONG, full=False, **info):
    lines = [{"name": a, "code": s, "specs": s, "qty": q, "price": p, "vat_name": "Van phun chân không K15L", "unit": "EA"} for a, s, q, p in (NAMES * n)[:n]]
    if full:
        for i, ln in enumerate(lines): ln.update(note="Hàng đặt, giao 2 đợt", nego=ln["price"] * 0.95, image=png(300, 200).getvalue() if i % 3 == 0 else None)
        info = {"nego": True, "remark": True, "vat_out": 8, **info}
    out = g["fill_entity_quote"](form(), "APL", {"quote_no": number, "include_vat_name": True, "leadtime": "2-4WKS", "customer": {"name": "KHÁCH A"}, **info}, lines, add_images=full)
    return load_workbook(io.BytesIO(out)).active


def width(ws, a=1, b=None): return sum(ws.column_dimensions[L(c)].width for c in range(a, (b or last_col(ws)) + 1))
def header(ws): return next(r for r in range(1, 30) if ws.cell(r, 1).value == "#")
def last_col(ws): return max(c.column for c in ws[header(ws)] if c.value)
def column(ws, name): return next(c.column for c in ws[header(ws)] if c.value == name)
def region(ws, r, c): return next((m for m in ws.merged_cells.ranges if m.min_row <= r <= m.max_row and m.min_col <= c <= m.max_col), None)
def beside(ws, label):
    """(ô, vùng gộp) giá trị ngay cạnh nhãn ở đầu form."""
    c = next(c for row in ws.iter_rows(max_row=header(ws) - 1) for c in row if c.value == label)
    m = region(ws, c.row, c.column + 1)
    return (ws.cell(c.row, m.min_col) if m else ws.cell(c.row, c.column + 1)), m


@pytest.mark.parametrize("full", [False, True])
@pytest.mark.parametrize("number", [SHORT, LONG])
def test_quote_number_is_whole_and_beside_its_label(full, number):
    ws = fill(number=number, full=full)
    cell, m = beside(ws, "Quote No.")
    assert cell.value == number and m.max_col == last_col(ws)                      # sát nhãn, kéo tới mép phải của bảng
    assert "OLD-1" not in [c.value for row in ws.iter_rows() for c in row]         # Nego bật: số cũ của form không còn
    size = cell.font.sz
    lines = g["quote_wrap_lines"](number, width(ws, m.min_col, m.max_col) * g["quote_char_px"](ws) - 6, g["quote_text_px"](size, True, "Segoe UI"))
    assert lines <= 3 and ws.row_dimensions[cell.row].height >= lines * size * 1.3 and size >= 9
    assert beside(ws, "Lead time")[0].value == "2-4WKS"


@pytest.mark.parametrize("full", [False, True])
def test_table_and_header_end_at_the_same_edge(full):
    ws = fill(full=full); end = last_col(ws)
    assert ws.print_area.endswith(f"${ws.max_row}") and f"${L(end)}$" in ws.print_area
    title = region(ws, 1, next(c.column for c in ws[1] if c.value == "QUOTATION"))
    assert title.max_col == end
    assert all(ws.cell(4, c).border.bottom.style == "medium" for c in range(1, end + 1))   # đường kẻ đỏ liền suốt
    assert ws.page_setup.fitToWidth == 1 and ws.sheet_properties.pageSetUpPr.fitToPage


def test_extra_column_stays_on_one_portrait_page():
    ws = fill()
    assert ws.page_setup.orientation == "portrait"
    # rộng bằng form (112), chỉ nới khi chữ/số cần, tối đa mức in dọc còn 85%
    assert 111.5 <= width(ws) <= 120.4 and g["print_scale"](width(ws), "portrait") >= 0.85
    assert ws.column_dimensions[L(column(ws, "Note"))].width < 8                   # cột trống chỉ rộng bằng tiêu đề
    assert ws.column_dimensions[L(column(ws, "Tên VAT"))].width > 10


def test_all_columns_on_still_prints_readable():
    ws = fill(full=True)
    assert g["print_scale"](width(ws), ws.page_setup.orientation) >= 0.85


def test_rows_are_as_tall_as_their_text():
    ws = fill(3); r = header(ws) + 1
    assert [ws.row_dimensions[r + 2].height < 45, ws.row_dimensions[r + 1].height < 60] == [True, True]
    one_line = g["fill_entity_quote"](form(), "APL", {"quote_no": "1", "include_vat_name": True}, [{"name": "Nozzle", "qty": 1, "price": 5}])
    assert load_workbook(io.BytesIO(one_line)).active.row_dimensions[12].height <= 26


@pytest.mark.parametrize("full", [False, True])
def test_content_and_totals_do_not_change(full):
    ws = fill(5, full=full); r = header(ws)
    q, p, a = L(column(ws, "Q'ty")), L(column(ws, "Nego price" if full else "Unit price")), L(column(ws, "Amount"))
    for i in range(5):
        name, spec, qty, price = NAMES[i % 3]
        assert ws.cell(r + 1 + i, column(ws, "Item name")).value == name and ws.cell(r + 1 + i, column(ws, "Specs")).value == spec
        assert ws.cell(r + 1 + i, column(ws, "Unit price")).value == price
        assert ws[f"{a}{r + 1 + i}"].value == f"={q}{r + 1 + i}*{p}{r + 1 + i}"
    sub = f"{a}{r + 6}"
    assert ws[sub].value == f"=SUM({a}{r + 1}:{a}{r + 5})"
    assert ws[f"{a}{r + 8}"].value == (f"={sub}+{a}{r + 7}" if full else f"={sub}")
    formulas = [c.coordinate for row in ws.iter_rows(min_row=r + 9) for c in row if isinstance(c.value, str) and c.value.startswith("=")]
    assert formulas == []                                                          # không còn số tiền VAT lạc xuống phần điều khoản / dưới con dấu


@pytest.mark.parametrize("full", [False, True])
@pytest.mark.parametrize("n", [1, 8, 14, 20, 45])
def test_seal_stays_whole(n, full):
    ws = fill(n, full=full)
    seal = ws._images[0].anchor
    first = seal._from.row + 1
    label = next(c.row for row in ws.iter_rows() for c in row if str(c.value).startswith("Authorized signature"))
    assert (seal.ext.cx / 9525, seal.ext.cy / 9525) == pytest.approx((165, 130), abs=1)
    assert not any(min(first, label) <= b.id < max(first, label) for b in ws.row_breaks.brk)


def test_supplier_po_form_is_untouched():
    out = g["fill_supplier_po"](form(), "APL", "PO-1", {"name": "NCC"}, [{"name": "Nozzle", "qty": 1, "price": 5}])
    ws = load_workbook(io.BytesIO(out)).active
    assert [round(ws.column_dimensions[c].width) for c in "ABCDEFGH"] == [4, 21, 25, 14, 6, 14, 18, 10]
    assert ws.row_dimensions[12].height == 52.5 and ws["G2"].value == "PO-1"


def test_hidden_remark_column_shows_only_when_remark_is_on():
    wb = load_workbook(io.BytesIO(form())); wb.active.column_dimensions["H"].hidden = True
    b = io.BytesIO(); wb.save(b)
    for on in (False, True):
        info = {"quote_no": "1", "include_vat_name": True, "nego": True, "remark": on}
        ws = load_workbook(io.BytesIO(g["fill_entity_quote"](b.getvalue(), "APL", info, [{"name": "N", "qty": 1, "price": 5, "note": "x"}]))).active
        hidden = [ws.cell(header(ws), c).value for c in range(1, last_col(ws) + 1) if ws.column_dimensions[L(c)].hidden]
        assert hidden == ([] if on else ["Note"])


@pytest.mark.parametrize("n", range(8, 24))
def test_totals_stay_with_the_seal(n):
    ws = fill(n); r = header(ws)
    subtotal = next(c.row for row in ws.iter_rows(min_row=r) for c in row if c.value == "Subtotal")
    label = next(c.row for row in ws.iter_rows() for c in row if str(c.value).startswith("Authorized signature"))
    assert not any(subtotal <= b.id < label for b in ws.row_breaks.brk)
