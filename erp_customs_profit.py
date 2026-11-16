"""2 mức lãi. Lý thuyết = profit_vnd (bảng chi phí PO).
16/11 anh Alex: giá nhập khai = giá bán − 5% profit − thuế NK% (của giá bán) = bán × (HQ_RATE − t); HQ_RATE = 1 − %profit (sửa được).
16/11 anh Alex chốt 2 mức: (1) lãi theo báo giá = profit thật (Profit(VND) bảng chi phí PO);
(2) lãi SỔ SÁCH = giá bán − giá khai HQ − thuế NK theo giá khai (≈ %profit). End user, Buyer, GAP, phí quản lý, VAT NK, cước…
KHÔNG phải chi phí trên sổ sách nên KHÔNG trừ ở mức (2). 1 hàm gốc, chỉ đọc."""
import json
from decimal import Decimal, InvalidOperation

HQ_RATE = Decimal('0.95')
BUY = 'Total buying price(VND)'


def _d(v):
    try: n = Decimal(str(v).replace(',', '')) if v not in (None, '') else Decimal(0)
    except (InvalidOperation, ValueError): return Decimal(0)
    return n if n.is_finite() else Decimal(0)


def full_data(row):
    cfg = row.get('config_data') or {}
    if isinstance(cfg, float): return []
    try:
        while isinstance(cfg, str): cfg = json.loads(cfg or '{}')
    except ValueError: return []
    return (cfg or {}).get('full_data') or [] if isinstance(cfg, dict) else []


def po_items(rows):
    """16/11: item của các dòng crm_shared_history (cùng 1 PO). Nhiều dòng có thể lưu CÙNG 1 bảng full_data
    (vd NEXGA-AJAX 8 dòng × 8 item) -> chỉ lấy 1 lần, không nhân bản (trước: chênh HQ x8, biên Dashboard −90%)."""
    items, seen = [], set()
    for h in rows or []:
        fd = full_data(h)
        sig = json.dumps(fd, sort_keys=True, default=str)
        if fd and sig not in seen: seen.add(sig); items.extend(fd)
    return items


SALE, TAX = 'Total price(VND)', 'Import tax(%)'


def tax_rate(item):
    """Thuế NK % mặc định của 1 dòng = thuế NK / giá mua (bảng chi phí PO)."""
    buy, tax = _d(item.get(BUY)), _d(item.get(TAX))
    return tax / buy if buy else Decimal(0)


def declared(item, rate=HQ_RATE, t=None):
    """16/11 anh Alex (file Excel): giá khai = giá bán × (rate − t), rate = 1 − %profit; t = thuế NK % (sửa được từng dòng, mặc định tax_rate).
    Trả (giá nhập khai, thuế NK tính trên giá khai)."""
    sale = _d(item.get(SALE))
    t = tax_rate(item) if t is None else Decimal(str(t))
    dv = max(sale * (Decimal(str(rate)) - t), Decimal(0))
    return dv, dv * t


def gap(item, rate=HQ_RATE, t=None):
    """Lãi sổ sách − lãi báo giá. Lãi sổ sách = giá bán − giá khai − thuế NK theo giá khai (không trừ End user/Buyer/GAP/... – anh Alex 16/11)."""
    dv, dt = declared(item, rate, t)
    return _d(item.get(SALE)) - dv - dt - _d(item.get('Profit(VND)'))


def hq_item(item, rate=HQ_RATE, t=None):
    """Bản sao 1 dòng full_data: giá mua/thuế NK = theo giá khai, lãi = lãi HQ; giữ 'Lãi lý thuyết'."""
    dv, dt = declared(item, rate, t)
    out = dict(item, **{'Lãi lý thuyết': _d(item.get('Profit(VND)')), 'Giá mua khai HQ': dv, 'Thuế NK khai HQ': dt})
    if item.get('Profit(VND)') not in (None, ''): out['Profit(VND)'] = _d(item.get('Profit(VND)')) + gap(item, rate, t)
    return out


def _k(v): return str(v or '').strip().casefold()


def saved_rates(lines):
    """% khai HQ ĐÃ LƯU (crm_customs_valuation_lines.formula '=SALE*(1-p%-t%)'): key (khách, PO khách) -> 1 − p;
    key (khách, PO khách, mã hàng) -> t đã sửa của dòng. PO chưa lưu -> HQ_RATE + thuế theo bảng chi phí (tạm tính)."""
    import re
    out = {}
    for l in lines or []:
        m = re.match(r'=SALE\*\(1-([0-9.]+)%-([0-9.]+%|T)\)', str(l.get('formula') or ''))
        if not m: continue
        key = (_k(l.get('customer')), _k(l.get('customer_po')))
        out[key] = 1 - Decimal(m.group(1)) / 100
        if m.group(2) != 'T': out[key + (_k(l.get('item_code')),)] = Decimal(m.group(2)[:-1]) / 100
    return out


def tax_for(rates, customer, po, item):
    """Thuế NK % đã lưu cho dòng (None = dùng thuế bảng chi phí PO)."""
    return (rates or {}).get((_k(customer), _k(po), _k(item.get('Item code'))))


def rate_for(rates, customer, po):
    return (rates or {}).get((_k(customer), _k(po)), HQ_RATE)


def with_hq(hist, rate=HQ_RATE, rates=None):
    """Bản sao crm_shared_history: profit_vnd = lãi theo HQ (dòng có full_data cộng phần chênh của cả PO), profit_theory_vnd = lý thuyết.
    rates: tỉ lệ đã lưu theo PO khách (saved_rates); PO chưa lưu dùng rate mặc định."""
    out, seen = [], set()
    for h in hist or []:
        r = dict(h); r['profit_theory_vnd'] = h.get('profit_vnd')
        rt = (rates or {}).get((_k(h.get('customer')), _k(h.get('quote_no'))), rate)
        fd = full_data(h)
        sig = (_k(h.get('customer')), _k(h.get('quote_no')), json.dumps(fd, sort_keys=True, default=str))
        if sig in seen: fd = []   # 16/11: nhiều dòng cùng PO mang cùng bảng full_data -> chỉ tính chênh HQ 1 lần (trước: x8 -> biên âm 90%)
        seen.add(sig)
        g = sum((gap(i, rt, tax_for(rates, h.get('customer'), h.get('quote_no'), i)) for i in fd), Decimal(0))
        if g and h.get('profit_vnd') is not None and h.get('profit_vnd') == h.get('profit_vnd'):   # bỏ None/NaN
            r['profit_vnd'] = float(_d(h.get('profit_vnd')) + g)
        out.append(r)
    return out


ITEM_VIEW = [('Item code', 'Mã hàng'), ('Item name', 'Tên hàng'), ("Q'ty", 'SL'), ('Total price(VND)', 'Trị giá bán'),
             (BUY, 'Giá mua PO'), (TAX, 'Thuế NK PO'), ('Giá mua khai HQ', 'Giá mua khai HQ'), ('Thuế NK khai HQ', 'Thuế NK khai HQ'), ('Lãi lý thuyết', 'Lãi lý thuyết'), ('Profit(VND)', 'Lãi theo HQ')]


def po_view(hist, customer, po, rate=HQ_RATE, taxes=None):
    """Bảng item 1 PO khách: giá mua PO → giá khai HQ (rate) + 2 mức lãi. Trả (rows, tổng)."""
    k = lambda v: str(v or '').strip().casefold()
    items = [hq_item(i, rate, (taxes or {}).get(k(i.get('Item code')))) for i in po_items(h for h in hist if k(h.get('customer')) == k(customer) and k(h.get('quote_no')) == k(po))]
    rows = [{lab: (float(_d(i.get(col))) if lab not in ('Mã hàng', 'Tên hàng') else str(i.get(col) or '')) for col, lab in ITEM_VIEW} for i in items]
    tot = {lab: sum(r[lab] for r in rows) for _, lab in ITEM_VIEW[2:]}
    return rows, tot

