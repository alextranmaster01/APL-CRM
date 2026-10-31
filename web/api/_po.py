# TỰ SINH: python web/api/_extract_q.py streamlit_app.py --stub audit,cust_db,cust_name,cust_opts,fetch_all_rows,is_service,load_data,local_parse_money,np,pd,po_read_quote_history,st,supabase read_po_file po_customer_quote_history po_stock_match build_alias_index lookup_sku kho_buy_vnd guess_category is_epe_customer vat_opt po_file_date fmt_num fmt_dmy match_triple_then_code get_history_config get_history_payload get_history_line get_deep_history_info po_history_stock_supplier kho_latest_buy CAT_COL TAX_PCT_COL PRODUCT_CATS > web/api/_po.py – KHÔNG sửa tay.
import re, io, math, json
from datetime import datetime, date, timedelta
from _po_stub import *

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

def fmt_num(x):
    try:
        if x is None: return "0"
        val = float(x)
        if val != val: return "0"          # NaN -> '0' (trước đây hiện chữ 'nan')
        if val.is_integer(): return "{:,.0f}".format(val)
        else:
            s = "{:,.3f}".format(val)
            return s.rstrip('0').rstrip('.')
    except: return "0"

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

def po_customer_quote_history(rows, customer, preferred_quote=""):
    rows = [r for r in rows if norm_key(r.get("customer")) == norm_key(customer)]
    return sorted(rows, key=lambda r: (
        bool(preferred_quote and safe_str(r.get("quote_no")) == preferred_quote),
        safe_str(r.get("date"))[:10], safe_str(r.get("created_at")),
        to_float(r.get("id")), safe_str(r.get("history_id"))), reverse=True)

def fmt_dmy(iso):
    d = parse_date(iso)
    return d.strftime("%d/%m/%Y") if d else safe_str(iso)

PRODUCT_CATS = ["Machine", "Spare part", "Service", "Solution", "Consumable", "Khác"]

CAT_COL = "Loại hàng"

def guess_category(row, is_service=False):
    """Đoán loại hàng khi chưa chọn: báo giá Sửa chữa & Dịch vụ hoặc mã MISA DV... -> Service; còn lại để trống (người bán chọn)."""
    return "Service" if is_service or safe_str(row.get("SKU")).upper().startswith("DV") else ""

def build_alias_index():
    """norm(mã bí danh) -> [(sku, partner, code_type)] từ crm_item_aliases + chính mã SKU."""
    idx = {}
    for a in fetch_all_rows("crm_item_aliases"):
        if safe_str(a.get("alias_code")) and safe_str(a.get("sku")):
            idx.setdefault(norm_key(a["alias_code"]), []).append((safe_str(a["sku"]).upper(), safe_str(a.get("partner")), safe_str(a.get("code_type"))))
    for it in fetch_all_rows("crm_items"):
        if safe_str(it.get("sku")): idx.setdefault(norm_key(it["sku"]), []).append((safe_str(it["sku"]).upper(), "", "SKU"))
    return idx

def lookup_sku(alias_idx, codes, customer=""):
    """Tìm mã chuẩn từ các mã trên RFQ/PO. Ưu tiên bí danh của chính khách đó (IMV CODE của IMV), rồi bí danh chung."""
    for c in codes:
        hits = alias_idx.get(norm_key(c), [])
        mine = [h for h in hits if h[1].lower() == safe_str(customer).lower()]
        if mine: return mine[0][0]
    for c in codes:
        skus = {h[0] for h in alias_idx.get(norm_key(c), [])}
        if len(skus) == 1: return next(iter(skus))
    return ""

def vat_opt(v):
    """Chuẩn hóa % VAT về 1 trong 3 lựa chọn 0 / 8 / 10."""
    n = parse_number(v, 0.0)
    return "10" if n >= 9 else "8" if n >= 4 else "0"

def customer_info(cust_name):
    for r in fetch_all_rows("crm_customers"):
        if safe_str(r.get("short_name")).lower() == safe_str(cust_name).lower(): return r
    return {}

def is_epe_customer(cust_name):
    return safe_str(customer_info(cust_name).get("is_epe")).upper() in ("Y", "YES", "TRUE", "1", "X", "CÓ", "CO")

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

def kho_buy_vnd(r):
    rmb, rate = to_float(r.get("buying_price_rmb")), to_float(r.get("exchange_rate"))
    return rmb * rate if rmb > 0 and rate > 0 else to_float(r.get("buying_price_vnd"))

def find_soffice():
    """LibreOffice để đổi Excel -> PDF: Windows (cài sẵn) hoặc Linux/Streamlit Cloud (packages.txt: libreoffice-calc-nogui)."""
    import shutil, os as _os
    for c in [shutil.which("soffice"), shutil.which("libreoffice"), r"C:\Program Files\LibreOffice\program\soffice.exe",
              r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"]:
        if c and _os.path.exists(c): return c
    return None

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

def _norm_header(v):
    return norm_key(v)

def _map_header_row(cells):
    """Map cột theo ĐỘ ƯU TIÊN tên cột (vd có cả 'Item code' và 'Item No.' thì lấy 'Item code' làm mã)."""
    norm = []
    for c in cells:
        s = safe_str(c)
        norm.append({norm_key(s), norm_key(re.sub(r"\(.*?\)", "", s))} - {""})
    m, used = {}, set()
    for field, keys in PO_FIELD_KEYS.items():
        for k in keys:
            idx = next((i for i, hs in enumerate(norm) if k in hs and i not in used), None)
            if idx is not None: m[field] = idx; used.add(idx); break
    # Tên cột dài (form RFQ/báo giá NEXGA: 'Item Description & Detailed Specifications', 'Est. Qty', 'Specs/Part number') -> khớp đầu/cuối tên
    for field, test in (("name", lambda h: h.startswith(("itemdescription", "description", "itemname"))),
                        ("specs", lambda h: h.startswith(("specs", "specification"))), ("qty", lambda h: h.endswith("qty"))):
        if field in m: continue
        idx = next((i for i, hs in enumerate(norm) if i not in used and any(test(h) for h in hs)), None)
        if idx is not None: m[field] = idx; used.add(idx)
    return m

TERMS_RE = re.compile(r"^\W*(bảo hành|bao hanh|warranty|guarantee|giao hàng|địa điểm giao|nơi giao|thời gian giao|delivery|"
                      r"thời hạn thanh toán|hình thức thanh toán|điều khoản thanh toán|thanh toán|payment|hiệu lực|validity|valid|"
                      r"điều kiện|xuất xứ|origin|ghi chú|lưu ý|note|remark|giá trên|giá chưa|price (?:is|are|excl|incl))\b[^:：]{0,40}[:：]", re.I)

def is_terms_line(code, name, specs=""):
    """'Bảo hành: 12 tháng', 'Giao hàng tại: Giao hàng tận nơi'… -> True (điều kiện đi kèm, không đưa vào bảng báo giá)."""
    text = " ".join(safe_str(v) for v in (code,name,specs)).strip()
    if not text: return False
    plain = norm_key(text)
    primary=norm_key(safe_str(code) or safe_str(name) or safe_str(specs))
    if primary in {"vat","leadtime","deliverytime","warranty","baohanh","giaohang","payment","paymentterms","dap","ddp","exw","fob","cif","fca","cpt","cip","dpu"}:return True
    if plain in {"dap","ddp","exw","fob","cif","fca","cpt","cip","dpu"}: return True
    if re.match(r"^vat\s+(?:not|incl|excl|exclud|includ)",text,re.I):return True
    if re.match(r"^(?:vat|lead\s*time|delivery\s*time|warranty|bảo hành|thời gian giao hàng)\s*(?:[:：]|\d|$)",text,re.I):return True
    if re.match(r"^(within\s+\d+\s+(?:working\s+)?days?\s+from\b|payment\s*(?:terms?|:)|terms\s*(?:&|and)\s*conditions|authorized\s+signature|thank\s+you\s+for\s+your\s+business)",text,re.I): return True
    return not safe_str(code) and bool(TERMS_RE.match(safe_str(name) or safe_str(specs)))

HDR_WORDS = {k for ks in PO_FIELD_KEYS.values() for k in ks} | {"no", "stt", "item", "partname"}

def table_to_po_lines(raw_rows):
    """raw_rows: list các dòng (list ô). Trả về (DataFrame chuẩn, thông tin header)."""
    def code_cols(row, used):
        """Mọi cột mã khác: 'HEV CODE', 'IMV CODE', 'Customer P/N', 'Mã KH'... (giữ nguyên tên cột làm nhãn)."""
        out = []
        for i, c in enumerate(row):
            k = norm_key(c)
            if i in used or not k: continue
            if k.endswith("code") or k.endswith("pn") or k.endswith("partno") or safe_str(c).strip().lower().startswith("mã"):   # không bắt 'Maker', 'Material'
                out.append((i, safe_str(c).replace("\n", " ").strip()))
        return out
    hdr_idx, hmap, extra = None, {}, []
    for i, row in enumerate(raw_rows[:40]):
        m = _map_header_row(row)
        ex = code_cols(row, set(m.values()))
        if "code" not in m and ex: m["code"] = ex[0][0]                 # không có cột 'Item code' -> lấy cột mã đầu tiên (vd HEV CODE)
        if ("code" in m or "name" in m or "specs" in m) and "qty" in m:
            hdr_idx, hmap = i, m
            main_lbl = safe_str(row[m["code"]]).replace("\n", " ").strip() if "code" in m else ""
            extra = [(j, lbl) for j, lbl in code_cols(row, set(m.values()))]
            if main_lbl: extra = [(m["code"], main_lbl)] + extra
            break
    if hdr_idx is None: return pd.DataFrame(), {}
    # Specs = Part number (user 24/10): cột Part No / P/N chưa dùng làm Specs -> đưa vào Specs (vẫn giữ làm mã nếu không có cột mã khác)
    PN_KEYS = ("partnumber", "partno", "partnum", "pn")
    hrow = raw_rows[hdr_idx]
    pn_col = None if "specs" in hmap else next((j for j, c in enumerate(hrow) if norm_key(c) in PN_KEYS or norm_key(re.sub(r"\(.*?\)", "", safe_str(c))) in PN_KEYS), None)
    out = []
    for row in raw_rows[hdr_idx + 1:]:
        get = lambda f: safe_str(row[hmap[f]]) if f in hmap and hmap[f] < len(row) else ""
        code, name, specs = get("code"), get("name"), get("specs")
        if pn_col is not None and pn_col < len(row) and not specs: specs = safe_str(row[pn_col])
        codes = {lbl: safe_str(row[j]) for j, lbl in extra if j < len(row) and safe_str(row[j])}
        if any(norm_key(x).startswith(("total", "grandtotal", "tongcong")) for x in row) and not to_float(get("qty")) and not specs: break   # dòng TOTAL -> hết bảng hàng
        if not (code or name or specs or codes): continue          # dòng tổng / dòng trống / chữ ký
        if all(norm_key(x) in HDR_WORDS for x in (code, name, specs) if x): continue      # tiêu đề bảng lặp lại (sang trang)
        if any(_norm_header(x) in ("total", "tongcong", "tong", "subtotal", "grandtotal", "vat", "cong")
               or _norm_header(x).startswith(("grandtotal", "subtotal", "tongcong")) for x in (code, name, specs)): continue
        qty, price, amt = to_float(get("qty")), to_float(get("unit_price")), to_float(get("amount"))
        if is_terms_line(code, name, specs): continue
        if price == 0 and amt > 0 and qty > 0: price = round(amt / qty, 2)     # PO chỉ ghi Thành tiền
        out.append({"code": code, "name": name, "specs": specs, "qty": qty,
                    "unit_price": price, "po_no": re.sub(r"^(số|so|no)\s*[:.]\s*", "", get("po_no"), flags=re.I).strip(),
                    "customer": get("customer"), "leadtime": get("leadtime"), "po_date": get("po_date"), "codes": codes})
    return pd.DataFrame(out), hmap

def po_file_date(vals):
    """Ngày PO đầu tiên đọc được trong cột 'PO date' của file (chuỗi / serial Excel) -> date, không có -> None."""
    for v in vals:
        s = safe_str(v)
        d = parse_po_date(s) or (parse_po_date(to_float(s)) if re.fullmatch(r"\d{5}(\.0+)?", s) else None)
        if d: return d
    return None

def wrap_join(a, b):
    """Nối 2 mảnh chữ bị xuống dòng trong 1 ô: mã/specs bị cắt giữa chừng ('N5100548' + '43AA=VQ') nối liền, chữ thường cách 1 dấu cách."""
    a, b = safe_str(a).strip(), safe_str(b).strip()
    if not a or not b: return a or b
    ta, tb = a.split()[-1], b.split()[0]
    glue = ta[-1] in "-=/_.+:#" or tb[0] in "-=/_.+:#" or (re.search(r"\d", ta) and re.search(r"\d", tb) and len(ta) >= 4)
    return a + ("" if glue else " ") + b

def wrap_cell(v):
    """Ô bảng PDF/Word có xuống dòng ('\n') -> 1 dòng (mã bị cắt giữa chừng nối liền)."""
    out = ""
    for part in safe_str(v).splitlines(): out = wrap_join(out, part)
    return out

PO_TOTAL_RE = re.compile(r"^(?:(?:sub\s*|grand\s*)?total\b|vat\s*(?:[(:%\d]|$|not\b|incl|excl)|tổng|cộng\b|amount\s+in\s+words|bằng chữ)", re.I)

def _pdf_words_rows(page, gap=5.0):
    """Bảng PDF không kẻ khung: gom chữ thành dòng, gom chữ sát nhau thành ô, rồi xếp ô vào cột theo tọa độ dòng tiêu đề.
    1 dòng hàng có ô xuống nhiều dòng (mã/specs dài) -> gộp lại 1 dòng (user 30/10): dòng mới bắt đầu ở dòng có STT
    (không có cột STT thì dòng có Q'ty) hoặc sau đường kẻ ngang; gặp dòng Tổng/VAT/điều khoản -> hết bảng."""
    words = sorted(page.extract_words() or [], key=lambda w: (w["top"], w["x0"]))
    lines = []
    for w in words:                                            # gom theo khoảng cách dọc (không cắt cứng theo top/3)
        if lines and abs(w["top"] - lines[-1]["top"]) <= 3:
            lines[-1]["ws"].append(w); lines[-1]["bottom"] = max(lines[-1]["bottom"], w["bottom"])
        else: lines.append({"top": w["top"], "bottom": w["bottom"], "ws": [w]})
    try: rules = sorted(e["top"] for e in page.edges if e.get("orientation") == "h" and e["x1"] - e["x0"] > 60)
    except Exception: rules = []
    rows, col_x, hmap, stt, cur, nums = [], None, {}, None, None, set()
    for ln in lines:
        cells = []
        for w in sorted(ln["ws"], key=lambda w: w["x0"]):
            if cells and w["x0"] - cells[-1]["x1"] < gap:
                cells[-1]["text"] += " " + w["text"]; cells[-1]["x1"] = w["x1"]
            else: cells.append({"x0": w["x0"], "x1": w["x1"], "text": w["text"]})
        if col_x is None:
            m = _map_header_row([c["text"] for c in cells])
            if ("code" in m or "name" in m) and "qty" in m:
                col_x = [c["x0"] for c in cells]; rows.append([c["text"] for c in cells]); hmap = m
                stt = next((i for i, c in enumerate(cells) if norm_key(c["text"]) in ("", "no", "stt", "sn", "nr") and i not in m.values()), None)
                if stt is not None and norm_key(cells[stt]["text"]) == "" and cells[stt]["text"].strip() != "#": stt = None
                nums = {m[f] for f in ("qty", "unit_price", "amount") if f in m}
            continue
        row = [""] * len(col_x)
        for c in cells:   # cột = cột tiêu đề chồng lấn nhiều nhất (số canh phải dài hơn tiêu đề không bị lệch sang cột trái)
            ov = [min(c["x1"], col_x[i + 1] if i + 1 < len(col_x) else 1e9) - max(c["x0"], x) for i, x in enumerate(col_x)]
            idx = max(range(len(col_x)), key=lambda i: ov[i]) if max(ov) > 0 else max([i for i, x in enumerate(col_x) if x <= c["x0"] + 3] or [0])
            row[idx] = (row[idx] + " " + c["text"]).strip()
        txt = " ".join(x for x in row if x)
        if PO_TOTAL_RE.match(txt) or is_terms_line("", txt): break     # hết bảng hàng (Tổng / VAT / điều khoản)
        anchor = bool(row[stt]) if stt is not None else bool(row[hmap["qty"]])
        ruled = cur is not None and any(cur["bottom"] - 1 <= y <= ln["top"] + 1 for y in rules)
        if cur is None or ruled or (anchor and cur["anchor"]):
            cur = {"row": row, "anchor": anchor, "bottom": ln["bottom"]}; rows.append(row)
        else:                                                  # dòng chữ xuống dòng của dòng hàng phía trên -> nối vào
            for i, v in enumerate(row):     # ô số (STT, SL, giá, tiền) đã có thì giữ, không nối chữ số
                cur["row"][i] = cur["row"][i] if cur["row"][i] and (i == stt or i in nums) else wrap_join(cur["row"][i], v)
            cur["anchor"] = cur["anchor"] or anchor; cur["bottom"] = ln["bottom"]
    return rows

OCR_UNITS = r"EA|PCS|PC|SET|SETS|UNIT|UNITS|CÁI|CAI|BỘ|BO|CHIẾC|CHIEC|M|MET|MÉT|KG|ROLL|BOX|HỘP|HOP|CUỘN|CUON|PAIR|LOT|TẤM|TAM|CÂY|CAY"

OCR_NUM = r"\d{1,3}(?:[.,]\d{3})+|\d+"

OCR_ROW_RE = re.compile(rf"(?P<qty>\d+(?:[.,]\d+)?)\s*[|\]\[!l}}{{)(:;'\"]{{0,2}}\s*(?P<unit>{OCR_UNITS})\b[^\d]{{0,6}}(?P<price>{OCR_NUM})\s*[^\d]{{0,6}}(?P<amt>{OCR_NUM})\s*\S{{0,3}}$", re.I)

OCR_CODE_RE = re.compile(r"(?<![\w_])([A-Za-z0-9>]{3,}(?:-[A-Za-z0-9ịỊ]{2,}){1,3})(?![\w_])")

def find_tesseract():
    """Tìm tesseract: secrets 'tesseract_cmd' -> thư mục cài mặc định Windows -> PATH (Linux/Streamlit Cloud)."""
    import shutil, os as _os
    cands = []
    try: cands.append(str(st.secrets.get("tesseract_cmd", "")))
    except Exception: pass
    cands += [r"C:\Program Files\Tesseract-OCR\tesseract.exe", r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe", shutil.which("tesseract") or ""]
    return next((c for c in cands if c and _os.path.exists(c)), None)

def _ocr_num(s): return float(re.sub(r"[.,](?=\d{3}\b)", "", s).replace(",", "."))

def _ocr_variants(pil_img):
    """Các cách xử lý ảnh khác nhau (mỗi cách đọc tốt dòng khác nhau) -> dùng để 'bỏ phiếu'."""
    import numpy as _np
    from PIL import Image as _Image
    rgb = _np.asarray(pil_img.convert("RGB"))
    gray = _np.asarray(pil_img.convert("L"))
    def otsu(a):
        hist = _np.bincount(a.ravel(), minlength=256).astype(float); tot = a.size
        w = _np.cumsum(hist); mu = _np.cumsum(hist * _np.arange(256)); mt = mu[-1]
        with _np.errstate(divide="ignore", invalid="ignore"):
            sb = (mt * w / tot - mu) ** 2 / (w * (tot - w))
        th = int(_np.nanargmax(sb)); return _Image.fromarray(((a > th) * 255).astype(_np.uint8))
    yield otsu(gray)                                  # nhị phân: bỏ nền xám
    yield otsu(rgb.max(axis=2).astype(_np.uint8))     # bỏ màu con dấu đỏ/xanh
    yield _Image.fromarray(gray)

def _code_shape(c): return re.sub(r"[A-Z]", "A", re.sub(r"\d", "9", c))

def _snap_code_to_shape(c, shape):
    """Sửa lỗi OCR theo 'dạng mã' chung: O->0, I->1, S->5... ở vị trí số và ngược lại; thêm lại dấu '-'."""
    raw = re.sub(r"[^A-Z0-9]", "", c.upper()); flat = shape.replace("-", "")
    if len(raw) != len(flat): return None
    to_d = {"O": "0", "D": "0", "Q": "0", "I": "1", "L": "1", "Z": "2", "S": "5", "B": "8", "G": "6", "T": "7"}
    to_a = {v: k for k, v in {"O": "0", "I": "1", "S": "5", "B": "8", "Z": "2", "G": "6"}.items()}
    out = []
    for ch, s in zip(raw, flat):
        if s == "9": ch = to_d.get(ch, ch)
        else: ch = to_a.get(ch, ch)
        if (s == "9") != ch.isdigit(): return None
        out.append(ch)
    res, k = "", 0
    for s in shape:
        if s == "-": res += "-"
        else: res += out[k]; k += 1
    return res

def ocr_po_images(images, known_codes=None, lang=None):
    """OCR ảnh PO -> (DataFrame dòng hàng, thông báo). Nhận dòng hàng theo cụm SL-ĐVT-Đơn giá-Thành tiền,
    chỉ giữ dòng có SL x Đơn giá = Thành tiền; nhiều cách xử lý ảnh bỏ phiếu chọn mã hàng; đối chiếu dòng TOTAL."""
    import difflib
    try: import pytesseract
    except ImportError: return pd.DataFrame(), "⚠️ Chưa cài pytesseract (pip install pytesseract) nên chưa OCR được."
    cmd = find_tesseract()
    if not cmd: return pd.DataFrame(), "⚠️ Chưa cài Tesseract OCR trên máy chủ (Windows: C:\\Program Files\\Tesseract-OCR; Streamlit Cloud: thêm 'tesseract-ocr' và 'tesseract-ocr-vie' vào packages.txt)."
    pytesseract.pytesseract.tesseract_cmd = cmd
    if lang is None:
        try: lang = "vie+eng" if "vie" in pytesseract.get_languages(config="") else "eng"
        except Exception: lang = "eng"
    rows, order, total, first_text = {}, [], None, ""
    def _all_variants(img):
        yield from _ocr_variants(img)
        # Vòng 2 (chỉ khi chưa khớp TOTAL): phóng to ảnh -> đọc được thêm dòng chữ nhỏ/bị dấu đè
        from PIL import Image as _Image
        big = img.resize((int(img.width * 1.35), int(img.height * 1.35)), _Image.LANCZOS)
        yield from _ocr_variants(big)
    for page_no, img in enumerate(images):
        for vi, vimg in enumerate(_all_variants(img)):
            txt = pytesseract.image_to_string(vimg, lang=lang, config="--psm 6")
            if page_no == 0 and vi == 0: first_text = txt
            for line in txt.splitlines():
                line = line.strip()
                mt = re.search(rf"^(?:SUB\s*)?TOTAL\s*[:]?\s*({OCR_NUM})\s*$", line, re.I)
                if mt and total is None: total = _ocr_num(mt.group(1))
                m = OCR_ROW_RE.search(line)
                if not m: continue
                q, p, a = _ocr_num(m["qty"]), _ocr_num(m["price"]), _ocr_num(m["amt"])
                if q <= 0 or abs(q * p - a) > max(1.0, a * 0.0005): continue     # kiểm tra chéo
                key = (page_no, q, p, a)
                head = line[:m.start()]
                codes = [c.upper() for c in OCR_CODE_RE.findall(head) if "_" not in c]
                if key not in rows:
                    rows[key] = {"codes": [], "head": head, "unit": m["unit"]}; order.append(key)
                rows[key]["codes"] += codes
            got = sum(k[3] for k in rows)
            all_shapes = [_code_shape(c) for r in rows.values() for c in r["codes"] if re.search(r"\d", c)]
            dom = max(set(all_shapes), key=all_shapes.count) if all_shapes else None
            codes_ok = (not dom) or all(any(_code_shape(c) == dom for c in r["codes"]) or
                                        any(_snap_code_to_shape(c, dom) for c in r["codes"]) for r in rows.values())
            if total and abs(got - total) < 1 and codes_ok and vi >= 0 and page_no == len(images) - 1:
                break   # đủ dòng, tổng khớp, mã hợp lệ -> dừng sớm cho nhanh
    if not rows:
        return pd.DataFrame(), "⚠️ OCR không nhận ra dòng hàng nào (ảnh mờ/nghiêng?). Hãy dùng file Excel của PO."
    all_shapes = [_code_shape(c) for r in rows.values() for c in r["codes"] if re.search(r"\d", c)]
    dom = max(set(all_shapes), key=all_shapes.count) if all_shapes else None
    # known_codes: list mã hoặc list (mã, đơn giá đã báo) -> {mã_phẳng: (mã, {giá})}
    known = {}
    for k in (known_codes or []):
        code_k, price_k = (k if isinstance(k, (tuple, list)) else (k, None))
        if not safe_str(code_k): continue
        ent = known.setdefault(re.sub(r"[^A-Z0-9]", "", str(code_k).upper()), (str(code_k), set()))
        if price_k: ent[1].add(round(float(price_k)))
    out = []
    for key in order:
        r = rows[key]; votes = {}
        for c in r["codes"]:
            if dom and _code_shape(c) == dom: votes[c] = votes.get(c, 0) + 2        # đọc đúng nguyên dạng: 2 phiếu
            elif dom:
                fixed = _snap_code_to_shape(c, dom)
                if fixed: votes[fixed] = votes.get(fixed, 0) + 1                    # phải sửa lỗi OCR: 1 phiếu
        if not votes:
            for c in r["codes"]:
                if re.search(r"\d", c): votes[c] = votes.get(c, 0) + 1
        code = max(votes, key=votes.get) if votes else ""
        # Khớp gần đúng với mã đã có trong Kho/Lịch sử báo giá – THẬN TRỌNG vì mã 'anh em' (…-003 / …-004) rất giống nhau
        if code and known:
            flat = re.sub(r"[^A-Z0-9]", "", code)
            if flat in known: code = known[flat][0]
            else:
                sims = sorted(((difflib.SequenceMatcher(None, flat, kf).ratio(), kf) for kf in known), reverse=True)
                same_price = [kf for s, kf in sims if s >= 0.8 and round(key[2]) in known[kf][1]]
                exact_votes = sum(1 for c in r["codes"] if dom and _code_shape(c) == dom and c == code)
                if same_price: code = known[same_price[0]][0]                         # giống mã + trùng đơn giá đã báo
                elif sims and sims[0][0] >= 0.9 and exact_votes == 0 and (len(sims) == 1 or sims[1][0] < sims[0][0] - 0.05):
                    code = known[sims[0][1]][0]                                        # mã OCR yếu, chỉ 1 ứng viên rõ ràng
        name = r["head"]
        for c in r["codes"]: name = name.replace(c, " ").replace(c.lower(), " ")
        name = re.sub(r"\b[A-Z]{2,}\d{6,}_?\w*", " ", name)            # bỏ Req.No (SMD1061524118_D001...)
        name = re.sub(r"[|\[\]{}_()]+", " ", name)
        keep = []
        for tok in name.split():
            t_up = tok.upper()
            if re.fullmatch(r"D\d{3}", t_up): continue                    # đuôi Req.No bị xuống dòng (D001)
            if len(re.sub(r"\W", "", tok)) <= 1 and not keep: continue    # rác 1 ký tự ở đầu
            if re.fullmatch(r"\d{1,3}", tok) and not keep: continue       # số thứ tự dòng
            if code and re.search(r"\d", tok) and "-" in tok and difflib.SequenceMatcher(None, t_up, code).ratio() >= 0.45: continue  # mảnh mã đọc lỗi
            keep.append(tok)
        name = re.sub(r"\s{2,}", " ", " ".join(keep)).strip(" -—:;,.?")
        out.append({"code": code, "name": name, "specs": "", "qty": key[1], "unit_price": key[2], "po_no": "",
                    "customer": "", "leadtime": "", "amount": key[3], "ocr": True})
    df = pd.DataFrame(out)
    # Số PO & bên mua từ phần đầu trang
    m = re.search(r"P\.?\s*O\.?\s*(?:No|Number|số)\.?\s*[:#]?\s*([A-Z0-9][A-Z0-9/\-_.]{3,})", first_text, re.I)
    if m: df["po_no"] = m.group(1).strip(" .")
    mb = re.search(r"(?:Buyer|Bên mua|Purchaser)\s*[:]?\s*(.+)", first_text, re.I)
    if mb: df["customer"] = mb.group(1).strip()
    got = df["amount"].sum()
    if total:
        msg = (f"🔎 OCR đọc {len(df)} dòng – tổng {fmt_num(got)} KHỚP dòng TOTAL trên PO. Vẫn nên rà lại mã/tên hàng."
               if abs(got - total) < 1 else
               f"⚠️ OCR đọc {len(df)} dòng – tổng {fmt_num(got)} ≠ TOTAL trên PO {fmt_num(total)} → có dòng bị sót, hãy kiểm tra & bổ sung tay.")
    else:
        msg = f"🔎 OCR đọc {len(df)} dòng (tổng {fmt_num(got)}; không thấy dòng TOTAL để đối chiếu) – hãy rà lại."
    return df.drop(columns=["amount"]), msg

def pdf_to_images(data, dpi=300, max_pages=5):
    import pdfplumber
    imgs = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for pg in pdf.pages[:max_pages]:
            imgs.append(pg.to_image(resolution=dpi).original.convert("RGB"))
    return imgs

def office_po_pdf(data,extension):
    import subprocess,tempfile
    from pathlib import Path
    if extension not in (".doc",".docx",".odt",".rtf"):return None
    exe=find_soffice()
    if not exe:return None
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder);src=root/('po'+extension);src.write_bytes(data)
        result=subprocess.run([exe,"--headless","--norestore","-env:UserInstallation="+(root/'profile').as_uri(),"--convert-to","pdf","--outdir",folder,str(src)],capture_output=True,timeout=90)
        return (root/'po.pdf').read_bytes() if result.returncode==0 and (root/'po.pdf').exists() else None

def read_po_file(fobj, known_codes=None):
    """Đọc Excel/CSV/PDF(có chữ). Trả về (DataFrame dòng hàng, thông báo)."""
    name = fobj.name.lower(); data = fobj.getvalue()
    try:
        if name.endswith((".xlsx", ".xls")):
            raw = pd.read_excel(io.BytesIO(data), header=None, dtype=str).fillna("").values.tolist()
        elif name.endswith(".csv"):
            raw = pd.read_csv(io.BytesIO(data), header=None, dtype=str).fillna("").values.tolist()
        elif name.endswith((".docx",".doc",".odt",".rtf")):
            if name.endswith('.docx'):
                import zipfile,xml.etree.ElementTree as ET
                with zipfile.ZipFile(io.BytesIO(data)) as doc:
                    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
                    tree=ET.fromstring(doc.read('word/document.xml'))
                    tables=[]
                    for table in tree.findall('.//w:tbl',ns):
                        raw=[[" ".join(x for x in ("".join(t.text or '' for t in para.findall('.//w:t',ns)).strip() for para in cell.findall('.//w:p',ns)) if x) for cell in row.findall('w:tc',ns)] for row in table.findall('w:tr',ns)]
                        found,_=table_to_po_lines(raw)
                        if not found.empty:tables.append(found)
                    if tables:return pd.concat(tables,ignore_index=True),""
            converted=office_po_pdf(data,'.'+name.rsplit('.',1)[1])
            if not converted:return pd.DataFrame(),"⚠️ Chưa đọc được Word này. Có thể tải PDF/ảnh tương ứng; file gốc vẫn được giữ đính kèm."
            proxy=io.BytesIO(converted);proxy.name='po.pdf'
            return read_po_file(proxy,known_codes)
        elif name.endswith((".png", ".jpg", ".jpeg",".webp",".bmp",".tif",".tiff")):   # ảnh chụp PO -> OCR
            from PIL import Image as _Image
            try: return ocr_po_images([_Image.open(io.BytesIO(data)).convert("RGB")], known_codes)
            except Exception as e: return pd.DataFrame(), f"⚠️ Lỗi OCR ảnh {fobj.name}: {e}"
        elif name.endswith(".pdf"):
            try: import pdfplumber
            except ImportError: return pd.DataFrame(), "⚠️ Chưa cài pdfplumber (pip install pdfplumber) nên chưa đọc được PDF."
            raw, raw_words, has_text = [], [], False
            with pdfplumber.open(io.BytesIO(data)) as pdf:
                for pg in pdf.pages:
                    has_text = has_text or bool((pg.extract_text() or "").strip())
                    for t in pg.extract_tables(): raw.extend([[wrap_cell(c) for c in r] for r in t])
                    raw_words.extend(_pdf_words_rows(pg))     # bảng không kẻ khung
            if not has_text:   # PDF scan -> OCR
                try: return ocr_po_images(pdf_to_images(data), known_codes)
                except Exception as e: return pd.DataFrame(), f"⚠️ Lỗi OCR file {fobj.name}: {e}"
            df, _ = table_to_po_lines(raw)
            if df.empty: raw = raw_words
        else:
            return pd.DataFrame(), ""
    except Exception as e:
        return pd.DataFrame(), f"⚠️ Lỗi đọc file {fobj.name}: {e}"
    df, hmap = table_to_po_lines(raw)
    if df.empty and name.endswith((".xlsx", ".xls")):                 # sheet đầu không có bảng (vd sheet DIRECT ẩn của form NEXGA) -> thử sheet khác, sheet đang hiện trước
        try:
            sheets = pd.read_excel(io.BytesIO(data), header=None, dtype=str, sheet_name=None)
            order = list(sheets)
            try:
                wb = load_workbook(io.BytesIO(data), read_only=True)
                vis = {ws.title for ws in wb.worksheets if ws.sheet_state == "visible"}; act = wb.active.title if wb.active else ""; wb.close()
                order.sort(key=lambda t: (t != act, t not in vis))
            except Exception: pass
            for t in order[:12]:
                df, hmap = table_to_po_lines(sheets[t].fillna("").values.tolist())
                if not df.empty: break
        except Exception: pass
    if df.empty: return df, f"⚠️ {fobj.name}: không tìm thấy bảng hàng (cần cột Item code/Item name và Q'ty)."
    return df, ""

TAX_PCT_COL = "Thuế NK %"                 # % thuế nhập khẩu TỪNG DÒNG (ô chung = áp cho tất cả, sửa tay từng dòng được)

def po_stock_match(rows, code, name, specs, aliases=None, customer=""):
    """Resolve exact SKU/partner aliases, then canonical codes; never fuzzy-match an item."""
    key = norm_key(code)
    sku = lookup_sku(aliases or {}, [code], customer) if aliases else ""
    candidates = [r for r in rows if (sku and safe_str(r.get("sku")).upper()==sku.upper()) or
                  (key and key in {norm_key(r.get(f)) for f in ("item_code","hev_code","imv_code","specs")}) or
                  (norm_key(name) and norm_key(name)==norm_key(r.get("item_name")) and norm_key(specs)==norm_key(r.get("specs")))]
    return max(candidates,key=lambda r:(safe_str(r.get("po_date")),safe_str(r.get("created_at")),to_float(r.get("id")))) if candidates else None

def normalize_match_str(val):
    return norm_key(val)   # bỏ dấu tiếng Việt -> 'Day quay' khớp 'Dây quay'

def get_history_payload(record):
    raw = record.get("config_data")
    try:
        cfg = raw if isinstance(raw, dict) else json.loads(raw or "{}")
        return cfg if isinstance(cfg, dict) else {}
    except (TypeError, ValueError):
        return {}

def get_history_config(record):
    params = get_history_payload(record).get("params", {})
    return params if isinstance(params, dict) else {}

def get_history_line(record, target_code):
    rows = get_history_payload(record).get("full_data", [])
    if not isinstance(rows, list): return {}
    candidates = [r for r in rows if isinstance(r, dict) and normalize_match_str(r.get("Item code")) == normalize_match_str(target_code)]
    exact = [r for r in candidates if normalize_match_str(r.get("Item name")) == normalize_match_str(record.get("item_name"))
             and normalize_match_str(r.get("Specs", r.get("SPECS"))) == normalize_match_str(record.get("specs"))]
    candidates = exact or candidates
    return candidates[0] if len(candidates) == 1 else {}

def get_deep_history_info(record, target_code):
    item = get_history_line(record, target_code)
    return (safe_str(record.get("supplier_name")) or safe_str(item.get("Supplier")),
            safe_str(record.get("leadtime")) or safe_str(item.get("Leadtime")))

def po_history_stock_supplier(record, rows, code, name, specs, aliases, customer):
    # Only recover an unambiguous supplier at the quoted buying price.
    price = kho_buy_vnd(record)
    hits = [r for r in rows if safe_str(r.get("supplier_name")) and price > 0
            and abs(kho_buy_vnd(r) - price) < 0.5
            and po_stock_match([r], code, name, specs, aliases, customer)]
    suppliers = {norm_key(r.get("supplier_name")) for r in hits}
    return safe_str(hits[0].get("supplier_name")) if len(suppliers) == 1 else ""

def kho_latest_buy(rows, code, name, specs, codes=()):
    """Dòng kho có giá mua GẦN NHẤT (theo PO date, rồi ngày tạo) cho mặt hàng: khớp mã (P/N / HEV / IMV) hoặc tên + quy cách."""
    keys = {normalize_match_str(c) for c in [code, *codes] if normalize_match_str(c)}
    nn, ns = normalize_match_str(name), normalize_match_str(specs)
    cand = []
    for r in rows:
        if not (to_float(r.get("buying_price_rmb")) > 0 or to_float(r.get("buying_price_vnd")) > 0): continue
        rk = {normalize_match_str(r.get(f)) for f in ("item_code", "hev_code", "imv_code")} - {""}
        if (keys & rk) or (nn and normalize_match_str(r.get("item_name")) == nn and normalize_match_str(r.get("specs")) == ns): cand.append(r)
    return max(cand, key=lambda r: (safe_str(r.get("po_date"))[:10], safe_str(r.get("created_at")), to_float(r.get("id")))) if cand else None

def match_triple_then_code(recs, code, name, specs, code_f, name_f, specs_f, ok=lambda r: True):
    n_code, n_name, n_specs = normalize_match_str(code), normalize_match_str(name), normalize_match_str(specs)
    for h in recs:
        if (normalize_match_str(h.get(code_f)) == n_code and normalize_match_str(h.get(name_f)) == n_name
                and normalize_match_str(h.get(specs_f)) == n_specs and ok(h)):
            return h
    if n_code:
        for h in recs:   # recs đã sắp xếp mới nhất trước
            if normalize_match_str(h.get(code_f)) == n_code and ok(h): return h
    return None

