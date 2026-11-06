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


def _description(name, specs):
    def clean(s):
        s = _ascii(s)
        # Cosmetic purchase-document prefixes, not actual identifying attributes.
        s = re.sub(r"^\s*(?:(?:copy\s+part|copy\s+parts)\b\s*)+", "", s)
        s = re.sub(r"\b(\d+(?:[.,]\d+)?)\s+(mm|cm|kg|pcs)\b", r"\1\2", s)
        return re.findall(r"[a-z0-9]+", s)
    return clean(name) + clean(specs)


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


def _condition_conflict(a, b):
    return any(x and y and x != y for x, y in zip(a, b))


def _rank(code, name, specs, record, code_f, name_f, specs_f):
    rc, rn, rs = (_text(record.get(f)) for f in (code_f, name_f, specs_f))
    # Cùng mã nhưng ghi rõ khác tình trạng (NEW vs USED, ORIGINAL vs COPY) = 2 mặt hàng khác giá: không ghép.
    if _condition_conflict(_conditions(code, name, specs), _conditions(rc, rn, rs)):
        return 0
    c, hc = _key(code), _key(rc)
    if c and hc and c != hc:
        return 0  # Two different, explicitly recorded part numbers: never text-match.
    a, b = _description(name, specs), _description(rn, rs)
    if c and hc and c == hc:
        # Equal P/N must not mask conflicting measurable specifications.
        da = {x for x in a if any(z.isdigit() for z in x) and x != c}
        db = {x for x in b if any(z.isdigit() for z in x) and x != hc}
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
    highest = max(x[0] for x in candidates)
    options = [r for score, r in candidates if score == highest]
    if price is not None and price > 0 and unit_price is not None:
        same = [r for r in options if abs(unit_price(r) - price) <= 0.5]
        if same: options = same
    chosen = options[0]
    # Multiple conflicting lines in the SAME saved quote cannot be distinguished
    # by a newer date, or by a shared blank item code: do not restore guesses.
    same_snapshot = [r for r in options if r.get("history_id") == chosen.get("history_id")
                     and r.get("quote_no") == chosen.get("quote_no")]
    if len(same_snapshot) > 1:
        return None, "ambiguous"
    return chosen, "matched"
