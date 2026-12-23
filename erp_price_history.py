"""21/11 anh Alex: Matching Báo giá tra giá ĐÃ MUA / ĐÃ BÁO của cùng 1 hàng ở Kho, PO NCC, Lịch sử BG (giá mới nhất + nguồn).

Cùng hàng = mọi "số nhận dạng" của dòng hỏi (cỡ 2.0/4.5, mã 213510…) có trong dòng nguồn + chung 1 từ mô tả
(bỏ qua từ khi khớp mã ≥5 ký tự). '3510' khớp '213510' (tên gọi tắt = đuôi P/N). Khác tình trạng (COPY/USED/NEW) -> không ghép.
Hàm thuần: app truyền các dòng đã chuẩn hoá (src, ref, date, texts, buy_rmb, rate, buy_vnd, supplier, sell, customer).
"""
import re
import unicodedata
from datetime import date

_SPLIT = re.compile(r"[\s,;:()\[\]{}|\"'*]+")
_SIZE = re.compile(r"\d+(?:[.,]\d+)?(?:[/x×*]\d+(?:[.,]\d+)?)+")
_TAG = re.compile(r"\[(original|copy)\]\s*$", re.I)   # nhãn cuối Specs (erp_origin)
_COND = {"copy", "used", "new", "original", "oem", "refurbished", "2nd"}


def _tokens(*texts):
    s = unicodedata.normalize("NFC", " ".join(str(t or "") for t in texts)).casefold()
    return {t.strip(".-_/") for t in _SPLIT.split(s)} - {""}


def item_identity(code, name, specs):
    toks = _tokens(code, name, specs)
    nums = {t for t in toks if any(c.isdigit() for c in t) and len(t) >= 3}
    # Mã của khách (PO NEXGA '000200118') không có ở Kho/NCC: số trong mô tả (2.0/4.5, 3510) đủ thì không bắt khớp mã.
    desc = {t for t in _tokens(name, specs) - _tokens(code) if any(c.isdigit() for c in t) and len(t) >= 3}
    if desc: nums = desc
    words = {t for t in toks if t.isalpha() and len(t) >= 3} - _COND
    return nums, words, toks & _COND


def _num_hit(q, toks):
    return q in toks or (q.isdigit() and len(q) >= 4 and any(t.isdigit() and len(t) > len(q) and t.endswith(q) for t in toks))


def same_item(query, texts, toks=None):
    """query = item_identity(...) của dòng báo giá; texts = các ô chữ của dòng nguồn (toks: đã tách sẵn, để quét nhiều dòng nhanh)."""
    nums, words, cond = query
    if not nums: return False
    toks = _tokens(*texts) if toks is None else toks
    if cond != (toks & _COND): return False
    if not all(_num_hit(n, toks) for n in nums): return False
    if any(len(n) >= 5 and n in toks for n in nums): return True
    return not words or bool(words & toks)


def row_label(r):
    """'Original' / 'Copy' / '' của dòng nguồn."""
    return next((m.group(1).capitalize() for t in r.get("texts", ()) for m in [_TAG.search(str(t or ""))] if m), "")


def _same_row(q, r, toks=None, loose=False):
    """loose: dòng hỏi CHƯA ghi Original/Copy (PO khách) vẫn thấy giá của cả 2 loại – nguồn giá có ghi nhãn (source_label)."""
    toks = _tokens(*r.get("texts", ())) if toks is None else toks
    if same_item(q, (), toks): return True
    mark = row_label(r).lower() if loose and not q[2] & {"original", "copy"} else ""
    return bool(mark) and same_item(q, (), toks - {mark})


def _key_date(r):
    return (r.get("date") or date.min, r.get("order", 0))


def price_history(code, name, specs, rows, customer="", loose=False):
    """-> {"buy": dòng giá mua mới nhất | None, "sell": dòng giá đã báo mới nhất (ưu tiên cùng khách) | None, "n": số dòng khớp}."""
    q = item_identity(code, name, specs)
    hits = [r for r in rows if _same_row(q, r, loose=loose)]
    buys = [r for r in hits if (r.get("buy_vnd") or 0) > 0 or (r.get("buy_rmb") or 0) > 0]
    sells = [r for r in hits if (r.get("sell") or 0) > 0]
    cu = str(customer or "").strip().casefold()
    mine = [r for r in sells if cu and str(r.get("customer") or "").strip().casefold() == cu]
    return {"buy": max(buys, key=_key_date) if buys else None,
            "sell": max(mine or sells, key=_key_date) if sells else None, "n": len(hits)}


def row_tokens(rows):
    """Tách từ sẵn 1 lần cho history(..., toks=) khi tra nhiều dòng PO trên cùng bộ nguồn."""
    return [_tokens(*r.get("texts", ())) for r in rows]


def history(code, name, specs, rows, toks=None, loose=False):
    """Mọi dòng nguồn cùng hàng, mới nhất trước (để hiện đủ lịch sử cũ trong khung chọn giá)."""
    q = item_identity(code, name, specs)
    return sorted((r for i, r in enumerate(rows) if _same_row(q, r, toks[i] if toks else None, loose)), key=_key_date, reverse=True)


def history_text(hits, limit=4):
    """Lịch sử khách / PO / BG từ các dòng khớp: 'KHÁCH · PO … · dd/mm/yyyy' (PO NCC), 'KHÁCH · BG … · dd/mm/yyyy · giá'."""
    out = []
    for r in hits:
        d = f" · {r['date']:%d/%m/%Y}" if r.get("date") else ""
        if r.get("src") == "PO NCC" and (r.get("cust_po") or r.get("customer")):
            t = f"{r.get('customer') or '?'} · PO {r.get('cust_po') or r.get('ref')}{d}"
        elif r.get("src") == "BG":
            t = f"{r.get('customer') or '?'} · BG {r.get('ref')}{d}" + (f" · {r['sell']:,.0f}" if r.get("sell") else "")
        else: continue
        if t not in out: out.append(t)
    return "\n".join(out[:limit])


def build_rows(purchases, supplier_orders, quote_logs, *, kho_date, kho_vnd, parse_date, num, exclude_quote=""):
    """Dòng giá chuẩn hoá (1 nguồn dùng chung Báo giá + Tải PO): Kho + PO NCC + Lịch sử BG.
    exclude_quote: số BG đang soạn (gốc, không -Rn) -> bỏ dòng BG đó và dòng Kho do chính BG đó tự lưu."""
    s = lambda v: "" if v is None else str(v).strip()
    base = re.sub(r"-R\d+$", "", s(exclude_quote), flags=re.I).upper()
    rows = []
    for i, k in enumerate(purchases):
        kn = s(k.get("note"))
        if kn.startswith("Giá NCC mới") and (kho_vnd(k) <= 0 or (base and f"BG {base}" in kn.upper())): continue
        rows.append({"src": "Kho", "id": k.get("id"), "ref": s(k.get("po_no")), "note": kn, "date": kho_date(k), "order": i,
                     "texts": [k.get(c) for c in ("item_code", "item_name", "specs", "hev_code", "imv_code")],
                     "buy_rmb": num(k.get("buying_price_rmb")), "rate": num(k.get("exchange_rate")), "buy_vnd": kho_vnd(k),
                     "supplier": s(k.get("supplier_name")), "sell": 0.0, "customer": s(k.get("customer"))})
    for i, o in enumerate(supplier_orders):
        rmb, rate = num(o.get("buying_price_rmb")), num(o.get("exchange_rate"))
        rows.append({"src": "PO NCC", "id": o.get("id"), "ref": s(o.get("po_number")), "cust_po": s(o.get("customer_po")),
                     "date": parse_date(o.get("order_date")) or parse_date(o.get("created_at")), "order": i,
                     "texts": [o.get(c) for c in ("item_code", "item_name", "specs")], "buy_rmb": rmb, "rate": rate,
                     "buy_vnd": rmb * rate if rmb > 0 and rate > 0 else num(o.get("buying_price_vnd")),
                     "supplier": s(o.get("supplier")), "sell": 0.0, "customer": s(o.get("customer"))})
    for i, h in enumerate(quote_logs):
        if base and re.sub(r"-R\d+$", "", s(h.get("quote_no")), flags=re.I).upper() == base: continue
        rmb, rate = num(h.get("buying_price_rmb")), num(h.get("exchange_rate"))
        rows.append({"src": "BG", "id": h.get("id"), "ref": s(h.get("quote_no")), "date": parse_date(h.get("date")) or parse_date(h.get("created_at")), "order": i,
                     "texts": [h.get(c) for c in ("item_code", "item_name", "specs", "cust_item_code")], "buy_rmb": rmb, "rate": rate,
                     "buy_vnd": rmb * rate if rmb > 0 and rate > 0 else num(h.get("buying_price_vnd")),
                     "supplier": s(h.get("supplier_name")), "sell": num(h.get("unit_price")), "customer": s(h.get("customer"))})
    return rows


def buy_options(hits, limit=3):
    """Các giá đã mua khác nhau của cùng 1 hàng, mới nhất trước. Cùng giá nhiều nguồn -> giữ 1 dòng, ưu tiên dòng có NCC."""
    out = {}
    for r in hits:
        if (r.get("buy_vnd") or 0) <= 0: continue
        key = round(r["buy_vnd"])
        if key not in out or (r.get("supplier") and not out[key].get("supplier")): out[key] = r
    return list(out.values())[:limit]


def sold_rows(orders, *, parse_date, num, exclude_po="", customer=""):
    """PO khách đã lưu -> dòng giá đã bán, bỏ chính PO đang tải."""
    s = lambda v: "" if v is None else str(v).strip()
    me = (s(exclude_po).upper(), s(customer).casefold())
    return [{"src": "PO", "id": o.get("id"), "ref": s(o.get("po_number")), "order": i,
             "date": parse_date(o.get("order_date")) or parse_date(o.get("created_at")),
             "texts": [o.get(c) for c in ("item_code", "item_name", "specs")],
             "sell": num(o.get("unit_price")), "customer": s(o.get("customer"))}
            for i, o in enumerate(orders)
            if num(o.get("unit_price")) > 0 and not (me[0] and (s(o.get("po_number")).upper(), s(o.get("customer")).casefold()) == me)]


def last_sold(code, name, specs, rows, customer="", toks=None, loose=False):
    """Giá đã bán mới nhất cùng hàng, ưu tiên cùng khách."""
    hits = history(code, name, specs, rows, toks, loose)
    cu = str(customer or "").strip().casefold()
    return next((r for r in hits if cu and r["customer"].casefold() == cu), hits[0] if hits else None)


def source_label(r):
    d = r.get("date")
    return f"{r.get('src')} {r.get('ref') or ''}".strip() + (f" {d:%d/%m/%Y}" if d else "") + (f" [{row_label(r)}]" if row_label(r) else "")


def reference_candidates(code, name, specs, rows, minimum=75, limit=8):
    """Read-only price suggestions. Never establish item identity or mutate a quote."""
    from difflib import SequenceMatcher
    def norm(v):
        t = unicodedata.normalize("NFKC", str(v or "")).casefold()
        return re.sub(r"\s+", "", t) if t.strip() not in ("n/a", "na", "none", "null", "nan", "unknown", "-", "") else ""
    def service(v):
        t = unicodedata.normalize("NFD", str(v or "").casefold().replace("đ", "d"))
        t = "".join(c for c in t if not unicodedata.combining(c))
        return "warranty" if "warranty" in t or "bao hanh" in t else "repair" if "repair" in t or "sua chua" in t else "other"
    target = norm(specs) or norm(code)
    if not target: return []
    # 11/12 anh Alex: khác cỡ (2.4/5.0 vs 2.0/4.5) KHÔNG gợi ý dù chữ giống 76.9%; cùng hàng theo same_item
    # (Kho "Nozzle 2.0/4.5 (213510) …") vẫn giữ dù chữ giống thấp. Model gần giống (iMat1330L/P) vẫn tham khảo theo tỷ lệ chữ.
    q = item_identity(code, name, specs)
    sizes = {t for t in _tokens(code, name, specs) if _SIZE.fullmatch(t)}   # 2.0/4.5, 10x20: kích thước phải trùng hẳn
    out, seen = [], set()
    for r in rows:
        if not (r.get("buy_vnd", 0) > 0 or (r.get("buy_rmb", 0) > 0 and r.get("rate", 0) > 0)): continue
        texts = list(r.get("texts") or []) + ["", "", ""]
        if service(name) != service(texts[1]): continue
        source = norm(texts[2]) or norm(texts[0])
        if not source: continue
        k = (r.get("src"), r.get("id"))
        if r.get("id") is not None and k in seen: continue
        toks = _tokens(*(r.get("texts") or ()))
        mark = row_label(r).lower()
        if mark and {"original": "copy", "copy": "original"}[mark] in q[2]: continue   # Original không tham khảo giá Copy
        if not sizes <= toks: continue
        same = bool(q[0]) and same_item(q, r.get("texts") or ())
        score = round(100 * SequenceMatcher(None, target, source, autojunk=False).ratio(), 1)
        if score < minimum and not same: continue
        seen.add(k)
        out.append(dict(r, similarity=score, source_code=texts[0], source_name=texts[1], source_specs=texts[2]))
    return sorted(out, key=lambda r: (_key_date(r), r["similarity"]), reverse=True)[:limit]
