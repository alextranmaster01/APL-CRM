# TỰ SINH: python web/api/_extract.py streamlit_app.py parse_ecus_declaration allocate_freight > web/api/_ecus.py (+ import pandas) – KHÔNG sửa tay.
import pandas as pd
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

_DECL_CUR = re.compile(r"\b(USD|VND|CNY|RMB|EUR|JPY|KRW|HKD|SGD|TWD)\b")

def _vn_num(s):
    """'5.136.000' / '6.937,8' / '0,02' / '8%' -> float; không phải số -> None."""
    s = safe_str(s).strip().rstrip("%").strip()
    if not re.fullmatch(r"-?\d[\d.]*(,\d+)?", s): return None
    try: return float(s.replace(".", "").replace(",", "."))
    except ValueError: return None

def parse_ecus_declaration(data):
    """File tờ khai ECUS (Excel 'ToKhaiHQ7N/7X') -> (header, lines). Đọc theo NHÃN, không theo ô cố định."""
    raw = pd.read_excel(io.BytesIO(data), header=None, dtype=str, sheet_name=0)
    rows = [[safe_str(c).strip() for c in r if safe_str(c).strip() and safe_str(c).strip().lower() != "nan"] for r in raw.itertuples(index=False)]
    def after(cells, label, num=False, last=False):
        for i, c in enumerate(cells):
            if c.startswith(label):
                rest = [x for x in cells[i + 1:] if x not in ("-", "/")]
                if num: rest = [v for v in (_vn_num(x) for x in rest) if v is not None]
                return (rest[-1] if last else rest[0]) if rest else None
        return None
    h = {"kind": "IMP" if rows and rows[0] and rows[0][0].startswith("<IMP") else "EXP"}
    lines, cur, party, sub, tax = [], None, None, None, ""
    for i, cells in enumerate(rows):
        if not cells: continue
        if re.fullmatch(r"<\d+>", cells[0]):
            cur = {"line_no": int(cells[0][1:-1]), "import_tax_rate": 0.0, "import_tax": 0.0, "vat_rate": 0.0, "vat": 0.0}
            lines.append(cur); sub = None; continue
        first = cells[0]
        if cur is None:                                    # ---- phần đầu tờ khai
            if first.startswith("Người nhập khẩu"): party = "importer"
            elif first.startswith("Người xuất khẩu"): party = "exporter"
            elif first.startswith(("Người ủy thác", "Đại lý")): party = None
            elif party and first == "Tên" and len(cells) > 1: h.setdefault(party, cells[1])
            elif party and first == "Mã" and len(cells) > 1: h.setdefault(party + "_tax", cells[1])
            for key, label, kw in (("decl_no", "Số tờ khai", {}), ("reg_date", "Ngày đăng ký", {}), ("invoice_date", "Ngày phát hành", {}),
                                   ("gross_kg", "Tổng trọng lượng hàng", {"num": True}), ("customs_value_vnd", "Tổng trị giá tính thuế", {"num": True, "last": True}),
                                   ("release_date", "Ngày cấp phép", {}), ("type_code", "Mã loại hình", {})):
                if key not in h and (v := after(cells, label, **kw)) is not None: h[key] = v
            if "invoice_value" not in h and (v := after(cells, "Tổng trị giá hóa đơn", num=True, last=True)) is not None:
                h["invoice_value"] = v; m = _DECL_CUR.search(" ".join(cells)); h["currency"] = m[1] if m else ""
            if "invoice_no" not in h and (v := after(cells, "Số hóa đơn")) is not None and h["kind"] == "IMP": h["invoice_no"] = v
            if "Thuế NK" in " ".join(cells): h["import_tax"] = after(cells[cells.index(next(c for c in cells if "Thuế NK" in c)):], "", num=True) or 0.0
            if "Thuế GTGT" in " ".join(cells): h["vat"] = after(cells[cells.index(next(c for c in cells if "Thuế GTGT" in c)):], "", num=True) or 0.0
            if "Tỷ giá tính thuế" in cells: h["fx_rate"] = after(cells, "Tỷ giá tính thuế", num=True, last=True) or 0.0
            if first == "Số vận đơn" and "bill_no" not in h:
                v = after(cells, "Số vận đơn") or (rows[i + 1][1] if i + 1 < len(rows) and len(rows[i + 1]) > 1 else "")
                if re.fullmatch(r"[A-Z0-9\-]{6,}", safe_str(v)): h["bill_no"] = v
            continue
        # ---- từng dòng hàng
        if first.startswith("Mã số hàng hóa"): cur.setdefault("hs_code", after(cells, "Mã số hàng hóa") or "")
        elif first.startswith("Mô tả hàng hóa"): cur.setdefault("description", after(cells, "Mô tả hàng hóa") or "")
        elif first.startswith("Số lượng (1)"): cur["qty"] = _vn_num(after(cells, "Số lượng (1)")) or 0.0; cur["uom"] = after(cells, "Số lượng (1)", last=True) or ""
        elif first.startswith("Trị giá hóa đơn"):
            cur["invoice_value"] = _vn_num(cells[1]) or 0.0 if len(cells) > 1 else 0.0
            cur["unit_price"] = after(cells, "Đơn giá hóa đơn", num=True) or 0.0
        elif first.startswith("Trị giá tính thuế") and sub in (None, "duty") and "customs_value_vnd" not in cur:
            cur["customs_value_vnd"] = _vn_num(cells[1]) or 0.0 if len(cells) > 1 else 0.0
        elif first.startswith(("Thuế nhập khẩu", "Thuế xuất khẩu")): sub = "duty"
        elif first.startswith("Thuế và thu khác"): sub = "other"
        elif sub == "other" and len(cells) > 1 and cells[1] == "Tên": tax = cells[2] if len(cells) > 2 and not cells[2].startswith("Mã áp dụng") else ""
        elif first.startswith("Thuế suất"):
            pct = next((_vn_num(c) for c in cells if c.endswith("%")), None)
            if pct is not None:
                if sub == "duty": cur["import_tax_rate"] = pct
                elif sub == "other" and "GTGT" in tax: cur["vat_rate"] = pct
        elif first.startswith("Số tiền thuế") and not first.startswith("Số tiền thuế chậm"):
            v = _vn_num(cells[1]) if len(cells) > 1 else None
            if v is not None:
                if sub == "duty": cur["import_tax"] = v
                elif sub == "other" and "GTGT" in tax: cur["vat"] = v
    for k in ("reg_date", "release_date", "invoice_date"): h[k] = safe_str(h.get(k))[:10] if parse_date(safe_str(h.get(k))[:10]) else ""
    if not re.fullmatch(r"\d{9,}", safe_str(h.get("decl_no"))): h["decl_no"] = ""      # bản nháp / xác nhận chưa có số tờ khai
    h["type_code"] = safe_str(h.get("type_code")).split()[0] if h.get("type_code") else ""
    for k in ("import_tax", "vat", "fx_rate", "gross_kg", "invoice_value", "customs_value_vnd"): h[k] = float(h.get(k) or 0.0)
    h["n_lines"] = len(lines)
    return h, lines

def allocate_freight(lines, total_cost, gross_kg=0.0):
    """Chia cước + phí lô xuống từng dòng theo KG ước tính (est_kg); dòng chưa có kg -> ước theo tỷ trọng trị giá × tổng kg (anh Alex 30/10)."""
    val = sum(to_float(l.get("customs_value_vnd")) or to_float(l.get("invoice_value")) for l in lines) or 1.0
    for l in lines:
        if not to_float(l.get("est_kg")):
            l["est_kg"] = round((gross_kg or 1.0) * (to_float(l.get("customs_value_vnd")) or to_float(l.get("invoice_value"))) / val, 4)
    kg = sum(to_float(l["est_kg"]) for l in lines) or 1.0
    for l in lines: l["freight_vnd"] = round(to_float(total_cost) * to_float(l["est_kg"]) / kg)
    return lines

