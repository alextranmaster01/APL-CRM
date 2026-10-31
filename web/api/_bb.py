import re, io, math
from datetime import datetime, date, timedelta
from openpyxl import load_workbook
class np:  # không cần numpy trên Vercel
    integer = floating = ()

BBGH_COLS = ["Mã hàng", "Tên hàng", "Quy cách", "ĐVT", "SL", "Ghi chú"]

def build_bbgh_wb(info, lines):
    """Form biên bản giao hàng A4 dọc. info: no, date, entity, seller, seller_addr, customer, cust_addr, receiver, phone, place, po, note."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    wb = Workbook(); ws = wb.active; ws.title = "BBGH"
    thin = Side(style="thin", color="888888"); box = Border(top=thin, bottom=thin, left=thin, right=thin)
    wrap = Alignment(vertical="center", wrap_text=True); mid = Alignment(horizontal="center", vertical="center", wrap_text=True)
    def line(r, text, bold=False, size=11, center=False):
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=7)
        c = ws.cell(r, 1, text); c.font = Font(bold=bold, size=size); c.alignment = mid if center else wrap
    line(1, "CỘNG HOÀ XÃ HỘI CHỦ NGHĨA VIỆT NAM", True, 12, True)
    line(2, "Độc lập – Tự do – Hạnh phúc", True, 11, True)
    line(4, "BIÊN BẢN GIAO HÀNG", True, 16, True)
    line(5, f"Số: {info['no']}    Ngày: {info['date']:%d/%m/%Y}" + (f"    Theo PO: {info['po']}" if info.get("po") else ""), False, 11, True)
    r = 7
    for title, rows in (("BÊN GIAO (BÊN A)", [("Công ty", info.get("seller") or info.get("entity")), ("Địa chỉ", info.get("seller_addr"))]),
                        ("BÊN NHẬN (BÊN B)", [("Công ty", info.get("customer")), ("Địa chỉ", info.get("cust_addr")),
                                              ("Người nhận", info.get("receiver")), ("Điện thoại", info.get("phone")), ("Địa điểm giao", info.get("place"))])):
        line(r, title, True); r += 1
        for k, v in rows:
            ws.cell(r, 1, k).font = Font(bold=True)
            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
            ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=7)
            ws.cell(r, 3, safe_str(v)).alignment = wrap; r += 1
        r += 1
    line(r, "Hai bên cùng xác nhận Bên A đã giao, Bên B đã nhận đủ số hàng dưới đây, đúng chủng loại, số lượng và tình trạng tốt:"); r += 1
    hdr = ["STT"] + BBGH_COLS
    for j, h in enumerate(hdr, start=1):
        c = ws.cell(r, j, h); c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="EEEEEE"); c.border = box; c.alignment = mid
    for i, ln in enumerate(lines, start=1):
        r += 1
        vals = [i] + [ln.get(k) if k == "SL" else safe_str(ln.get(k)) for k in BBGH_COLS]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(r, j, v); c.border = box; c.alignment = mid if j in (1, 5, 6) else wrap
            if j == 6: c.number_format = "#,##0.##"
    r += 1
    c = ws.cell(r, 5, "Tổng SL"); c.font = Font(bold=True); c.border = box
    c = ws.cell(r, 6, sum(to_float(ln.get("SL")) for ln in lines)); c.font = Font(bold=True); c.border = box; c.number_format = "#,##0.##"
    if safe_str(info.get("note")): r += 2; line(r, f"Ghi chú: {info['note']}")
    r += 2
    line(r, "Biên bản lập thành 02 bản, mỗi bên giữ 01 bản, có giá trị như nhau."); r += 2
    for col, t in ((1, "ĐẠI DIỆN BÊN GIAO"), (5, "ĐẠI DIỆN BÊN NHẬN")):
        ws.merge_cells(start_row=r, start_column=col, end_row=r, end_column=col + 2)
        c = ws.cell(r, col, t); c.font = Font(bold=True); c.alignment = mid
        ws.merge_cells(start_row=r + 1, start_column=col, end_row=r + 1, end_column=col + 2)
        c = ws.cell(r + 1, col, "(Ký, ghi rõ họ tên)"); c.font = Font(italic=True, size=9); c.alignment = mid
    for col, w in zip("ABCDEFG", [6, 16, 34, 22, 8, 9, 18]): ws.column_dimensions[col].width = w
    ws.page_setup.paperSize = ws.PAPERSIZE_A4; ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0; ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True
    out = io.BytesIO(); wb.save(out); return out.getvalue()

_NULL_STR = frozenset(("nan", "none", "null", "nat", ""))

def safe_str(val):
    if val is None: return ""
    s = (val if val.__class__ is str else str(val)).strip()
    if len(s) <= 4 and s.lower() in _NULL_STR: return ""
    return s

def parse_number(val, default=0.0):
    """Đọc số theo cách người Việt gõ: '500.000' = 500 nghìn, '1.234.567,5', '12,5' = 12.5, '1,000' = 1000,
    '500k', '1,5tr', '2 tỷ', '10 pcs', '¥1,200', '(5,000)' = -5000. Số thật (int/float) giữ nguyên."""
    if val is None: return default
    if isinstance(val, bool): return float(val)
    if isinstance(val, (int, float, np.integer, np.floating)):
        f = float(val); return default if (f != f or f in (float("inf"), float("-inf"))) else f
    s = str(val).strip().lower()
    if not s or s in ("nan", "none", "null", "-", "n/a"): return default
    m = re.search(r"([-(]?)\s*(\d[\d.,\s]*\d|\d)\s*(k|nghìn|ngàn|tr|triệu|trieu|tỷ|ty)?(?![a-zà-ỹ])", s)
    if not m: return default
    neg = m.group(1) in ("-", "("); ns = re.sub(r"\s", "", m.group(2)); suf = m.group(3) or ""
    if "." in ns and "," in ns:          # dấu xuất hiện sau cùng là dấu thập phân
        dec = "." if ns.rfind(".") > ns.rfind(",") else ","
        ns = ns.replace("," if dec == "." else ".", "").replace(",", ".")
    elif "," in ns:
        ns = ns.replace(",", "") if re.fullmatch(r"[1-9]\d{0,2}(,\d{3})+", ns) else ns.replace(",", ".")
    elif "." in ns:
        if re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+", ns): ns = ns.replace(".", "")   # 500.000 / 1.234.567
    try: f = float(ns)
    except ValueError:
        try: f = float(ns.replace(".", "", ns.count(".") - 1))
        except ValueError: return default
    f *= {"k": 1e3, "nghìn": 1e3, "ngàn": 1e3, "tr": 1e6, "triệu": 1e6, "trieu": 1e6, "tỷ": 1e9, "ty": 1e9}.get(suf, 1)
    return -f if neg else f

def to_float(val):
    return parse_number(val, 0.0)

