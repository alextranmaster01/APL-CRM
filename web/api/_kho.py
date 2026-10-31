# TỰ SINH: python web/api/_extract.py streamlit_app.py read_kho_file kho_sig > web/api/_kho.py – KHÔNG sửa tay.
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

def parse_po_date(v, ym=None):
    """Ngày PO trong file theo dõi: '16/9', '1/10/26', '2026-10-02', datetime. Excel hay đảo ngày/tháng ('3/9' thành 2026-03-09 ở
    sheet tháng 9) -> nếu tháng lệch với tháng của sheet mà NGÀY = tháng sheet thì đảo lại. Thiếu năm -> năm của sheet."""
    import datetime as _dt
    Y, M = ym or (datetime.now().year, None)
    if v is None or safe_str(v) == "": return None
    if isinstance(v, (_dt.datetime, _dt.date)):
        d = v.date() if isinstance(v, _dt.datetime) else v
        if M and d.month != M and d.day == M and d.month <= 12:
            try: d = _dt.date(d.year, d.day, d.month)
            except ValueError: pass
        return d
    if isinstance(v, (int, float)) and 20000 < float(v) < 80000:       # số serial Excel
        return (_dt.date(1899, 12, 30) + _dt.timedelta(days=int(v)))
    s = safe_str(v)
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T].*)?", s)
    if m: return parse_po_date(_dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))), ym)
    m = re.fullmatch(r"(\d{1,2})\s*[/.\-]\s*(\d{1,2})(?:\s*[/.\-]\s*(\d{2,4}))?\.?", s)
    if not m: return None
    d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
    y = (2000 + int(y) if len(y) == 2 else int(y)) if y else (Y - 1 if M and mo > M + 1 else Y)   # 'Dec' trong sheet tháng 1 = năm trước
    try: return _dt.date(y, mo, d)
    except ValueError: return None

MISA_CODE_MAX = 25

KHO_FORM = [("no", "No."), ("po_date", "PO date"), ("customer", "Customer"), ("po_no", "PO No"), ("supplier_name", "Supplier"),
            ("item_name", "Name"), ("specs", "Specs"), ("hev_code", "HEV CODE"), ("qty", "Q'ty"), ("imv_code", "IMV CODE"),
            ("po_unit_price_vnd", "PO Unit Price (VND)"), ("po_total_price_vnd", "PO Total Price (VND)"),
            ("buying_price_rmb", "Buying Unit Price (RMB)"), ("exchange_rate", "Exchange"), ("nuoc", "New/Used"), ("sku", "SKU(Misa)"),
            ("image_path", "Image")]

KHO_HEAD = {"no": ["no", "stt"], "po_date": ["podate", "ngaymua", "ngaypo", "orderdate"],
            "customer": ["customer", "khachhang", "tenkhachhang", "customername"], "po_no": ["pono", "pokh", "sopo", "ponumber"],
            "supplier_name": ["supplier", "nhacungcap", "ncc", "suppliername", "supp"],
            # 'P/N' trong file PROFIT thực chất là TÊN hàng (user đổi tên cột thành Name) -> đồng nghĩa của Name
            "item_code": ["partno", "partnumber", "itemcode", "code", "mahang"], "item_name": ["name", "itemname", "tenhang", "partname", "pn"],
            "specs": ["specs", "spec", "quycach", "specification"], "hev_code": ["hevcode"], "qty": ["qty", "quantity", "soluong"],
            "imv_code": ["imvcode"], "po_unit_price_vnd": ["pounitpricevnd", "pounitprice"], "po_total_price_vnd": ["pototalpricevnd", "pototalprice"],
            "buying_price_rmb": ["buyingunitpricermb", "buyingunitprice", "buyrmb", "buyingpricermb"],
            "total_buying_price_rmb": ["buyingtotalpricermb", "totalbuyingpricermb", "totalrmb"],
            "exchange_rate": ["exchange", "tygiarmbvnd", "tygia", "exchangerate", "rate"],
            "buying_price_vnd": ["buyingunitpricevnd", "buyingpricevnd", "buyvnd"],
            "total_buying_price_vnd": ["buyingtotalpricevnd", "totalbuyingpricevnd", "totalvnd"],
            "leadtime": ["leadtime", "lead", "thoigiangiao"], "image_path": ["images", "image", "img", "hinhanh", "anh"], "type": ["type", "loai"],
            "nuoc": ["newused", "newusedauto", "nuoc"], "note": ["ghichu", "remark", "note"], "sku": ["skumisa", "sku", "mamisa", "mahangmisa"]}

KHO_NUM = ("qty", "buying_price_rmb", "total_buying_price_rmb", "exchange_rate", "buying_price_vnd", "total_buying_price_vnd",
           "po_unit_price_vnd", "po_total_price_vnd")

def _kho_map(cells):
    norm = [{norm_key(s), norm_key(re.sub(r"\(.*?\)", "", s))} - {""} for s in map(safe_str, cells)]
    m, used = {}, set()
    for f, keys in KHO_HEAD.items():
        for k in keys:
            i = next((i for i, hs in enumerate(norm) if k in hs and i not in used), None)
            if i is not None: m[f] = i; used.add(i); break
    return m

def read_kho_file(data, default_rate=0.0):
    """File kho (sheet đầu tiên): tìm dòng tiêu đề trong 10 dòng đầu. Trả (records, info{format, header_row, map}).
    Form mới: P/N là tên hàng -> item_name = P/N; giá mua VND = RMB × tỷ giá (cột tỷ giá hoặc default_rate)."""
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True); ws = wb.worksheets[0]
    raw = [list(r) for r in ws.iter_rows(values_only=True)]; wb.close()
    hi, m = None, {}
    for i, r in enumerate(raw[:10]):
        mm = _kho_map(r)
        if len(mm) >= 3 and any(k in mm for k in ("item_code", "specs", "item_name", "hev_code")): hi, m = i, mm; break
    if hi is None:      # CHỈ ghép theo TÊN cột (user 23/10: tuyệt đối không theo số thứ tự cột) -> không nhận ra thì báo, không đoán
        heads = [safe_str(c) for c in (raw[0] if raw else []) if safe_str(c)]
        raise ValueError("Không nhận ra dòng tiêu đề trong 10 dòng đầu. Cần ít nhất 3 cột có tên như: " + ", ".join(h for _, h in KHO_FORM)
                         + f". Tiêu đề đang có: {', '.join(heads[:20]) or '(trống)'}")
    fmt = "new" if any(k in m for k in ("po_no", "po_date", "customer", "hev_code", "po_unit_price_vnd")) else "header"
    recs = []
    for i, r in enumerate(raw[hi + 1:], start=hi + 2):          # i = số dòng Excel (để ghép ảnh trong ô)
        d = {f: (r[j] if j < len(r) else None) for f, j in m.items()}
        for f in list(d):
            if f in KHO_NUM: d[f] = to_float(d[f])
            elif f == "po_date":
                pd_ = parse_po_date(d[f]); d[f] = pd_.isoformat() if pd_ else safe_str(d[f])
            else: d[f] = safe_str(d[f])
        if d.get("po_no", "").endswith(".0") and d["po_no"][:-2].isdigit(): d["po_no"] = d["po_no"][:-2]
        if not (d.get("item_code") or d.get("item_name") or d.get("specs") or d.get("hev_code")): continue
        if norm_key(d.get("item_code")) in ("total", "tongcong", "tong"): continue
        if not d.get("item_name"): d["item_name"] = d.get("item_code", "")
        # mã nội bộ: KHÔNG tự điền HEV CODE / tên nữa (user 25/10) – chỉ lấy từ cột Code của file, tối đa MISA_CODE_MAX ký tự
        d["item_code"] = d.get("item_code", "") if len(d.get("item_code", "")) <= MISA_CODE_MAX else ""   # luôn có khoá (bảng 'trùng' cần cột này)
        if not safe_str(d.get("image_path")).lower().startswith("http"): d["image_path"] = ""
        rate = d.get("exchange_rate") or to_float(default_rate)
        if rate and not d.get("exchange_rate") and d.get("buying_price_rmb"): d["exchange_rate"] = rate
        if not d.get("buying_price_vnd") and d.get("buying_price_rmb") and rate: d["buying_price_vnd"] = round(d["buying_price_rmb"] * rate, 0)
        q = d.get("qty") or 0
        if not d.get("po_total_price_vnd") and d.get("po_unit_price_vnd"): d["po_total_price_vnd"] = round(d["po_unit_price_vnd"] * (q or 1), 0)
        if not d.get("total_buying_price_rmb") and d.get("buying_price_rmb"): d["total_buying_price_rmb"] = round(d["buying_price_rmb"] * (q or 1), 2)
        if not d.get("total_buying_price_vnd") and d.get("buying_price_vnd"): d["total_buying_price_vnd"] = round(d["buying_price_vnd"] * (q or 1), 0)
        d["_row"] = i
        recs.append(d)
    return recs, {"format": fmt, "header_row": hi + 1, "map": m}

def kho_sig(rec):
    """Khóa trùng: dòng PO (có PO/ngày/khách) = PO + khách + ngày + mã + SL + giá bán; dòng giá mua kiểu cũ = mã + tên + quy cách + N/U."""
    c = lambda v: re.sub(r"\s+", "", safe_str(v)).lower()
    if safe_str(rec.get("note")).startswith("Giá NCC mới"):
        return ("QUOTE_PRICE", c(rec.get("customer")), c(rec.get("item_code")), c(rec.get("item_name")), c(rec.get("specs")),
                to_float(rec.get("buying_price_vnd")), c(rec.get("supplier_name")), c(rec.get("po_no")), c(rec.get("po_date")))
    if c(rec.get("po_no")) or c(rec.get("po_date")) or c(rec.get("customer")):
        # + tên + quy cách: cùng PO, cùng HEV CODE / SL / giá nhưng khác Specs (Nozzle 2.0/4.5 vs 1.8/4.5) trước đây bị coi là trùng -> mất dòng (user 25/10)
        # KHÔNG xét Code nội bộ (gán sau khi import -> dòng import lại chưa có mã bị coi là mới -> 840 dòng trùng, user 25/10)
        return ("PO", c(rec.get("po_no")), c(rec.get("customer")), c(rec.get("po_date"))[:10], c(rec.get("hev_code")),
                c(rec.get("item_name")), c(rec.get("specs")), round(to_float(rec.get("qty")), 3), round(to_float(rec.get("po_unit_price_vnd"))))
    return (c(rec.get("item_code")), c(rec.get("item_name")), c(rec.get("specs")), c(rec.get("nuoc")))

