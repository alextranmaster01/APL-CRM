# Vẽ sheet .xlsx (đã điền bằng fill_entity_quote) thành HTML giữ bố cục form: độ rộng cột, ô gộp, chữ đậm, viền, nền, logo.
# Dùng cho trang Xem / In báo giá trên web -> tờ in giống hệt file Excel form pháp nhân.
import base64, datetime as dt, io, re
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter, column_index_from_string, range_boundaries

_REF = re.compile(r"(?<![A-Z\[\]!'])\$?([A-Z]{1,3})\$?(\d+)(?![\d(])")

def _evaluator(ws):
    cache = {}
    def val(coord, depth=0):
        if coord in cache: return cache[coord]
        v = ws[coord].value
        if isinstance(v, str) and v.startswith("="):
            v = calc(v[1:], depth + 1)
        cache[coord] = v
        return v
    def num(x):
        if isinstance(x, (int, float)) and not isinstance(x, bool): return x
        try: return float(str(x).replace(",", ""))
        except Exception: return 0
    def calc(f, depth):
        if depth > 30 or "[" in f or "!" in f: return ""          # tham chiếu file/sheet ngoài -> bỏ trống
        f = f.strip()
        if f.upper() == "TODAY()": return dt.date.today()
        def sum_rng(m):
            c1, r1, c2, r2 = range_boundaries(m.group(1).replace("$", ""))
            return repr(sum(num(val(f"{get_column_letter(c)}{r}", depth)) for c in range(c1, c2 + 1) for r in range(r1, r2 + 1)))
        g = re.sub(r"SUM\(([$A-Z0-9:]+)\)", sum_rng, f, flags=re.I)
        if _REF.fullmatch(g.strip()): return val(g.strip().replace("$", ""), depth)
        g = _REF.sub(lambda m: repr(num(val(m.group(1) + m.group(2), depth))), g)
        if not re.fullmatch(r"[\d.eE+\-*/() ]+", g): return ""
        try: return eval(g, {"__builtins__": {}}, {})
        except Exception: return ""
    return val

def _fmt(v, nf):
    if v is None or v == "": return ""
    if isinstance(v, dt.datetime): v = v.date()
    if isinstance(v, dt.date): return v.strftime("%d/%m/%Y")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        dec = 2 if re.search(r"0\.00", nf or "") else (0 if ("#,##0" in (nf or "") or abs(v) >= 1000) else None)
        if dec is None: return f"{v:g}"
        s = f"{v:,.{dec}f}"
        return s
    return str(v)

def _color(c):
    try:
        if c is not None and c.type == "rgb" and isinstance(c.rgb, str) and len(c.rgb) == 8 and c.rgb not in ("00000000",): return "#" + c.rgb[2:]
    except Exception: pass
    return None

def _border(side):
    if not side or not side.style: return None
    w = {"medium": 2, "thick": 3, "double": 3}.get(side.style, 1)
    return f"{w}px {'double' if side.style == 'double' else 'solid'} {_color(side.color) or '#000'}"

def _last_col(ws):
    if ws.print_area:
        try: return range_boundaries(str(ws.print_area).split(",")[0].split("!")[-1].replace("$", ""))[2]
        except Exception: pass
    best = 0
    for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row, 60)):
        cells = [c for c in row if c.value not in (None, "")]
        if len(cells) >= 4: best = max(best, max(c.column for c in cells))
    for m in ws.merged_cells.ranges:
        if m.max_col <= best + 3: best = max(best, m.max_col)
    return best or ws.max_column

def sheet_html(xlsx: bytes) -> str:
    wb = load_workbook(io.BytesIO(xlsx)); ws = wb.worksheets[0]
    val = _evaluator(ws)
    maxc, maxr = _last_col(ws), ws.max_row
    while maxr > 1 and all(ws.cell(maxr, c).value in (None, "") for c in range(1, maxc + 1)): maxr -= 1
    span, skip = {}, set()
    for m in ws.merged_cells.ranges:
        if m.min_col > maxc or m.min_row > maxr: continue
        span[(m.min_row, m.min_col)] = (min(m.max_row, maxr) - m.min_row + 1, min(m.max_col, maxc) - m.min_col + 1)
        for r in range(m.min_row, m.max_row + 1):
            for c in range(m.min_col, m.max_col + 1):
                if (r, c) != (m.min_row, m.min_col): skip.add((r, c))
    imgs = {}
    for im in getattr(ws, "_images", []):
        try:
            anc = im.anchor; a = anc._from; data = im._data()
            if getattr(anc, "ext", None) is not None and anc.ext.width:              # OneCellAnchor: kích thước thật trong ext (EMU)
                iw, ih = anc.ext.width / 9525, anc.ext.height / 9525
            elif getattr(anc, "to", None) is not None:                              # TwoCellAnchor: đo từ ô đầu đến ô cuối
                cw = lambda c: (ws.column_dimensions[get_column_letter(c + 1)].width or 8.43) * 7.2
                rh = lambda r: (ws.row_dimensions[r + 1].height or 15) * 1.333
                iw = sum(cw(c) for c in range(a.col, anc.to.col)) - a.colOff / 9525 + anc.to.colOff / 9525
                ih = sum(rh(r) for r in range(a.row, anc.to.row)) - a.rowOff / 9525 + anc.to.rowOff / 9525
            else: iw, ih = im.width, im.height
            mime = "image/png" if data[:4] == b"\x89PNG" else "image/jpeg"
            imgs.setdefault((a.row + 1, a.col + 1), []).append(
                f'<img src="data:{mime};base64,{base64.b64encode(data).decode()}" style="position:absolute;left:{a.colOff / 9525:.0f}px;top:{a.rowOff / 9525:.0f}px;width:{iw:.0f}px;height:{ih:.0f}px">')
        except Exception: pass
    widths = [((ws.column_dimensions[get_column_letter(c)].width or 8.43) if not ws.column_dimensions[get_column_letter(c)].hidden else 0) * 7.2 for c in range(1, maxc + 1)]
    out = ['<table class="xl" style="border-collapse:collapse;table-layout:fixed;width:%dpx">' % sum(widths), "<colgroup>"]
    out += [f'<col style="width:{w:.0f}px">' for w in widths] + ["</colgroup>"]
    for r in range(1, maxr + 1):
        rd = ws.row_dimensions[r]
        if rd.hidden: continue
        out.append(f'<tr style="height:{(rd.height or 15) * 1.333:.0f}px">')
        for c in range(1, maxc + 1):
            if (r, c) in skip: continue
            cell = ws.cell(r, c); st = []
            f, al, fl, b = cell.font, cell.alignment, cell.fill, cell.border
            if f.b: st.append("font-weight:700")
            if f.i: st.append("font-style:italic")
            if f.u: st.append("text-decoration:underline")
            if f.sz: st.append(f"font-size:{float(f.sz) * 1.333:.0f}px")
            if _color(f.color): st.append(f"color:{_color(f.color)}")
            if fl and fl.fill_type == "solid" and _color(fl.fgColor): st.append(f"background:{_color(fl.fgColor)}")
            v = val(cell.coordinate); txt = _fmt(v, cell.number_format)
            h = al.horizontal or ("right" if isinstance(v, (int, float)) and not isinstance(v, bool) else None)
            if h in ("center", "centerContinuous"): st.append("text-align:center")
            elif h == "right": st.append("text-align:right")
            st.append("vertical-align:" + {"center": "middle", "top": "top"}.get(al.vertical or "", "bottom"))
            st.append("white-space:pre-wrap" if al.wrap_text else "white-space:pre")
            rs, cs = span.get((r, c), (1, 1))
            # viền: ô gộp lấy viền phải/dưới của ô cuối vùng
            br = ws.cell(r, c + cs - 1).border.right if cs > 1 else b.right
            bb = ws.cell(r + rs - 1, c).border.bottom if rs > 1 else b.bottom
            for k, s in (("left", b.left), ("right", br), ("top", b.top), ("bottom", bb)):
                x = _border(s)
                if x: st.append(f"border-{k}:{x}")
            pic = imgs.get((r, c))
            if pic: st.append("position:relative")
            attrs = (f' rowspan="{rs}"' if rs > 1 else "") + (f' colspan="{cs}"' if cs > 1 else "")
            esc = txt.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            out.append(f'<td{attrs} style="{";".join(st)}">{"".join(pic or [])}{esc}</td>')
        out.append("</tr>")
    out.append("</table>")
    return "".join(out)
