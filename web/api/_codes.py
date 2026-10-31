# TỰ SINH: python web/api/_extract.py streamlit_app.py read_code_file plan_partner_codes > web/api/_codes.py – KHÔNG sửa tay.
import re, io, math
import json, random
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

_BANNED_3 = {f"{d}{d}{d}" for d in "0123456789"} | {"123", "234", "345", "456", "567", "678", "789", "987", "876", "765", "654", "543", "432", "321"}

def gen_partner_code(kind, letters, taken, rng=None):
    """Quy định mã kín: KH = 'C' + 2 chữ gợi nhớ + 3 số ngẫu nhiên (CHT482); NCC = 'S' + 2 chữ + 3 số (SKM305).
    3 số bốc ngẫu nhiên 100-999, bỏ số dễ đoán (111, 123...), không trùng mã đã từng cấp."""
    import random
    rng = rng or random.SystemRandom()
    letters = norm_key(letters).upper()
    if not re.fullmatch(r"[A-Z][A-Z0-9]", letters): raise ValueError(f"'{letters}': cần đúng 2 ký tự gợi nhớ (vd HE = Hansol Electronics)")
    prefix = ("C" if kind == "KH" else "S") + letters
    pool = [f"{n}" for n in range(100, 1000) if f"{n}" not in _BANNED_3 and f"{prefix}{n}" not in taken]
    if not pool: raise ValueError(f"Hết số cho {prefix}")
    return prefix + rng.choice(pool)

def read_code_file(data):
    """File mã kín (Mục CRM | Tên công ty | Mã kín). Ô 'Mục CRM' có nhiều tên cách dấu phẩy (ONSEMI, OSI) -> chung mã + đuôi -1, -2.
    Mã chỉ có 3 chữ ('CHE' / 'CHE###') -> app tự cấp 3 số. Trả list {names, company, prefix, digits, raw}."""
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    rows = [list(r) for r in wb.worksheets[0].iter_rows(values_only=True)]
    wb.close()
    def find(hdr, keys): return next((i for i, h in enumerate(hdr) if any(k in norm_key(h) for k in keys)), None)
    hi, cn, cc, cm = 0, 0, 1, 2
    for i, r in enumerate(rows[:10]):
        m = find(r, ["makin", "tenquydinh", "maquydinh", "custcode", "suppcode"])
        if m is not None:
            hi, cm = i, m
            cn = find(r, ["crm", "khachhang", "nhacungcap", "shortname", "tenviettat"]); cn = 0 if cn is None else cn
            cc = find(r, ["tencongty", "engname", "company"]); break
    out = []
    for r in rows[hi + 1:]:
        cell = lambda j: safe_str(r[j]) if j is not None and j < len(r) else ""
        names = list(dict.fromkeys(n.strip() for n in cell(cn).split(",") if n.strip()))
        if not names: continue
        raw = cell(cm).upper().replace(" ", "")
        m = re.match(r"^([CS][A-Z][A-Z0-9])(\d{3}|#{3})?(?![\d#])", raw)
        out.append({"names": names, "company": cell(cc), "raw": cell(cm),
                    "prefix": m.group(1) if m else "", "digits": m.group(2) if m and m.group(2) and m.group(2).isdigit() else ""})
    return out

def plan_partner_codes(file_rows, crm_rows, kind, taken, owners, overwrite=False, create_missing=True, rng=None):
    """Lập kế hoạch cấp mã kín hàng loạt từ file. Trả (plan, errors, notes).
    plan: {id, short_name, company, old, new, action}; owners: mã -> tên chủ (sổ đăng ký + CRM) để chặn cấp mã của người khác."""
    col = "cust_code" if kind == "KH" else "supp_code"
    lead = "C" if kind == "KH" else "S"
    by = {}
    for r in sorted(crm_rows, key=lambda x: to_float(x.get("id"))):
        by.setdefault(safe_str(r.get("short_name")).upper(), []).append(r)
    taken, owners = set(taken), dict(owners); plan, errors, notes, seen = [], [], [], {}
    for fr in file_rows:
        label = ", ".join(fr["names"])
        if not fr["prefix"] or fr["prefix"][0] != lead:
            errors.append(f"{label}: mã '{fr['raw']}' sai quy định ({lead} + 2 ký tự + 3 số, vd {'CHE482' if kind == 'KH' else 'SKM305'})"); continue
        if fr["digits"] in _BANNED_3:
            errors.append(f"{label}: {fr['prefix']}{fr['digits']} – 3 số dễ đoán, để ### cho app tự cấp"); continue
        targets, missing = [], []
        for n in fr["names"]:
            hits = by.get(n.upper(), [])
            if hits: targets += [h for h in hits if h not in targets]
            else: missing.append(n)
        if missing and not create_missing: notes.append(f"Không có trong CRM (bỏ qua): {', '.join(missing)}")
        elif missing: targets += [{"id": None, "short_name": n, "_company": fr["company"]} for n in missing]
        if not targets: continue
        mine = {safe_str(t.get("short_name")).upper() for t in targets}
        foreign = lambda c: c in taken and safe_str(owners.get(c)).upper() not in mine
        base = fr["prefix"] + fr["digits"] if fr["digits"] else ""
        if not base:   # chưa có số: dùng lại số đã cấp trước đó cho chính mục này, nếu không thì bốc số mới
            prev = [safe_str(t.get(col)).upper() for t in targets if safe_str(t.get(col)).upper().startswith(fr["prefix"])]
            base = prev[0][:6] if prev else ""
        if not base:
            try:
                while True:
                    base = gen_partner_code(kind, fr["prefix"][1:], taken, rng)
                    if not any(foreign(f"{base}-{k}") for k in range(1, len(targets) + 1)): break
                    taken.add(base)
            except ValueError as e: errors.append(f"{label}: {e}"); continue
        if foreign(base): errors.append(f"{label}: mã {base} đã cấp cho {owners.get(base)} – mã đã dùng không cấp lại"); continue
        for c in [base] + [f"{base}-{k}" for k in range(1, len(targets) + 1)]:   # giữ chỗ cho các dòng sau trong file
            if c not in taken: taken.add(c); owners[c] = targets[0].get("short_name")
        for k, t in enumerate(targets, 1):
            new = base if len(targets) == 1 else f"{base}-{k}"
            if foreign(new): errors.append(f"{label}: mã {new} đã cấp cho {owners.get(new)}"); continue
            if new in seen: errors.append(f"{label}: mã {new} trùng với dòng {seen[new]} trong file"); continue
            seen[new] = label
            old = safe_str(t.get(col)).upper()
            if t.get("id") is None: action = "tạo khách mới" if kind == "KH" else "tạo NCC mới"
            elif old == new: action = "giữ nguyên"
            elif not old: action = "cấp mã"
            elif overwrite: action = f"đổi mã (cũ {old})"
            else: action = f"bỏ qua – đang có mã {old}"
            plan.append({"id": t.get("id"), "short_name": safe_str(t.get("short_name")), "company": fr["company"] or safe_str(t.get("eng_name")),
                         "old": old, "new": new, "action": action})
    in_file = {p["short_name"].upper() for p in plan}
    left = [safe_str(r.get("short_name")) for r in crm_rows if safe_str(r.get("short_name")) and safe_str(r.get("short_name")).upper() not in in_file and not safe_str(r.get(col))]
    if left: notes.append(f"{len(left)} mục trong CRM chưa có trong file và chưa có mã: {', '.join(left[:20])}{'…' if len(left) > 20 else ''}")
    return plan, errors, notes

