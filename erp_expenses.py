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
            if scope == ACTUAL_SHIP and (category != 'Vận chuyển' or not clean('PO khách') or not clean('Tên khách hàng')):
                raise ValueError('Vận chuyển thực tế cần đúng khách hàng, PO khách và loại Vận chuyển')
            if category == 'Vận chuyển' and clean('PO khách') and scope == ADDITIONAL:
                raise ValueError('Vận chuyển gắn PO phải thay số tạm tính: chọn Vận chuyển thực tế đã chốt PO khi đủ bill, hoặc Chờ đối soát')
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
        full = []
        for h in hs:
            config = h.get('config_data') or '{}'
            if isinstance(config,str): config = json.loads(config)
            full.extend(config.get('full_data') or [])
        if not full or any('Transportation' not in item for item in full):
            raise ValueError(f'Chưa đối chiếu được vận chuyển tạm tính PO {po}; chưa chốt lãi')
        estimate = sum((number(item['Transportation']) for item in full),Decimal(0))
        first = min(str(r['expense_date']) for r in costs)
        if not year or first[:4] == str(year): delta += estimate
        delta -= sum((number(r['amount']) for r in costs if not year or str(r['expense_date'])[:4] == str(year)),Decimal(0))
    return delta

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

def render(st, pd, client, insert, refresh, user, today):
    import io
    import base64
    st.header('Chi phí')
    st.caption('Số tiền = đơn giá VND; tổng chi phí = số lượng × số tiền. Vận chuyển trong báo giá là tạm tính. Gắn đúng khách + PO và chọn Vận chuyển thực tế đã chốt PO khi đã nhập đủ bill: số thực sẽ thay số tạm tính, không trừ hai lần. Chưa đủ bill thì để Chờ đối soát.')
    st.caption('Đã trong giá vốn PO chỉ dùng cho khoản thực tế đã hạch toán ở nguồn khác; không dùng để bỏ qua chi phí tạm tính trong báo giá.')
    try: saved = read_rows(client)
    except Exception:
        st.error('Chưa đọc được sổ chi phí. Vui lòng làm mới và kiểm tra kết nối; lợi nhuận chưa thể chốt khi thiếu sổ chi phí.')
        return
    customer = st.text_input('Lọc khách hàng (để trống = toàn công ty)')
    filtered = [r for r in saved if customer.casefold() in r['customer'].casefold()]
    totals, groups = summarize(filtered)
    st.metric('Tổng bill trong sổ', f'{sum(totals.values()):,.0f} VND')
    st.dataframe(pd.DataFrame([dict(zip(['Khách hàng', 'Khoản lớn', 'Phân loại', 'Hạch toán'], k), **{'Tổng chi phí': float(v)}) for k,v in groups.items()]), use_container_width=True)
    template = pd.DataFrame([{k: v for k,v in zip(COLUMNS, [today, '', '', 'Khác', '', 1, 0, PENDING, '', ''])}])
    buf = io.BytesIO()
    template.to_excel(buf, index=False)
    st.download_button('Tải mẫu Excel', buf.getvalue(), 'MAU_CHI_PHI.xlsx')
    upload = st.file_uploader('Nhập Excel (.xlsx)', type=['xlsx'], key='expense_excel')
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
    category = st.selectbox('Phân loại hàng loạt', CATEGORIES)
    mode = st.radio('Áp dụng cho', ['Các dòng được chọn', 'Tất cả dòng'], horizontal=True)
    source.insert(0, 'Chọn', False)
    edited = st.data_editor(source, num_rows='dynamic', key='expense_editor_' + digest,
        column_config={'Phân loại': st.column_config.SelectboxColumn(options=CATEGORIES, required=True),
                       'Hạch toán': st.column_config.SelectboxColumn(options=SCOPES, required=True)}, use_container_width=True)
    # Category override is explicit and previewed; the database batch remains atomic.
    if st.checkbox('Áp dụng phân loại hàng loạt vào bản xem trước'):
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
        st.dataframe(pd.DataFrame(display_rows([{**r, 'bill_image': bool(r['bill_image'])} for r in rows])), use_container_width=True)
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
    if saved:
        st.subheader('Chi tiết đã lưu')
        st.dataframe(pd.DataFrame(display_rows(filtered)), use_container_width=True)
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
                    st.dataframe(pd.DataFrame(history or []), use_container_width=True)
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
                    client.rpc('crm_classify_company_expenses', {'p_rows': [{'id': r['id'], 'category': r['category']} for r in targets], 'p_category': saved_category, 'p_actor': user}).execute()
                    refresh(); st.rerun()
                except Exception: st.error('Không cập nhật được phân loại; làm mới để kiểm tra dữ liệu mới nhất.')
        new_scope = st.selectbox('Hạch toán sau đối soát', SCOPES)
        if st.button('Ghi nhận đối soát'):
            targets = filtered if all_rows else [r for r in filtered if r['id'] in ids]
            if not targets: st.info('Chưa chọn dòng')
            elif new_scope == INCLUDED and any(not r['reference'] for r in targets): st.error('Thiếu tham chiếu PO/bill')
            else:
                try:
                    validate_actual_shipping(client, [{**r,'scope':new_scope} for r in targets])
                    client.rpc('crm_reconcile_company_expenses', {'p_rows': [{'id': r['id'], 'scope': r['scope']} for r in targets], 'p_scope': new_scope, 'p_actor': user}).execute()
                    refresh(); st.rerun()
                except ValueError as exc: st.error(str(exc))
                except Exception: st.error('Đối soát không thành công; dữ liệu có thể đã được người khác sửa. Làm mới và thử lại.')
