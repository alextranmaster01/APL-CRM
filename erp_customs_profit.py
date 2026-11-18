"""2 mức lãi. Lý thuyết = profit_vnd (bảng chi phí PO).
16/11 anh Alex: giá nhập khai = giá bán − 5% profit − thuế NK% (của giá bán) = bán × (HQ_RATE − t); HQ_RATE = 1 − %profit (sửa được).
16/11 anh Alex chốt 2 mức: (1) lãi theo báo giá = profit thật (Profit(VND) bảng chi phí PO);
(2) lãi SỔ SÁCH = giá bán − giá khai HQ − thuế NK theo giá khai (≈ %profit). End user, Buyer, GAP, phí quản lý, VAT NK, cước…
KHÔNG phải chi phí trên sổ sách nên KHÔNG trừ ở mức (2). 1 hàm gốc, chỉ đọc.
17/11 anh Alex CHỐT công thức Net Profit (thay đợt 7–8): D = P(1−M)/(1+T); Duty = D·T; VAT = (D+Duty)·V; VAT_Cost = VAT(1−R);
Profit = P − (C + Duty + VAT_Cost + Customer_Cost + E). Net Profit mọi tab = công thức này (hàm `net_profit` / `item_net`)."""
import json
from decimal import Decimal, InvalidOperation

HQ_RATE = Decimal('0.95')          # = 1 − M (M = lãi giả định khai báo 5%)
M_DEFAULT, K_DEFAULT, R_DEFAULT = Decimal('0.05'), Decimal('0.10'), Decimal(0)
M_COL, R_COL = 'Lãi khai HQ %', 'VAT khấu trừ %'   # lưu trong full_data từng dòng (Báo giá/PO)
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


SALE, TAX, VAT = 'Total price(VND)', 'Import tax(%)', 'VAT'
TAX_PCT, VAT_PCT = 'Thuế NK %', 'VAT %'


def import_cost(P, T, M=M_DEFAULT, V=Decimal(0), R=R_DEFAULT):
    """17/11 anh Alex: (D, Duty, VAT, VAT_Cost). D = P(1−M)/(1+T) (mô hình nội bộ), Duty = D·T, VAT = (D+Duty)·V, VAT_Cost = VAT(1−R).
    Tỷ lệ dạng thập phân (5% = 0.05). Không làm tròn (chỉ làm tròn khi hiển thị)."""
    P, T, M, V, R = (_d(x) for x in (P, T, M, V, R))
    D = max(P * (1 - M) / (1 + T), Decimal(0)) if T > -1 else Decimal(0)
    duty = D * T; vat = (D + duty) * V
    return D, duty, vat, vat * (1 - R)


def net_profit(P, C, T, M=M_DEFAULT, K=K_DEFAULT, V=Decimal(0), R=R_DEFAULT, E=0, customer_cost=None, D=None, duty=None, vat=None):
    """Lợi nhuận thực tế (chưa trừ TNDN). customer_cost (tiền) thay P·K khi đã có số từng dòng (End user/Buyer/GAP/...).
    D/duty/vat: số trên TỜ KHAI HQ hợp lệ (nếu có) thay mô hình giả định."""
    P, C, E = _d(P), _d(C), _d(E)
    d0, du0, v0, _ = import_cost(P, T, M, V, R)
    D = d0 if D is None else _d(D); duty = du0 if duty is None else _d(duty)
    vat = (D + duty) * _d(V) if vat is None else _d(vat)
    vat_cost = vat * (1 - _d(R)); cc = P * _d(K) if customer_cost is None else _d(customer_cost)
    total = C + duty + vat_cost + cc + E
    profit = P - total
    return {'D': D, 'Duty': duty, 'VAT': vat, 'VAT_Cost': vat_cost, 'Customer_Cost': cc, 'Total_Cost': total,
            'Profit': profit, 'Profit_Margin': profit / P * 100 if P else Decimal(0)}


def _pct(item, col):
    v = item.get(col)
    return None if v is None or str(v).strip() in ('', 'nan', 'None') else _d(v) / 100


def tax_rate(item):
    """Thuế NK % của 1 dòng: cột 'Thuế NK %' (bảng chi phí PO); dữ liệu cũ không có cột -> thuế NK / giá mua."""
    p = _pct(item, TAX_PCT)
    if p is not None: return p
    buy, tax = _d(item.get(BUY)), _d(item.get(TAX))
    return tax / buy if buy else Decimal(0)


def vat_rate(item):
    """VAT NK % của 1 dòng: cột 'VAT %'; dữ liệu cũ -> VAT / giá mua."""
    p = _pct(item, VAT_PCT)
    if p is not None: return p
    buy, v = _d(item.get(BUY)), _d(item.get(VAT))
    return v / buy if buy else Decimal(0)


AP_TOT, OV_KEYS = 'AP total price(VND)', ('t', 'v', 'g', 'u', 'b')
OV_LABELS = {'t': 'Thuế NK %', 'v': 'VAT %', 'g': 'GAP trả %', 'u': 'End user %', 'b': 'Buyer %'}


def _ov(t):
    """t = thuế NK % (số) hoặc dict tỷ lệ sửa ở tab Hải quan {'t','v','g','u','b'} (thập phân)."""
    if isinstance(t, dict): return {k: (None if t.get(k) is None else Decimal(str(t[k]))) for k in OV_KEYS}
    return dict.fromkeys(OV_KEYS) | {'t': None if t is None else Decimal(str(t))}


def item_rates(item):
    """18/11 anh Alex: tỷ lệ mặc định lấy từ báo giá (số chuẩn): T, V, G = GAP trả đối tác (1 − Payback%), U = End user / giá bán gốc P0,
    B = Buyer / giá bán cuối P1."""
    p1, gp, pay = _d(item.get(SALE)), _d(item.get('GAP')), _d(item.get('Payback(%)'))
    p0 = _d(item.get(AP_TOT)) if item.get(AP_TOT) not in (None, '') else p1 - gp
    g = (1 - _pct(item, 'Payback %')) if _pct(item, 'Payback %') is not None else ((gp - pay) / gp if gp else Decimal(1))
    u = _pct(item, 'End user %'); b = _pct(item, 'Buyer %')
    u = u if u is not None else (_d(item.get('End user(%)')) / p0 if p0 else Decimal(0))
    b = b if b is not None else (_d(item.get('Buyer(%)')) / p1 if p1 else Decimal(0))
    return {'t': tax_rate(item), 'v': vat_rate(item), 'g': g, 'u': u, 'b': b}


def declared(item, rate=None, t=None):
    """17/11 anh Alex: giá khai D = giá bán × (1 − M) / (1 + T), rate = 1 − M (mặc định theo dòng / 95%); t = thuế NK % (sửa được từng dòng).
    Trả (giá nhập khai, thuế NK tính trên giá khai)."""
    m = 1 - _d(rate) if rate is not None else (_pct(item, M_COL) if _pct(item, M_COL) is not None else M_DEFAULT)
    tt = _ov(t)['t']; tt = tax_rate(item) if tt is None else tt
    D, duty, _, _ = import_cost(item.get(SALE), tt, m)
    return D, duty


def item_detail(item, rate=None, t=None, r=None):
    """18/11 anh Alex – Profit thực (tab Hải quan): Profit = P1 − C − Duty − VAT − (P1−P0)·G − P0·U − P1·B (− Quản lý − Vận chuyển nếu có);
    D = P1(1−M)/(1+T), Duty = D·T, VAT = D(1+T)·V·(1−R). P1 = giá bán cuối (sau Nego), P0 = giá bán gốc (AP).
    Tỷ lệ mặc định = báo giá (item_rates); t (dict) = số sửa ở tab Hải quan. Ô không sửa giữ đúng tiền của báo giá."""
    m = 1 - _d(rate) if rate is not None else (_pct(item, M_COL) if _pct(item, M_COL) is not None else M_DEFAULT)
    r = (_pct(item, R_COL) or R_DEFAULT) if r is None else _d(r)
    ov, base = _ov(t), item_rates(item)
    x = {k: base[k] if ov[k] is None else ov[k] for k in OV_KEYS}
    p1, c, gp = _d(item.get(SALE)), _d(item.get(BUY)), _d(item.get('GAP'))
    p0 = _d(item.get(AP_TOT)) if item.get(AP_TOT) not in (None, '') else p1 - gp
    D, duty, _, vc = import_cost(p1, x['t'], m, x['v'], r)
    gap_c = gp - _d(item.get('Payback(%)')) if ov['g'] is None else (p1 - p0) * x['g']
    eu = _d(item.get('End user(%)')) if ov['u'] is None else p0 * x['u']
    by = _d(item.get('Buyer(%)')) if ov['b'] is None else p1 * x['b']
    other = _d(item.get('Management fee(%)')) + _d(item.get('Transportation'))
    profit = p1 - c - duty - vc - gap_c - eu - by - other
    return {'Profit': profit, 'D': D, 'Duty': duty, 'VAT': vc, 'GAP': gap_c, 'EU': eu, 'BY': by, 'rates': x}


def item_net(item, rate=None, t=None, r=None):
    """Net Profit 1 dòng full_data (công thức 18/11, item_detail). Trả (profit, D, duty, vat_cost)."""
    d = item_detail(item, rate, t, r)
    return d['Profit'], d['D'], d['Duty'], d['VAT']


def gap(item, rate=None, t=None):
    """Net Profit (công thức 17/11) − lãi đã lưu của dòng. Dòng đã tính theo công thức mới -> 0."""
    return item_net(item, rate, t)[0] - _d(item.get('Profit(VND)'))


def hq_item(item, rate=None, t=None):
    """Bản sao 1 dòng full_data: thuế NK / VAT NK theo giá khai, lãi = Net Profit; giữ 'Lãi lý thuyết' (lãi đã lưu)."""
    d = item_detail(item, rate, t)
    out = dict(item, **{'Lãi lý thuyết': _d(item.get('Profit(VND)')), 'Giá mua khai HQ': d['D'], 'Thuế NK khai HQ': d['Duty'], 'VAT NK khai HQ': d['VAT'],
                        'GAP khai HQ': d['GAP'], 'End user khai HQ': d['EU'], 'Buyer khai HQ': d['BY']})
    if item.get('Profit(VND)') not in (None, ''): out['Profit(VND)'] = d['Profit']
    return out


def _k(v): return str(v or '').strip().casefold()


def saved_rates(lines):
    """% khai HQ ĐÃ LƯU (crm_customs_valuation_lines.formula '=SALE*(1-p%-t%)'): key (khách, PO khách) -> 1 − p;
    key (khách, PO khách, mã hàng) -> t đã sửa của dòng. PO chưa lưu -> HQ_RATE + thuế theo bảng chi phí (tạm tính)."""
    import re
    out = {}
    for l in lines or []:
        f = str(l.get('formula') or '')   # 17/11: '=SALE*(1-p%)/(1+t%)'; bản cũ '=SALE*(1-p%-t%)' vẫn đọc p, t
        m = re.match(r'=SALE\*\(1-([0-9.]+)%\)/\(1\+([0-9.]+%|T)\)', f) or re.match(r'=SALE\*\(1-([0-9.]+)%-([0-9.]+%|T)\)', f)
        if not m: continue
        key = (_k(l.get('customer')), _k(l.get('customer_po')))
        out[key] = 1 - Decimal(m.group(1)) / 100
        ex = {k.lower(): Decimal(v) / 100 for k, v in re.findall(r';([VGUB])=([0-9.]+)%', f)}   # 18/11: ;V=8%;G=50%;U=5%;B=5%
        t = None if m.group(2) == 'T' else Decimal(m.group(2)[:-1]) / 100
        if ex: out[key + (_k(l.get('item_code')),)] = dict(ex, t=t)
        elif t is not None: out[key + (_k(l.get('item_code')),)] = t
    return out


def tax_for(rates, customer, po, item):
    """Thuế NK % đã lưu cho dòng (None = dùng thuế bảng chi phí PO)."""
    return (rates or {}).get((_k(customer), _k(po), _k(item.get('Item code'))))


def rate_for(rates, customer, po):
    return (rates or {}).get((_k(customer), _k(po)))   # None = M theo dòng / mặc định 5%


def with_hq(hist, rate=None, rates=None):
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
             (BUY, 'Giá mua PO'), (TAX, 'Thuế NK PO'), ('Giá mua khai HQ', 'Giá mua khai HQ'), ('Thuế NK khai HQ', 'Thuế NK khai HQ'), ('VAT NK khai HQ', 'VAT NK chi phí'),
             ('GAP khai HQ', 'GAP'), ('End user khai HQ', 'End user'), ('Buyer khai HQ', 'Buyer'), ('Lãi lý thuyết', 'Lãi lý thuyết'), ('Profit(VND)', 'Lãi theo HQ')]


def po_view(hist, customer, po, rate=None, taxes=None):
    """Bảng item 1 PO khách: giá mua PO → giá khai HQ (rate) + 2 mức lãi. Trả (rows, tổng)."""
    k = lambda v: str(v or '').strip().casefold()
    items = [hq_item(i, rate, (taxes or {}).get(k(i.get('Item code')))) for i in po_items(h for h in hist if k(h.get('customer')) == k(customer) and k(h.get('quote_no')) == k(po))]
    rows = [{lab: (float(_d(i.get(col))) if lab not in ('Mã hàng', 'Tên hàng') else str(i.get(col) or '')) for col, lab in ITEM_VIEW} for i in items]
    tot = {lab: sum(r[lab] for r in rows) for _, lab in ITEM_VIEW[2:]}
    return rows, tot

