# TỰ SINH: python web/api/_extract.py streamlit_app.py read_misa_partner_list read_misa_stock derive_short_name read_price_history match_customer_name price_history_records > web/api/_md.py – KHÔNG sửa tay.
import re, io, math
import json
import pandas as pd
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

def _map_hist_header(cells):
    norm = [{norm_key(s), norm_key(re.sub(r"\(.*?\)", "", s))} - {""} for s in map(safe_str, cells)]
    m, used = {}, set()
    for f, keys in PRICE_HIST_KEYS.items():
        for k in keys:
            i = next((i for i, hs in enumerate(norm) if k in hs and i not in used), None)
            if i is not None: m[f] = i; used.add(i); break
    return m

def _cell_date(v):
    """Ngày trong ô Excel/Sheet: datetime, chuỗi dd/mm/yyyy, hoặc số serial Excel (45356)."""
    if isinstance(v, (int, float)) and 20000 < v < 80000: return (datetime(1899, 12, 30) + timedelta(days=int(v))).date()
    return parse_date(v)

def read_price_history(data):
    """Đọc MỌI sheet: tự tìm dòng tiêu đề (cần cột giá + mã/tên hàng). Ngày / khách / số BG để trống (ô gộp) -> lấy theo dòng trên.
    Trả list {sheet, map, headers, rows:[{customer, date, quote_no, code, name, specs, qty, unit_price}]}."""
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    out = []
    for ws in wb.worksheets:
        raw = [list(r) for r in ws.iter_rows(values_only=True)]
        hi, m = None, {}
        for i, r in enumerate(raw[:30]):
            mm = _map_hist_header(r)
            if "unit_price" in mm and ("code" in mm or "name" in mm): hi, m = i, mm; break
        info = {"sheet": ws.title, "map": m, "rows": [],
                "headers": [safe_str(x) for x in raw[hi]] if hi is not None else [safe_str(x) for x in (raw[0] if raw else [])]}
        last = {"customer": "", "date": "", "quote_no": ""}
        for r in (raw[hi + 1:] if hi is not None else []):
            g = lambda f: r[m[f]] if f in m and m[f] < len(r) else None
            code, name, specs, price = safe_str(g("code")), safe_str(g("name")), safe_str(g("specs")), to_float(g("unit_price"))
            d = _cell_date(g("date"))
            for f, v in [("customer", safe_str(g("customer"))), ("date", d.strftime("%Y-%m-%d") if d else ""), ("quote_no", safe_str(g("quote_no")))]:
                if v: last[f] = v
            if not (code or name) or price <= 0: continue
            if norm_key(code or name) in ("total", "tongcong", "tong", "subtotal", "grandtotal", "vat", "cong"): continue
            info["rows"].append(dict(last, code=code, name=name, specs=specs, qty=to_float(g("qty")) or 1.0, unit_price=price))
        out.append(info)
    wb.close()
    return out

def match_customer_name(text, customers):
    """Tên khách trong file cũ -> short_name trong CRM: khớp đúng (tên tắt / mã kín / tên đầy đủ / mã MISA), không thì tên tắt DÀI NHẤT nằm trong tên."""
    t = norm_key(text)
    if not t: return ""
    for c in customers:
        if any(t == norm_key(c.get(f)) for f in ("short_name", "cust_code", "eng_name", "vn_name", "misa_code") if safe_str(c.get(f))):
            return safe_str(c.get("short_name"))
    import unicodedata
    def words(v):
        s = "".join(ch for ch in unicodedata.normalize("NFD", safe_str(v).lower().replace("đ", "d")) if unicodedata.category(ch) != "Mn")
        return re.findall(r"[a-z0-9]+", s)
    tw = " " + " ".join(words(text)) + " "
    best = ""
    for c in customers:   # tên tắt phải nằm trong tên dưới dạng NGUYÊN TỪ ('XYZ' không khớp 'XYZW')
        sw = " ".join(words(c.get("short_name")))
        if len(sw.replace(" ", "")) >= 3 and f" {sw} " in tw and len(sw) > len(" ".join(words(best))): best = safe_str(c.get("short_name"))
    return best

def price_history_records(sheets, cust_map, existing_logs, batch_id):
    """Dòng giá cũ -> bản ghi crm_quotations_log. cust_map: tên trong file -> short_name CRM ('' = bỏ qua).
    Bỏ dòng đã có (cùng khách + mã/tên + ngày + giá) -> nhập lại / đồng bộ lại nhiều lần không bị trùng. Trả (recs, n_dup, n_nocust)."""
    key = lambda cust, code, name, d, p: (safe_str(cust).lower(), norm_key(code) or norm_key(name), safe_str(d)[:10], round(to_float(p)))
    have = {key(r.get("customer"), r.get("item_code"), r.get("item_name"), r.get("date"), r.get("unit_price")) for r in existing_logs}
    recs, n_dup, n_nocust = [], 0, 0
    for sh in sheets:
        for r in sh["rows"]:
            cust = cust_map.get(r["customer"] or sh["sheet"], "")
            if not cust: n_nocust += 1; continue
            k = key(cust, r["code"], r["name"], r["date"], r["unit_price"])
            if k in have: n_dup += 1; continue
            have.add(k)
            recs.append({"history_id": batch_id, "date": r["date"], "quote_no": r["quote_no"] or "GIÁ CŨ", "customer": cust,
                         "item_code": r["code"], "item_name": r["name"], "specs": r["specs"], "qty": r["qty"], "unit_price": r["unit_price"],
                         "total_price_vnd": round(r["unit_price"] * r["qty"], 0),
                         "config_data": json.dumps({"source": "import", "sheet": sh["sheet"]}, ensure_ascii=False)})
    return recs, n_dup, n_nocust

def derive_short_name(company):
    """'CÔNG TY TNHH HANSOL ELECTRONICS VIỆT NAM' -> 'HANSOL ELECTRONICS' (gợi ý, người dùng sửa lại được)."""
    s = re.sub(r"(?i)\b(công ty|cong ty|tnhh|cổ phần|co phan|cp|trách nhiệm hữu hạn|một thành viên|mtv|thương mại|dịch vụ|"
               r"việt nam|viet nam|vietnam|vina|co\.?,?\s*ltd\.?|company|limited|jsc|hộ kinh doanh|chi nhánh|"
               # từ chung chung – không giúp nhận ra công ty
               r"phát triển|sản xuất|kỹ thuật|công nghệ|giải pháp|đầu tư|xuất nhập khẩu|thiết bị|tự động hóa|tự động hoá|"
               r"cơ điện tử|cơ điện|điện tử|công nghiệp|kinh doanh|tổng hợp|quốc tế|toàn cầu|và|tm|dv|xnk|sx)\b", " ", safe_str(company))
    words = [w for w in re.sub(r"[^\w&\s-]", " ", s).split() if w]
    if words and words[0].isascii():          # tên thương hiệu Latin -> bỏ chữ tiếng Việt phía sau (thường là địa danh: HỒ CHÍ MINH, HÀ NỘI...)
        words = [words[0]] + [w for w in words[1:] if w.isascii()]
    return " ".join(words[:2]).upper() or derive_short_fallback(company)

def derive_short_fallback(company):
    words = [w for w in re.sub(r"(?i)\b(công ty|tnhh|cổ phần|việt nam)\b", " ", safe_str(company)).split() if w]
    return " ".join(words[:3]).upper()[:30] or safe_str(company)[:20].upper()

def read_misa_partner_list(data):
    """File MISA AMIS 'Danh sách khách hàng' / 'Danh sách nhà cung cấp' -> DataFrame(misa_code, name, address, tax_code, debt)."""
    raw = pd.read_excel(io.BytesIO(data), header=None, dtype=str).fillna("").values.tolist()
    hdr = next((i for i, r in enumerate(raw[:15]) if any(norm_key(c) in ("makhachhang", "manhacungcap", "madoituong") for c in r)), None)
    if hdr is None: return pd.DataFrame()
    h = [norm_key(c) for c in raw[hdr]]
    def col(*keys): return next((i for i, x in enumerate(h) if x in keys), None)
    ci = {"misa_code": col("makhachhang", "manhacungcap", "madoituong"), "name": col("tenkhachhang", "tennhacungcap", "tendoituong"),
          "address": col("diachi"), "tax_code": col("masothuecccdchuho", "masothue", "mst"), "debt": col("congno")}
    out = []
    for r in raw[hdr + 1:]:
        g = lambda k: safe_str(r[ci[k]]) if ci[k] is not None and ci[k] < len(r) else ""
        if not g("misa_code") or g("misa_code").lower().startswith("tổng"): continue
        out.append({k: g(k) for k in ci})
    return pd.DataFrame(out)

def read_misa_stock(data):
    """File MISA AMIS 'Tổng hợp tồn kho' -> (đến ngày, DataFrame sku/name/unit/warehouse/qty/value...)."""
    raw = pd.read_excel(io.BytesIO(data), header=None, dtype=str).fillna("").values.tolist()
    as_of = ""
    for r in raw[:6]:
        m = re.search(r"đến ngày\s*(\d{1,2}/\d{1,2}/\d{4})", " ".join(map(str, r)), re.I)
        if m: as_of = m.group(1); break
    hdr = next((i for i, r in enumerate(raw[:15]) if "mahang" in [norm_key(c) for c in r]), None)
    if hdr is None: return as_of, pd.DataFrame()
    h = [norm_key(c) for c in raw[hdr]]
    i_kho, i_ma, i_ten, i_dvt = h.index("tenkho") if "tenkho" in h else None, h.index("mahang"), h.index("tenhang"), h.index("dvt") if "dvt" in h else None
    i_ck = h.index("cuoiky") if "cuoiky" in h else len(h) - 3          # 'Cuối kỳ' = 2 cột Số lượng | Giá trị
    out = []
    for r in raw[hdr + 2:]:
        if not safe_str(r[i_ma]): continue
        out.append({"warehouse": safe_str(r[i_kho]) if i_kho is not None else "", "sku": safe_str(r[i_ma]).upper(),
                    "item_name": safe_str(r[i_ten]), "unit": safe_str(r[i_dvt]) if i_dvt is not None else "",
                    "qty": to_float(r[i_ck]), "value": to_float(r[i_ck + 1])})
    return as_of, pd.DataFrame(out)

_PARSE_DATE_MEMO = {}

def parse_date(val):
    """Đọc ngày dạng dd/mm/YYYY hoặc YYYY-mm-dd (có/không giờ). Trả về date hoặc None."""
    s = safe_str(val)
    if not s: return None
    if s in _PARSE_DATE_MEMO: return _PARSE_DATE_MEMO[s]
    out = None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
        try: out = datetime.strptime(s[:10], fmt).date(); break
        except ValueError: pass
    else:
        try: out = pd.to_datetime(s).date()
        except Exception: out = None
    if len(_PARSE_DATE_MEMO) < 100_000: _PARSE_DATE_MEMO[s] = out
    return out

PO_FIELD_KEYS = {
    "code": ["itemcode", "partnumber", "partno", "partnum", "materialcode", "mahang", "masp", "mavattu", "code", "sku", "part", "itemno"],
    "name": ["itemname", "productname", "itemdescription", "description", "tenhang", "tensanpham", "tenvattu", "diengiai", "desc", "name"],
    "specs": ["specs", "spec", "specification", "quycach", "thongso", "model", "specspartnumber", "specpartnumber"],
    "qty": ["qty", "quantity", "soluong", "sl", "qtypcs", "estqty", "estimatedqty", "orderqty", "requestqty", "rfqqty"],
    "unit_price": ["unitprice", "unitpricevnd", "dongia", "dongiavnd", "uprice", "unitcost", "price", "pricevnd"],
    "amount": ["amount", "amountvnd", "amt", "amtvnd", "thanhtien", "thanhtienvnd", "totalprice", "totalamount", "totalvnd", "total"],
    "po_no": ["pono", "ponumber", "sopo", "purchaseorderno", "orderno", "po"],
    "customer": ["customer", "khachhang", "buyer"],
    "leadtime": ["leadtime", "deliverydate", "ngaygiao", "delivery"],
    "po_date": ["podate", "orderdate", "ngaypo", "ngaydathang", "ngaydat", "issuedate"],
}

PRICE_HIST_KEYS = {
    "customer": ["khachhang", "tenkhachhang", "customer", "customername", "client", "kh"],
    "date": ["ngaybaogia", "quotedate", "quotationdate", "ngay", "date", "thoigian", "ngaymua", "podate", "ngaypo", "orderdate"],
    "quote_no": ["sobaogia", "quoteno", "quotationno", "quotationnumber", "sobg", "quoteref", "refno", "quotation", "baogia",
                 "pokh", "pono", "sopo", "ponumber"],
    # File PROFIT CALCULATION (user 23/10): 'PO Unit Price (VND)' = giá bán thật cho khách; 'HEV CODE' = mã hàng; 'P/N' = tên hàng
    "unit_price": ["pounitprice", "pounitpricevnd", "giaban", "giabao", "dongiaban", "giabaokhach", "sellingprice", "salesprice",
                   "quoteprice"] + PO_FIELD_KEYS["unit_price"],
    "code": PO_FIELD_KEYS["code"] + ["hevcode", "pn", "imvcode"], "name": PO_FIELD_KEYS["name"] + ["pn", "partname", "partnamepo"],
    "specs": PO_FIELD_KEYS["specs"], "qty": PO_FIELD_KEYS["qty"],
}

