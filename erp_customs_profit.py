"""15/11 anh Alex: 2 mức lãi. Lý thuyết = profit_vnd (bảng chi phí PO). Theo HQ = giá mua khai hải quan = HQ_RATE × giá mua PO.
Net Profit mọi tab lấy theo HQ. 1 hàm gốc, chỉ đọc, không ghi DB. Thuế/VAT NK, chi phí khác giữ nguyên số trong bảng chi phí PO."""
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


def gap(buy, rate=HQ_RATE):
    """Lãi HQ − lãi lý thuyết = phần giá mua không khai (buy × (1 − rate))."""
    return _d(buy) * (Decimal(1) - Decimal(str(rate)))


def hq_item(item, rate=HQ_RATE):
    """Bản sao 1 dòng full_data: giá mua = khai HQ, lãi = lãi HQ; giữ 'Lãi lý thuyết'."""
    g = gap(item.get(BUY), rate)
    out = dict(item, **{'Lãi lý thuyết': _d(item.get('Profit(VND)')), 'Giá mua khai HQ': _d(item.get(BUY)) - g})
    if item.get('Profit(VND)') not in (None, ''): out['Profit(VND)'] = _d(item.get('Profit(VND)')) + g
    return out


def with_hq(hist, rate=HQ_RATE):
    """Bản sao crm_shared_history: profit_vnd = lãi theo HQ (dòng có full_data cộng phần chênh của cả PO), profit_theory_vnd = lý thuyết."""
    out = []
    for h in hist or []:
        r = dict(h); r['profit_theory_vnd'] = h.get('profit_vnd')
        g = sum((gap(i.get(BUY), rate) for i in full_data(h)), Decimal(0))
        if g and h.get('profit_vnd') is not None and h.get('profit_vnd') == h.get('profit_vnd'):   # bỏ None/NaN
            r['profit_vnd'] = float(_d(h.get('profit_vnd')) + g)
        out.append(r)
    return out


ITEM_VIEW = [('Item code', 'Mã hàng'), ('Item name', 'Tên hàng'), ("Q'ty", 'SL'), ('Total price(VND)', 'Trị giá bán'),
             (BUY, 'Giá mua PO'), ('Giá mua khai HQ', 'Giá mua khai HQ'), ('Lãi lý thuyết', 'Lãi lý thuyết'), ('Profit(VND)', 'Lãi theo HQ')]


def po_view(hist, customer, po, rate=HQ_RATE):
    """Bảng item 1 PO khách: giá mua PO → giá khai HQ (rate) + 2 mức lãi. Trả (rows, tổng)."""
    k = lambda v: str(v or '').strip().casefold()
    items = [hq_item(i, rate) for h in hist if k(h.get('customer')) == k(customer) and k(h.get('quote_no')) == k(po) for i in full_data(h)]
    rows = [{lab: (float(_d(i.get(col))) if lab not in ('Mã hàng', 'Tên hàng') else str(i.get(col) or '')) for col, lab in ITEM_VIEW} for i in items]
    tot = {lab: sum(r[lab] for r in rows) for _, lab in ITEM_VIEW[2:]}
    return rows, tot


def render_po(st, pd, hist, money_cfg=None):
    """Tab Hải quan: gõ/chọn PO khách → tự tính giá mua khai HQ = 95% giá mua PO + Lãi lý thuyết vs Lãi theo HQ (chỉ đọc)."""
    pos = sorted({(str(h.get('customer') or '').strip(), str(h.get('quote_no') or '').strip()) for h in hist or []
                  if str(h.get('quote_no') or '').strip() and full_data(h)}, key=lambda x: x[1], reverse=True)
    pick = st.selectbox('PO khách', pos, index=None, key='hq_price_po', placeholder='Gõ số PO hoặc tên khách…',
                        format_func=lambda x: f'{x[1]} · {x[0]}', label_visibility='collapsed')
    if not pick:
        st.caption(f'Bước tiếp: gõ số PO → chọn PO ▸ phần mềm tự tính giá mua khai HQ = {HQ_RATE:.0%} giá mua PO.'); return
    rows, tot = po_view(hist, *pick)
    if not rows: st.info('PO này chưa có bảng chi phí (báo giá → PO) nên chưa tính được.'); return
    c = st.columns(4)
    c[0].metric('Giá mua PO', f"{tot['Giá mua PO']:,.0f}"); c[1].metric(f'Giá mua khai HQ ({HQ_RATE:.0%})', f"{tot['Giá mua khai HQ']:,.0f}")
    c[2].metric('Lãi lý thuyết', f"{tot['Lãi lý thuyết']:,.0f}"); c[3].metric('Lãi theo HQ (Net Profit)', f"{tot['Lãi theo HQ']:,.0f}")
    df = pd.DataFrame(rows + [{'Mã hàng': 'TỔNG', 'Tên hàng': '', **tot}])
    st.dataframe(df, hide_index=True, width='stretch', column_config=money_cfg(list(tot)) if money_cfg else None)
    st.caption('Net Profit ở Chi phí, Dashboard, Quản lý PO, Giao dịch theo kỳ đều tính theo giá mua khai HQ này. Thuế/VAT NK, chi phí khác giữ nguyên bảng chi phí PO.')
