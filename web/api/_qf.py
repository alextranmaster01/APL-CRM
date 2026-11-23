# TỰ SINH từ streamlit_app.py (fill_supplier_po + phụ thuộc): python web/api/_extract.py streamlit_app.py fill_supplier_po > web/api/_qf.py – KHÔNG sửa tay.
import re, io, math
from datetime import datetime, date, timedelta
from openpyxl import load_workbook
class np:  # không cần numpy trên Vercel
    integer = floating = ()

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

def leadtime_days(val):
    """'30 days'->30, '2-3 weeks'->21, '4 tuần'->28, '1 month'/'1 tháng'->30, '7~15 days'->15, 'Ex-stock'->0.
    Khoảng thời gian lấy mốc XA NHẤT để không hứa giao sớm hơn thực tế."""
    s = safe_str(val).lower()
    if not s or any(w in s for w in ("ex-stock", "exstock", "sẵn", "san hang", "in stock", "có sẵn")): return 0
    nums = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", s)]
    if not nums: return 0
    n = max(nums)
    if re.search(r"week|wk|tuần|tuan", s): n *= 7
    elif re.search(r"month|tháng|thang", s): n *= 30
    return int(round(n))

_NORM_KEY_MEMO = {}

def norm_key(val):
    """Khóa so khớp: bỏ dấu tiếng Việt, chữ thường, chỉ giữ a-z0-9 ('Dây quay-01' == 'day quay 01')."""
    raw = safe_str(val); out = _NORM_KEY_MEMO.get(raw)
    if out is None:
        import unicodedata
        s = raw.lower().replace("đ", "d")
        s = "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")
        out = re.sub(r"[^a-z0-9]", "", s)
        if len(_NORM_KEY_MEMO) < 200_000: _NORM_KEY_MEMO[raw] = out
    return out

ENTITY_SHEET = {"NEXGA": ["indirect", "indrect"]}

QF_COLS = {          # cột bảng hàng trong form báo giá (đã chuẩn hóa tên, cả bản bỏ phần trong ngoặc)
    "no": ["no", "stt", "item", "itemno", "so"],
    "code": ["itemcode", "code", "mahang"],
    "name": ["itemname", "name", "tenhang", "itemdescriptiondetailedspecifications", "description", "namedescription", "tenhanghoa"],
    "specs": ["specs", "specspartnumber", "partnumber", "quycach", "specification"],
    "qty": ["qty", "quantity", "soluong", "sl", "estqty"],
    "unit": ["unit", "uom", "donvi", "dvt", "donvitinh"],
    "price": ["unitprice", "dongia", "price"],
    "amount": ["amount", "thanhtien", "totalprice", "total"],
    "note": ["note", "remark", "remarks", "ghichu"],
    "image": ["hinhanh", "image", "picture", "photo", "anh"],
    "currency": ["currency", "tiente"], "vat": ["vat", "thuevat"], "leadtime": ["leadtime", "thoigiangiao"],
    "category": ["category", "loaihang"], "origin": ["countryoforigin", "xuatxu", "origin"],
}

QF_LABELS = {        # nhãn ô thông tin (khớp TRỌN nhãn, bỏ dấu ':'); inline = nhãn và giá trị chung 1 ô "Quotation No.: 123"
    "quote_no": (["quoteno", "quotationno", "baogiaso", "sobaogia", "quotenumber"], True),
    "date": (["date", "quotedate", "quotationdate", "ngaybaogia"], True),
    "valid_date": (["validdate", "ngayhethan", "hieulucden"], True),
    "customer": (["companyname", "kinhgui", "tenkhachhang", "customer", "khachhang"], False),
    "address": (["address", "diachi"], False),
    "contact": (["contactperson", "nguoinhan", "nguoilienhe", "attn"], False),
    "phone": (["phone", "tel", "dienthoai"], False),
    "leadtime": (["leadtime", "leadtimedays", "thoihangiaohang"], True),
    "prepared_by": (["preparedby", "nguoilap"], True),
}

def put_warranty(ws, warranty, skip=(0, -1)):
    """Ghi bảo hành vào file báo giá: có ô 'Warranty: …' / 'Bảo hành: …' (hoặc nhãn riêng 1 ô) -> thay giá trị; không có -> thêm 1 dòng cuối."""
    w = safe_str(warranty).strip(); m = re.match(r"\d+", w)
    na = w.upper() == "N/A"
    raw = w if w and not na and not re.fullmatch(r"\d+\s*(tháng|thang|months?)?", w, re.I) else ""   # bảo hành "Khác" tự điền -> ghi nguyên văn
    if not m and not na and not raw: return
    n = int(m.group()) if m else 0
    for row in ws.iter_rows():
        for cell in row:
            if not isinstance(cell.value, str) or skip[0] <= cell.row <= skip[1]: continue      # bỏ vùng dòng hàng (hạng mục 'Bảo hành máy…')
            mt = re.match(r"^\s*(?:\d+\s*[.)]\s*)?(warranty(?:\s*period)?|bảo\s*hành|bao\s*hanh|thời\s*gian\s*bảo\s*hành)\s*[:：]?\s*(.*)$", cell.value, re.I | re.S)   # cho phép "4. Warranty: …"
            if not mt: continue
            vi = not mt.group(1).lower().startswith("warranty")
            val = "N/A" if na else raw or (f"{n} tháng" if vi else f"{n} months")
            if ":" in cell.value or "：" in cell.value or mt.group(2).strip(): cell.value = f"{cell.value[:mt.start(1)].lstrip()}{mt.group(1).strip()}: {val}"
            else:
                from openpyxl.cell.cell import MergedCell   # nhãn gộp nhiều ô (A:B) -> ghi vào ô thường đầu tiên bên phải
                nxt = next((ws.cell(cell.row, c) for c in range(cell.column + 1, cell.column + 8) if not isinstance(ws.cell(cell.row, c), MergedCell)), None)
                if nxt is not None: nxt.value = val
                else: cell.value = f"{mt.group(1).strip()}: {val}"
            return
    ws.cell(ws.max_row + 2, 1).value = "Bảo hành / Warranty: N/A" if na else f"Bảo hành / Warranty: {n} tháng ({n} months)"

QF_TEXT_FIX = [(re.compile(r"VAT\s+is\s+not\s+excluded", re.I), "VAT excluded")]

SEAL_LABELS = ["authorizedsignaturecompanyseal", "authorizedsignature", "signedby", "giamdoc", "director", "daidiencongty"]

def _qf_norms(v):
    s = safe_str(v)
    return {norm_key(s), norm_key(re.sub(r"\(.*?\)", "", s))} - {""}

PO_NCC_NOTE = ("MUST write this PO No. on invoice, packing list, cartons and DHL Shipper's Reference / "
               "请务必在发票、装箱单、外箱及DHL运单参考号上注明此PO号")

PO_NCC_RELABEL = {"quotation": "PURCHASE ORDER", "baogia": "PURCHASE ORDER", "quoteno": "PO No.", "quotationno": "PO No.",
                  "quoteto": "VENDOR", "quotedetails": "ORDER DETAILS", "validfor": "Ship to", "thankyouforyourbusiness": PO_NCC_NOTE}

def put_document_number(ws, number, kind="quote", header_row=None):
    """Overwrite every recognized document-number field, including inline/merged labels."""
    from openpyxl.cell.cell import MergedCell
    number = str(number) if kind == "quote" and number is not None else safe_str(number).strip()
    if not number.strip(): raise ValueError("Nhập số báo giá / PO trước khi xuất file.")
    keys = {"quoteno", "quotationno", "quotenumber", "quotationnumber", "sobaogia", "baogiaso"}
    if kind == "po": keys |= {"pono", "ponumber", "purchaseorderno", "purchaseordernumber", "sopo"}
    found = 0
    for row in list(ws.iter_rows(max_row=(header_row - 1) if header_row else ws.max_row)):
        for cell in row:
            if isinstance(cell, MergedCell) or not isinstance(cell.value, str): continue
            txt = cell.value.strip(); mt = re.match(r"^(.*?)\s*[:：]\s*(.*)$", txt, re.S)
            if norm_key(mt.group(1) if mt else txt) not in keys: continue
            if mt and mt.group(2).strip(): cell.value = f"{mt.group(1).strip()}: {number}"
            else:
                end = next((mr.max_col for mr in ws.merged_cells.ranges if cell.coordinate in mr), cell.column)
                target = ws.cell(cell.row, end + 1)
                target.value = number
                if kind == "quote": target.data_type = "s"
            found += 1
    if not found:
        row = ws.max_row + 2
        ws.cell(row, 1).value = "PO No." if kind == "po" else "Quote No."
        target = ws.cell(row, 2)
        target.value = number
        if kind == "quote": target.data_type = "s"
    return found

def fill_supplier_po(data, entity, po_no, supplier, lines, currency="CNY", ship_to="", leadtime=""):
    """PO đặt NCC theo FORM BÁO GIÁ của pháp nhân (user 26/10: lấy form QUOTE APL): điền như báo giá (NCC ở chỗ khách),
    rồi đổi nhãn QUOTATION -> PURCHASE ORDER, Quote No -> PO No, QUOTE TO -> VENDOR, Valid for -> Ship to (kho mình), tiền tệ của NCC,
    câu cảm ơn -> yêu cầu ghi số PO (Anh/Trung). Trả bytes .xlsx."""
    from openpyxl.cell.cell import MergedCell
    info = {"quote_no": po_no, "valid_days": 0, "leadtime": leadtime, "customer": supplier}
    wb = load_workbook(io.BytesIO(fill_entity_quote(data, entity, info, lines)))
    ws = wb.active
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c, MergedCell) or not isinstance(c.value, str): continue
            k = norm_key(c.value)
            if k in PO_NCC_RELABEL:
                c.value = PO_NCC_RELABEL[k]
                if k == "validfor": ws.cell(c.row, c.column + 1).value = ship_to or "Our warehouse (address above)"
            elif re.match(r"^\s*(?:Quote|Quotation)\s*(?:No\.?|Number)\s*[:：]", c.value, re.I):
                c.value = f"PO No.: {po_no}"
            elif k == "currency": ws.cell(c.row, c.column + 1).value = currency
            elif re.fullmatch(r"total\s*\((vnd|usd|cny|rmb)\)", c.value.strip(), re.I): c.value = f"TOTAL ({currency})"
    put_document_number(ws, po_no, "po")
    out = io.BytesIO(); wb.save(out); return out.getvalue()

def quote_autofit_sheet(ws, first_row, last_row, last_col, grow=True):
    """Measure wrapped table content, including merged-cell widths, for Excel/PDF. grow=False: giữ độ rộng cột, chỉ tính chiều cao dòng."""
    from copy import copy
    from openpyxl.utils import get_column_letter
    from PIL import ImageFont
    fonts = {}
    def font_for(size, bold=False):
        key = (size, bold)
        if key not in fonts:
            for name in (["arialbd.ttf", "DejaVuSans-Bold.ttf"] if bold else ["arial.ttf", "DejaVuSans.ttf"]):
                try: fonts[key] = ImageFont.truetype(name, max(10, int(size * 96 / 72))); break
                except OSError: pass
            if key not in fonts: fonts[key] = ImageFont.load_default()
        return fonts[key]
    merged = {}
    for region in ws.merged_cells.ranges:
        if region.max_row < first_row or region.min_row > last_row: continue
        for r in range(region.min_row, region.max_row + 1):
            for c in range(region.min_col, region.max_col + 1): merged[(r, c)] = region
    for c in range(1, last_col + 1):
        header = safe_str(ws.cell(first_row, c).value)
        dim = ws.column_dimensions[get_column_letter(c)]
        if grow and (first_row, c) not in merged:
            dim.width = max(dim.width or 8.43, min(42, len(header) + 3))
    for r in range(first_row, last_row + 1):
        needed = ws.row_dimensions[r].height or 18
        for c in range(1, last_col + 1):
            cell = ws.cell(r, c)
            region = merged.get((r, c))
            if region and (region.min_row != r or region.min_col != c): continue
            text = safe_str(cell.value)
            if not text: continue
            align = copy(cell.alignment); align.wrap_text = True; align.vertical = "top"; cell.alignment = align
            if text.startswith("="): continue
            size = float(cell.font.sz or 11)
            font = font_for(size, bool(cell.font.b))
            end_col = region.max_col if region else c
            px = sum((ws.column_dimensions[get_column_letter(k)].width or 8.43) * 7 + 5 for k in range(c, end_col + 1)) - 12
            count = 0
            for paragraph in text.split('\n'):
                line = ""
                for word in re.findall(r"\S+\s*", paragraph):
                    candidate = line + word
                    width = font.getlength(candidate) if hasattr(font, "getlength") else font.getbbox(candidate)[2]
                    if line and width > max(20, px): count += 1; line = word
                    else: line = candidate
                    while line and (font.getlength(line) if hasattr(font, "getlength") else font.getbbox(line)[2]) > max(20, px):
                        cut = len(line) - 1
                        while cut > 1 and (font.getlength(line[:cut]) if hasattr(font, "getlength") else font.getbbox(line[:cut])[2]) > max(20, px): cut -= 1
                        count += 1; line = line[cut:]
                count += 1
            align = copy(cell.alignment); align.wrap_text = True; align.vertical = "top"; cell.alignment = align
            row_span = region.max_row - region.min_row + 1 if region else 1
            needed = max(needed, (count * size * 1.4 + 8) / row_span)
        ws.row_dimensions[r].height = needed

def quote_item_fields(name, code, specs):
    """Prepare customer-facing item fields without changing the saved row."""
    from unicodedata import normalize

    def key(value):
        return " ".join(normalize("NFC", value).casefold().split())

    name, code, specs = map(safe_str, (name, code, specs))
    # Older repair quotes can have the entire description in the code field.
    if not name and re.match(r"^(?:dịch vụ\b|sửa chữa\b|repair\s)", code, re.I):
        name, code = code, ""

    # Older rows may already contain a description joined to itself.
    parts = re.split(r"\s+·\s+", name)
    if len(parts) == 2 and key(parts[0]) == key(parts[1]):
        name = parts[0]

    if key(code) == key(name):
        code = ""
    if key(specs) in (key(name), key(code)):
        specs = ""
    return name, code, specs


def fill_entity_quote(data, entity, info, lines, add_images=False, seal=None):
    """Điền file mẫu báo giá của pháp nhân. data = bytes .xlsx mẫu. info: quote_no, date (date), valid_days, customer {short, name, name_vn,
    address, address2, contact, phone, is_epe}, leadtime, prepared_by, known_shorts. lines: [{name, code, specs, qty, unit, price, leadtime,
    note, category, image (bytes|None)}]. Trả bytes .xlsx. Không tìm thấy dòng tiêu đề bảng hàng -> ValueError (nói rõ cần cột gì)."""
    import datetime as _dt
    from copy import copy as _copy
    from openpyxl.cell.cell import MergedCell
    from openpyxl.utils import get_column_letter as L
    wb = load_workbook(io.BytesIO(data))
    want = ENTITY_SHEET.get(entity)
    ws = next((s for s in wb.worksheets if want and any(w in norm_key(s.title) for w in want)), wb.worksheets[0])
    for s in list(wb.worksheets):                                   # chỉ giữ sheet báo giá (bỏ sheet DIRECT, hướng dẫn RFQ, sheet trống)
        if s is not ws: wb.remove(s)
    wb.active = 0
    try: wb._external_links = []                                    # bỏ liên kết tới file khác ([1]QuotationV!A17...) -> không báo lỗi link
    except Exception: pass

    def topleft(r, c):
        for mr in ws.merged_cells.ranges:
            if mr.min_row <= r <= mr.max_row and mr.min_col <= c <= mr.max_col: return mr.min_row, mr.min_col, mr.max_col
        return r, c, c
    def put(r, c, v):
        r0, c0, _ = topleft(r, c); ws.cell(r0, c0).value = v

    # 1) Dòng tiêu đề bảng hàng: dòng có >= 3 tên cột nhận ra
    hdr, cols = None, {}
    for r in range(1, min(ws.max_row, 60) + 1):
        m, used = {}, set()
        for f, keys in QF_COLS.items():
            for c in range(1, ws.max_column + 1):
                v = ws.cell(r, c).value
                if c in used or isinstance(v, (int, float)) or not safe_str(v) or safe_str(v).startswith("="): continue
                ns = _qf_norms(v) | ({"no"} if safe_str(v).strip() == "#" else set())
                if any(k in ns for k in keys): m[f] = c; used.add(c); break
        if len(m) >= 3 and ("name" in m or "code" in m or "specs" in m) and ("qty" in m or "price" in m): hdr, cols = r, m; break
    if hdr is None:
        raise ValueError("File mẫu báo giá không có dòng tiêu đề bảng hàng (cần các cột như: No, Item name / Tên hàng, Q'ty / SL, Unit price / Đơn giá, Amount)")
    last_col = max(max(cols.values()), max((topleft(hdr, c)[2] for c in cols.values()), default=1))
    start = hdr + 1
    if start <= ws.max_row and any(norm_key(ws.cell(start, c).value) in ("moq2", "moq") for c in range(1, last_col + 1)): start += 1
    # 2) Dòng TOTAL đầu tiên dưới bảng
    total_r = None
    for r in range(start, ws.max_row + 1):
        if any(norm_key(ws.cell(r, c).value).startswith(("total", "subtotal", "tongcong", "grandtotal", "tongtien"))
               for c in range(1, last_col + 1) if not safe_str(ws.cell(r, c).value).startswith("=")):
            total_r = r; break
    if total_r is None: total_r = start + max(len(lines), 1); ws.insert_rows(total_r, 0)
    n, slots = len(lines), total_r - start
    same = [mr for mr in list(ws.merged_cells.ranges) if mr.min_row == mr.max_row == start]
    if n > slots:                                                   # thêm dòng hàng
        extra = n - slots
        below = [mr for mr in list(ws.merged_cells.ranges) if mr.min_row >= total_r]
        hs = {rr: ws.row_dimensions[rr].height for rr in range(total_r, ws.max_row + 1)}
        for mr in below: ws.unmerge_cells(str(mr))
        ws.insert_rows(total_r, extra)
        for mr in below: mr.shift(row_shift=extra); ws.merge_cells(str(mr))
        for img in ws._images:                                      # ảnh dưới bảng (con dấu + chữ ký có sẵn trong form) dời xuống theo
            anc = img.anchor
            if isinstance(anc, str): continue
            if getattr(anc, "_from", None) is not None and anc._from.row >= total_r - 1:
                anc._from.row += extra
                if getattr(anc, "to", None) is not None: anc.to.row += extra
        for rr, h in sorted(hs.items(), reverse=True): ws.row_dimensions[rr + extra].height = h   # chiều cao dòng phía dưới dời theo
        total_r += extra
    elif n >= 1 and slots > n:                                      # ít hàng hơn số dòng mẫu -> xóa dòng trống thừa, phần dưới dời lên
        fewer, d0 = slots - n, start + n
        touched = [m for m in list(ws.merged_cells.ranges) if m.max_row >= d0]
        hs = {rr: ws.row_dimensions[rr].height for rr in range(total_r, ws.max_row + 1)}   # chiều cao các dòng phía dưới (kể cả mặc định)
        for mr in touched: ws.unmerge_cells(str(mr))
        ws.delete_rows(d0, fewer)
        for mr in touched:                                          # ô gộp phía dưới (dòng tổng, điều khoản) dời lên; ô gộp của dòng bị xóa bỏ đi
            if mr.min_row >= d0 + fewer: mr.shift(row_shift=-fewer); ws.merge_cells(str(mr))
        for img in ws._images:
            anc = img.anchor
            if isinstance(anc, str) or getattr(anc, "_from", None) is None: continue
            if anc._from.row >= total_r - 1:
                anc._from.row -= fewer
                if getattr(anc, "to", None) is not None: anc.to.row -= fewer
        for rr, h in sorted(hs.items()): ws.row_dimensions[rr - fewer].height = h
        total_r -= fewer
    end = start + max(n, 1) - 1
    for rr in range(start + 1, total_r):                            # mọi dòng hàng: định dạng + ô gộp + chiều cao như dòng hàng đầu
        for cc in range(1, last_col + 1):
            src, dst = ws.cell(start, cc), ws.cell(rr, cc)
            if src.has_style and not isinstance(dst, MergedCell): dst._style = _copy(src._style)
        ws.row_dimensions[rr].height = ws.row_dimensions[start].height
        for mr in same:
            if not any(m.min_row == rr and m.min_col == mr.min_col for m in ws.merged_cells.ranges):
                ws.merge_cells(start_row=rr, start_column=mr.min_col, end_row=rr, end_column=mr.max_col)
    # 3) Xóa dữ liệu mẫu trong vùng hàng + cột ngoài bảng (cột tính nội bộ J/K...) + ô rác ở xa bên phải
    for r in range(start, total_r):
        for c in range(1, ws.max_column + 1):
            if not isinstance(ws.cell(r, c), MergedCell): ws.cell(r, c).value = None
    for r in range(1, ws.max_row + 1):
        for c in range(last_col + 1, ws.max_column + 1):
            cell = ws.cell(r, c)
            if isinstance(cell, MergedCell) or cell.value is None: continue
            if r >= hdr or c > last_col + 3: cell.value = None
    for row in ws.iter_rows():
        for cell in row:
            v = cell.value
            if isinstance(v, str) and v.startswith("=") and "[" in v and not isinstance(cell, MergedCell): cell.value = None   # công thức link file khác
            elif isinstance(v, str):
                for rx, rep in QF_TEXT_FIX: v = rx.sub(rep, v)
                cell.value = v
    # 4) Ghi dòng hàng (thiếu cột Mã / Specs -> gộp sang cột có sẵn, không mất thông tin)
    C = {f: L(c) for f, c in cols.items()}
    description_cols = {cols[f] for f in ("name", "code", "specs") if f in cols}
    cust = info.get("customer") or {}
    for i, ln in enumerate(lines):
        r = start + i
        name, code, specs = quote_item_fields(ln.get("name"), ln.get("code"), ln.get("specs"))
        for region in list(ws.merged_cells.ranges):
            if region.min_row == r == region.max_row and sum(region.min_col <= c <= region.max_col for c in description_cols) > 1:
                ws.unmerge_cells(str(region))
        def join(*xs):
            return " / ".join(x for x in xs if x)
        if "code" not in cols:
            if "specs" in cols: specs = join(code, specs)
            else: name = join(name, code, specs)
        if "specs" not in cols and "code" in cols and specs: name = join(name, specs)
        vals = {"no": i + 1, "name": name, "code": code, "specs": specs, "qty": to_float(ln.get("qty")) or 1.0,
                "unit": safe_str(ln.get("unit")) or "EA", "price": to_float(ln.get("price")), "note": safe_str(ln.get("note")),
                "currency": "VND", "category": safe_str(ln.get("category")),
                "leadtime": (leadtime_days(ln.get("leadtime")) or safe_str(ln.get("leadtime"))) if safe_str(ln.get("leadtime")) else None,
                "vat": 0 if safe_str(cust.get("is_epe")).upper() == "Y" else None}
        for f, v in vals.items():
            if f in cols and v not in (None, ""): put(r, cols[f], v)
        if "amount" in cols and "qty" in cols and "price" in cols: put(r, cols["amount"], f"={C['qty']}{r}*{C['price']}{r}")
        elif "amount" in cols: put(r, cols["amount"], vals["qty"] * vals["price"])
    # 5) Dòng tổng: Subtotal = SUM; VAT x% = Subtotal * x%; Other giữ; Total = Subtotal + VAT + Other (công thức – sửa trong Excel tự tính)
    if "amount" in cols:
        a = C["amount"]; sub_cell, vat_cells, other_cells = None, [], []
        for r in range(total_r, min(total_r + 8, ws.max_row) + 1):
            raw = " ".join(safe_str(ws.cell(r, c).value) for c in range(1, last_col + 1)
                           if c != cols["amount"] and not safe_str(ws.cell(r, c).value).startswith("="))
            lab = norm_key(raw)
            tr0, tc0, _ = topleft(r, cols["amount"])
            if not lab or tc0 != cols["amount"] or tr0 != r: continue   # ô gộp cả dòng (đoạn ghi chú dài có chữ VAT...) -> không phải dòng tổng
            tgt = ws.cell(r, cols["amount"])
            is_tot = lab.startswith(("total", "subtotal", "tongcong", "grandtotal", "tongtien", "tongcuoi"))
            if sub_cell is None and is_tot:                         # dòng tổng đầu tiên = cộng tiền hàng (kể cả 'GRAND TOTAL (EXCL. VAT)')
                tgt.value = f"=SUM({a}{start}:{a}{end})"; sub_cell = tgt.coordinate
            elif "vat" in lab:
                pm = re.search(r"(\d+(?:[.,]\d+)?)\s*%", raw)
                if pm and sub_cell: tgt.value = f"={sub_cell}*{float(pm.group(1).replace(',', '.')) / 100:g}"; vat_cells.append(tgt.coordinate)
                elif isinstance(tgt.value, (int, float)) or safe_str(tgt.value).startswith("="): tgt.value = 0; vat_cells.append(tgt.coordinate)
            elif "other" in lab or "khac" in lab:
                if not isinstance(tgt.value, (int, float)): tgt.value = None
                other_cells.append(tgt.coordinate)
            elif is_tot and sub_cell:
                tgt.value = "=" + "+".join([sub_cell] + vat_cells + other_cells)
    # 6) Ô thông tin theo nhãn
    today = info.get("date") or _dt.date.today()
    vi = any(norm_key(c.value) in ("kinhgui", "diachi", "nguoinhan") for row in ws.iter_rows(max_row=hdr) for c in row if isinstance(c.value, str))
    vals = {"quote_no": safe_str(info.get("quote_no")), "date": today, "valid_date": today + _dt.timedelta(days=int(info.get("valid_days") or 30)),
            "customer": (cust.get("name_vn") if vi else cust.get("name")) or cust.get("name") or cust.get("short", ""),
            "address": cust.get("address", ""), "contact": cust.get("contact", ""), "phone": cust.get("phone", ""),
            "leadtime": safe_str(info.get("leadtime")), "prepared_by": safe_str(info.get("prepared_by"))}
    label_cells = [c for row in ws.iter_rows(max_row=hdr - 1) for c in row if not isinstance(c, MergedCell) and isinstance(c.value, str)]
    for f, (keys, inline) in QF_LABELS.items():
        v = vals.get(f)
        if v in (None, "") and f != "customer": continue
        hit = None
        for k in keys:                                              # theo THỨ TỰ ưu tiên nhãn ('Company Name' trước 'CUSTOMER')
            for cell in label_cells:
                if not isinstance(cell.value, str): continue                # ô vừa được ghi giá trị (ngày...) không còn là nhãn
                txt = cell.value.strip(); mt = re.match(r"^(.*?)\s*[:：]\s*(.*)$", txt, re.S)
                if norm_key(txt) == k: hit = (cell, None); break
                if inline and mt and norm_key(mt.group(1)) == k: hit = (cell, mt); break
            if hit: break
        if not hit: continue
        cell, mt = hit
        if mt is not None:                                          # 'Quotation No.: 123' -> thay phần sau dấu ':'
            cell.value = f"{mt.group(1).strip()}: {v.strftime('%d/%m/%Y') if isinstance(v, _dt.date) else v}"; continue
        r0, c0, c1 = topleft(cell.row, cell.column)                 # nhãn riêng 1 ô -> giá trị ở ô bên phải (sau vùng gộp của nhãn)
        vr, vcol, _ = topleft(r0, c1 + 1)
        vc = ws.cell(vr, vcol); vc.value = v
        if isinstance(v, _dt.date): vc.number_format = "dd/mm/yyyy"
        if f == "address":                                          # dòng địa chỉ thứ 2 ngay dưới (bản tiếng Việt / dòng tiếp)
            nr, ncol, _ = topleft(r0 + 1, vc.column)
            if (nr, ncol) != (vr, vcol) and r0 + 1 < hdr and safe_str(ws.cell(nr, ncol).value) and not safe_str(ws.cell(r0 + 1, c0).value):
                ws.cell(nr, ncol).value = cust.get("address2") or None
    # 'QUOTE TO' (form APL): tên khách / Attn / địa chỉ ở 3 dòng ngay dưới
    for row in ws.iter_rows(max_row=hdr - 1):
        for cell in row:
            if isinstance(cell.value, str) and norm_key(cell.value) in ("quoteto", "billto", "kinhguiden"):
                r, c = cell.row, cell.column
                put(r + 1, c, cust.get("name") or cust.get("short", ""))
                put(r + 2, c, f"Attn: {cust.get('contact')}" if cust.get("contact") else None)
                put(r + 3, c, cust.get("address") or None)
    # Tên viết tắt khách cũ trên form (vd 'DRT', 'DSGLOBAL' góc phải) -> khách hiện tại
    shorts = {safe_str(s).upper() for s in (info.get("known_shorts") or []) if safe_str(s)}
    for row in ws.iter_rows(max_row=hdr - 1):
        for cell in row:
            if isinstance(cell.value, str) and cell.value.strip().upper() in shorts and not isinstance(cell, MergedCell):
                cell.value = cust.get("short", "")
    for row in ws.iter_rows():                                      # =TODAY() -> ngày báo giá cố định
        for cell in row:
            if isinstance(cell.value, str) and cell.value.strip().upper() == "=TODAY()":
                cell.value = today; cell.number_format = "dd/mm/yyyy"
    if info.get("warranty"): put_warranty(ws, info["warranty"], skip=(hdr, total_r - 1))
    # 7) Ảnh sản phẩm (tùy chọn): cột Hình ảnh của form; form không có cột ảnh -> thêm cột 'Image' bên phải bảng
    if add_images and any(ln.get("image") for ln in lines):
        from openpyxl.drawing.image import Image as XLImage
        from PIL import Image as _PIL
        ic = cols.get("image")
        if not ic:
            ic = last_col + 1; h = ws.cell(hdr, ic); h.value = "Image"; h._style = _copy(ws.cell(hdr, last_col)._style)
            ws.column_dimensions[L(ic)].width = 16
        for i, ln in enumerate(lines):
            if not ln.get("image"): continue
            try:
                im = _PIL.open(io.BytesIO(ln["image"])).convert("RGB"); im.thumbnail((110, 80))
                b = io.BytesIO(); im.save(b, "PNG"); b.seek(0)
                xi = XLImage(b); xi.anchor = f"{L(topleft(start + i, ic)[1])}{start + i}"; ws.add_image(xi)
                ws.row_dimensions[start + i].height = max(ws.row_dimensions[start + i].height or 15, 64)
            except Exception: pass
    # 8) Con dấu công ty dưới form (ô 'Authorized signature' / 'Signed by' / 'Giám đốc')
    if seal:
        from openpyxl.drawing.image import Image as XLImage
        from PIL import Image as _PIL
        try:
            im = _PIL.open(io.BytesIO(seal)); im.thumbnail((170, 170)); b = io.BytesIO(); im.save(b, "PNG"); b.seek(0)
            pos = None
            for row in ws.iter_rows(min_row=total_r):
                for cell in row:
                    lab = norm_key(cell.value) if isinstance(cell.value, str) else ""
                    if lab in SEAL_LABELS or lab.startswith("authorizedsignature"):
                        pos = (max(total_r + 1, cell.row - 7), cell.column) if "signature" in lab else (cell.row + 1, cell.column); break
                if pos: break
            if not pos: pos = (ws.max_row + 2, cols.get("price", last_col))
            xi = XLImage(b); xi.anchor = f"{L(pos[1])}{pos[0]}"; ws.add_image(xi)
        except Exception: pass
    # Vùng in: từ A1 tới hết bảng + phần điều khoản (form cũ đặt vùng in cố định -> thêm dòng là mất dòng TOTAL khi in)
    img_rows = [getattr(getattr(i.anchor, "to", None) or getattr(i.anchor, "_from", None), "row", 0) + 6 for i in ws._images if not isinstance(i.anchor, str)]
    pcol = max(last_col, ws.max_column if ws.max_column <= last_col + 1 else last_col)
    ws.print_area = f"A1:{L(pcol)}{max([ws.max_row] + img_rows)}"
    # Form quá rộng (in ngang vẫn phải thu nhỏ chữ < 85%) -> thu cột bảng hàng rộng thừa về vừa nội dung, chữ in to hơn
    widths = {c: (ws.column_dimensions[L(c)].width or 8.43) for c in range(1, pcol + 1)}
    if print_scale(sum(widths.values()), "landscape") < PRINT_MIN_SCALE:
        merged_multi = {(r, c) for mr in ws.merged_cells.ranges if mr.max_col > mr.min_col
                        for r in range(mr.min_row, mr.max_row + 1) for c in range(mr.min_col, mr.max_col + 1)}
        for c in range(1, pcol + 1):
            need = 4
            for r in range(hdr, min(total_r + 2, ws.max_row) + 1):
                if (r, c) in merged_multi: continue
                v = ws.cell(r, c).value
                if v is None or (isinstance(v, str) and v.startswith("=")):
                    v = 10 ** 9 if c == cols.get("amount") and r >= start else None   # cột tiền: chừa chỗ cho tổng
                if v is None: continue
                s = f"VND {v:,.0f}" if isinstance(v, (int, float)) else str(v)
                need = max(need, max(len(x) for x in s.split("\n")) * (0.9 if r == hdr else 1.0))
            for r in range(1, hdr):                                 # nhãn phần đầu ('Customer:') mà ô bên phải có chữ -> không được cắt
                v = ws.cell(r, c).value
                if isinstance(v, str) and (r, c) not in merged_multi and ws.cell(r, c + 1).value not in (None, ""):
                    need = max(need, len(v.strip()) + 1)
            ws.column_dimensions[L(c)].width = round(max(6, min(widths[c], need + 3)), 1)
    # Long descriptions can use adjacent empty code/specs cells without changing
    # template column widths (which also position the company header and totals).
    if "name" in cols:
        nc = cols["name"]
        optional = {cols[k] for k in ("code", "specs") if k in cols}
        for rr in range(start, end + 1):
            text = safe_str(ws.cell(rr, nc).value)
            if len(text) < 80 and "\n" not in text: continue
            regions = list(ws.merged_cells.ranges)
            own = next((m for m in regions if m.min_row <= rr <= m.max_row and m.min_col <= nc <= m.max_col), None)
            if own and (own.min_row != rr or own.max_row != rr or own.min_col != nc): continue
            right = own.max_col if own else nc
            while right + 1 in optional:
                cc = right + 1
                region = next((m for m in regions if m.min_row <= rr <= m.max_row and m.min_col <= cc <= m.max_col), None)
                if region and (region.min_row != rr or region.max_row != rr or region.min_col != cc): break
                stop = region.max_col if region else cc
                if any(ws.cell(rr, k).value not in (None, "") for k in range(cc, stop + 1)): break
                right = stop
            if right > (own.max_col if own else nc):
                for region in regions:
                    if region.min_row == rr == region.max_row and nc <= region.min_col <= region.max_col <= right:
                        ws.unmerge_cells(str(region))
                ws.merge_cells(start_row=rr, start_column=nc, end_row=rr, end_column=right)
    quote_autofit_sheet(ws, hdr, total_r - 1, pcol, grow=False)   # form pháp nhân: không nới cột lại (chữ in ≥ 72%, không tự đổi dọc → ngang)
    put_document_number(ws, info.get("quote_no"), header_row=hdr)
    excel_print_setup(ws, header_row=hdr, last_col=pcol)
    out = io.BytesIO(); wb.save(out); return out.getvalue()

PRINT_MIN_SCALE = 0.85

_CHAR_IN = 0.0729

def print_scale(width_chars, orientation):
    usable = (8.27 if orientation == "portrait" else 11.69) - 0.8   # A4 trừ lề 0.4" mỗi bên
    return min(1.0, usable / max(width_chars * _CHAR_IN, 0.01))

def excel_print_setup(ws, header_row=None, last_col=None):
    from openpyxl.utils import get_column_letter as L
    from openpyxl.worksheet.properties import PageSetupProperties
    lc = last_col or ws.max_column
    width = sum((ws.column_dimensions[L(c)].width or 8.43) for c in range(1, lc + 1) if not ws.column_dimensions[L(c)].hidden)
    ps = ws.page_setup
    ps.paperSize = ws.PAPERSIZE_A4
    ps.orientation = "portrait" if print_scale(width, "portrait") >= PRINT_MIN_SCALE else "landscape"
    ps.fitToWidth, ps.fitToHeight = 1, 0                             # vừa ngang 1 trang, dài thì sang trang (không thu nhỏ cả trang)
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top, ws.page_margins.bottom = 0.5, 0.5
    ws.page_margins.header = ws.page_margins.footer = 0.25
    ws.print_options.horizontalCentered = True
    if header_row: ws.print_title_rows = f"{header_row}:{header_row}"
    return ps.orientation

