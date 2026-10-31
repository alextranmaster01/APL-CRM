# TỰ SINH: python web/api/_extract_q.py streamlit_app.py --stub fetch_all_rows,load_data,np,pd,st find_in_master note_buy_options note_similar buy_options build_master_index quote_stock_reference price_history_index find_old_price kho_buy_vnd pick_latest_buy kho_row_date quote_buy_comparison quote_purchase_context quote_buy_for_stock sub_code_check sim_line_key kho_sig fmt_dmy local_fmt_vnd > web/api/_qm.py – KHÔNG sửa tay.
import re, io, math, json
from datetime import datetime, date, timedelta
from _qm_stub import *

def _pn_norm(s): return re.sub(r"[^A-Z0-9]", "", str(s).upper())

_UNIT = r"(?:VDC|VCD|VAC|DC|AC|KVA|KW|W|V|MA|A|HZ|KHZ|MM|CM|M|PINS|PIN|KG|BAR|MPA|KPA|PSI|RPM|NM|ML|INCH|PCS|PC|EA|SET|PH|UF|NF|PF|OHM|DEG)"

_SPEC_RE = re.compile(rf"(?:{_UNIT})?\d+(?:[.,]\d+)?(?:{_UNIT})+(?:\d+(?:[.,]\d+)?(?:{_UNIT})+)*|(?:{_UNIT})+\d{{1,4}}(?:[.,]\d+)?(?:{_UNIT})*")

def is_spec_value(tok):
    """'24VDC', 'DC24V', '4.8W', '8PIN', '220VAC', '10MM', 'M8X1.25' kiểu thông số -> True (không dùng làm mã tìm ảnh)."""
    n = re.sub(r"[^A-Z0-9.,]", "", str(tok).upper())
    return bool(_SPEC_RE.fullmatch(n)) or bool(re.fullmatch(r"M\d+(?:X\d+(?:[.,]\d+)?)?", n)) \
        or bool(re.fullmatch(rf"\d+(?:[.,]\d+)?(?:X\d+(?:[.,]\d+)?)+(?:{_UNIT})?", n)) \
        or bool(re.fullmatch(r"\d+(?:AXES|AXIS|AX|CH|CHANNEL|PHASE|WAY|WAYS|PORT|PORTS|POLE|POLES|CORE|CORES|LINE|STEP|SPEED)", n))

def part_numbers(text):
    """Mã hàng dạng chuẩn trong tên/specs: có cả chữ và số, ≥5 ký tự; bỏ kích thước (1700*7*1mm) và thông số (24VDC, DC24V, 4.8W, 8PIN)."""
    out = []
    for tok in re.findall(r"[A-Za-z0-9][A-Za-z0-9\-./]{3,}[A-Za-z0-9]", str(text or "")):
        n = _pn_norm(tok)
        if len(n) >= 5 and re.search(r"[A-Z]", n) and re.search(r"\d", n) and "*" not in tok and n not in [_pn_norm(o) for o in out]:
            if not re.fullmatch(r"\d+(MM|CM|M|V|W|KW|A|HZ|MA)?", n) and not is_spec_value(tok): out.append(tok.upper())
    return out

ITEM_TYPES = {   # loại: (từ nhận ra trong tên hàng – đã bỏ dấu, từ phải có trên trang nguồn)
    "belt": (["belt", "day curoa", "bang tai", "day dai", "curoa"], ["belt", "ベルト", "皮带", "同步带"]),
    "nozzle": (["nozzle", "voi hut", "voi phun", "dau hut"], ["nozzle", "ノズル", "吸嘴"]),
    "pad": (["vacuum pad", "vaccum pad", "vacum pad", "tool hut", "num hut", "num cao su", "giac hut", "suction cup", "suction pad"], ["pad", "vacuum", "suction", "吸盘", "パッド"]),
    "sensor": (["sensor", "cam bien"], ["sensor", "photoelectric", "proximity", "fiber", "switch", "autoswitch", "photomicrosensor", "amplifier", "センサ", "传感器", "光电", "开关"]),
    "filter": (["filter", "loc"], ["filter", "element", "フィルタ", "过滤", "滤芯", "滤"]),
    "spring": (["spring", "lo xo", "gas spring"], ["spring", "damper", "スプリング", "ばね", "弹簧"]),
    "valve": (["valve", "van dien tu", "van khi", "van"], ["valve", "solenoid", "バルブ", "電磁弁", "阀"]),
    "board": (["board", "ban mach", "bo mach", "pcb", "card"], ["board", "pcb", "card", "amp", "amplifier", "基板", "板卡", "主板", "电路板"]),
    "motor": (["motor", "dong co", "servo motor"], ["motor", "servo", "モーター", "モータ", "电机", "马达"]),
    "drive": (["driver", "servo drive", "amplifier", "servo amplifier", "driver unit"], ["drive", "driver", "amplifier", "servo", "ドライバ", "アンプ", "驱动"]),
    "cylinder": (["cylinder", "xi lanh", "xylanh"], ["cylinder", "シリンダ", "气缸"]),
    "screw": (["screw", "oc", "vit", "bulong", "bolt"], ["screw", "bolt", "ねじ", "ネジ", "螺丝", "螺钉"]),
    "pulley": (["pulley", "puly", "buli", "pully"], ["pulley", "プーリ", "皮带轮", "带轮"]),
    "relay": (["relay", "ro le"], ["relay", "リレー", "继电器"]),
    "battery": (["battery", "pin nuoi", "pin lithium", "pin"], ["battery", "lithium", "バッテリ", "电池"]),
    "pump": (["pump", "bom"], ["pump", "ポンプ", "泵"]),
    "bearing": (["bearing", "vong bi", "bac dan"], ["bearing", "ベアリング", "轴承"]),
    "switch": (["button", "nut nhan", "cong tac", "switch"], ["switch", "button", "スイッチ", "开关", "按钮"]),
    "memory": (["memory", "bo nho", "ram"], ["memory", "ram", "ddr", "dimm", "内存"]),
    "feeder": (["feeder", "bo cap linh kien"], ["feeder", "フィーダ", "飞达", "供料器"]),
    "cable": (["cable", "day cap", "day dien"], ["cable", "harness", "ケーブル", "电缆", "线"]),
    "rail": (["lm guide", "linear guide", "sliding rail", "slide rail", "guide rail", "rail", "ray truot", "thanh truot", "thanh ray", "con truot"],
             ["guide", "rail", "linear", "slide", "ガイド", "导轨", "滑轨"]),
    "seal": (["packing", "gasket", "seal", "oring", "o ring", "gioang", "ron"], ["packing", "gasket", "seal", "oring", "パッキン", "シール", "密封", "垫片"]),
}

def row_item_types(row):
    """Loại hàng nhận ra từ tên hàng / specs (bỏ dấu): {'belt', 'sensor', …}."""
    t = " " + " ".join(norm_key(w) for w in re.split(r"[\s,;:()\[\]/.|\-]+", " ".join(safe_str(row.get(c)) for c in ("item_name", "specs")))) + " "
    return {k for k, (vi, _) in ITEM_TYPES.items() if any(f" {w} " in t for w in vi)}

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

def price_history_index(logs, customer, exclude_quote=""):
    """Giá đã báo cho 1 khách: khóa (SKU / mã hàng / mã khách / tên+quy cách) -> list lần báo, MỚI NHẤT trước."""
    idx = {}
    for r in logs:
        if safe_str(r.get("customer")).lower() != safe_str(customer).lower() or to_float(r.get("unit_price")) <= 0: continue
        if exclude_quote and safe_str(r.get("quote_no")) == exclude_quote: continue
        v = {"price": to_float(r.get("unit_price")), "date": safe_str(r.get("date"))[:10], "quote_no": safe_str(r.get("quote_no")),
             "ap": to_float(r.get("ap_price_vnd")), "cat": safe_str(r.get("category"))}
        keys = {"sku:" + safe_str(r.get("sku")).upper() if safe_str(r.get("sku")) else "",
                "c:" + norm_key(r.get("item_code")) if norm_key(r.get("item_code")) else "",
                "c:" + norm_key(r.get("cust_item_code")) if norm_key(r.get("cust_item_code")) else "",
                "n:" + norm_key(r.get("item_name")) + "|" + norm_key(r.get("specs")) if norm_key(r.get("item_name")) else ""} - {""}
        if not norm_key(r.get("item_code")): keys |= {"c:" + norm_key(c) for c in lead_codes(r.get("item_name"), r.get("specs"))}
        for k in keys: idx.setdefault(k, []).append(v)
    for k in idx: idx[k].sort(key=lambda v: (v["date"], v["quote_no"]), reverse=True)
    return idx

def lead_codes(*texts):
    """Mã nằm ở ĐẦU tên / specs khi file không có cột mã (RFQ AJAX: '213510\n(Vòi phun 3510)') -> ['213510'].
    Chỉ nhận token đầu có số, >= 5 ký tự, không phải thông số (24VDC, 10MM…)."""
    out = []
    for t in texts:
        m = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9\-./_]{3,}[A-Za-z0-9])(?=\s|\(|$)", safe_str(t))
        if m and re.search(r"\d", m.group(1)) and len(norm_key(m.group(1))) >= 5 and not is_spec_value(m.group(1)): out.append(m.group(1))
    return out

PN_STRONG = 8          # mã >= 8 ký tự: đủ đặc trưng để tra trong tên khi đã có cột mã, và để tra mã bị cắt ngắn / thêm đuôi

def pn_index(rows):
    """{mã chính chuẩn hoá: [dòng kho]} từ mã / tên / specs / HEV / IMV của mỗi dòng kho."""
    idx = {}
    for c in rows:
        for pn in {_pn_norm(t) for f in ("item_code", "item_name", "specs", "hev_code", "imv_code") for t in part_numbers(c.get(f))}:
            idx.setdefault(pn, []).append(c)
        for k in {spec_key(c.get(f)) for f in ("specs", "item_name", "hev_code")} - {""}:
            idx.setdefault(k, []).append(c)
    return idx

def spec_key(text):
    """Khoá quy cách (user 26/10: RFQ '263686 (Vòi phun 3686)' + 'Nozzle 16.0/20.0', kho chỉ có 'Nozzle 16.0/20.0' -> trước đây 'Không tìm thấy').
    Chỉ nhận quy cách đủ đặc trưng: có chữ + số, >= 6 ký tự sau khi bỏ dấu / ký tự đặc biệt."""
    k = norm_key(text)
    return "~" + k if len(k) >= 6 and re.search(r"\d", k) and re.search(r"[a-z]", k) else ""

def main_codes(codes, name, specs):
    """Mã chính của 1 dòng báo giá (dạng gốc): mã ở cột mã (cả mã ngắn), rồi mã trong tên/specs (khi đã có cột mã thì chỉ mã dài >= PN_STRONG)."""
    out = []
    for c in codes:
        out += part_numbers(c) or ([safe_str(c).strip().upper()] if len(_pn_norm(c)) >= 4 else [])
    out += [t for t in part_numbers(f"{safe_str(name)} {safe_str(specs)}") if not codes or len(_pn_norm(t)) >= PN_STRONG]
    return list(dict.fromkeys(t for t in out if _pn_norm(t)))

def pn_candidates(pidx, codes, name, specs, limit=6):
    """Ứng viên kho theo mã chính: [{'pn', 'kind' ('exact' | 'prefix'), 'hits'}], khớp đúng mã trước, rồi:
    - mã báo giá có thêm đuôi ('ZP3-08BN-Z9') -> bỏ dần đoạn cuối sau dấu - / . ('ZP3-08BN');
    - mã bị cắt ngắn / kho có thêm đuôi (mã >= PN_STRONG là đầu của mã kho: '2MGTCA002' -> …500/…501/…600) -> người dùng chọn."""
    raw = main_codes([c for c in codes if safe_str(c)], name, specs)
    mains = [_pn_norm(t) for t in raw]
    out = [{"pn": p, "kind": "exact", "hits": pidx[p]} for p in mains if pidx.get(p)]
    for t in raw:
        parts = re.split(r"[-/.]", t)
        for i in range(len(parts) - 1, 0, -1):
            p = _pn_norm("".join(parts[:i]))
            if len(p) >= 5 and re.search(r"\d", p) and re.search(r"[A-Z]", p) and pidx.get(p): out.append({"pn": p, "kind": "prefix", "hits": pidx[p]}); break
    for p in (p for p in mains if len(p) >= PN_STRONG):
        out += sorted(({"pn": k, "kind": "prefix", "hits": pidx[k]} for k in pidx
                       if k != p and (k.startswith(p) or (len(k) >= PN_STRONG and p.startswith(k)))), key=lambda o: (-sum(1 for x, y in zip(o["pn"], p) if x == y), o["pn"]))
    if not out:      # không có mã nào khớp -> cùng QUY CÁCH (specs / tên) với 1 dòng kho -> ứng viên để người làm báo giá xác nhận
        for t in (specs, name):
            k = spec_key(t)
            if k and pidx.get(k): out.append({"pn": safe_str(t).strip(), "kind": "specs", "hits": pidx[k]}); break
    seen, uniq = set(), []
    for o in out:
        if o["pn"] not in seen: seen.add(o["pn"]); uniq.append(o)
    return uniq[:limit]

def text_types(*texts):
    """Mã phụ = loại hàng nhận ra trong chữ (Việt / Anh, bỏ dấu): {'sensor', 'pad', …}."""
    return row_item_types({"item_name": " ".join(safe_str(t) for t in texts), "specs": ""})

def sub_code_check(rfq_texts, kho_row):
    """So mã phụ: ('same', loại) cùng loại · ('diff', loại báo giá, loại kho) khác loại · ('unknown', …) một bên không rõ loại."""
    a, b = text_types(*rfq_texts), text_types(kho_row.get("item_name"), kho_row.get("specs"), kho_row.get("item_code"))
    if a and b: return ("same", a & b) if a & b else ("diff", a, b)
    return ("unknown", a or b)

def find_old_price(idx, row):
    """(khóa, list lần báo) cho 1 dòng báo giá – ưu tiên SKU, mã khách, mã hàng, rồi tên+quy cách, rồi mã ở đầu tên (file không có cột mã)."""
    for k in ["sku:" + safe_str(row.get("SKU")).upper() if safe_str(row.get("SKU")) else "",
              "c:" + norm_key(row.get("Item code 2")) if norm_key(row.get("Item code 2")) else "",
              "c:" + norm_key(row.get("Item code")) if norm_key(row.get("Item code")) else "",
              "n:" + norm_key(row.get("Item name")) + "|" + norm_key(row.get("Specs")) if norm_key(row.get("Item name")) else ""] + \
             ["c:" + norm_key(c) for c in lead_codes(row.get("Item name"), row.get("Specs"))]:
        if k and k in idx: return k, idx[k]
    return "", []

def fmt_dmy(iso):
    d = parse_date(iso)
    return d.strftime("%d/%m/%Y") if d else safe_str(iso)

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

SIMILAR_KHO_MIN = 0.95

def kho_row_date(r):
    """Ngày giá mua: ngày PO/ngày mua của dòng kho, không có thì ngày lưu vào CRM."""
    if safe_str(r.get("note")).startswith("Giá NCC mới"):
        stamp=re.search(r"\d{2}/\d{2}/\d{4}",safe_str(r.get("note")))
        return parse_date(r.get("created_at")) or (parse_date(stamp.group()) if stamp else None) or parse_date(r.get("po_date"))
    return parse_date(r.get("po_date")) or parse_date(r.get("created_at"))

def kho_buy_vnd(r):
    rmb, rate = to_float(r.get("buying_price_rmb")), to_float(r.get("exchange_rate"))
    return rmb * rate if rmb > 0 and rate > 0 else to_float(r.get("buying_price_vnd"))

def pick_latest_buy(cands):
    """Kho có nhiều giá mua cho cùng 1 hàng -> lấy giá MỚI NHẤT (user 24/10: vật tư tăng giá, NCC báo lại giá cao hơn -> giá cũ rẻ không còn đúng).
    Mới nhất = ngày PO / ngày mua, rồi ngày lưu, rồi dòng nhập sau. Dòng chưa có giá mua chỉ dùng khi không còn dòng nào có giá."""
    priced = [c for c in cands if kho_buy_vnd(c) > 0] or list(cands)
    return max(priced, key=lambda c: (kho_row_date(c) or datetime.min.date(), safe_str(c.get("created_at")), to_float(c.get("id"))))

def kho_sim_prep(rows):
    """Chuẩn hóa kho 1 lần cho so khớp gần đúng, xếp theo độ dài chuỗi (chỉ so với chuỗi dài gần bằng -> nhanh với kho vài nghìn dòng).
    code/full = [(độ dài, chuỗi, vị trí dòng)]: mã chính + HEV/IMV; mã+tên+specs."""
    code, full = [], []
    for i, r in enumerate(rows):
        for k in dict.fromkeys(k for k in (norm_key(r.get(f)) for f in ("item_code", "hev_code", "imv_code")) if len(k) >= 6): code.append((len(k), k, i))
        f = norm_key(r.get("item_code")) + norm_key(r.get("item_name")) + norm_key(r.get("specs"))
        if f: full.append((len(f), f, i))
    return {"rows": rows, "code": sorted(code), "full": sorted(full)}

def _one_edit(a, b):
    """a, b khác đúng 1 ký tự (thay / thêm / bớt)."""
    if a == b or abs(len(a) - len(b)) > 1: return False
    if len(a) > len(b): a, b = b, a
    i = next((j for j, (x, y) in enumerate(zip(a, b)) if x != y), len(a))
    return a[i + (len(a) == len(b)):] == b[i + 1:]

def similar_kho(prep, code, name, specs, min_ratio=SIMILAR_KHO_MIN, top=3):
    """Hàng trong kho giống hàng hỏi >= min_ratio (so mã với mã, và mã+tên+specs với nhau). Trả [{row, score, date}] giống nhất trước;
    cùng mã/tên/specs chỉ giữ 1 dòng (có giá mua, mới nhất). Mã ngắn (< 6 ký tự) không so riêng để tránh nhầm 'M3' với 'M4'."""
    import bisect, difflib
    if not prep: return []
    q_code, q_full = norm_key(code), norm_key(code) + norm_key(name) + norm_key(specs)
    scores = {}
    for is_code, q, lst in ((True, q_code if len(q_code) >= 6 else "", prep["code"]), (False, q_full, prep["full"])):
        if not q: continue
        sm = difflib.SequenceMatcher(autojunk=False); sm.set_seq2(q); nq = re.findall(r"\d+", q)
        lo, hi = len(q) * min_ratio / (2 - min_ratio), len(q) * (2 - min_ratio) / min_ratio     # ngoài khoảng độ dài này không thể giống >= min_ratio
        edit1 = is_code and len(q) >= 8      # mã >= 8 ký tự gõ sai đúng 1 chữ (khác số vẫn loại) -> vẫn hỏi lại dù < 95%
        if edit1: lo, hi = min(lo, len(q) - 1), max(hi, len(q) + 1)
        for _, a, i in lst[bisect.bisect_left(lst, (lo,)):bisect.bisect_right(lst, (hi, "￿"))]:
            na = re.findall(r"\d+", a)
            if len(na) == len(nq) and na != nq: continue      # cùng cấu trúc, khác SỐ = model khác (MR-J4-20A ≠ 40A, M3 ≠ M4, 6204 ≠ 6205)
            sm.set_seq1(a)
            if edit1 and na == nq and _one_edit(q, a):
                s = sm.ratio()
                if s > scores.get(i, 0): scores[i] = s
            elif sm.real_quick_ratio() >= min_ratio and sm.quick_ratio() >= min_ratio:
                s = sm.ratio()
                if s >= min_ratio and s > scores.get(i, 0): scores[i] = s

    best = {}
    for i, s in scores.items():
        r = prep["rows"][i]
        k = (norm_key(r.get("item_code")), norm_key(r.get("item_name")), norm_key(r.get("specs")))
        priced = to_float(r.get("buying_price_rmb")) > 0 or to_float(r.get("buying_price_vnd")) > 0
        cand = {"row": r, "score": round(s, 3), "date": kho_row_date(r), "_rank": (s, priced, kho_row_date(r) or datetime.min.date())}
        if k not in best or cand["_rank"] > best[k]["_rank"]: best[k] = cand
    res = sorted(best.values(), key=lambda c: c["_rank"], reverse=True)[:top]
    for c in res: c.pop("_rank")
    return res

def customer_match(short, text):
    """Tên viết tắt khách ('HANSOL') khớp tên khách trong PO / file theo dõi ('HANSOL', 'Hansol Electronics')."""
    a, b = norm_key(short), norm_key(text)
    return bool(a) and (a == b or (len(a) >= 3 and a in b))

def quote_purchase_context(row, customer, orders, aliases=()):
    """Actual latest PO for this customer/item; never substitute quotation date."""
    codes = {norm_key(row.get(k)) for k in ("Item code", "Item code 2", "SKU")} - {""}
    sku = norm_key(row.get("SKU"))
    for alias in aliases:
        if sku and norm_key(alias.get("sku")) == sku and norm_key(alias.get("partner")) in ("", norm_key(customer)):
            codes.add(norm_key(alias.get("alias_code")))
    hits = []
    for order in orders:
        if not customer_match(customer, order.get("customer")): continue
        if not safe_str(order.get("po_number") or order.get("po_no")): continue
        same_code = bool(codes & {norm_key(order.get(k)) for k in ("item_code", "cust_item_code", "sku", "hev_code", "imv_code")})
        same_name = bool(safe_str(row.get("Item name"))) and norm_key(row.get("Item name")) == norm_key(order.get("item_name")) and norm_key(row.get("Specs")) == norm_key(order.get("specs"))
        if same_code or same_name: hits.append(order)
    if not hits: return {"customer": customer, "po_no": "", "po_date": None}
    latest = max(hits, key=lambda r: ((parse_date(r.get("order_date") or r.get("po_date")) or datetime.min.date()), to_float(r.get("id"))))
    date = parse_date(latest.get("order_date") or latest.get("po_date"))
    return {"customer": customer, "po_no": safe_str(latest.get("po_number") or latest.get("po_no")), "po_date": date.isoformat() if date else None}

def quote_buy_for_stock(row, configured_rate=0):
    rate=parse_number(configured_rate,0) or parse_number(row.get("Exchange rate"),0) or 4000.0
    if rate<=0:rate=4000.0
    rmb=parse_number(row.get("Buying price(RMB)"),0)
    vnd=parse_number(row.get("Buying price(VND)"),0)
    if rmb<=0 and vnd>0:return vnd/rate,rate,vnd
    return rmb,rate,(rmb*rate if rmb>0 else vnd)

def quote_stock_identity(row):
    return tuple(norm_key(row.get(c)) for c in ("Item code", "Item name", "Specs"))

def quote_stock_reference(row, stock):
    """Remember an explicit match even when quotation text differs from stock text."""
    fields = ("id", "item_code", "item_name", "specs", "sku", "hev_code", "imv_code", "supplier_name",
              "buying_price_rmb", "exchange_rate", "buying_price_vnd", "po_date", "created_at", "leadtime")
    clean = {}
    for key in fields:
        value = stock.get(key)
        if isinstance(value, np.generic): value = value.item()
        if isinstance(value, float) and not np.isfinite(value): value = None
        if hasattr(value, "isoformat"): value = value.isoformat()
        clean[key] = value
    return {"query": list(quote_stock_identity(row)), "stock": clean}

def quote_buy_comparison(row, purchases):
    """Read-only comparison. Never starts matching or changes confirmation state."""
    ref = row.get("__stock_ref")
    chosen = (ref.get("stock") if isinstance(ref, dict) and tuple(ref.get("query", ())) == quote_stock_identity(row) else None)
    codes = {norm_key(row.get(c)) for c in ("Item code", "Item code 2", "SKU")} - {""}
    matches = []
    for stock in purchases:
        code_match = bool(codes & {norm_key(stock.get(c)) for c in ("item_code", "hev_code", "imv_code", "sku")})
        text_match = bool(safe_str(row.get("Item name"))) and norm_key(row.get("Item name")) == norm_key(stock.get("item_name")) and norm_key(row.get("Specs")) == norm_key(stock.get("specs"))
        if code_match or text_match: matches.append(stock)
    if chosen:
        current = [s for s in purchases if (safe_str(s.get("id")) and safe_str(s.get("id")) == safe_str(chosen.get("id"))) or
                   (all(norm_key(s.get(k)) == norm_key(chosen.get(k)) for k in ("item_code", "item_name", "specs", "supplier_name")) and safe_str(chosen.get("item_name")))]
        chosen = pick_latest_buy(current) if current else None
        matches.extend(current)
    priced = [s for s in matches if kho_buy_vnd(s) > 0]
    reference = chosen or (pick_latest_buy(priced) if priced else None)
    buy = kho_buy_vnd({"buying_price_rmb": row.get("Buying price(RMB)"), "exchange_rate": row.get("Exchange rate"), "buying_price_vnd": row.get("Buying price(VND)")})
    supplier = norm_key(row.get("Supplier"))
    exists = any(round(kho_buy_vnd(s)) == round(buy) and (not supplier or not safe_str(s.get("supplier_name")) or norm_key(s.get("supplier_name")) == supplier) for s in priced)
    return reference, kho_buy_vnd(reference) if reference else 0.0, exists

db_supp_po = load_data("db_supplier_orders")

def _prep(df, date_col, amount_col, who_col):
    if df.empty: return pd.DataFrame(columns=["date", "Year", "Month", "Amount", "Who", "item_code"])
    out = pd.DataFrame({
        "date": df[date_col].apply(parse_date) if date_col in df.columns else None,
        "Amount": df[amount_col].apply(to_float) if amount_col in df.columns else 0.0,
        "Who": df[who_col].apply(safe_str) if who_col in df.columns else "",
        "item_code": df["item_code"].apply(safe_str) if "item_code" in df.columns else "",
    })
    out["date"] = out["date"].apply(lambda d: d or datetime.now().date())
    out["Year"] = out["date"].apply(lambda d: str(d.year))
    out["Month"] = out["date"].apply(lambda d: d.strftime("%Y-%m"))
    return out

cost = _prep(db_supp_po, "order_date", "total_vnd", "supplier")

def normalize_match_str(val):
    return norm_key(val)   # bỏ dấu tiếng Việt -> 'Day quay' khớp 'Dây quay'

def build_master_index(db_recs):
    """Index kho 1 lần (trước đây so từng dòng RFQ với cả kho -> chậm khi kho vài nghìn mã)."""
    idx = {"triple": {}, "code": {}, "sku": {}, "alias": build_alias_index(),
           "items": {safe_str(i.get("sku")).upper(): i for i in fetch_all_rows("crm_items") if safe_str(i.get("sku"))}}
    for c in db_recs:
        k_code = normalize_match_str(c.get('item_code'))
        idx["triple"].setdefault((k_code, normalize_match_str(c.get('item_name')), normalize_match_str(c.get('specs'))), []).append(c)
        if k_code: idx["code"].setdefault(k_code, []).append(c)
        for alt in ("hev_code", "imv_code"):      # form Kho mới: mã của khách (HEV / IMV) cũng tra được giá mua
            k_alt = normalize_match_str(c.get(alt))
            if k_alt and k_alt != k_code: idx["code"].setdefault(k_alt, []).append(c)
        if safe_str(c.get("sku")): idx["sku"].setdefault(safe_str(c["sku"]).upper(), []).append(c)
    idx["sim"] = kho_sim_prep(db_recs)
    idx["pn"] = pn_index(db_recs)      # mã chính nằm trong tên/specs/ô mã ('Vaccum pad  ZP3-T10UMNK6-B5')
    return idx

PN_MATCH_TAG = "ℹ️ Khớp theo mã chính"

def note_similar(index, code, name, specs, warning):
    """Không khớp tuyệt đối -> tìm hàng kho giống >= 95%; nhớ ứng viên để người bán xác nhận ở khung '🔎 Có thể đã có trong kho'."""
    if sim_line_key(code, name, specs) in (st.session_state.get("_q_pnconf") or {}): return warning   # đã chờ xác nhận mã trong tên
    cands = similar_kho(index.get("sim"), code, name, specs)
    if not cands: return warning
    st.session_state.setdefault("_q_sim", {})[sim_line_key(code, name, specs)] = cands
    return (warning + " | " if warning else "") + f"🔎 Giống kho {cands[0]['score'] * 100:.0f}% – xác nhận"

def sim_line_key(code, name, specs):
    return "|".join(norm_key(v) for v in (code, name, specs))

def _cheapest(cands):
    def cost(c):
        r, x, v = to_float(c.get('buying_price_rmb')), to_float(c.get('exchange_rate')), to_float(c.get('buying_price_vnd'))
        p = r * x if r > 0 and x > 0 else v
        return p if p > 0 else float("inf")
    return min(cands, key=cost)

def find_in_master(index, code, name, specs, codes=None, customer=""):
    """Trả (dòng giá mua, ghi chú, SKU).
    1) Tìm MÃ CHUẨN (SKU) qua bảng bí danh – ưu tiên mã của chính khách (IMV CODE của IMV), rồi HEV CODE...
    2) Có SKU -> lấy giá mua của SKU đó. 3) Không có -> khớp tuyệt đối 3 biến / theo Code như cũ.
    Kho có nhiều dòng cùng mã (nhiều NCC/giá) -> lấy giá mua MỚI NHẤT (giá NCC báo gần đây) và báo giá thấp nhất trước đây để tham khảo."""
    hits, note, sku = master_hits(index, code, name, specs, codes, customer)
    if not hits: return None, (note or "⚠️ Không tìm thấy data"), sku
    if PN_MATCH_TAG in note:      # khớp theo MÃ CHÍNH (không tuyệt đối) -> CHƯA dùng, người làm báo giá kiểm tra rồi bấm OK (user 25-26/10)
        lk = sim_line_key(code, name, specs)
        st.session_state.setdefault("_q_pnconf", {})[lk] = {"opts": hits, "texts": [name, specs]}
        st.session_state.setdefault("_pnconf_decided", set()).discard(lk)      # Matching lại -> hỏi lại
        o = hits[0]
        return None, f"❓ Khớp {'quy cách' if o['kind'] == 'specs' else 'mã chính'} {o['pn']}" + (f" (+{len(hits) - 1} mã gần giống)" if len(hits) > 1 else "") + " – kiểm tra & bấm OK", sku
    priced = [h for h in hits if to_float(h.get("buying_price_rmb")) > 0 or to_float(h.get("buying_price_vnd")) > 0]
    hits = priced or hits          # Kho giờ có cả dòng lịch sử PO chưa có giá mua -> ưu tiên dòng có giá mua
    best = pick_latest_buy(hits) if len(hits) > 1 else hits[0]
    if len(hits) > 1:
        sups = sorted({safe_str(h.get('supplier_name')) for h in hits if safe_str(h.get('supplier_name'))})
        d = kho_row_date(best)
        note = (note + " | " if note else "") + f"ℹ️ {len(hits)} giá trong kho ({', '.join(sups)}) – lấy giá mới nhất" + \
               (f" {d:%d/%m/%Y}" if d else "")
        low = _cheapest(hits)
        if kho_buy_vnd(low) > 0 and kho_buy_vnd(low) < kho_buy_vnd(best) - 0.5:
            ld = kho_row_date(low)
            note += f" (thấp nhất trước đây {kho_buy_vnd(low):,.0f} – {safe_str(low.get('supplier_name')) or '?'}" + (f" {ld:%d/%m/%Y}" if ld else "") + ")"
    return best, note, (sku or safe_str(best.get("sku")).upper())

def buy_options(index, code, name, specs, codes=None, customer=""):
    """Các mức giá mua KHÁC NHAU trong kho cho hàng này (mỗi giá + NCC 1 dòng, lần gần nhất), mới nhất trước. < 2 mức -> []."""
    hits, note, _ = master_hits(index, code, name, specs, codes, customer)
    if PN_MATCH_TAG in note: return []           # ứng viên theo mã chính: chọn ở khung xác nhận riêng
    hits = [h for h in hits if kho_buy_vnd(h) > 0 or to_float(h.get("buying_price_rmb")) > 0]
    by = {}
    for h in hits:
        k = (round(kho_buy_vnd(h)),to_float(h.get("buying_price_rmb")),safe_str(h.get("supplier_name")).upper())
        if k not in by or pick_latest_buy([by[k], h]) is h: by[k] = h
    if not by: return []
    return sorted(by.values(), key=lambda h: (kho_row_date(h) or datetime.min.date(), safe_str(h.get("created_at")), to_float(h.get("id"))), reverse=True)[:6]

def note_buy_options(index, code, name, specs, codes, customer, warning):
    """Nhiều giá mua khác nhau -> nhớ các lựa chọn, cảnh báo để người làm báo giá CHỌN giá (khung '⚖️ Chọn giá mua')."""
    opts = buy_options(index, code, name, specs, codes, customer)
    if not opts: return warning
    st.session_state.setdefault("_q_buyopt", {})[sim_line_key(code, name, specs)] = opts
    st.session_state.setdefault("_buyopt_decided",set()).discard(sim_line_key(code,name,specs))
    return (warning + " | " if warning else "") + "⚖️ Chờ xác nhận giá mua từ kho"

def master_hits(index, code, name, specs, codes=None, customer=""):
    """Các dòng kho khớp TUYỆT ĐỐI hàng này (qua SKU/bí danh, 3 biến, rồi theo Code). Trả (hits, ghi chú, SKU)."""
    all_codes = [c for c in ([code] + list((codes or {}).values())) if safe_str(c)]
    if not all_codes: all_codes = lead_codes(name, specs)        # file không có cột mã: mã nằm đầu tên ('213510 (Vòi phun 3510)')
    sku = lookup_sku(index.get("alias", {}), all_codes, customer) if all_codes else ""
    note, hits = "", []
    if sku:
        hits = index["sku"].get(sku, [])
        note = f"🔗 {sku}" if hits else f"🔗 {sku} – chưa có giá mua"
    if not hits:
        n_code, n_name, n_specs = normalize_match_str(code), normalize_match_str(name), normalize_match_str(specs)
        hits = index["triple"].get((n_code, n_name, n_specs), [])
        if not hits:
            for cc in [code] + [c for c in all_codes if c != code]:      # mã chính, rồi mã thứ 2 (HEV CODE / IMV CODE…)
                hits = index["code"].get(normalize_match_str(cc), []) if normalize_match_str(cc) else []
                if hits: note = (note + " | " if note else "") + "ℹ️ Khớp theo Code"; break
    if not hits:      # mã chính (ô mã / trong tên / specs) -> danh sách ỨNG VIÊN cho người dùng chọn (find_in_master)
        hits = pn_candidates(index.get("pn", {}), [code] + list((codes or {}).values()), name, specs)
        sim = similar_kho(index.get("sim"), code, name, specs, top=1) if hits else []
        if sim and (all(o["kind"] == "specs" for o in hits) or not any(h is sim[0]["row"] for o in hits for h in o["hits"])):
            hits = []      # mã gõ sai 1 ký tự (cùng tên/quy cách, hoặc ứng viên mã chính không có dòng đó) -> '🔎 Giống kho' (note_similar)
        if hits: note = (note + " | " if note else "") + PN_MATCH_TAG
    return hits, note, sku

def local_fmt_vnd(value):
    """Format số thành chuỗi integer có dấu phẩy: 1,200,000"""
    try:
        val = float(value)
        return "{:,.0f}".format(val)
    except:
        return "0"

