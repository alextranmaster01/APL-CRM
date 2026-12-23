"""Conservative, read-only identity matching between PO lines and saved quote lines.

No fuzzy matching on product descriptions alone. A match must have the same explicit
part number, the same complete normalized description, or a corroborated embedded
part number. When the same snapshot contains conflicting eligible lines, fail closed.
This module has no CRM/Streamlit/Supabase dependencies and is copied verbatim to
web/api/_po_quote_identity.py for the Vercel Python path.
"""
import re
import unicodedata


def _text(value):
    if value is None: return ""
    t = str(value).strip()
    return "" if t.lower() in ("nan", "none", "null", "nat") else t


def _ascii(value):
    s = _text(value).lower().replace("đ", "d")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def _key(value):
    return re.sub(r"[^a-z0-9]", "", _ascii(value))


_ORIGIN_TAG = re.compile(r"\s*\[(original|copy)\]\s*$", re.I)   # nhãn nội bộ cuối Specs (erp_origin): file khách không có


def _origin(record, *fields):
    found = [m.group(1).lower() for f in fields for m in [_ORIGIN_TAG.search(_text(record.get(f)))] if m]
    return found[-1] if found else ""


def _description(name, specs):
    def clean(s):
        s = _ascii(s)
        # Diameter glyphs must not prevent the boundary in "Ø10 mm" from
        # normalizing the same way as "ø 10 mm" / "10mm".
        s = re.sub(r'[ø⌀φ](?=\s*\d)', ' ', s)
        # Cosmetic purchase-document prefixes, not actual identifying attributes.
        s = re.sub(r"^\s*(?:(?:copy\s+part|copy\s+parts)\b\s*)+", "", s)
        s = re.sub(r"\b(\d+(?:[.,]\d+)?)\s+(mm|cm|kg|pcs)\b", r"\1\2", s)
        return re.findall(r"[a-z0-9]+", s)
    return clean(_ORIGIN_TAG.sub("", _text(name))) + clean(_ORIGIN_TAG.sub("", _text(specs)))


def _model_tokens(code, name, specs):
    """Detect explicit part/model numbers, excluding dimensions such as 100mm."""
    a = _ascii(" ".join((_text(code), _text(name), _text(specs))))
    out = set()
    for token in re.findall(r"(?<![a-z0-9])[a-z0-9]+(?:-[a-z0-9]+)*(?![a-z0-9])", a):
        compact = re.sub(r"[^a-z0-9]", "", token)
        if len(compact) < 5 or not any(c.isdigit() for c in compact): continue
        if re.fullmatch(r"\d+(?:mm|cm|kg|pcs|inch)", compact): continue
        digit_count = sum(c.isdigit() for c in compact)
        # Numeric P/N (317115), 6HDSGLGEW-289, PA-G3565, KHD200-306... .
        if (compact.isdigit() and len(compact) >= 5) or (
                len(compact) >= 6 and digit_count >= 2 and any(c.isalpha() for c in compact)):
            out.add(compact)
    return out


_CONDITION = ({"new": "new", "brandnew": "new", "used": "used", "secondhand": "used", "refurbished": "used", "refurb": "used", "hangcu": "used", "hangmoi": "new"},
              {"original": "orig", "genuine": "orig", "chinhhang": "orig", "copy": "copy", "replica": "copy", "compatible": "copy"})


def _conditions(*texts):
    """Tình trạng hàng ghi RÕ trong mô tả: NEW/USED, ORIGINAL/COPY (kiểm toán 06/11)."""
    words = re.findall(r"[a-z0-9]+", _ascii(" ".join(_text(t) for t in texts)))
    joined = {a + b for a, b in zip(words, words[1:])}
    return [{g[w] for w in set(words) | joined if w in g} for g in _CONDITION]


def _part_key(value):
    """Old imports sometimes put the entire description in Item code.

    Only extract a single unambiguous part number; do not turn dimensions or
    similar names into product identity. A visibly truncated code needs the
    complete model in the description to corroborate it later.
    """
    text = _ascii(value).strip()
    if text.endswith(('-', '/')):
        return ''
    if re.fullmatch(r'[a-z0-9]+(?:[._/-][a-z0-9]+)*', text):
        return _key(text)
    models = _model_tokens(value, '', '')
    return next(iter(models)) if len(models) == 1 else _key(value)


def _condition_conflict(a, b):
    return any(x and y and x != y for x, y in zip(a, b))


def _resolved_part_key(code, name, specs):
    if _text(code).endswith(('-', '/')):
        prefix = _key(code)
        models = {m for m in _model_tokens('', name, specs) if m.startswith(prefix) and len(m) > len(prefix)}
        return next(iter(models)) if len(models) == 1 else None
    return _part_key(code)


def _identity_numbers(code, name, specs, part):
    tokens = _description(name, specs)
    if _part_key(code) and _part_key(code) != _key(code):
        tokens += _description(code, '')
    # "213510 (Vòi phun 3510)": 3510 = tên gọi tắt của chính P/N, không phải kích thước khác (20/11)
    return {x for x in tokens if any(z.isdigit() for z in x) and x != part
            and not (part and len(x) >= 3 and x in part)}


def _rank(code, name, specs, record, code_f, name_f, specs_f):
    rc, rn, rs = (_text(record.get(f)) for f in (code_f, name_f, specs_f))
    # Cùng mã nhưng ghi rõ khác tình trạng (NEW vs USED, ORIGINAL vs COPY) = 2 mặt hàng khác giá: không ghép.
    if _condition_conflict(_conditions(code, name, specs), _conditions(rc, rn, rs)):
        return 0
    c, hc = _resolved_part_key(code, name, specs), _resolved_part_key(rc, rn, rs)
    if c is None or hc is None:
        return 0  # A truncated cell needs a complete, compatible model in its own description.
    if c and hc and c != hc:
        return 0  # Two different, explicitly recorded part numbers: never text-match.
    a, b = _description(name, specs), _description(rn, rs)
    if c and hc and c == hc:
        # Equal P/N must not mask conflicting measurable specifications.
        da = _identity_numbers(code, name, specs, c)
        db = _identity_numbers(rc, rn, rs, hc)
        if da and db and da != db: return 0
        return 100 if a and a == b else 90  # Exact P/N also works for code-only PO rows.
    if not a or not b: return 0
    if a == b: return 85
    if sorted(a) == sorted(b): return 80  # Name/specs moved between columns.
    models = _model_tokens(code, name, specs) & _model_tokens(rc, rn, rs)
    if not models: return 0
    # Require supporting description and no contradictory numeric dimensions.
    aa, bb = set(a), set(b)
    common_words = {x for x in aa & bb if len(x) >= 4 and x.isalpha() and x not in ("copy", "part", "parts", "item", "code", "specs")}
    if not common_words: return 0
    nums_a = {x for x in a if any(z.isdigit() for z in x) and x not in models}
    nums_b = {x for x in b if any(z.isdigit() for z in x) and x not in models}
    # Distinct dimensions / other model tokens imply a different SKU.
    if nums_a and nums_b and nums_a != nums_b: return 0
    return 70


def match_quote_line(records, code, name, specs, *, code_field="item_code", name_field="item_name",
                     specs_field="specs", eligible=None, price=None, unit_price=None):
    """Return (matching record, status), status = matched | missing | ambiguous.

    Records must be newest-first and filtered to ONE customer by the caller.
    A price is used only to break ties of equally strong identities, never to
    make a weak identity win over a stronger one.
    """
    if not (_key(code) or _description(name, specs)):
        return None, "missing"
    candidates = []
    for r in records:
        if not isinstance(r, dict) or (eligible is not None and not eligible(r)): continue
        rank = _rank(code, name, specs, r, code_field, name_field, specs_field)
        if rank: candidates.append((rank, r))
    if not candidates: return None, "missing"
    # Same identity tier (same P/N | same description | model token) = same item:
    # the NEWEST quote of the customer wins (repeat order months later), not the
    # wording of an old imported line.
    tier = lambda score: 2 if score >= 90 else 1 if score >= 80 else 0
    highest = max(tier(x[0]) for x in candidates)
    options = [(score, r) for score, r in candidates if tier(score) == highest]
    if price is not None and price > 0 and unit_price is not None:
        same = [x for x in options if abs(unit_price(x[1]) - price) <= 0.5]
        if same: options = same
    # PO không ghi nhãn mà đã báo cả hàng Original lẫn hàng Copy: giá cũng không phân biệt được -> người dùng chọn.
    if len({_origin(r, name_field, specs_field) for _, r in options} - {""}) > 1:
        return None, "ambiguous"
    chosen = options[0][1]
    # Multiple conflicting lines in the SAME saved quote (same date) cannot be
    # distinguished: do not restore guesses. Imports keep one batch id for years
    # of lines ("GIÁ CŨ"), so a different date is a different, older quote.
    snap = [x for x in options if x[1].get("history_id") == chosen.get("history_id")
            and x[1].get("quote_no") == chosen.get("quote_no")
            and str(x[1].get("date") or "")[:10] == str(chosen.get("date") or "")[:10]]
    best = max(score for score, _ in snap)   # inside one quote the stronger identity still wins
    snap = [r for score, r in snap if score == best]
    if len(snap) > 1:
        return None, "ambiguous"
    return snap[0], "matched"


def match_stock_line(records, code, name, specs):
    """Warehouse rows are separate dated purchases, not lines in one quote snapshot."""
    candidates = [(_rank(code, name, specs, r, 'item_code', 'item_name', 'specs'), r) for r in records]
    candidates = [(score, r) for score, r in candidates if score]
    if not candidates: return None, 'missing'
    highest = max(score for score, _ in candidates)
    options = [r for score, r in candidates if score == highest]
    parts = {_resolved_part_key(r.get('item_code'), r.get('item_name'), r.get('specs')) for r in options} - {None, ''}
    if len(parts) > 1: return None, 'ambiguous'
    dimensions = [_identity_numbers(r.get('item_code'), r.get('item_name'), r.get('specs'), _part_key(r.get('item_code'))) for r in options]
    conditions = [_conditions(r.get('item_code'), r.get('item_name'), r.get('specs')) for r in options]
    for i in range(len(options)):
        for j in range(i):
            if (dimensions[i] and dimensions[j] and dimensions[i] != dimensions[j]) or _condition_conflict(conditions[i], conditions[j]):
                return None, 'ambiguous'
    return options[0], 'matched'  # caller orders purchases newest-first


