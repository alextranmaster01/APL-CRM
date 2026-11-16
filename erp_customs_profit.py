"""2 mức lãi. Lý thuyết = profit_vnd (bảng chi phí PO).
16/11 anh Alex: sau thuế NK, profit sổ sách HQ = %profit × giá bán → giá khai = bán × (1 − %profit) / (1 + thuế NK%); HQ_RATE = 1 − %profit (sửa được).
Net Profit mọi tab lấy theo HQ. 1 hàm gốc, chỉ đọc. VAT NK, chi phí khác giữ nguyên bảng chi phí PO."""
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


SALE, TAX = 'Total price(VND)', 'Import tax(%)'


def declared(item, rate=HQ_RATE):
    """16/11 anh Alex chốt: sau thuế NK, profit trên sổ sách HQ đúng p% giá bán (rate = 1 − p):
    giá khai + thuế NK (= khai × t) = rate × giá bán → giá khai = rate × bán / (1 + t), t = thuế NK/giá mua của item.
    Trả (giá nhập khai, thuế NK tính trên giá khai)."""
    buy, tax, sale = _d(item.get(BUY)), _d(item.get(TAX)), _d(item.get(SALE))
    t = tax / buy if buy else Decimal(0)
    dv = Decimal(str(rate)) * sale / (1 + t)
    return dv, dv * t


def gap(item, rate=HQ_RATE):
    """Lãi HQ − lãi lý thuyết = (giá mua + thuế NK theo PO) − (giá khai + thuế khai) = (mua + thuế PO) − rate × giá bán."""
    return _d(item.get(BUY)) + _d(item.get(TAX)) - Decimal(str(rate)) * _d(item.get(SALE))


def hq_item(item, rate=HQ_RATE):
    """Bản sao 1 dòng full_data: giá mua/thuế NK = theo giá khai, lãi = lãi HQ; giữ 'Lãi lý thuyết'."""
    dv, dt = declared(item, rate)
    out = dict(item, **{'Lãi lý thuyết': _d(item.get('Profit(VND)')), 'Giá mua khai HQ': dv, 'Thuế NK khai HQ': dt})
    if item.get('Profit(VND)') not in (None, ''): out['Profit(VND)'] = _d(item.get('Profit(VND)')) + gap(item, rate)
    return out


def _k(v): return str(v or '').strip().casefold()


def saved_rates(lines):
    """% khai HQ ĐÃ LƯU theo PO khách (formula '=SALE*(1-p%-T)', p = % profit ở crm_customs_valuation_lines). PO chưa lưu -> HQ_RATE (tạm tính)."""
    import re
    out = {}
    for l in lines or []:
        m = re.match(r'=SALE\*\(1-([0-9.]+)%-T\)', str(l.get('formula') or ''))
        if m: out[(_k(l.get('customer')), _k(l.get('customer_po')))] = 1 - Decimal(m.group(1)) / 100
    return out


def rate_for(rates, customer, po):
    return (rates or {}).get((_k(customer), _k(po)), HQ_RATE)


def with_hq(hist, rate=HQ_RATE, rates=None):
    """Bản sao crm_shared_history: profit_vnd = lãi theo HQ (dòng có full_data cộng phần chênh của cả PO), profit_theory_vnd = lý thuyết.
    rates: tỉ lệ đã lưu theo PO khách (saved_rates); PO chưa lưu dùng rate mặc định."""
    out = []
    for h in hist or []:
        r = dict(h); r['profit_theory_vnd'] = h.get('profit_vnd')
        rt = (rates or {}).get((_k(h.get('customer')), _k(h.get('quote_no'))), rate)
        g = sum((gap(i, rt) for i in full_data(h)), Decimal(0))
        if g and h.get('profit_vnd') is not None and h.get('profit_vnd') == h.get('profit_vnd'):   # bỏ None/NaN
            r['profit_vnd'] = float(_d(h.get('profit_vnd')) + g)
        out.append(r)
    return out


ITEM_VIEW = [('Item code', 'Mã hàng'), ('Item name', 'Tên hàng'), ("Q'ty", 'SL'), ('Total price(VND)', 'Trị giá bán'),
             (BUY, 'Giá mua PO'), (TAX, 'Thuế NK PO'), ('Giá mua khai HQ', 'Giá mua khai HQ'), ('Thuế NK khai HQ', 'Thuế NK khai HQ'), ('Lãi lý thuyết', 'Lãi lý thuyết'), ('Profit(VND)', 'Lãi theo HQ')]


def po_view(hist, customer, po, rate=HQ_RATE):
    """Bảng item 1 PO khách: giá mua PO → giá khai HQ (rate) + 2 mức lãi. Trả (rows, tổng)."""
    k = lambda v: str(v or '').strip().casefold()
    items = [hq_item(i, rate) for h in hist if k(h.get('customer')) == k(customer) and k(h.get('quote_no')) == k(po) for i in full_data(h)]
    rows = [{lab: (float(_d(i.get(col))) if lab not in ('Mã hàng', 'Tên hàng') else str(i.get(col) or '')) for col, lab in ITEM_VIEW} for i in items]
    tot = {lab: sum(r[lab] for r in rows) for _, lab in ITEM_VIEW[2:]}
    return rows, tot

