"""Company expenses: append-only batches, decimal arithmetic, explicit cost scope."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date, datetime
import re
import hashlib
import json

CATEGORIES = ['Vận chuyển', 'Comm', 'Quà tặng', 'Công tác', 'Taxi', 'Ăn uống', 'Chế tài', 'Khác']
ADDITIONAL = 'Chi bổ sung'
INCLUDED = 'Đã trong giá vốn PO'
PENDING = 'Chờ đối soát'
ACTUAL_SHIP = 'Vận chuyển thực tế đã chốt PO'
SCOPES = [PENDING, ADDITIONAL, INCLUDED, ACTUAL_SHIP]
COLUMNS = ['Ngày chi', 'Tên khách hàng', 'Nhóm khoản chi', 'Phân loại', 'Chi tiết', 'Số lượng', 'Số tiền', 'Hạch toán', 'Tham chiếu PO/bill', 'PO khách']
DISPLAY = dict(expense_date='Ngày chi', customer='Tên khách hàng', cost_group='Nhóm khoản chi',
               category='Phân loại', detail='Chi tiết', quantity='Số lượng', unit_amount='Số tiền',
               amount='Tổng chi phí', scope='Hạch toán', reference='Tham chiếu PO/bill', customer_po='PO khách', bill_image='Có ảnh bill')

COMPANY = 'Toàn công ty'
REQUIRED_EXCEL = ['Tên khách hàng', 'Phân loại', 'Chi tiết', 'Số tiền']

def _blank(v):
    return v is None or (isinstance(v, float) and v != v) or str(v).strip().lower() in ('', 'nan', 'none', 'nat')

def parse_money(v):
    """'1.500.000' / '1,500,000' / '1500000 đ' / 1500000.0 -> Decimal; ô trống -> None."""
    if _blank(v): return None
    if isinstance(v, (int, float, Decimal)): return Decimal(str(v))
    s = re.sub(r'(?i)vn[dđ]|đ|\s', '', str(v))
    if re.fullmatch(r'-?\d{1,3}(\.\d{3})+', s): s = s.replace('.', '')
    elif re.fullmatch(r'-?\d{1,3}(,\d{3})+(\.\d+)?', s): s = s.replace(',', '')
    elif re.fullmatch(r'-?\d+,\d+', s): s = s.replace(',', '.')
    try: return Decimal(s)
    except InvalidOperation: raise ValueError(f'"{v}" không phải số')

def parse_day(v, today):
    if _blank(v): return today
    if hasattr(v, 'date') and callable(v.date): return v.date()
    if isinstance(v, date): return v
    s = str(v).strip()[:10]
    for f in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%d.%m.%Y'):
        try: return datetime.strptime(s, f).date()
        except ValueError: pass
    raise ValueError(f'Ngày "{v}" không đúng dạng ngày/tháng/năm')

def default_scope(category, po):
    """Mặc định hợp lý: khoản chi thêm = Chi bổ sung; vận chuyển gắn PO chờ đối soát (đã có cước tạm tính trong PO)."""
    return PENDING if category == 'Vận chuyển' and str(po or '').strip() else ADDITIONAL

def money(v):
    """Số tiền đủ dấu phân cách: 1,234,567,890 — đọc ra ngay tỉ/triệu/nghìn."""
    return f'{float(v or 0):,.0f}'

def money_short(v):
    """Đọc bằng chữ gọn 2 cấp: 1 tỉ 250 triệu · 88 triệu 731 nghìn · 850 nghìn."""
    n = int(round(abs(float(v or 0)))); parts = []
    for div, unit in ((10**9, 'tỉ'), (10**6, 'triệu'), (10**3, 'nghìn'), (1, 'đồng')):
        if n >= div or (parts and len(parts) < 2):
            q, n = divmod(n, div)
            if q: parts.append(f'{q:,} {unit}')
            if len(parts) == 2 or (parts and div == 1): break
    return ('âm ' if float(v or 0) < 0 else '') + (' '.join(parts) or '0 đồng')

def prepare(rows, customers, pos, today):
    """Chuẩn hoá dòng nhập tay/Excel theo TỪNG KHÁCH + TỪNG KHOẢN: bỏ dòng trống, khớp tên khách/PO/phân loại không phân biệt hoa thường,
    số tiền có dấu chấm/phẩy, ngày dd/mm/yyyy. Trả (dòng sạch theo COLUMNS, [(số dòng, lỗi)]) – báo hết lỗi một lần, không dừng ở dòng đầu."""
    key = lambda v: str(v or '').strip().casefold()
    cus_map = {key(c): c for c in [COMPANY] + list(customers or [])}
    po_map = {k: {key(p): p for p in v} for k, v in (pos or {}).items()}
    cats, scopes = {key(c): c for c in CATEGORIES}, {key(c): c for c in SCOPES}
    good, errors = [], []
    for i, r in enumerate(rows, 1):
        if all(_blank(r.get(c)) for c in ('Tên khách hàng', 'Chi tiết', 'Số tiền', 'PO khách', 'Tham chiếu PO/bill')): continue
        try:
            cus = COMPANY if _blank(r.get('Tên khách hàng')) else str(r['Tên khách hàng']).strip()
            if key(cus) not in cus_map: raise ValueError(f'Khách "{cus}" chưa có trong Master data khách hàng')
            cus = cus_map[key(cus)]
            po = '' if _blank(r.get('PO khách')) else str(r['PO khách']).strip()
            if po and key(cus) in po_map:
                if key(po) not in po_map[key(cus)]: raise ValueError(f'PO "{po}" không thuộc khách {cus}')
                po = po_map[key(cus)][key(po)]
            cat = 'Khác' if _blank(r.get('Phân loại')) else str(r['Phân loại']).strip()
            if key(cat) not in cats: raise ValueError(f'Phân loại "{cat}" không có (chọn: {", ".join(CATEGORIES)})')
            cat = cats[key(cat)]
            sc = default_scope(cat, po) if _blank(r.get('Hạch toán')) else str(r['Hạch toán']).strip()
            if key(sc) not in scopes: raise ValueError(f'Hạch toán "{sc}" không có')
            qty, price = parse_money(r.get('Số lượng')), parse_money(r.get('Số tiền'))
            if not price: raise ValueError('Thiếu số tiền')
            row = {'Ngày chi': parse_day(r.get('Ngày chi'), today).isoformat(), 'Tên khách hàng': cus,
                   'Nhóm khoản chi': '' if _blank(r.get('Nhóm khoản chi')) else str(r['Nhóm khoản chi']).strip(),
                   'Phân loại': cat, 'Chi tiết': '' if _blank(r.get('Chi tiết')) else str(r['Chi tiết']).strip(),
                   'Số lượng': qty if qty is not None else Decimal(1), 'Số tiền': price, 'Hạch toán': scopes[key(sc)],
                   'Tham chiếu PO/bill': '' if _blank(r.get('Tham chiếu PO/bill')) else str(r['Tham chiếu PO/bill']).strip(), 'PO khách': po}
            normalize([row])
            good.append(row)
        except (ValueError, KeyError, TypeError, InvalidOperation) as exc:
            errors.append((i, str(exc).split(': ', 1)[-1] if str(exc).startswith('Dòng ') else str(exc)))
    return good, errors

def display_rows(rows):
    return [{'STT': i, **{label: (float(r[key]) if key in ('quantity','unit_amount','amount') else r.get(key))
                          for key,label in DISPLAY.items() if key in r}} for i,r in enumerate(rows,1)]

def number(value):
    try:
        n = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError('Số lượng/số tiền phải là số hợp lệ')
    if not n.is_finite() or n < 0:
        raise ValueError('Không nhận số âm, NaN hoặc vô cực')
    return n

def scope_rule(category, scope, customer_po, customer):
    """Quy tắc chung khi NHẬP, ĐỔI HẠCH TOÁN và ĐỔI PHÂN LOẠI: vận chuyển gắn PO không được trừ thêm lần 2 (đã có tạm tính trong lãi PO)."""
    if scope == ACTUAL_SHIP and (category != 'Vận chuyển' or not customer_po or not customer or customer == 'Toàn công ty'):
        raise ValueError('Vận chuyển thực tế cần đúng khách hàng, PO khách và loại Vận chuyển')
    if category == 'Vận chuyển' and customer_po and scope == ADDITIONAL:
        raise ValueError('Vận chuyển gắn PO phải thay số tạm tính: chọn Vận chuyển thực tế đã chốt PO khi đủ bill, hoặc Chờ đối soát')

def check_saved(rows, category=None, scope=None):
    """Kiểm dòng ĐÃ LƯU trước khi đổi phân loại/hạch toán hàng loạt (cùng quy tắc lúc nhập)."""
    for r in rows:
        try: scope_rule(category or r['category'], scope or r['scope'], str(r.get('customer_po') or '').strip(), str(r.get('customer') or '').strip())
        except ValueError as exc: raise ValueError(f"{r.get('detail', '')} ({money(r.get('amount'))} VND): {exc}") from None

def normalize(rows):
    out = []
    for i, r in enumerate(rows, 1):
        try:
            day = date.fromisoformat(str(r['Ngày chi'])[:10])
            qty, price = number(r['Số lượng']), number(r['Số tiền'])
            if qty <= 0: raise ValueError('Số lượng phải lớn hơn 0')
            if qty >= Decimal('1e9') or price >= Decimal('1e15') or qty*price >= Decimal('1e15'):
                raise ValueError('Số lượng/số tiền vượt giới hạn cho một dòng chi phí')
            category, scope = str(r['Phân loại']), str(r['Hạch toán'])
            if category not in CATEGORIES or scope not in SCOPES: raise ValueError('Sai phân loại/hạch toán')
            detail = str(r['Chi tiết']).strip()
            if not detail or detail.lower() in ('nan','none','nat'): raise ValueError('Thiếu nội dung')
            if len(detail)>1000: raise ValueError('Nội dung tối đa 1.000 ký tự')
            ref = str(r.get('Tham chiếu PO/bill', '') or '').strip()
            if ref.lower() in ('nan','none','nat'): ref = ''
            if scope == INCLUDED and (not ref or ref.lower() == 'nan'): raise ValueError('Cần tham chiếu khoản đã tính trong PO')
            clean = lambda k: '' if str(r.get(k, '')).strip().lower() in ('nan', 'none', 'nat') else str(r.get(k, '')).strip()
            if len((clean('Tên khách hàng')+detail+ref).encode('utf-8'))>1800:
                raise ValueError('Tên khách/nội dung/tham chiếu quá dài; vui lòng rút gọn nội dung')
            scope_rule(category, scope, clean('PO khách'), clean('Tên khách hàng'))
            out.append(dict(expense_date=day.isoformat(), customer=clean('Tên khách hàng') or 'Toàn công ty',
                            cost_group=clean('Nhóm khoản chi') or category, category=category, detail=detail,
                            quantity=str(qty), unit_amount=str(price), scope=scope, reference=ref, customer_po=clean('PO khách'),
                            amount=str((qty * price).quantize(Decimal('1'), rounding=ROUND_HALF_UP))))
        except (KeyError, ValueError, TypeError, InvalidOperation) as exc:
            raise ValueError(f'Dòng {i}: {exc}') from exc
    if not out: raise ValueError('Chưa có khoản chi')
    return out

def batch_key(rows):
    return hashlib.sha256(json.dumps(sorted(rows, key=lambda r: json.dumps(r, sort_keys=True)), sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def summarize(rows, year=None):
    totals = {s: Decimal(0) for s in SCOPES}
    groups = {}
    for r in rows:
        if year and str(r['expense_date'])[:4] != str(year): continue
        if r['scope'] not in totals: raise ValueError('Khoản chi có hạch toán không hợp lệ')
        amount = number(r['amount'])
        totals[r['scope']] += amount
        key = (r['customer'], r['cost_group'], r['category'], r['scope'])
        groups[key] = groups.get(key, Decimal(0)) + amount
    return totals, groups

def actual_shipping(rows, customer, po):
    key = lambda v: str(v or '').strip().casefold()
    matches = [r for r in rows if r['scope'] == ACTUAL_SHIP and key(r['customer']) == key(customer)
               and key(r.get('customer_po')) == key(po)]
    return sum((number(r['amount']) for r in matches), Decimal(0)) if matches else None

def allocate_shipping(items, actual):
    if not items or actual is None: return items
    weights = [number(i['Giá mua']) for i in items]
    base = sum(weights)
    allocated = Decimal(0)
    for index,item in enumerate(items):
        share = ((actual * weights[index] / base) if base else (actual / len(items)))
        share = share.quantize(Decimal(1),rounding=ROUND_HALF_UP) if index<len(items)-1 else actual-allocated
        # A tiny total shared across many rows must not make the final row negative.
        share = min(share,actual-allocated)
        allocated += share
        old = float(item['Cước'])
        item['Cước'] = float(share)
        item['Giá vốn'] += float(share)-old
        item['Giá vốn / 1'] = item['Giá vốn']/item['SL'] if item['SL'] else 0
        item['_expense_ship'] = True
    return items

def profit_adjustment(rows, hist, year=None):
    """Reverse an estimate once, in the first finalized actual-cost period."""
    totals, _ = summarize(rows, year)
    delta = -totals[ADDITIONAL]
    groups = {}
    key = lambda v: str(v or '').strip().casefold()
    for r in rows:
        if r['scope'] == ACTUAL_SHIP:
            groups.setdefault((key(r['customer']),key(r.get('customer_po'))),[]).append(r)
    for (customer,po), costs in groups.items():
        hs = [h for h in hist if key(h.get('customer')) == customer and key(h.get('quote_no')) == po]
        full = _items(hs)
        if not full or any('Transportation' not in item for item in full):
            raise ValueError(f'Chưa đối chiếu được vận chuyển tạm tính PO {po}; chưa chốt lãi')
        estimate = sum((number(item['Transportation']) for item in full),Decimal(0))
        first = min(str(r['expense_date']) for r in costs)
        if not year or first[:4] == str(year): delta += estimate
        delta -= sum((number(r['amount']) for r in costs if not year or str(r['expense_date'])[:4] == str(year)),Decimal(0))
    return delta

# Chi phí chuẩn bắt buộc lấy từ bảng chi phí từng PO (full_data). Các khoản này ĐÃ nằm trong profit_vnd,
# nên Net Profit = Doanh thu − Tổng chi phí phải trả = Σ lãi PO − chi bổ sung ± (vận chuyển thực tế − tạm tính).
PO_PARTS = [('Tiền mua NCC', 'Total buying price(VND)'), ('GAP', 'GAP'), ('End user', 'End user(%)'),
            ('Buyer', 'Buyer(%)'), ('Quản lý', 'Management fee(%)'), ('Thuế NK', 'Import tax(%)'),
            ('VAT NK', 'VAT'), ('Vận chuyển tạm tính', 'Transportation')]
STANDARD = [label for label, _ in PO_PARTS[:5]]

def _money(value):
    """Decimal, or None when the cell is missing/blank/invalid (never silently 0)."""
    if value is None or str(value).strip().lower() in ('', 'nan', 'none', 'nat'): return None
    try: n = Decimal(str(value).replace(',', ''))
    except (InvalidOperation, ValueError): return None
    return n if n.is_finite() else None

def _items(rows):
    items = []
    for h in rows:
        config = h.get('config_data') or {}
        try:
            while isinstance(config, str): config = json.loads(config or '{}')
        except ValueError: return None
        items.extend((config or {}).get('full_data') or [])
    return items

def cost_report(hist, expenses, customers=None, year=None):
    """Bảng chi phí phải trả + Net Profit cho bộ lọc khách/năm. PO thiếu dữ liệu: 'Chưa đủ', không tính 0."""
    key = lambda v: str(v or '').strip().casefold()
    pick = {key(c) for c in customers} if customers else None
    groups = {}
    for h in hist:
        if pick is not None and key(h.get('customer')) not in pick: continue
        g = groups.setdefault((key(h.get('customer')), key(h.get('quote_no'))),
                              {'customer': str(h.get('customer') or '').strip(), 'po': str(h.get('quote_no') or '').strip(), 'rows': []})
        g['rows'].append(h)
    labels = ['Doanh thu'] + [l for l, _ in PO_PARTS] + ['Hoàn lại (payback)', 'Lãi PO']
    total = {l: Decimal(0) for l in labels}
    po_rows, missing = [], []
    for g in groups.values():
        dates = sorted(str(h.get('date') or '')[:10] for h in g['rows'] if str(h.get('date') or '').strip())
        day = dates[0] if dates else ''
        if year and day[:4] != str(year): continue
        items, reason, sums = _items(g['rows']), None, {l: Decimal(0) for l in labels}
        if not day: reason = 'Thiếu ngày PO'
        elif not items: reason = 'Chưa có bảng chi phí PO'
        else:
            for item in items:
                for label, col in [('Doanh thu', 'Total price(VND)')] + PO_PARTS + [('Lãi PO', 'Profit(VND)')]:
                    n = _money(item.get(col))
                    if n is None: reason = f'Thiếu {label}'; break
                    sums[label] += n
                if reason: break
                sums['Hoàn lại (payback)'] += _money(item.get('Payback(%)')) or Decimal(0)
        if not reason:
            calc = sums['Doanh thu'] - sum(sums[l] for l, _ in PO_PARTS) + sums['Hoàn lại (payback)']
            saved = [_money(h.get('profit_vnd')) for h in g['rows']]
            if sums['Doanh thu'] <= 0: reason = 'Chưa có giá bán'
            elif abs(calc - sums['Lãi PO']) > 2: reason = 'Công thức chi phí PO lệch'
            elif None in saved or abs(sum(saved) - sums['Lãi PO']) > 2: reason = 'Lãi đã lưu lệch bảng chi phí'
        row = {'Khách hàng': g['customer'], 'PO khách': g['po'], 'Ngày': day, 'Tình trạng': reason or 'Đủ', '_items': items or []}
        if reason: missing.append(row)
        else:
            for l in labels: total[l] += sums[l]
            row.update({l: sums[l] for l in labels})
        po_rows.append(row)
    exp = [r for r in expenses if pick is None or key(r.get('customer')) in pick]
    scopes, by_group = summarize(exp, year)
    try:
        ship = profit_adjustment(exp, [h for g in groups.values() for h in g['rows']], year) + scopes[ADDITIONAL]
        ship_error = None
    except (ValueError, KeyError, TypeError, InvalidOperation) as exc:
        ship, ship_error = Decimal(0), str(exc)
    po_cost = sum(total[l] for l, _ in PO_PARTS) - total['Hoàn lại (payback)']
    cost = po_cost + scopes[ADDITIONAL] - ship
    net = total['Doanh thu'] - cost
    complete = not missing and not ship_error
    return dict(total=total, po_rows=po_rows, missing=missing, scopes=scopes, groups=by_group, ship_delta=ship,
                ship_error=ship_error, po_cost=po_cost, cost=cost, net=net, complete=complete,
                final=complete and not scopes[PENDING], n_po=len(po_rows))

def read_rows(client):
    # One SQL statement provides one MVCC snapshot, without REST's row cap.
    rows = client.rpc('crm_company_expense_snapshot', {}).execute().data
    if not isinstance(rows,list): raise RuntimeError('Không đọc được sổ chi phí')
    return rows

def validate_actual_shipping(client, rows):
    hist = []
    for customer,po in {(r['customer'],r.get('customer_po','')) for r in rows if r['scope']==ACTUAL_SHIP}:
        start = 0
        while True:
            part = client.table('crm_shared_history').select('*').eq('customer',customer).eq('quote_no',po).order('id').range(start,start+499).execute().data
            if part is None: raise ValueError('Không đọc được chi phí PO để đối chiếu')
            hist.extend(part)
            if len(part)<500: break
            start += 500
    if any(r['scope']==ACTUAL_SHIP for r in rows): profit_adjustment(rows,hist)

def _vnd(value):
    return money(value)

def _cus_pos(customers, pos, hist, saved):
    """Danh sách khách (Master data + PO + sổ) và PO khách theo từng khách để chọn, không phải gõ tay."""
    key = lambda v: str(v or '').strip().casefold()
    names = {key(c): str(c).strip() for c in list(customers or []) if str(c or '').strip()}
    for r in list(hist or []) + list(saved or []):
        c = str(r.get('customer') or '').strip()
        if c and c != COMPANY: names.setdefault(key(c), c)
    po_map = {}
    for c, p in list(pos or []) + [(h.get('customer'), h.get('quote_no')) for h in hist or []]:
        c, p = str(c or '').strip(), str(p or '').strip()
        if c and p:
            names.setdefault(key(c), c)
            lst = po_map.setdefault(key(c), [])
            if key(p) not in {key(x) for x in lst}: lst.append(p)
    return sorted(names.values(), key=str.casefold), {k: sorted(v) for k, v in po_map.items()}

def _money_cfg(st, cols):
    return {c: st.column_config.NumberColumn(c, format='accounting', step=1) for c in cols}

def render(st, pd, client, insert, refresh, user, today, hist=None, can_profit=False, customers=None, pos=None):
    """Một màn: lọc (năm, khách ẩn/hiện) → tổng chi phí phải trả + Net Profit → 3 thẻ: Theo PO · Theo khách hàng · Nhập chi phí."""
    import io
    import base64
    st.header('Chi phí')
    try: saved = read_rows(client)
    except Exception:
        st.error('Chưa đọc được sổ chi phí. Vui lòng làm mới và kiểm tra kết nối; lợi nhuận chưa thể chốt khi thiếu sổ chi phí.')
        return
    hist = list(hist or []) if can_profit else []
    all_names, po_map = _cus_pos(customers, pos, hist, saved)
    names = sorted({str(r.get('customer') or '').strip() for r in list(saved) + hist} - {''}, key=str.casefold)
    years = sorted({str(r.get('expense_date') or '')[:4] for r in saved} | {str(h.get('date') or '')[:4] for h in hist}
                   - {''}, reverse=True)
    c_year, c_tog, c_pick = st.columns([1, 1.2, 4], vertical_alignment='bottom')
    year = c_year.selectbox('Năm', ['Tất cả'] + [y for y in years if y.isdigit()], key='expense_year')
    year = None if year == 'Tất cả' else year
    show = c_tog.toggle('Lọc khách hàng', key='expense_cus_on', help='Bật để chọn khách; tắt = toàn công ty')
    customers_pick = c_pick.multiselect('Khách hàng', names, key='expense_cus', placeholder='Bấm để chọn hoặc gõ tên khách…',
                                        label_visibility='collapsed') if show else []
    key = lambda v: str(v or '').strip().casefold()
    filtered = [r for r in saved if (not customers_pick or key(r['customer']) in {key(c) for c in customers_pick})
                and (not year or str(r['expense_date'])[:4] == year)]
    if can_profit:
        rep = cost_report(hist, saved, customers_pick or None, year)
        t = rep['total']
        m1, m2, m3 = st.columns(3)
        m1.metric('Doanh thu', f"{_vnd(t['Doanh thu'])} VND", f"{money_short(t['Doanh thu'])} · {rep['n_po'] - len(rep['missing'])}/{rep['n_po']} PO đủ dữ liệu", delta_color='off', delta_arrow='off')
        m2.metric('Tổng chi phí phải trả', f"{_vnd(rep['cost'])} VND" if rep['complete'] else 'Chưa đủ',
                  money_short(rep['cost']) if rep['complete'] else f"tạm tính {_vnd(rep['cost'])} VND", delta_color='off', delta_arrow='off')
        m3.metric('Net Profit', f"{_vnd(rep['net'])} VND" if rep['complete'] else 'Chưa đủ',
                  money_short(rep['net']) if rep['complete'] else f"tạm tính {_vnd(rep['net'])} VND", delta_color='off', delta_arrow='off')
        if rep['missing']:
            st.warning(f"{len(rep['missing'])} PO chưa đủ dữ liệu chi phí nên chưa cộng vào tổng (không tự tính 0). Xem thẻ Theo PO.")
        if rep['ship_error']: st.warning(rep['ship_error'])
        if rep['scopes'][PENDING]:
            st.info(f"Còn {_vnd(rep['scopes'][PENDING])} VND chờ đối soát: Net Profit chưa chốt.")
        lines = [(l, t[l], 'Chuẩn, lấy từ từng PO' if l in STANDARD else 'Từ bảng chi phí PO') for l, _ in PO_PARTS]
        lines += [('Điều chỉnh vận chuyển thực tế', -rep['ship_delta'], 'Bill thực thay số tạm tính'),
                  ('Hoàn lại (payback)', -t['Hoàn lại (payback)'], 'Giảm chi phí'),
                  ('Chi phí phát sinh', rep['scopes'][ADDITIONAL], 'Sổ Chi phí: Chi bổ sung'),
                  ('TỔNG CHI PHÍ PHẢI TRẢ', rep['cost'], ''), ('NET PROFIT', rep['net'], 'Doanh thu − Tổng chi phí')]
        with st.expander('Cách tính tổng chi phí → Net Profit', expanded=False):
            st.dataframe(pd.DataFrame([{'Khoản': l, 'Số tiền (VND)': float(v), 'Đọc là': money_short(v), 'Nguồn': n} for l, v, n in lines if v or l in STANDARD or l in ('TỔNG CHI PHÍ PHẢI TRẢ', 'NET PROFIT')]),
                         hide_index=True, width='stretch', column_config=_money_cfg(st, ['Số tiền (VND)']))
        tab_po, tab_exp, tab_new = st.tabs(['Chi phí theo khách hàng', 'Sổ chi phí phát sinh', 'Nhập chi phí'])
        with tab_po:
            _cost_drill(st, pd, rep['po_rows'], saved, year)
    else:
        st.caption('Vai trò này xem và nhập sổ chi phí; tổng chi phí PO và Net Profit chỉ hiện cho người có quyền xem giá vốn + giá bán.')
        tab_exp, tab_new = st.tabs(['Sổ chi phí phát sinh', 'Nhập chi phí'])
    with tab_exp:
        totals, _ = summarize(filtered)
        st.caption(f"Trong sổ: {_vnd(sum(totals.values()))} VND · Chi bổ sung {_vnd(totals[ADDITIONAL])} · Chờ đối soát {_vnd(totals[PENDING])} · "
                   f"Đã trong giá vốn PO {_vnd(totals[INCLUDED])} · Vận chuyển thực tế {_vnd(totals[ACTUAL_SHIP])}")
        if filtered:
            _ledger_by_customer(st, pd, filtered)
            _saved_panel(st, pd, client, refresh, user, filtered, base64)
        else: st.caption('Chưa có khoản chi trong bộ lọc này. Bấm thẻ "Nhập chi phí" để thêm.')
    with tab_new:
        _entry_panel(st, pd, client, insert, refresh, user, today, io, base64, all_names, po_map)

DRILL_COST = ['Tiền mua NCC', 'End user', 'Buyer', 'Quản lý', 'GAP', 'Thuế NK', 'VAT NK', 'Vận chuyển tạm tính']
ITEM_COLS = [('Item code', 'Mã hàng'), ('Item name', 'Tên hàng'), ("Q'ty", 'SL'), ('Total price(VND)', 'Trị giá bán'), ('Profit(VND)', 'Lãi'),
             ('Total buying price(VND)', 'Tiền mua NCC'), ('End user(%)', 'End user'), ('Buyer(%)', 'Buyer'), ('Management fee(%)', 'Quản lý'),
             ('GAP', 'GAP'), ('Import tax(%)', 'Thuế NK'), ('VAT', 'VAT NK'), ('Transportation', 'Vận chuyển tạm tính'),
             ('Payback(%)', 'Hoàn lại (payback)')]

def _picked(st, pd, df, key, money_cols, hint):
    """Bảng chọn 1 dòng: bấm 1 dòng -> trả chỉ số dòng (chi tiết hiện ngay bên dưới, chỉ của dòng đó)."""
    st.caption(hint)
    ev = st.dataframe(df, hide_index=True, width='stretch', key=key, on_select='rerun', selection_mode='single-row',
                      column_config=_money_cfg(st, [c for c in money_cols if c in df]))
    rows = list(getattr(getattr(ev, 'selection', None), 'rows', None) or [])
    return rows[0] if rows and rows[0] < len(df) else None

def _cost_drill(st, pd, po_rows, expenses, year):
    """Chi phí theo khách: 1 bảng (ẩn/hiện) mỗi khách 1 dòng -> bấm khách xem PO -> bấm PO xem từng item."""
    key = lambda v: str(v or '').strip().casefold()
    if not st.toggle('Hiện bảng chi phí theo khách hàng', value=True, key='expense_show_table'): return
    extra = {}
    for r in expenses:
        if r['scope'] == ADDITIONAL and (not year or str(r['expense_date'])[:4] == str(year)):
            k = (key(r['customer']), key(r.get('customer_po')))
            extra[k] = extra.get(k, Decimal(0)) + number(r['amount'])
    def po_line(r):
        ok = r['Tình trạng'] == 'Đủ'
        add = extra.get((key(r['Khách hàng']), key(r['PO khách'])), Decimal(0))
        line = {'PO khách': r['PO khách'], 'Ngày': r['Ngày'], 'Tình trạng': r['Tình trạng'],
                'Trị giá PO': float(r['Doanh thu']) if ok else None}
        for c in DRILL_COST: line[c] = float(r[c]) if ok else None
        cost = (sum(r[c] for c, _ in PO_PARTS) - r['Hoàn lại (payback)'] + add) if ok else None
        line.update({'Chi phát sinh': float(add), 'Tổng chi phí': float(cost) if ok else None,
                     'Lãi': float(r['Doanh thu'] - cost) if ok else None})
        return line
    groups = {}
    for r in po_rows: groups.setdefault(r['Khách hàng'], []).append(r)
    summary = []
    for cus, rs in groups.items():
        lines = [po_line(r) for r in rs]
        cus_extra = sum((v for (c, p), v in extra.items() if c == key(cus) and p not in {key(r['PO khách']) for r in rs}), Decimal(0))
        tot = lambda c: sum(l[c] or 0 for l in lines)
        row = {'Khách hàng': cus, 'Số PO': len(rs), 'Trị giá PO': tot('Trị giá PO')}
        row.update({c: tot(c) for c in DRILL_COST})
        row['Chi phát sinh'] = tot('Chi phát sinh') + float(cus_extra)
        row['Tổng chi phí'] = tot('Tổng chi phí') + float(cus_extra)
        row['Lãi'] = row['Trị giá PO'] - row['Tổng chi phí']
        row['PO thiếu dữ liệu'] = sum(1 for l in lines if l['Tình trạng'] != 'Đủ')
        summary.append(row)
    if not summary: st.caption('Chưa có PO trong bộ lọc này.'); return
    summary.sort(key=lambda r: -r['Trị giá PO'])
    money_cols = ['Trị giá PO', 'Tổng chi phí', 'Lãi'] + DRILL_COST + ['Chi phát sinh']
    order = lambda first: first + money_cols + [c for c in ('PO thiếu dữ liệu',)]
    summary = [{c: r[c] for c in order(['Khách hàng', 'Số PO'])} for r in summary]
    i = _picked(st, pd, pd.DataFrame(summary), 'expense_cus_tbl', money_cols, 'Tick 1 khách để xem chi phí từng PO của khách đó; bỏ tick là ẩn hết bảng con.')
    cus = summary[i]['Khách hàng'] if i is not None else None
    if st.session_state.get('_exp_cus_open') != cus:   # bỏ tick / đổi khách -> bảng PO, item cũ ẩn hết, mở lại bắt đầu từ đầu
        for k in [k for k in st.session_state if str(k).startswith('expense_po_tbl_')]: del st.session_state[k]
        st.session_state['_exp_cus_open'] = cus
    if cus is None: return
    rs = sorted(groups[cus], key=lambda r: r['Ngày'], reverse=True)
    with st.container(border=True):
        st.markdown(f"**{cus}** · {len(rs)} PO · trị giá {money(summary[i]['Trị giá PO'])} VND · chi phí {money(summary[i]['Tổng chi phí'])} VND")
        j = _picked(st, pd, pd.DataFrame([po_line(r) for r in rs], columns=['PO khách', 'Ngày'] + money_cols + ['Tình trạng']), f'expense_po_tbl_{key(cus)}', money_cols, 'Tick 1 PO để xem từng item; bỏ tick là ẩn.')
        if j is None: return
        r = rs[j]
        st.markdown(f"**PO {r['PO khách']}** · {r['Ngày']} · {len(r['_items'])} item")
        if not r['_items']: st.caption(r['Tình trạng']); return
        items = [{label: (it.get(col) if col in ('Item code', 'Item name') else _num_or_none(it.get(col))) for col, label in ITEM_COLS} for it in r['_items']]
        st.dataframe(pd.DataFrame(items), hide_index=True, width='stretch',
                     column_config=_money_cfg(st, [l for c, l in ITEM_COLS if c not in ('Item code', 'Item name', "Q'ty")]))

def _num_or_none(v):
    n = _money(v)
    return float(n) if n is not None else None

def _ledger_by_customer(st, pd, filtered):
    """Sổ chi phí phát sinh: 1 bảng tổng theo khách -> bấm khách xem từng khoản chi (không liệt kê dài mọi khách)."""
    groups = {}
    for r in filtered: groups.setdefault(r['customer'], []).append(r)
    summary = []
    for cus, rs in groups.items():
        t = {s: sum((number(r['amount']) for r in rs if r['scope'] == s), Decimal(0)) for s in SCOPES}
        summary.append({'Khách hàng': cus, 'Số khoản': len(rs), **{s: float(v) for s, v in t.items()}, 'Tổng': float(sum(t.values()))})
    summary.sort(key=lambda r: -r['Tổng'])
    i = _picked(st, pd, pd.DataFrame(summary), 'expense_ledger_tbl', SCOPES + ['Tổng'], 'Bấm 1 khách để xem từng khoản chi.')
    if i is None: return
    cus = summary[i]['Khách hàng']
    cols = ['Ngày chi', 'PO khách', 'Phân loại', 'Chi tiết', 'Số lượng', 'Số tiền', 'Tổng chi phí', 'Hạch toán', 'Tham chiếu PO/bill']
    rows = display_rows(sorted(groups[cus], key=lambda r: str(r['expense_date']), reverse=True))
    st.markdown(f"**{cus}** · {len(rows)} khoản · {money(summary[i]['Tổng'])} VND")
    st.dataframe(pd.DataFrame(rows, columns=cols), hide_index=True, width='stretch', column_config=_money_cfg(st, ['Số tiền', 'Tổng chi phí']))

def _save_batch(st, client, insert, refresh, user, rows, nonce=''):
    key = batch_key(rows) if not nonce else hashlib.sha256((batch_key(rows) + nonce).encode()).hexdigest()
    payload = [{**{k: v for k, v in r.items() if k != 'amount'}, 'batch_key': key, 'line_no': i, 'created_by': user} for i, r in enumerate(rows, 1)]
    try:
        validate_actual_shipping(client, rows)
        insert('crm_company_expenses', payload)
        return True
    except ValueError as exc: st.error(str(exc))
    except Exception:
        st.error('Không lưu được. Đợt này đã lưu rồi (trùng) hoặc mất kết nối; mở thẻ "Theo khách hàng" kiểm tra trước khi thử lại.')
    return False

def _entry_panel(st, pd, client, insert, refresh, user, today, io, base64, customers=(), pos=None):
    pos = pos or {}
    key = lambda v: str(v or '').strip().casefold()
    if st.session_state.pop('_exp_saved_msg', None): st.success(st.session_state.pop('_exp_saved_txt', 'Đã lưu khoản chi'))
    mode = st.radio('Cách nhập', ['Nhập tay', 'Nhập Excel'], horizontal=True, key='expense_mode', label_visibility='collapsed')
    if mode == 'Nhập tay': _manual_entry(st, client, insert, refresh, user, today, io, base64, customers, pos, key)
    else: _excel_entry(st, pd, client, insert, refresh, user, today, io, base64, customers, pos)

def _manual_entry(st, client, insert, refresh, user, today, io, base64, customers, pos, key):
    if st.session_state.pop('_exp_reset', False):
        st.session_state.update(exp_detail='', exp_price=0.0, exp_qty=1.0, exp_ref='')
        st.session_state['exp_nonce'] = hashlib.sha256(str(datetime.now().timestamp()).encode()).hexdigest()[:12]
    nonce = st.session_state.setdefault('exp_nonce', hashlib.sha256(str(datetime.now().timestamp()).encode()).hexdigest()[:12])
    st.caption('Mỗi lần nhập 1 khoản chi cho 1 khách. Chi phí chung công ty: chọn "Toàn công ty".')
    c1, c2, c3 = st.columns([1, 2, 2])
    day = c1.date_input('Ngày chi', value=today, key='exp_day', format='DD/MM/YYYY')
    cus = c2.selectbox('Khách hàng', [COMPANY] + list(customers), key='exp_cus')
    po = c3.selectbox('PO khách (nếu có)', [''] + pos.get(key(cus), []), key='exp_po', format_func=lambda v: v or '— Không gắn PO —')
    c4, c5 = st.columns([1, 3])
    cat = c4.selectbox('Khoản chi', CATEGORIES, key='exp_cat')
    detail = c5.text_input('Nội dung', key='exp_detail', placeholder='vd: Taxi giao hàng, ăn trưa với khách…')
    c6, c7, c8 = st.columns([1, 2, 2])
    qty = c6.number_input('Số lượng', min_value=1.0, value=1.0, step=1.0, key='exp_qty')
    price = c7.number_input('Đơn giá (VND)', min_value=0.0, step=10000.0, format='%.0f', key='exp_price')
    scope0 = default_scope(cat, po)
    scope = c8.selectbox('Hạch toán', SCOPES, index=SCOPES.index(scope0), key=f'exp_scope_{cat}_{bool(po)}',
                         help='Chi bổ sung: trừ vào Net Profit. Chờ đối soát: chưa chốt. Vận chuyển thực tế: thay cước tạm tính của PO.')
    total = Decimal(str(qty)) * Decimal(str(price))
    c8.caption(f'Thành tiền: **{money(total)} VND** ({money_short(total)})')
    c9, c10 = st.columns([1, 2])
    ref = c9.text_input('Số bill / tham chiếu', key='exp_ref', placeholder='không bắt buộc')
    bill = c10.file_uploader('Ảnh bill (không bắt buộc)', type=['png', 'jpg', 'jpeg'], key=f'exp_bill_{nonce}')
    if st.button('💾 Lưu khoản chi', type='primary', key='exp_save'):
        try:
            if not detail.strip(): raise ValueError('Nhập Nội dung khoản chi (vd: Taxi giao hàng)')
            if not price: raise ValueError('Nhập Đơn giá (VND)')
            raw = bill.getvalue() if bill else None
            if raw and len(raw) > 2_000_000: raise ValueError('Ảnh bill tối đa 2 MB')
            if raw:
                from PIL import Image
                Image.open(io.BytesIO(raw)).verify()
                ref = ref.strip() or 'bill-' + hashlib.sha256(raw).hexdigest()[:12]
            rows = normalize([{'Ngày chi': day.isoformat(), 'Tên khách hàng': cus, 'Nhóm khoản chi': '', 'Phân loại': cat, 'Chi tiết': detail,
                               'Số lượng': qty, 'Số tiền': price, 'Hạch toán': scope, 'Tham chiếu PO/bill': ref, 'PO khách': po}])
            rows[0]['bill_image'] = base64.b64encode(raw).decode() if raw else None
        except (ValueError, OSError, SyntaxError) as exc:
            st.error(str(exc)); return
        if _save_batch(st, client, insert, refresh, user, rows, nonce):
            st.session_state.update(_exp_reset=True, _exp_saved_msg=True,
                                    _exp_saved_txt=f'Đã lưu: {cus} · {cat} · {detail.strip()} · {money(total)} VND')
            refresh(); st.rerun()

def _template(pd, io, customers, pos):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine='openpyxl') as w:
        pd.DataFrame(columns=COLUMNS).to_excel(w, index=False, sheet_name='Chi phí')
        n = max(len(customers) + 1, len(CATEGORIES), len(SCOPES))
        pad = lambda xs: list(xs) + [''] * (n - len(xs))
        pd.DataFrame({'Tên khách hàng': pad([COMPANY] + list(customers)),
                      'Phân loại': pad(CATEGORIES), 'Hạch toán': pad(SCOPES)}).to_excel(w, index=False, sheet_name='Danh mục')
        pd.DataFrame([{'Tên khách hàng': c, 'PO khách': p} for c in customers for p in pos.get(str(c).strip().casefold(), [])],
                     columns=['Tên khách hàng', 'PO khách']).to_excel(w, index=False, sheet_name='PO theo khách')
    return buf.getvalue()

def _excel_entry(st, pd, client, insert, refresh, user, today, io, base64, customers, pos):
    st.caption('1) Tải mẫu → mỗi dòng 1 khoản chi: Tên khách hàng, Phân loại, Chi tiết, Số tiền (bắt buộc); Ngày chi trống = hôm nay, Số lượng trống = 1, '
               'Hạch toán trống = Chi bổ sung. Tên khách/PO/phân loại lấy đúng ở sheet "Danh mục", "PO theo khách". 2) Kéo file vào → kiểm tra → Lưu.')
    c1, c2 = st.columns([1, 3], vertical_alignment='bottom')
    c1.download_button('Tải mẫu Excel', _template(pd, io, customers, pos), 'MAU_CHI_PHI.xlsx')
    upload = c2.file_uploader('Nhập Excel (.xlsx)', type=['xlsx'], key=f"expense_excel_{st.session_state.get('_exp_up', 0)}")
    if not upload: return
    embedded_images = {}
    try:
        source = pd.read_excel(upload, sheet_name=0, dtype=object)
        source.columns = [str(c).strip() for c in source.columns]
        miss = [c for c in REQUIRED_EXCEL if c not in source.columns]
        if miss: raise ValueError(f'Excel thiếu cột {", ".join(miss)}; dùng file mẫu bên trên')
        for c in COLUMNS:
            if c not in source.columns: source[c] = None
        source = source[COLUMNS].copy()
        from openpyxl import load_workbook
        book = load_workbook(io.BytesIO(upload.getvalue()))
        for picture in book.worksheets[0]._images:
            index = picture.anchor._from.row - 1
            if index < 0 or index >= len(source): raise ValueError('Ảnh Excel phải nằm trên đúng dòng chi phí')
            raw = picture._data()
            if len(raw) > 2_000_000: raise ValueError('Mỗi ảnh bill tối đa 2 MB')
            ref = source.iloc[index]['Tham chiếu PO/bill']
            if _blank(ref):
                ref = 'excel-bill-' + hashlib.sha256(raw).hexdigest()[:16]
                source.loc[source.index[index], 'Tham chiếu PO/bill'] = ref
            ref = str(ref).strip()
            if ref in embedded_images: raise ValueError('Mỗi tham chiếu bill chỉ nhận một ảnh')
            embedded_images[ref] = raw
    except Exception as exc:
        st.error(str(exc)); return
    good, errors = prepare(source.to_dict('records'), customers, pos, today)
    digest = hashlib.sha256(upload.getvalue()).hexdigest()[:16]
    if errors:
        st.error(f'{len(errors)} dòng chưa đúng — sửa trong file rồi kéo lại:')
        st.dataframe(pd.DataFrame([{'Dòng trong Excel': str(i + 1), 'Lỗi': e} for i, e in errors]), hide_index=True, width='stretch')
    if not good:
        if not errors: st.info('File chưa có dòng chi phí nào.')
        return
    df = pd.DataFrame(good, columns=COLUMNS)
    for c in ('Số lượng', 'Số tiền'): df[c] = df[c].astype(float)
    df.insert(0, 'Chọn', False)
    edited = st.data_editor(df, key='expense_editor_' + digest, hide_index=True, width='stretch', disabled=['Tên khách hàng', 'PO khách'],
        column_config={'Phân loại': st.column_config.SelectboxColumn(options=CATEGORIES, required=True),
                       'Hạch toán': st.column_config.SelectboxColumn(options=SCOPES, required=True),
                       'Số tiền': st.column_config.NumberColumn('Số tiền', format='accounting', step=1)})
    if st.toggle('Đổi phân loại hàng loạt', key='expense_bulk_on'):
        b1, b2 = st.columns(2)
        category = b1.selectbox('Phân loại', CATEGORIES, key='expense_bulk_cat')
        mode = b2.radio('Áp dụng cho', ['Các dòng được chọn', 'Tất cả dòng'], horizontal=True, key='expense_bulk_mode')
        edited.loc[edited.index if mode == 'Tất cả dòng' else edited['Chọn'].eq(True), 'Phân loại'] = category
    bills = st.file_uploader('Ảnh bill rời (tên file khớp cột Tham chiếu PO/bill)', type=['png', 'jpg', 'jpeg'], accept_multiple_files=True, key='expense_bills')
    try:
        rows = normalize(edited.drop(columns=['Chọn']).to_dict('records'))
        images = dict(embedded_images)
        from PIL import Image
        for bill in bills or []:
            if bill.size > 2_000_000: raise ValueError('Mỗi ảnh bill tối đa 2 MB')
            Image.open(io.BytesIO(bill.getvalue())).verify()
            if bill.name in images: raise ValueError('Ảnh bill trùng tên')
            images[bill.name] = bill.getvalue()
        for name, raw in list(images.items()):
            Image.open(io.BytesIO(raw)).verify()
            images[name] = base64.b64encode(raw).decode()
        for r in rows: r['bill_image'] = images.get(r['reference'])
        if set(images) - {r['reference'] for r in rows}: raise ValueError('Có ảnh chưa gắn với dòng chi phí')
    except (ValueError, OSError, SyntaxError) as exc:
        st.error(str(exc)); return
    total = sum(Decimal(r['amount']) for r in rows)
    by_cus = {}
    for r in rows: by_cus[r['customer']] = by_cus.get(r['customer'], Decimal(0)) + Decimal(r['amount'])
    st.caption('Theo khách: ' + ' · '.join(f'{c} {money(v)}' for c, v in by_cus.items()))
    label = f'💾 Lưu {len(rows)} khoản · {money(total)} VND ({money_short(total)})'
    if errors: st.caption('Còn dòng lỗi ở trên: sửa file rồi kéo lại để lưu đủ; hoặc lưu trước các dòng đúng.')
    if st.button(label, type='primary', key='expense_save_excel'):
        if _save_batch(st, client, insert, refresh, user, rows):
            st.session_state.update(_exp_saved_msg=True, _exp_saved_txt=f'Đã lưu {len(rows)} khoản chi từ Excel · {money(total)} VND')
            st.session_state['_exp_up'] = st.session_state.get('_exp_up', 0) + 1
            refresh(); st.rerun()

def _saved_panel(st, pd, client, refresh, user, filtered, base64):
    with st.expander('Xem bill · lịch sử · đổi phân loại · đối soát'):
        options = filtered
        if options:
            selected = st.selectbox('Xem bill', range(len(options)), format_func=lambda i: f"{options[i]['expense_date']} · {options[i]['customer']} · {options[i]['detail']}")
            if st.button('Mở ảnh bill'):
                try:
                    result = client.table('crm_company_expenses').select('bill_image').eq('id', options[selected]['id']).execute().data
                    if result and result[0].get('bill_image'): st.image(base64.b64decode(result[0]['bill_image'],validate=True))
                    else: st.info('Khoản chi này chưa có ảnh bill')
                except Exception: st.error('Chưa mở được ảnh bill. Dữ liệu chi phí đã lưu được giữ nguyên; vui lòng thử lại.')
            if st.button('Xem lịch sử khoản chi'):
                try:
                    history = client.table('crm_company_expense_audit').select('*').eq('expense_id', options[selected]['id']).order('id').execute().data
                    st.dataframe(pd.DataFrame(history or []), width='stretch')
                except Exception: st.error('Chưa đọc được lịch sử khoản chi. Vui lòng thử lại.')
        st.caption('Khoản đã lưu được giữ nguyên để truy vết. Đối soát từng dòng hoặc toàn bộ kết quả lọc bên dưới.')
        labels = {r['id']: f"{i}. {r['customer']} · {r['detail']} · {money(r['amount'])} VND" for i,r in enumerate(filtered,1)}
        ids = st.multiselect('Chọn dòng cần xử lý', [r['id'] for r in filtered], format_func=lambda k: labels[k])
        all_rows = st.checkbox('Áp dụng tất cả dòng đang lọc')
        saved_category = st.selectbox('Phân loại khoản đã lưu', CATEGORIES)
        if st.button('Lưu phân loại'):
            targets = filtered if all_rows else [r for r in filtered if r['id'] in ids]
            if not targets: st.info('Chưa chọn dòng')
            else:
                try:
                    check_saved(targets, category=saved_category)
                    client.rpc('crm_classify_company_expenses', {'p_rows': [{'id': r['id'], 'category': r['category']} for r in targets], 'p_category': saved_category, 'p_actor': user}).execute()
                    refresh(); st.rerun()
                except ValueError as exc: st.error(str(exc))
                except Exception: st.error('Không cập nhật được phân loại; làm mới để kiểm tra dữ liệu mới nhất.')
        new_scope = st.selectbox('Hạch toán sau đối soát', SCOPES)
        if st.button('Ghi nhận đối soát'):
            targets = filtered if all_rows else [r for r in filtered if r['id'] in ids]
            if not targets: st.info('Chưa chọn dòng')
            elif new_scope == INCLUDED and any(not r['reference'] for r in targets): st.error('Thiếu tham chiếu PO/bill')
            else:
                try:
                    check_saved(targets, scope=new_scope)
                    validate_actual_shipping(client, [{**r,'scope':new_scope} for r in targets])
                    client.rpc('crm_reconcile_company_expenses', {'p_rows': [{'id': r['id'], 'scope': r['scope']} for r in targets], 'p_scope': new_scope, 'p_actor': user}).execute()
                    refresh(); st.rerun()
                except ValueError as exc: st.error(str(exc))
                except Exception: st.error('Đối soát không thành công; dữ liệu có thể đã được người khác sửa. Làm mới và thử lại.')
