"""Company expenses: append-only batches, decimal arithmetic, explicit cost scope."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date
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
        except ValueError as exc: raise ValueError(f"{r.get('detail', '')} ({r.get('amount', '')} VND): {exc}") from None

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
        row = {'Khách hàng': g['customer'], 'PO khách': g['po'], 'Ngày': day, 'Tình trạng': reason or 'Đủ'}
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
    return f'{float(value):,.0f}'

def render(st, pd, client, insert, refresh, user, today, hist=None, can_profit=False):
    """Một màn: lọc (năm, khách ẩn/hiện) → tổng chi phí phải trả + Net Profit → 3 thẻ: Theo PO · Khoản phát sinh · Nhập chi phí."""
    import io
    import base64
    st.header('Chi phí')
    try: saved = read_rows(client)
    except Exception:
        st.error('Chưa đọc được sổ chi phí. Vui lòng làm mới và kiểm tra kết nối; lợi nhuận chưa thể chốt khi thiếu sổ chi phí.')
        return
    hist = list(hist or []) if can_profit else []
    names = sorted({str(r.get('customer') or '').strip() for r in list(saved) + hist} - {''}, key=str.casefold)
    years = sorted({str(r.get('expense_date') or '')[:4] for r in saved} | {str(h.get('date') or '')[:4] for h in hist}
                   - {''}, reverse=True)
    c_year, c_tog, c_pick = st.columns([1, 1.2, 4], vertical_alignment='bottom')
    year = c_year.selectbox('Năm', ['Tất cả'] + [y for y in years if y.isdigit()], key='expense_year')
    year = None if year == 'Tất cả' else year
    show = c_tog.toggle('Lọc khách hàng', key='expense_cus_on', help='Bật để chọn khách; tắt = toàn công ty')
    customers = c_pick.multiselect('Khách hàng', names, key='expense_cus', placeholder='Bấm để chọn hoặc gõ tên khách…',
                                   label_visibility='collapsed') if show else []
    key = lambda v: str(v or '').strip().casefold()
    filtered = [r for r in saved if (not customers or key(r['customer']) in {key(c) for c in customers})
                and (not year or str(r['expense_date'])[:4] == year)]
    if can_profit:
        rep = cost_report(hist, saved, customers or None, year)
        t = rep['total']
        m1, m2, m3 = st.columns(3)
        m1.metric('Doanh thu', f"{_vnd(t['Doanh thu'])} VND", f"{rep['n_po'] - len(rep['missing'])}/{rep['n_po']} PO đủ dữ liệu", delta_color='off')
        m2.metric('Tổng chi phí phải trả', f"{_vnd(rep['cost'])} VND" if rep['complete'] else 'Chưa đủ',
                  None if rep['complete'] else f"tạm tính {_vnd(rep['cost'])} VND", delta_color='off')
        m3.metric('Net Profit', f"{_vnd(rep['net'])} VND" if rep['complete'] else 'Chưa đủ',
                  None if rep['complete'] else f"tạm tính {_vnd(rep['net'])} VND", delta_color='off')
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
        with st.expander('Cách tính tổng chi phí → Net Profit', expanded=True):
            st.dataframe(pd.DataFrame([{'Khoản': l, 'Số tiền (VND)': float(v), 'Nguồn': n} for l, v, n in lines if v or l in STANDARD or l in ('TỔNG CHI PHÍ PHẢI TRẢ', 'NET PROFIT')]),
                         hide_index=True, width='stretch',
                         column_config={'Số tiền (VND)': st.column_config.NumberColumn(format='localized')})
        tab_po, tab_exp, tab_new = st.tabs(['Theo PO', 'Khoản phát sinh', 'Nhập chi phí'])
        with tab_po:
            cols = ['Khách hàng', 'PO khách', 'Ngày', 'Tình trạng', 'Doanh thu'] + [l for l, _ in PO_PARTS] + ['Lãi PO']
            st.dataframe(pd.DataFrame([{c: (float(r[c]) if isinstance(r.get(c), Decimal) else r.get(c)) for c in cols} for r in rep['po_rows']], columns=cols),
                         hide_index=True, width='stretch')
    else:
        st.caption('Vai trò này xem và nhập sổ chi phí; tổng chi phí PO và Net Profit chỉ hiện cho người có quyền xem giá vốn + giá bán.')
        tab_exp, tab_new = st.tabs(['Khoản phát sinh', 'Nhập chi phí'])
    with tab_exp:
        totals, groups = summarize(filtered)
        st.caption(f"Trong sổ: {_vnd(sum(totals.values()))} VND · Chi bổ sung {_vnd(totals[ADDITIONAL])} · Chờ đối soát {_vnd(totals[PENDING])} · "
                   f"Đã trong giá vốn PO {_vnd(totals[INCLUDED])} · Vận chuyển thực tế {_vnd(totals[ACTUAL_SHIP])}")
        if groups:
            st.dataframe(pd.DataFrame([dict(zip(['Khách hàng', 'Khoản chi', 'Phân loại', 'Hạch toán'], k), **{'Tổng chi phí': float(v)}) for k, v in groups.items()]),
                         hide_index=True, width='stretch')
        if filtered: _saved_panel(st, pd, client, refresh, user, filtered, base64)
        else: st.caption('Chưa có khoản chi trong bộ lọc này.')
    with tab_new:
        _entry_panel(st, pd, client, insert, refresh, user, today, io, base64)

def _entry_panel(st, pd, client, insert, refresh, user, today, io, base64):
    st.caption('Số tiền = đơn giá VND; tổng = số lượng × số tiền. Vận chuyển gắn khách + PO: khi đủ bill chọn "Vận chuyển thực tế đã chốt PO" '
               '(thay số tạm tính, không trừ hai lần), chưa đủ bill để "Chờ đối soát".')
    template = pd.DataFrame([{k: v for k,v in zip(COLUMNS, [today, '', '', 'Khác', '', 1, 0, PENDING, '', ''])}])
    buf = io.BytesIO()
    template.to_excel(buf, index=False)
    c1, c2 = st.columns([1, 3], vertical_alignment='bottom')
    c1.download_button('Tải mẫu Excel', buf.getvalue(), 'MAU_CHI_PHI.xlsx')
    upload = c2.file_uploader('Nhập Excel (.xlsx)', type=['xlsx'], key='expense_excel')
    embedded_images = {}
    try:
        source = pd.read_excel(upload) if upload else template
        if not set(COLUMNS).issubset(source.columns): raise ValueError('Excel thiếu cột; dùng mẫu bên trên')
        source = source[COLUMNS].copy()
        source['Ngày chi'] = pd.to_datetime(source['Ngày chi'], errors='raise').dt.date
        if upload:
            from openpyxl import load_workbook
            book = load_workbook(io.BytesIO(upload.getvalue()))
            for picture in book.active._images:
                index = picture.anchor._from.row - 1
                if index < 0 or index >= len(source): raise ValueError('Ảnh Excel phải nằm trên đúng dòng chi phí')
                raw = picture._data()
                if len(raw) > 2_000_000: raise ValueError('Mỗi ảnh bill tối đa 2 MB')
                ref = str(source.iloc[index]['Tham chiếu PO/bill'])
                if not ref.strip() or ref.lower() == 'nan':
                    ref = 'excel-bill-' + hashlib.sha256(raw).hexdigest()[:16]
                    source.loc[source.index[index], 'Tham chiếu PO/bill'] = ref
                if ref in embedded_images: raise ValueError('Mỗi tham chiếu bill chỉ nhận một ảnh')
                embedded_images[ref] = raw
    except Exception as exc:
        st.error(str(exc)); return
    digest = hashlib.sha256(upload.getvalue()).hexdigest() if upload else 'manual'
    source.insert(0, 'Chọn', False)
    edited = st.data_editor(source, num_rows='dynamic', key='expense_editor_' + digest,
        column_config={'Phân loại': st.column_config.SelectboxColumn(options=CATEGORIES, required=True),
                       'Hạch toán': st.column_config.SelectboxColumn(options=SCOPES, required=True)}, width='stretch')
    # Category override is explicit and previewed; the database batch remains atomic.
    if st.toggle('Đổi phân loại hàng loạt', key='expense_bulk_on'):
        b1, b2 = st.columns(2)
        category = b1.selectbox('Phân loại', CATEGORIES, key='expense_bulk_cat')
        mode = b2.radio('Áp dụng cho', ['Các dòng được chọn', 'Tất cả dòng'], horizontal=True, key='expense_bulk_mode')
        edited.loc[edited.index if mode == 'Tất cả dòng' else edited['Chọn'].eq(True), 'Phân loại'] = category
    bills = st.file_uploader('Ảnh bill cho đợt nhập (tên file khớp Tham chiếu PO/bill)', type=['png','jpg','jpeg'], accept_multiple_files=True)
    try:
        rows = normalize(edited.to_dict('records'))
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
        for r in rows:
            r['bill_image'] = images.get(r['reference'])
        if set(images) - {r['reference'] for r in rows}: raise ValueError('Có ảnh chưa gắn với dòng chi phí')
        st.dataframe(pd.DataFrame(display_rows([{**r, 'bill_image': bool(r['bill_image'])} for r in rows])), width='stretch')
        st.metric('Tổng đợt nhập', f"{sum(Decimal(r['amount']) for r in rows):,.0f} VND")
        if st.button('Lưu đợt chi phí', type='primary'):
            key = batch_key(rows)
            payload = [{**{k:v for k,v in r.items() if k != 'amount'}, 'batch_key': key, 'line_no': i, 'created_by': user} for i,r in enumerate(rows, 1)]
            try:
                validate_actual_shipping(client, rows)
                insert('crm_company_expenses', payload)
                refresh(); st.success('Đã lưu đợt chi phí'); st.rerun()
            except ValueError as exc: st.error(str(exc))
            except Exception:
                st.error('Không lưu được. Đợt trùng bị chặn; hãy kiểm tra sổ và kết nối trước khi thử lại.')
    except (ValueError, OSError, SyntaxError) as exc: st.info(str(exc))

def _saved_panel(st, pd, client, refresh, user, filtered, base64):
    st.dataframe(pd.DataFrame(display_rows(filtered)), width='stretch')
    with st.expander('Xem bill · lịch sử · phân loại · đối soát'):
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
        labels = {r['id']: f"{i}. {r['customer']} · {r['detail']} · {r['amount']} VND" for i,r in enumerate(filtered,1)}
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
