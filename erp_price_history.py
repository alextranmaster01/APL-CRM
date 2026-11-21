"""21/11 anh Alex: Matching Báo giá tra giá ĐÃ MUA / ĐÃ BÁO của cùng 1 hàng ở Kho, PO NCC, Lịch sử BG (giá mới nhất + nguồn).

Cùng hàng = mọi "số nhận dạng" của dòng hỏi (cỡ 2.0/4.5, mã 213510…) có trong dòng nguồn + chung 1 từ mô tả
(bỏ qua từ khi khớp mã ≥5 ký tự). '3510' khớp '213510' (tên gọi tắt = đuôi P/N). Khác tình trạng (COPY/USED/NEW) -> không ghép.
Hàm thuần: app truyền các dòng đã chuẩn hoá (src, ref, date, texts, buy_rmb, rate, buy_vnd, supplier, sell, customer).
"""
import re
import unicodedata
from datetime import date

_SPLIT = re.compile(r"[\s,;:()\[\]{}|\"'*]+")
_COND = {"copy", "used", "new", "original", "oem", "refurbished", "2nd"}


def _tokens(*texts):
    s = unicodedata.normalize("NFC", " ".join(str(t or "") for t in texts)).casefold()
    return {t.strip(".-_/") for t in _SPLIT.split(s)} - {""}


def item_identity(code, name, specs):
    toks = _tokens(code, name, specs)
    nums = {t for t in toks if any(c.isdigit() for c in t) and len(t) >= 3}
    words = {t for t in toks if t.isalpha() and len(t) >= 3} - _COND
    return nums, words, toks & _COND


def _num_hit(q, toks):
    return q in toks or (q.isdigit() and len(q) >= 4 and any(t.isdigit() and len(t) > len(q) and t.endswith(q) for t in toks))


def same_item(query, texts):
    """query = item_identity(...) của dòng báo giá; texts = các ô chữ của dòng nguồn."""
    nums, words, cond = query
    if not nums: return False
    toks = _tokens(*texts)
    if cond != (toks & _COND): return False
    if not all(_num_hit(n, toks) for n in nums): return False
    if any(len(n) >= 5 and n in toks for n in nums): return True
    return not words or bool(words & toks)


def _key_date(r):
    return (r.get("date") or date.min, r.get("order", 0))


def price_history(code, name, specs, rows, customer=""):
    """-> {"buy": dòng giá mua mới nhất | None, "sell": dòng giá đã báo mới nhất (ưu tiên cùng khách) | None, "n": số dòng khớp}."""
    q = item_identity(code, name, specs)
    hits = [r for r in rows if same_item(q, r.get("texts", ()))]
    buys = [r for r in hits if (r.get("buy_vnd") or 0) > 0 or (r.get("buy_rmb") or 0) > 0]
    sells = [r for r in hits if (r.get("sell") or 0) > 0]
    cu = str(customer or "").strip().casefold()
    mine = [r for r in sells if cu and str(r.get("customer") or "").strip().casefold() == cu]
    return {"buy": max(buys, key=_key_date) if buys else None,
            "sell": max(mine or sells, key=_key_date) if sells else None, "n": len(hits)}


def history(code, name, specs, rows):
    """Mọi dòng nguồn cùng hàng, mới nhất trước (để hiện đủ lịch sử cũ trong khung chọn giá)."""
    q = item_identity(code, name, specs)
    return sorted((r for r in rows if same_item(q, r.get("texts", ()))), key=_key_date, reverse=True)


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


def source_label(r):
    d = r.get("date")
    return f"{r.get('src')} {r.get('ref') or ''}".strip() + (f" {d:%d/%m/%Y}" if d else "")
