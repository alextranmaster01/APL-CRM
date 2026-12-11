"""Company expenses: append-only batches, decimal arithmetic, explicit cost scope."""
from erp_hint import hint as ihint  # 23/11: chữ giải thích → nút ⓘ
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date, datetime
import re
import hashlib
import json
import erp_customs_profit as HQ
from erp_grid import grid_row
from crm_tab_fragment import rerun_local

CATEGORIES = ['Vận chuyển', 'Comm', 'Quà tặng', 'Công tác', 'Taxi', 'Ăn uống', 'Chế tài', 'Mua hàng của nhà cung cấp', 'Mua bù hàng thiếu/mất', 'Khác']
MUA_BU = 'Mua bù hàng thiếu/mất'   # 28/11 anh Alex: bắt buộc gắn PO khách -> Chi bổ sung chia xuống item, trừ lãi PO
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
# 15/11 anh Alex: chi phí cho 3 cấp. Không thêm cột DB: suy ra từ khách + PO khách đã lưu.
FOR_PO, FOR_CUS, FOR_CO = 'Đơn hàng', 'Khách hàng', 'Chung công ty'
LEVELS = [FOR_PO, FOR_CUS, FOR_CO]
TEMPLATE_COLS = ['Chi phí cho'] + COLUMNS

def cost_level(r):
    """Đơn hàng = có khách + PO (chia xuống item, trừ lãi PO) · Khách hàng = có khách, không PO (trừ lãi khách) · Chung công ty."""
    cus = str(r.get('customer') or '').strip()
    if not cus or cus == COMPANY: return FOR_CO
    return FOR_PO if str(r.get('customer_po') or '').strip() else FOR_CUS

def check_level(level, customer, po):
    if not level: return
    if level not in LEVELS: raise ValueError(f'Chi phí cho "{level}" không có (chọn: {", ".join(LEVELS)})')
    company = customer in ('', COMPANY)
    if level == FOR_CO and (not company or po): raise ValueError('Chi phí chung công ty: để trống khách hàng và PO')
    if level == FOR_CUS and (company or po): raise ValueError('Chi phí khách hàng: cần tên khách, không gắn PO')
    if level == FOR_PO and (company or not po): raise ValueError('Chi phí đơn hàng: cần tên khách + PO khách')

def split_additional(rows, year=None):
    """Chi bổ sung tách 3 cấp; tổng 3 cấp = tổng Chi bổ sung (Net Profit, Dashboard không đổi)."""
    out = {l: Decimal(0) for l in LEVELS}
    for r in rows:
        if r['scope'] == ADDITIONAL and (not year or str(r['expense_date'])[:4] == str(year)):
            out[cost_level(r)] += number(r['amount'])
    return out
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
    return PENDING if category == 'Mua hàng của nhà cung cấp' or (category == 'Vận chuyển' and str(po or '').strip()) else ADDITIONAL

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
        if all(_blank(r.get(c)) for c in ('Tên khách hàng', 'Chi tiết', 'Số tiền', 'PO khách', 'Tham chiếu PO/bill')): continue   # cột "Chi phí cho" một mình = dòng trống
        try:
            cus = COMPANY if _blank(r.get('Tên khách hàng')) else str(r['Tên khách hàng']).strip()
            if key(cus) not in cus_map: raise ValueError(f'Khách "{cus}" chưa có trong Master data khách hàng')
            cus = cus_map[key(cus)]
            po = '' if _blank(r.get('PO khách')) else str(r['PO khách']).strip()
            lv = '' if _blank(r.get('Chi phí cho')) else str(r['Chi phí cho']).strip()
            lv = {key(l): l for l in LEVELS}.get(key(lv), lv)
            check_level(lv, cus, po)
            if po and key(cus) in po_map:
                if key(po) in po_map[key(cus)]: po = po_map[key(cus)][key(po)]
                elif lv != FOR_PO:   # PO mới (chưa có trong hệ thống) chỉ nhận khi ghi rõ Chi phí cho = Đơn hàng, tránh gõ nhầm số PO
                    raise ValueError(f'PO "{po}" không thuộc khách {cus} (PO mới: ghi cột Chi phí cho = {FOR_PO})')
            cat = 'Khác' if _blank(r.get('Phân loại')) else str(r['Phân loại']).strip()
            if key(cat) not in cats: raise ValueError(f'Phân loại "{cat}" không có (chọn: {", ".join(CATEGORIES)})')
            cat = cats[key(cat)]
            sc = default_scope(cat, po) if _blank(r.get('Hạch toán')) else str(r['Hạch toán']).strip()
            if key(sc) not in scopes: raise ValueError(f'Hạch toán "{sc}" không có')
            qty, price = parse_money(r.get('Số lượng')), parse_money(r.get('Số tiền'))
            if not price: raise ValueError('Thiếu số tiền')
            row = {'Chi phí cho': lv or cost_level({'customer': cus, 'customer_po': po}),
                   'Ngày chi': parse_day(r.get('Ngày chi'), today).isoformat(), 'Tên khách hàng': cus,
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
    if category == MUA_BU and (not customer_po or not customer or customer == COMPANY):
        raise ValueError('Mua bù hàng thiếu/mất: chọn khách + PO khách để cộng chi phí vào PO đó')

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
            check_level(clean('Chi phí cho'), clean('Tên khách hàng'), clean('PO khách'))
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

# 21/11 anh Alex: Comm (hoa hồng End user + Buyer) mặc định LẤY SỐ BÁO GIÁ (bảng chi phí PO), không trừ lần 2.
# Cần đối soát -> ghi khoản "Comm" gắn PO ở sổ chi phí: số đó THAY End user + Buyer của báo giá (lãi, Net Profit, thực chi dùng số mới).
COMM = 'Comm'
COMM_COLS = ('End user(%)', 'Buyer(%)')

def comm_rows(rows):
    """{(khách, PO): [dòng Comm thực tế]}: Comm gắn PO khách, hạch toán Chi bổ sung."""
    key = lambda v: str(v or '').strip().casefold()
    out = {}
    for r in rows:
        if r.get('category') == COMM and r.get('scope') == ADDITIONAL and str(r.get('customer_po') or '').strip() \
                and str(r.get('customer') or '').strip() not in ('', COMPANY):
            out.setdefault((key(r['customer']), key(r['customer_po'])), []).append(r)
    return out

def comm_estimate(items):
    """Comm theo báo giá của 1 PO = Σ End user + Buyer (VND) các item; thiếu số -> None."""
    tot = Decimal(0)
    for it in items or []:
        for c in COMM_COLS:
            n = _money(it.get(c))
            if n is None: return None
            tot += n
    return tot if items else None

def comm_adjustment(rows, hist, year=None):
    """Phần Comm báo giá được thay bằng Comm thực tế -> (cộng lại vào lãi, {(khách, PO): Comm báo giá}). Tính 1 lần, năm của khoản Comm đầu tiên."""
    key = lambda v: str(v or '').strip().casefold()
    back, per = Decimal(0), {}
    for (c, p), rs in comm_rows(rows).items():
        est = comm_estimate(_items([h for h in hist if key(h.get('customer')) == c and key(h.get('quote_no')) == p]))
        if est is None: continue   # PO chưa có bảng chi phí: Comm ghi sổ là chi bổ sung bình thường
        per[(c, p)] = est
        if not year or min(str(r['expense_date']) for r in rs)[:4] == str(year): back += est
    return back, per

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
    return delta + comm_adjustment(rows, hist, year)[0]   # 21/11: Comm thực tế thay số báo giá (Chi phí, Dashboard cùng 1 hàm)

# Chi phí chuẩn bắt buộc lấy từ bảng chi phí từng PO (full_data). Các khoản này ĐÃ nằm trong profit_vnd,
# nên Net Profit = Doanh thu − Tổng chi phí phải trả = Σ lãi PO − chi bổ sung ± (vận chuyển thực tế − tạm tính).
PO_PARTS = [('Tiền mua NCC', 'Total buying price(VND)'), ('GAP', 'GAP'), ('End user', 'End user(%)'),
            ('Buyer', 'Buyer(%)'), ('Quản lý', 'Management fee(%)'), ('Thuế NK', 'Import tax(%)'),
            ('VAT NK', 'VAT'), ('Vận chuyển tạm tính', 'Transportation')]
STANDARD = [label for label, _ in PO_PARTS[:5]]
# 17/11: Net Profit trừ ĐỦ chi phí (công thức anh Alex); chỉ Thuế NK + VAT NK tính theo giá khai HQ.
BOOK_EXCLUDED = []

def _money(value):
    """Decimal, or None when the cell is missing/blank/invalid (never silently 0)."""
    if value is None or str(value).strip().lower() in ('', 'nan', 'none', 'nat'): return None
    try: n = Decimal(str(value).replace(',', ''))
    except (InvalidOperation, ValueError): return None
    return n if n.is_finite() else None

def _items(rows):
    items, seen = [], set()
    for h in rows:
        config = h.get('config_data') or {}
        try:
            while isinstance(config, str): config = json.loads(config or '{}')
        except ValueError: return None
        fd = (config or {}).get('full_data') or []
        sig = json.dumps(fd, sort_keys=True, default=str)
        if sig in seen: continue   # 16/11: nhiều dòng cùng PO lưu cùng 1 bảng full_data -> chỉ lấy 1 lần
        seen.add(sig); items.extend(fd)
    return items

def cost_report(hist, expenses, customers=None, year=None, hq_rates=None):
    """Bảng chi phí phải trả + Net Profit cho bộ lọc khách/năm. PO thiếu dữ liệu: 'Chưa đủ', không tính 0."""
    key = lambda v: str(v or '').strip().casefold()
    pick = {key(c) for c in customers} if customers else None
    groups = {}
    for h in hist:
        if pick is not None and key(h.get('customer')) not in pick: continue
        g = groups.setdefault((key(h.get('customer')), key(h.get('quote_no'))),
                              {'customer': str(h.get('customer') or '').strip(), 'po': str(h.get('quote_no') or '').strip(), 'rows': []})
        g['rows'].append(h)
    labels = ['Doanh thu'] + [l for l, _ in PO_PARTS] + ['Hoàn lại (payback)', 'Lãi PO', 'Lãi lý thuyết']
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
        if not reason:   # 17/11 anh Alex: Net Profit = P − (C + Duty + VAT_Cost + chi phí khách K + E); Duty/VAT theo giá khai D = P(1−M)/(1+T)
            hq_r = HQ.rate_for(hq_rates, g['customer'], g['po'])
            tx = [HQ.tax_for(hq_rates, g['customer'], g['po'], i) for i in items]
            net = [HQ.item_detail(i, hq_r, t) for i, t in zip(items, tx)]
            Z = lambda f: sum((n[f] for n in net), Decimal(0))
            sums['Lãi lý thuyết'] = sums['Lãi PO']; sums['Lãi PO'] = Z('Profit')
            sums['Thuế NK'], sums['VAT NK'], sums['End user'], sums['Buyer'] = Z('Duty'), Z('VAT'), Z('EU'), Z('BY')
            sums['Hoàn lại (payback)'] = sums['GAP'] - Z('GAP')   # 18/11: GAP trả đối tác = (P1−P0)×G sửa ở tab Hải quan
            items = [HQ.hq_item(i, hq_r, t) for i, t in zip(items, tx)]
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
    comm_back, comm_po = comm_adjustment(exp, [h for g in groups.values() for h in g['rows']], year) if not ship_error else (Decimal(0), {})
    cost = po_cost + scopes[ADDITIONAL] - ship   # ship đã gồm phần Comm thực tế (profit_adjustment)
    net = total['Doanh thu'] - cost
    complete = not missing and not ship_error
    return dict(comm_back=comm_back, comm_po=comm_po, net_theory=net - total['Lãi PO'] + total['Lãi lý thuyết'], total=total, po_rows=po_rows, missing=missing, scopes=scopes, groups=by_group, ship_delta=ship, extra=split_additional(exp, year),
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

def render(st, pd, client, insert, refresh, user, today, hist=None, can_profit=False, customers=None, pos=None, match=None, hq_rates=None, settle=None, *,
           entry_hub, hub_go, page_head):
    import io
    import base64
    from crm_action_hub import set_view, show_hub, data_hub, data_detail_head, data_surface

    state = st.session_state
    cards = []
    if can_profit:
        cards.append(("by_customer", "Chi phí theo khách hàng", True))
        if settle:
            cards.append(("pay_supplier", "Trả NCC thực tế", False))
        if match:
            cards.append(("monthly_actual", "Thực chi & ghi nhận tháng", False))
    cards.extend([("incurred", "Sổ chi phí phát sinh", False), ("input", "Nhập chi phí", False)])
    allowed = {card[0] for card in cards}
    labels = {view: label for view, label, _ in cards}
    scope_tiles = (
        ("by_po_ledger", "📦", "Theo PO", FOR_PO),
        ("by_customer_ledger", "👥", "Theo khách", FOR_CUS),
        ("company_ledger", "🏢", "Chung công ty", FOR_CO),
    )
    labels.update({view: label for view, _, label, _ in scope_tiles})
    if "monthly_actual" in allowed and (state.pop("_cm_stay", False) or (match and match.get("focus"))):
        hub_go("chi_phi", "monthly_actual")
    if state.pop("_exp_sup_stay", False) and "pay_supplier" in allowed:
        hub_go("chi_phi", "pay_supplier")

    def _go_input(excel=False):
        hub_go("chi_phi", "input")
        if excel:
            state["expense_mode"] = "Nhập Excel"

    try: saved = read_rows(client)
    except Exception:
        st.error('Chưa đọc được sổ chi phí. Vui lòng làm mới và kiểm tra kết nối; lợi nhuận chưa thể chốt khi thiếu sổ chi phí.')
        return
    hist = list(hist or []) if can_profit else []
    all_names, po_map = _cus_pos(customers, pos, hist, saved)
    names = sorted({str(r.get('customer') or '').strip() for r in list(saved) + hist} - {''}, key=str.casefold)
    years = sorted({str(r.get('expense_date') or '')[:4] for r in saved} | {str(h.get('date') or '')[:4] for h in hist}
                   - {''}, reverse=True)
    for widget in ("expense_cus_on", "expense_cus", "expense_mode", "expense_year"):   # giữ lọc khi quay về màn lối vào (widget không vẽ)
        if widget in state:
            state[widget] = state[widget]
    tiles = [dict(id=view, icon=icon, label=label, count=sum(cost_level(r) == level for r in saved))
             for view, icon, label, level in scope_tiles]
    for view, icon, label, hint in (
        ("by_customer", "📊", "Lãi theo khách", "Doanh thu, chi phí và lãi"),
        ("pay_supplier", "🏭", "Trả NCC thực tế", "Ghi tiền đã trả và chứng từ"),
        ("monthly_actual", "💸", "Thực chi theo tháng", "Tiền đã thu và chi"),
    ):
        if view in allowed:
            tiles.append(dict(id=view, icon=icon, label=label, hint=hint,
                              count=len(names) if view == "by_customer" else None))
    latest = sorted(saved, key=lambda r: (str(r.get("expense_date") or ""), str(r.get("id"))), reverse=True)[:5]
    if latest:
        # The recent tile opens the complete ledger, including all scope levels.
        tiles.append(dict(id="incurred", icon="📒", label="Gần đây", hint="Mở sổ chi phí phát sinh", count=len(latest)))
    else:
        tiles.append(dict(id="incurred", icon="📒", label=labels["incurred"], count=0))
    view = entry_hub("chi_phi", "TÀI CHÍNH", "Chi phí",
                     new=dict(label="Thêm chi phí", id="input"), tiles=tiles)
    mode = state["expenses_view_mode"] = ("incurred" if view in {t[0] for t in scope_tiles} else view) or "hub"
    if view is None:
        return
    _left, _right = page_head("TÀI CHÍNH · CHI PHÍ", labels[view], key="expenses_workspace",
                              back="chi_phi", both=True)
    if mode == "input":
        with _left, st.container(key="subtab_expense_input", width="content"):
            entry_mode = st.radio("Cách nhập", ["Nhập tay", "Nhập Excel"], horizontal=True,
                                  key="expense_mode", label_visibility="collapsed")
        _entry_panel(st, pd, client, insert, refresh, user, today, io, base64, all_names, po_map,
                     mode=entry_mode)
        return
    # 22/11 anh Alex: đang xem chi tiết 1 khách / PO / NCC thì ẩn hết mục khác (bộ lọc, thẻ số, cảnh báo, hàng thẻ). Widget vẫn vẽ -> giữ key/state.
    focus_prefix = {"by_customer": "expense_cus_tbl", "pay_supplier": "exp_sup_tbl_",
                    "monthly_actual": "cm_", "incurred": f"expense_ledger_{view}"}.get(mode, "")
    _focus = bool(focus_prefix) and any(k.startswith(focus_prefix) and k.endswith('__pick') and v is not None
                                        for k, v in st.session_state.items() if isinstance(k, str))
    if _focus: st.markdown('<style>.st-key-crm_bar_chi_phi,.st-key-exp_kpis,.st-key-exp_tabs [data-baseweb="tab-list"],.st-key-exp_tabs [data-baseweb="tab-border"],'
                           '.st-key-expense_show_table{display:none!important}</style>', unsafe_allow_html=True)
    # 05/12 T4: 3 thẻ số to -> 1 dải số gọn (chỉ CSS, số liệu giữ nguyên)
    st.html('<style>.st-key-exp_kpis{background:var(--crm-glass-solid)!important;padding:6px 12px!important;border-radius:10px!important}'
            '.st-key-exp_kpis [data-testid=stMetric]{padding:2px 4px!important;min-height:0!important}'
            '.st-key-exp_kpis [data-testid=stMetricLabel]{font-size:11.5px!important}'
            '.st-key-exp_kpis [data-testid=stMetricValue]{font-size:16px!important;line-height:1.25!important}'
            '.st-key-exp_kpis [data-testid=stMetricDelta]{font-size:11px!important}'
            '.st-key-crm_bar_chi_phi{flex-wrap:nowrap!important}</style>')
    with _left:
        with st.container(key='crm_bar_chi_phi', horizontal=True, vertical_alignment='center', gap='small', width='content'):
            year = st.selectbox('Năm', ['Tất cả'] + [y for y in years if y.isdigit()], key='expense_year', label_visibility='collapsed',
                                format_func=lambda y: 'Mọi năm' if y == 'Tất cả' else f'Năm: {y}', width=130)
            _cp = state.get('expense_cus') or []
            with st.popover('Khách: ' + ('Toàn công ty' if not state.get('expense_cus_on') or not _cp else (_cp[0] + (f' +{len(_cp) - 1}' if len(_cp) > 1 else ''))),
                            help='Lọc khách hàng; tắt = toàn công ty'):
                show = st.toggle('Lọc khách hàng', key='expense_cus_on', help='Bật để chọn khách; tắt = toàn công ty', width='content')
                customers_pick = st.multiselect('Khách hàng', names, key='expense_cus', placeholder='Chọn hoặc gõ tên khách…',
                                                label_visibility='collapsed', width=320) if show else []
    with _right:
        with st.popover('⋯', help='Nhập chi phí từ Excel'):
            st.button('📥 Nhập chi phí từ Excel', key='exp_more_excel', on_click=_go_input, args=(True,), width='stretch')
        st.button('＋ Thêm chi phí', key='exp_add_top', type='primary', on_click=_go_input)
    year = None if year == 'Tất cả' else year
    key = lambda v: str(v or '').strip().casefold()
    filtered = [r for r in saved if (not customers_pick or key(r['customer']) in {key(c) for c in customers_pick})
                and (not year or str(r['expense_date'])[:4] == year)]
    if can_profit and mode in ("hub", "by_customer"):
        rep = cost_report(hist, saved, customers_pick or None, year, hq_rates)
        t = rep['total']
        with st.container(key='exp_kpis', border=True):
            m1, m2, m3 = st.columns(3)
            m1.metric('Doanh thu', f"{_vnd(t['Doanh thu'])} VND", f"{money_short(t['Doanh thu'])} · {rep['n_po'] - len(rep['missing'])}/{rep['n_po']} PO đủ dữ liệu", delta_color='off', delta_arrow='off')
            m2.metric('Tổng chi phí phải trả', f"{_vnd(rep['cost'])} VND" if rep['complete'] else 'Chưa đủ',
                      money_short(rep['cost']) if rep['complete'] else f"tạm tính {_vnd(rep['cost'])} VND", delta_color='off', delta_arrow='off')
            m3.metric('Net Profit', f"{_vnd(rep['net'])} VND" if rep['complete'] else 'Chưa đủ',
                      f"Lý thuyết {_vnd(rep['net_theory'])} VND" if rep['complete'] else f"tạm tính {_vnd(rep['net'])} VND", delta_color='off', delta_arrow='off',
                      help='Net Profit = P − (giá mua + Thuế NK + VAT NK không khấu trừ + chi phí khách + chi phí khác). Giá khai D = P×(1−M)/(1+T), Thuế NK = D×T, VAT NK = (D+Thuế)×V×(1−R); M/T theo Bảng giá khai đã lưu (chưa lưu: M 5%, T theo PO). Lý thuyết = lãi đã lưu ở bảng chi phí PO. Lãi DỰ KIẾN theo bảng chi phí từng PO, tính theo ngày PO. Lãi theo tiền khách đã trả + chi phí thực: thẻ 💸 Thực chi & ghi nhận tháng.')
            if rep['missing']:
                st.warning(f"{len(rep['missing'])} PO chưa đủ dữ liệu chi phí nên chưa cộng vào tổng (không tự tính 0). Xem thẻ Theo PO.")
            if rep['ship_error']: st.warning(rep['ship_error'])
            if rep['scopes'][PENDING]:
                st.info(f"Còn {_vnd(rep['scopes'][PENDING])} VND chờ đối soát: Net Profit chưa chốt.")
            if mode == "by_customer":
                lines = [(l + (' (theo giá khai HQ)' if l in ('Thuế NK', 'VAT NK') else ''), t[l], 'Duty = D×T, VAT = (D+Duty)×V×(1−R), D = P(1−M)/(1+T)' if l in ('Thuế NK', 'VAT NK')
                          else 'Chuẩn, lấy từ từng PO' if l in STANDARD else 'Từ bảng chi phí PO') for l, _ in PO_PARTS]
                lines += [('Điều chỉnh vận chuyển thực tế', -(rep['ship_delta'] - rep['comm_back']), 'Bill thực thay số tạm tính'),
                          ('Comm thực tế thay số báo giá', -rep['comm_back'], 'Comm ghi ở sổ gắn PO thay End user + Buyer của báo giá'),
                          ('Hoàn lại (payback)', -t['Hoàn lại (payback)'], 'Giảm chi phí'),
                          ('Chi phí phát sinh · đơn hàng', rep['extra'][FOR_PO], 'Chia xuống item theo trị giá, trừ lãi PO'),
                          ('Chi phí phát sinh · riêng khách', rep['extra'][FOR_CUS], 'Không gắn PO, trừ lãi khách'),
                          ('Chi phí chung công ty', rep['extra'][FOR_CO], 'Trừ Net Profit tháng'),
                          ('TỔNG CHI PHÍ PHẢI TRẢ', rep['cost'], ''), ('NET PROFIT (giá khai HQ)', rep['net'], 'Doanh thu − Tổng chi phí'),
                          ('Net Profit lý thuyết', rep['net_theory'], 'Giá mua + thuế NK theo bảng chi phí PO')]
                with st.expander('Cách tính tổng chi phí → Net Profit', expanded=False):
                    st.dataframe(pd.DataFrame([{'Khoản': l, 'Số tiền (VND)': float(v), 'Đọc là': money_short(v), 'Nguồn': n} for l, v, n in lines if v or l in STANDARD or l in ('TỔNG CHI PHÍ PHẢI TRẢ', 'NET PROFIT (giá khai HQ)', 'Net Profit lý thuyết')]),
                                 hide_index=True, width='stretch', column_config=_money_cfg(st, ['Số tiền (VND)']))
    if mode == "pay_supplier":
        _settle_tab(st, pd, settle, today, customers_pick)
    elif mode == "monthly_actual":
        try: data = match['data']()
        except Exception as exc: st.error(f'Chưa tính được đối soát thực chi: {str(exc)[:200]}'); data = None
        if data is not None:
            import erp_cost_match as _cm
            _cm.render(st, pd, data, year, customers_pick or None,
                       dict(match, money=money, money_short=money_short, today=today, user=user, picked=_picked, money_cfg=lambda c: _money_cfg(st, c)))
    elif mode == "by_customer":
        ctx = {'args': (client, insert, refresh, user, today, io, base64), 'customers': all_names, 'pos': po_map, 'settle': settle}
        if state.get('_exp_sup_msg'): st.success(state.pop('_exp_sup_msg'))
        _cost_drill(st, pd, rep['po_rows'], [r for r in saved if not customers_pick or key(r['customer']) in {key(c) for c in customers_pick}],
                    year, ctx, rep['ship_delta'], show_company=not customers_pick, comm=rep['comm_po'])
    elif mode == "incurred":
        scope = next((level for tile, _, _, level in scope_tiles if tile == view), None)
        if scope:
            filtered = [r for r in filtered if cost_level(r) == scope]
        totals, _ = summarize(filtered)
        st.caption(f"Trong sổ: {_vnd(sum(totals.values()))} VND · Chi bổ sung {_vnd(totals[ADDITIONAL])} · Chờ đối soát {_vnd(totals[PENDING])} · "
                   f"Đã trong giá vốn PO {_vnd(totals[INCLUDED])} · Vận chuyển thực tế {_vnd(totals[ACTUAL_SHIP])}")
        if not filtered:
            st.caption("Chưa có khoản chi trong bộ lọc này.")
            return
        frame = pd.DataFrame(display_rows(filtered))
        ordered = ("PO khách", "Ngày chi", "Tên khách hàng", "Chi tiết", "Tổng chi phí",
                   "Hạch toán", "Phân loại", "Nhóm khoản chi", "Số lượng", "Số tiền",
                   "Tham chiếu PO/bill", "Có ảnh bill")
        frame = frame.reindex(columns=[name for name in ordered if name in frame])
        preview = tuple(name for name in (
            "PO khách", "Ngày chi", "Tên khách hàng", "Chi tiết", "Phân loại", "Hạch toán",
            "Số lượng", "Số tiền", "Tổng chi phí", "Tham chiếu PO/bill",
        ) if name in frame)
        with st.container(key="expense_scope_grid"):
            index, detail = record_workspace(
                st, frame, [r["id"] for r in filtered], f"expense_ledger_{view}",
                back="Danh sách khoản chi", preview=preview, height=665,
                cfg=_money_cfg(st, ["Số tiền", "Tổng chi phí"]),
            )
        if detail is not None:
            with detail:
                _saved_panel(st, pd, client, refresh, user, filtered[index], base64)

DRILL_COST = ['Tiền mua NCC', 'End user', 'Buyer', 'Quản lý', 'GAP', 'Thuế NK', 'VAT NK', 'Vận chuyển tạm tính']
ITEM_COLS = [('Item code', 'Mã hàng'), ('Item name', 'Tên hàng'), ("Q'ty", 'SL'), ('Total price(VND)', 'Trị giá bán'), ('Profit(VND)', 'Lãi'),
             ('Total buying price(VND)', 'Tiền mua NCC'), ('End user(%)', 'End user'), ('Buyer(%)', 'Buyer'), ('Management fee(%)', 'Quản lý'),
             ('GAP', 'GAP'), ('Import tax(%)', 'Thuế NK'), ('VAT', 'VAT NK'), ('Transportation', 'Vận chuyển tạm tính'),
             ('Payback(%)', 'Hoàn lại (payback)')]

def record_workspace(st, frame, ids, key, *, back, preview, cfg=None, state_key=None, initial=None,
                     on_back=None, height=520):
    """Show a full list or one selected record with its detail container on the right."""
    from html import escape
    from numbers import Real

    ids = tuple(ids)
    state = st.session_state
    state_key = state_key or f"{key}__pick"
    revision = f"{key}__revision"
    picked = state.get(state_key, initial)
    cfg = cfg or {}
    if picked not in ids:
        state.pop(state_key, None)
        signature = hashlib.sha256(repr(ids).encode("utf-8")).hexdigest()[:16]
        widget = f"{key}_records_{signature}_{state.get(revision, 0)}"

        def select():
            selection = state[widget].selection
            position = selection.cells[0][0] if selection.cells else next(iter(selection.rows), None)
            state[state_key] = ids[position] if position is not None and 0 <= position < len(ids) else None

        st.dataframe(frame, key=widget, on_select=select, selection_mode=("single-row", "single-cell"),
                     hide_index=True, width="stretch", height=height, row_height=35, column_config=cfg)
        return None, None

    index = ids.index(picked)

    def clear():
        state[state_key] = None
        state[revision] = state.get(revision, 0) + 1
        if on_back:
            on_back()

    with st.container(key=f"{key}_workspace"):
        summary, detail = st.columns(2, gap="medium")
        with summary.container(key=f"{key}_selected", border=True):
            st.button(f"← {back} (Esc)", key=f"{key}__esc", on_click=clear)
            row = frame.iloc[index]
            fields = []
            for name in preview:
                value = row[name]
                if value is None or str(value).strip().casefold() in ("", "nan", "nat", "<na>"):
                    label = "—"
                elif isinstance(value, Real):
                    label = f"{value:,.2f}".rstrip("0").rstrip(".")
                else:
                    label = str(value)
                fields.append(f"<dt>{escape(name)}</dt><dd>{escape(label)}</dd>")
            st.html("""<style>
                .st-key-apl_expense_readable [class*="_workspace"]
                    :is([class*="_selected"],[class*="_detail"])[data-testid="stVerticalBlock"] {
                    background:var(--crm-glass-solid,#192234)!important;
                    border-radius:12px;
                }
                .erp-record-summary {display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.55fr);
                    gap:8px 12px;margin:4px 0;font-size:13px;line-height:1.4}
                .erp-record-summary dt {color:#aebed0}
                .erp-record-summary dd {margin:0;overflow-wrap:anywhere;font-weight:600}
                </style><dl class="erp-record-summary">""" + "".join(fields) + "</dl>")
        _esc_hook(st)
        return index, detail.container(key=f"{key}_detail", border=True)


def _picked(st, pd, df, key, money_cols, hint, cfg=None, style=None, back=False):
    """Tick 1 dòng -> bảng chỉ còn đúng dòng đó, dòng khác ẩn hết; bỏ tick (hoặc ✖ Đóng) -> hiện lại cả bảng để chọn dòng khác (anh Alex 15/11).
    Nhớ dòng theo giá trị cột đầu (tên khách/số PO), nên lưu xong dữ liệu đổi vẫn giữ đúng dòng. Trả chỉ số dòng trong df hoặc None."""
    df = df.reset_index(drop=True)
    pk, ver = key + '__pick', st.session_state.get(key + '__v', 0)
    ids = [str(v) for v in df.iloc[:, 0]] if len(df.columns) else []
    cur = ids.index(st.session_state[pk]) if st.session_state.get(pk) in ids else None
    if back and cur is not None:   # 22/11 Master-Detail: đang mở chi tiết -> ẩn hẳn bảng danh sách, chỉ còn nút quay lại (cùng key)
        if st.button(f"← {back if isinstance(back, str) else 'Quay lại danh sách'} (Esc)", key=f'{key}__esc', help='Hiện lại cả bảng để chọn dòng khác'):
            st.session_state[pk] = None; st.session_state[key + '__v'] = ver + 1; rerun_local(st)
        _esc_hook(st)
        return cur
    ihint(st, hint)
    view = (df.iloc[[cur]] if cur is not None else df).copy()
    view.insert(0, 'Chọn', cur is not None)
    ed = st.data_editor(style(view) if style else view, hide_index=True, width='stretch', height=min(520, 42 * (len(view) + 1) + 24), key=f'{key}__{ver}', disabled=[c for c in view.columns if c != 'Chọn'],
                        column_config={'Chọn': st.column_config.CheckboxColumn('Chọn', width=44), **_money_cfg(st, [c for c in money_cols if c in df]), **(cfg or {})})
    ticked = [int(i) for i, v in zip(view.index, ed['Chọn']) if v]
    new = (cur if cur in ticked else None) if cur is not None else (ticked[0] if ticked else None)
    if cur is not None and st.button('✖ Bỏ chọn (Esc)', key=f'{key}__esc', help='Hiện lại cả bảng để chọn dòng khác'): new = None
    if cur is not None: _esc_hook(st)
    if new != cur:
        st.session_state[pk] = ids[new] if new is not None else None
        st.session_state[key + '__v'] = ver + 1
        rerun_local(st)
    return cur

def _esc_hook(st):
    """Esc dùng cùng nút quay lại của màn hiện tại, ưu tiên nút chi tiết."""
    import streamlit.components.v1 as components
    components.html(r"""<script>
    const w = window.parent, d = w.document;
    if (!w.__crmEsc) {
        w.__crmEsc = true;
        d.addEventListener('keydown', event => {
            if (event.key !== 'Escape' || event.repeat || event.defaultPrevented) return;
            const visible = el => el.getClientRects().length && w.getComputedStyle(el).visibility === 'visible';
            const overlays = '[data-testid="stPopoverBody"], [role="dialog"], [role="listbox"], [data-baseweb="popover"], .apl-q-open, .q-review-on';
            if ([...d.querySelectorAll(overlays)].some(visible)) return;
            if (d.activeElement?.closest('input, textarea, select, [contenteditable="true"], [role="textbox"]')) return;
            const buttons = [...d.querySelectorAll('[data-testid="stMain"] button')]
                .filter(button => !button.disabled && visible(button));
            const detail = buttons.filter(button => button.closest('[class*="st-key-pickv_"], [class*="__esc"], .st-key-prj_create_back, .st-key-close_panel_inv')
                || /^(?:(?:←|✖).*\(Esc\)|← (?:Quay lại danh sách|Về tổng quan))/.test(button.textContent.trim()));
            const back = detail.at(-1) || buttons.find(button => /^←/.test(button.textContent.trim()));
            if (!back) return;
            event.preventDefault();
            event.stopImmediatePropagation();
            back.click();
        }, true);
    }
    </script>""", height=0)

def _extra_by(expenses, year):
    """Chi bổ sung theo cấp: {(khách, PO): tiền}, {khách: tiền}, [dòng chung công ty]. Không gọi DB."""
    key = lambda v: str(v or '').strip().casefold()
    po, cus, co = {}, {}, []
    for r in expenses:
        if r['scope'] != ADDITIONAL or (year and str(r['expense_date'])[:4] != str(year)): continue
        lv, a = cost_level(r), number(r['amount'])
        if lv == FOR_PO: k = (key(r['customer']), key(r['customer_po'])); po[k] = po.get(k, Decimal(0)) + a
        elif lv == FOR_CUS: cus[key(r['customer'])] = cus.get(key(r['customer']), Decimal(0)) + a
        else: co.append(r)
    return po, cus, co

def allocate_extra(items, extra):
    """Chi phí phát sinh của 1 PO chia xuống item theo tỉ lệ trị giá bán; dòng cuối nhận phần lẻ để tổng khớp đúng đồng."""
    extra = Decimal(extra or 0)
    vals = [_money(it.get('Total price(VND)')) or Decimal(0) for it in items]
    base, done, out = sum(vals), Decimal(0), []
    for i, v in enumerate(vals):
        share = extra - done if i == len(vals) - 1 else ((extra * v / base) if base else extra / len(vals)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
        share = min(share, extra - done); done += share; out.append(share)
    return out

def _cost_drill(st, pd, po_rows, expenses, year, ctx=None, ship_delta=Decimal(0), show_company=True, comm=None):
    """Chi phí theo khách: bảng khách (có cột Chi phí riêng khách) → tick khách: 2 mục xổ xuống "Chi phí PO" (tìm/nhập PO, tick PO ra item)
    và "Chi phí khách hàng"; cuối tab: "Chi phí chung công ty" + Net Profit từng tháng. Tick mới mở, bỏ tick ẩn hết bảng con."""
    key = lambda v: str(v or '').strip().casefold()
    if not st.toggle('Hiện bảng chi phí theo khách hàng', value=True, key='expense_show_table'):
        st.session_state.pop('expense_cus_tbl__pick', None)   # tắt bảng = bỏ chọn khách; bật lại thấy cả bảng
        return
    by_po, by_cus, co_rows = _extra_by(expenses, year)
    def po_line(r):
        ok = r['Tình trạng'] == 'Đủ'
        add = by_po.get((key(r['Khách hàng']), key(r['PO khách'])), Decimal(0)) - (comm or {}).get((key(r['Khách hàng']), key(r['PO khách'])), Decimal(0))   # 21/11: Comm thực tế thay số báo giá
        line = {'PO khách': r['PO khách'], 'Ngày': r['Ngày'], 'Tình trạng': r['Tình trạng'],
                'Trị giá PO': float(r['Doanh thu']) if ok else None}
        for c in DRILL_COST: line[c] = float(r[c]) if ok else None
        base = (sum(r[c] for c, _ in PO_PARTS) - r['Hoàn lại (payback)']) if ok else None
        line.update({'Chi phát sinh PO': float(add), 'Tổng chi phí': float(base + add) if ok else None,
                     'Lãi': float(r['Doanh thu'] - base - add) if ok else None, '_base': float(base or 0)})
        return line
    groups, names = {}, {}
    for r in po_rows:
        groups.setdefault(key(r['Khách hàng']), []).append(r); names.setdefault(key(r['Khách hàng']), r['Khách hàng'])
    for r in expenses:   # khách chỉ có chi phí (PO mới / chi phí riêng khách) vẫn có dòng
        if r['scope'] == ADDITIONAL and cost_level(r) != FOR_CO and (not year or str(r['expense_date'])[:4] == str(year)):
            names.setdefault(key(r['customer']), r['customer']); groups.setdefault(key(r['customer']), [])
    def lines_of(k):
        lines = [po_line(r) for r in groups[k]]
        known = {key(l['PO khách']) for l in lines}
        po_names = {key(r['customer_po']): r['customer_po'] for r in expenses if key(r['customer']) == k and r.get('customer_po')}
        for (c, p), a in by_po.items():   # PO mới chưa có trong hệ thống: chỉ có chi phí phát sinh
            if c == k and p not in known:
                lines.append({'PO khách': po_names.get(p, p), 'Ngày': '', 'Tình trạng': 'PO chưa có trong hệ thống', 'Trị giá PO': None,
                              **{c2: None for c2 in DRILL_COST}, 'Chi phát sinh PO': float(a), 'Tổng chi phí': None, 'Lãi': None, '_base': 0.0})
        return sorted(lines, key=lambda l: l['Ngày'] or '9999', reverse=True)
    summary = []
    for k in groups:
        lines = lines_of(k)
        tot = lambda c: sum(l[c] or 0 for l in lines)
        own = float(by_cus.get(k, 0))
        row = {'Khách hàng': names[k], 'Số PO': len(lines), 'Trị giá PO': tot('Trị giá PO')}
        row['Tổng chi phí'] = tot('_base') + tot('Chi phát sinh PO') + own
        row['Lãi'] = row['Trị giá PO'] - row['Tổng chi phí']
        row['Chi phí riêng khách'] = own
        row['Chi phát sinh PO'] = tot('Chi phát sinh PO')
        row.update({c: tot(c) for c in DRILL_COST})
        row['PO thiếu dữ liệu'] = sum(1 for l in lines if l['Tình trạng'] != 'Đủ')
        summary.append((k, row))
    if summary:
        summary.sort(key=lambda kr: -kr[1]['Trị giá PO'])
        keys, summary = [k for k, _ in summary], [r for _, r in summary]
        money_cols = ['Trị giá PO', 'Tổng chi phí', 'Lãi', 'Chi phí riêng khách', 'Chi phát sinh PO'] + DRILL_COST
        i, right = record_workspace(
            st, pd.DataFrame(summary), keys, "expense_cus_tbl", back="Danh sách khách",
            preview=("Khách hàng", "Số PO", "Trị giá PO", "Tổng chi phí", "Lãi",
                     "Chi phí riêng khách", "Chi phát sinh PO", "PO thiếu dữ liệu"), cfg=_money_cfg(st, money_cols),
        )
        k = keys[i] if i is not None else None
        if st.session_state.get('_exp_cus_open') != k:   # bỏ tick / đổi khách -> bảng PO, item cũ ẩn hết, mở lại bắt đầu từ đầu
            for s in [s for s in st.session_state if str(s).startswith(('expense_po_tbl_', 'expense_po_q_'))]: del st.session_state[s]
            st.session_state['_exp_cus_open'] = k
        if k is not None:
            with right:
                _customer_panel(st, pd, names[k], summary[i], lines_of(k), groups[k], expenses, year, ctx)
    else: st.caption('Chưa có PO hay chi phí khách trong bộ lọc này.')
    if show_company and not (summary and k is not None): _company_panel(st, pd, po_rows, expenses, co_rows, year, ctx, ship_delta)

def _customer_panel(st, pd, cus, row, lines, raw_rows, expenses, year, ctx):
    key = lambda v: str(v or '').strip().casefold()
    k = key(cus)
    money_cols = ['Trị giá PO', 'Tổng chi phí', 'Lãi', 'Chi phát sinh PO'] + DRILL_COST
    with st.container():
        st.markdown(f"**{cus}** · {row['Số PO']} PO · trị giá {money(row['Trị giá PO'])} · tổng chi phí {money(row['Tổng chi phí'])} · "
                    f"**lãi khách {money(row['Lãi'])} VND**")
        with st.expander('📦 Chi phí PO', expanded=False):
            st.caption(f"Chi phí phát sinh theo đơn hàng: {money(row['Chi phát sinh PO'])} VND · chia xuống item theo tỉ lệ trị giá, trừ vào lãi PO.")
            st.session_state.setdefault("_sb_cur", []).append(("Chi phí", "expense_po_ledger"))
            q = str(st.session_state.get("gsearch", "") or "").strip() if st.session_state.get("_gsearch_page") == "Chi phí" else ""
            shown = [l for l in lines if key(q) in key(l['PO khách'])]
            j = None
            if not shown: st.caption('Không có PO khớp. PO mới: nhập ở ô "Thêm chi phí cho PO" bên dưới.')
            else:
                df = pd.DataFrame([{c: l[c] for c in ['PO khách', 'Ngày'] + money_cols + ['Tình trạng']} for l in shown])
                _st = (ctx or {}).get('settle')
                if _st: df.insert(2, 'Đã trả NCC', [_st['pct'](cus, l['PO khách']) for l in shown])   # 21/11: % đọc từ sổ Trả NCC
                cfg = _money_cfg(st, money_cols)
                if _st:
                    cfg['Đã trả NCC'] = st.column_config.ProgressColumn(format='%.0f%%', min_value=0, max_value=100)
                j, right = record_workspace(
                    st, df, [line["PO khách"] for line in shown], f"expense_po_tbl_{k}_{key(q)}",
                    back="Danh sách PO", preview=tuple(c for c in ("PO khách", "Ngày", "Tình trạng", "Trị giá PO",
                        "Tổng chi phí", "Lãi", "Chi phát sinh PO", "Đã trả NCC") if c in df), cfg=cfg,
                )
                if j is not None:
                    with right:
                        _po_items(st, pd, shown[j], raw_rows)
                        if ctx: _comm_edit(st, cus, shown[j], expenses, ctx)
                        if ctx and ctx.get('settle'): _supplier_settle(st, pd, cus, shown[j]['PO khách'], ctx['settle'], ctx['args'][4])
            if ctx and j is None:   # 22/11 Single-Task: đang mở 1 PO thì ẩn ô thêm mới
                with st.popover('➕ Thêm chi phí cho PO', help='Chọn PO có sẵn hoặc gõ số PO mới'):   # 22/11 Progressive Disclosure
                    _manual_entry(st, *ctx['args'], ctx['customers'], ctx['pos'], key, level=FOR_PO, fixed_cus=cus, prefix=f'exp_po_{k}')
        if j is not None:
            return
        with st.expander('👤 Chi phí khách hàng', expanded=False):
            st.caption(f"Chi phí riêng khách (không gắn PO): {money(row['Chi phí riêng khách'])} VND · trừ vào lãi khách.")
            own = [r for r in expenses if key(r['customer']) == k and cost_level(r) == FOR_CUS and (not year or str(r['expense_date'])[:4] == str(year))]
            if own:
                cols = ['Ngày chi', 'Phân loại', 'Chi tiết', 'Tổng chi phí', 'Hạch toán', 'Tham chiếu PO/bill']
                st.dataframe(pd.DataFrame(display_rows(sorted(own, key=lambda r: str(r['expense_date']), reverse=True)), columns=cols),
                             hide_index=True, width='stretch', column_config=_money_cfg(st, ['Tổng chi phí']))
            else: st.caption('Chưa có chi phí riêng cho khách này.')
            if ctx:
                with st.popover('➕ Thêm chi phí riêng khách'):   # 22/11 Progressive Disclosure
                  _manual_entry(st, *ctx['args'], ctx['customers'], ctx['pos'], key, level=FOR_CUS, fixed_cus=cus, prefix=f'exp_cus_{k}')

def _po_items(st, pd, line, raw_rows):
    key = lambda v: str(v or '').strip().casefold()
    r = next((x for x in raw_rows if key(x['PO khách']) == key(line['PO khách'])), None)
    st.markdown(f"**PO {line['PO khách']}** · {line['Ngày']} · {len(r['_items']) if r else 0} item")
    if not r or not r['_items']: st.caption(line['Tình trạng']); return
    items = []
    for it, share in zip(r['_items'], allocate_extra(r['_items'], line['Chi phát sinh PO'])):
        d = {label: (it.get(col) if col in ('Item code', 'Item name') else _num_or_none(it.get(col))) for col, label in ITEM_COLS}
        cols = list(d)   # 2 cột phân bổ đứng ngay sau Lãi để thấy ngay, không phải kéo ngang
        d['Chi phát sinh (phân bổ)'] = float(share)
        d['Lãi sau chi phí'] = d['Lãi'] - float(share) if d['Lãi'] is not None else None
        at = cols.index('Lãi') + 1
        items.append({c: d[c] for c in cols[:at] + ['Chi phát sinh (phân bổ)', 'Lãi sau chi phí'] + cols[at:]})
    st.dataframe(pd.DataFrame(items), hide_index=True, width='stretch',
                 column_config=_money_cfg(st, [l for c, l in ITEM_COLS if c not in ('Item code', 'Item name', "Q'ty")] + ['Chi phát sinh (phân bổ)', 'Lãi sau chi phí']))

def _company_panel(st, pd, po_rows, expenses, co_rows, year, ctx, ship_delta):
    """Chi phí chung công ty + Net Profit tháng = Σ lãi khách trong tháng − chi phí chung tháng. Tổng các tháng = Net Profit trên đầu tab."""
    total = sum((number(r['amount']) for r in co_rows), Decimal(0))
    with st.expander('🏢 Chi phí chung công ty', expanded=False):
        st.caption(f'Tổng chi phí chung: {money(total)} VND · không gắn khách/PO, trừ vào Net Profit của tháng chi.')
        months = {}
        get = lambda m: months.setdefault(m, {'Tháng': m, 'Lãi khách': Decimal(0), 'Chi phí chung': Decimal(0)})
        for r in po_rows:
            if r['Tình trạng'] == 'Đủ': get(str(r['Ngày'])[:7])['Lãi khách'] += r['Lãi PO']
        for r in expenses:
            if r['scope'] == ADDITIONAL and (not year or str(r['expense_date'])[:4] == str(year)):
                m = get(str(r['expense_date'])[:7])
                m['Chi phí chung' if cost_level(r) == FOR_CO else 'Lãi khách'] += (number(r['amount']) if cost_level(r) == FOR_CO else -number(r['amount']))
        rows = [{**m, 'Net Profit tháng': m['Lãi khách'] - m['Chi phí chung']} for _, m in sorted(months.items(), reverse=True)]
        if ship_delta: rows.append({'Tháng': 'Điều chỉnh vận chuyển / Comm thực tế', 'Lãi khách': ship_delta, 'Chi phí chung': Decimal(0), 'Net Profit tháng': ship_delta})
        if rows:
            rows.append({'Tháng': 'TỔNG', **{c: sum(r[c] for r in rows) for c in ('Lãi khách', 'Chi phí chung', 'Net Profit tháng')}})
            st.dataframe(pd.DataFrame([{c: (float(v) if isinstance(v, Decimal) else v) for c, v in r.items()} for r in rows]), hide_index=True, width='stretch',
                         column_config=_money_cfg(st, ['Lãi khách', 'Chi phí chung', 'Net Profit tháng']))
        if co_rows:
            cols = ['Ngày chi', 'Phân loại', 'Chi tiết', 'Tổng chi phí', 'Hạch toán', 'Tham chiếu PO/bill']
            st.dataframe(pd.DataFrame(display_rows(sorted(co_rows, key=lambda r: str(r['expense_date']), reverse=True)), columns=cols),
                         hide_index=True, width='stretch', column_config=_money_cfg(st, ['Tổng chi phí']))
        if ctx:
            st.markdown('**➕ Thêm chi phí chung công ty**')
            _manual_entry(st, *ctx['args'], ctx['customers'], ctx['pos'], lambda v: str(v or '').strip().casefold(), level=FOR_CO, prefix='exp_co')

def _num_or_none(v):
    n = _money(v)
    return float(n) if n is not None else None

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

def _entry_panel(st, pd, client, insert, refresh, user, today, io, base64, customers, pos, *, mode):
    pos = pos or {}
    key = lambda v: str(v or '').strip().casefold()
    if st.session_state.pop('_exp_saved_msg', None): st.success(st.session_state.pop('_exp_saved_txt', 'Đã lưu khoản chi'))
    st.html("""<style>
    .st-key-expense_entry_sheet {
        max-width:960px; margin:12px auto 0!important; padding:18px 22px;
        background:var(--crm-glass-solid,#152740); border:1px solid rgba(130,170,255,.24);
        border-radius:12px;
    }
    html body .stApp.stApp .st-key-expense_entry_sheet [data-testid=stForm] {
        background:none!important; box-shadow:none!important; padding:0!important;
    }
    .st-key-expense_entry_sheet .expense-entry-section {
        border-top:1px solid rgba(187,231,255,.17); padding-top:10px;
        font-size:13px; font-weight:600;
    }
    .st-key-expense_entry_sheet [data-testid=stFileUploaderDropzoneInstructions] {display:none;}
    .st-key-expense_entry_sheet [data-testid=stFileUploaderDropzone] {min-height:36px;padding:3px 8px;}
    .st-key-expense_entry_sheet [data-testid=stFileUploaderDropzone] button {font-size:0!important;}
    .st-key-expense_entry_sheet [data-testid=stFileUploaderDropzone] button::after {
        content:"Chọn tệp";font-size:13px;
    }
    .st-key-expense_entry_sheet:has(.st-key-exp_save) [data-testid=stFileUploaderDropzone] button::after {
        content:"Chọn ảnh";
    }
    .st-key-expense_entry_sheet .expense-entry-total {
        display:flex; justify-content:space-between; align-items:center; gap:12px;
        background:rgba(47,155,255,.10); border-radius:8px; padding:8px 12px; font-size:13px;
    }
    .st-key-expense_entry_sheet .expense-entry-total strong {font-size:16px;font-variant-numeric:tabular-nums;}
    @media (min-width:900px) {
        @supports (anchor-name: --expense-save) {
            body:has(.st-key-exp_save) .st-key-crm_bar_expenses_workspace {
                anchor-name:--expense-save; padding-inline-end:150px;
            }
            .st-key-expense_entry_sheet .st-key-exp_save {
                position:absolute; position-anchor:--expense-save; top:anchor(center); right:anchor(right);
                transform:translateY(-50%); width:max-content!important; z-index:2;
            }
        }
    }
    @media (max-width:899px) {
        .st-key-expense_entry_sheet {padding:14px;}
        html body .stApp .st-key-expense_entry_sheet [data-testid=stHorizontalBlock] {
            display:grid!important; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px!important;
        }
        html body .stApp .st-key-expense_entry_sheet [data-testid=stColumn] {width:100%!important;min-width:0!important;}
    }
    @media (max-width:520px) {
        html body .stApp .st-key-expense_entry_sheet [data-testid=stHorizontalBlock] {
            grid-template-columns:minmax(0,1fr);
        }
    }
    </style>""")
    with st.container(key="expense_entry_sheet"):
        if mode == 'Nhập tay':
            _manual_entry(st, client, insert, refresh, user, today, io, base64, customers, pos, key)
        else:
            _document_entry(st, pd, client, insert, refresh, user, today, customers, pos)
            _excel_entry(st, pd, client, insert, refresh, user, today, io, base64, customers, pos)

def _manual_entry(st, client, insert, refresh, user, today, io, base64, customers, pos, key, level=None, fixed_cus=None, prefix='exp'):
    """Nhập 1 khoản chi. level/fixed_cus: ô nhập nhanh ngay trong mục Chi phí PO / Chi phí khách hàng / Chi phí chung (không phải sang tab khác)."""
    k = lambda s: f'{prefix}_{s}'
    standalone = prefix == 'exp'
    if st.session_state.pop(k('reset'), False):
        st.session_state.update({k('detail'): '', k('price'): 0.0, k('qty'): 1.0, k('ref'): ''})
        st.session_state[k('nonce')] = hashlib.sha256(str(datetime.now().timestamp()).encode()).hexdigest()[:12]
    if prefix != 'exp' and st.session_state.get(k('msg')): st.success(st.session_state.pop(k('msg')))
    nonce = st.session_state.setdefault(k('nonce'), hashlib.sha256(str(datetime.now().timestamp()).encode()).hexdigest()[:12])
    if level is None:
        if st.session_state.get(k('cat')) == MUA_BU: st.session_state[k('level')] = FOR_PO   # mua bù luôn gắn PO
        scope_tabs = st.container(key="subtab_expense_scope", width="content") if standalone else st
        level = scope_tabs.radio('Chi phí cho', LEVELS, horizontal=True, key=k('level'),
                                 help='Đơn hàng: chia xuống item, trừ lãi PO · Khách hàng: không PO, trừ lãi khách · Chung công ty: trừ Net Profit tháng')
    if standalone:
        widths = {FOR_PO: (1, 1, 1, 1), FOR_CUS: (1, 2, 1), FOR_CO: (1, 3)}
        fields = grid_row(*widths[level], st=st)
        c1, c4 = fields[0], fields[-1]
        c2 = fields[1]
        c3 = fields[2] if level == FOR_PO else None
    else:
        c1, c2, c3, c4 = grid_row(st=st)
    day = c1.date_input('Ngày chi', value=today, key=k('day'), format='DD/MM/YYYY')
    cus, po = COMPANY, ''
    if level != FOR_CO:
        cus = fixed_cus or c2.selectbox('Khách hàng *' if standalone else 'Khách hàng', list(customers), key=k('cus'), index=None, placeholder='Chọn khách…')
    if level == FOR_PO:
        po = c3.selectbox('PO khách *' if standalone else 'PO khách', pos.get(key(cus), []), key=k(f'po_{key(cus)}'), index=None, accept_new_options=True,
                          placeholder='Chọn hoặc nhập PO…') or ''
    cat = c4.selectbox('Khoản chi', CATEGORIES if level == FOR_PO or prefix == 'exp' else [c for c in CATEGORIES if c != MUA_BU], key=k('cat'))
    if cat == MUA_BU and level != FOR_PO: rerun_local(st)   # vừa chọn mua bù -> chuyển sang Đơn hàng để chọn PO
    if standalone:
        st.html('<div class="expense-entry-section">Số tiền</div>')
        c6, c7, c8 = grid_row(1, 1, 2, st=st)
    else:
        c6, c7 = grid_row(1, 1, n=2, st=st)
        c8 = st.container()
    qty = c6.number_input('Số lượng', min_value=1.0, value=1.0, step=1.0, key=k('qty'))
    price = c7.number_input('Đơn giá (VND) *' if standalone else 'Đơn giá (VND)', min_value=0.0, step=10000.0, format='%.0f', key=k('price'))
    scope0 = default_scope(cat, po)
    scope = c8.selectbox('Hạch toán', SCOPES, index=SCOPES.index(scope0), key=k(f'scope_{cat}_{bool(po)}'),
                         help='Chi bổ sung: trừ vào Net Profit. Chờ đối soát: chưa chốt. Vận chuyển thực tế: thay cước tạm tính của PO.')
    total = Decimal(str(qty)) * Decimal(str(price))
    if cat == MUA_BU:
        ihint(st, 'Bước tiếp: chọn PO khách ▸ tiền mua bù cộng vào chi phí PO đó (chia xuống item, trừ lãi PO, Net Profit, Dashboard). Xoá PO thì khoản này xoá theo.')
    if cat == COMM and str(po).strip() and scope == ADDITIONAL:
        ihint(st, 'Bước tiếp: Comm gắn PO = số THỰC TẾ, thay End user + Buyer của báo giá (không trừ lãi 2 lần). Chưa ghi thì lãi dùng số báo giá.')
    if standalone:
        st.html(f'<div class="expense-entry-total"><span>Thành tiền</span><strong>{money(total)} VND</strong></div>')
    else:
        c8.caption(f'Thành tiền: **{money(total)} VND** ({money_short(total)})')
    with st.form(k('form'), border=False, enter_to_submit=False):
        if standalone:
            detail = st.text_input('Nội dung *', key=k('detail'), placeholder='Ví dụ: Taxi giao hàng')
            st.html('<div class="expense-entry-section">Chứng từ <span style="font-weight:400">· Không bắt buộc</span></div>')
            c9, c10 = grid_row(2, 2, st=st)
        else:
            c5, c9, c10 = grid_row(2, 1, 2, n=5, st=st)
            detail = c5.text_input('Nội dung', key=k('detail'), placeholder='vd: Taxi giao hàng, ăn trưa với khách…')
        ref = c9.text_input('Số bill / tham chiếu', key=k('ref'), placeholder=None if standalone else 'không bắt buộc')
        bill = c10.file_uploader('Ảnh bill · JPG hoặc PNG, tối đa 2 MB' if standalone else 'Ảnh bill (không bắt buộc)',
                                 type=['png', 'jpg', 'jpeg'], key=k(f'bill_{nonce}'))
        save_expense = st.form_submit_button('💾 Lưu khoản chi', type='primary', key=k('save'))
    if save_expense:
        try:
            if level != FOR_CO and not cus: raise ValueError('Chọn khách hàng')
            if level == FOR_PO and not str(po).strip(): raise ValueError('Chọn hoặc gõ số PO khách')
            if not detail.strip(): raise ValueError('Nhập Nội dung khoản chi (vd: Taxi giao hàng)')
            if not price: raise ValueError('Nhập Đơn giá (VND)')
            raw = bill.getvalue() if bill else None
            if raw and len(raw) > 2_000_000: raise ValueError('Ảnh bill tối đa 2 MB')
            if raw:
                from PIL import Image
                Image.open(io.BytesIO(raw)).verify()
                ref = ref.strip() or 'bill-' + hashlib.sha256(raw).hexdigest()[:12]
            rows = normalize([{'Chi phí cho': level, 'Ngày chi': day.isoformat(), 'Tên khách hàng': cus, 'Nhóm khoản chi': '', 'Phân loại': cat,
                               'Chi tiết': detail, 'Số lượng': qty, 'Số tiền': price, 'Hạch toán': scope, 'Tham chiếu PO/bill': ref, 'PO khách': str(po).strip()}])
            rows[0]['bill_image'] = base64.b64encode(raw).decode() if raw else None
        except (ValueError, OSError, SyntaxError) as exc:
            st.error(str(exc)); return
        if _save_batch(st, client, insert, refresh, user, rows, nonce):
            txt = f"Đã lưu: {cus}{' · PO ' + str(po).strip() if po else ''} · {cat} · {detail.strip()} · {money(total)} VND"
            st.session_state.update({k('reset'): True, **({'_exp_saved_msg': True, '_exp_saved_txt': txt} if prefix == 'exp' else {k('msg'): txt})})
            refresh(); rerun_local(st)

def _template(pd, io, customers, pos):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine='openpyxl') as w:
        pd.DataFrame(columns=TEMPLATE_COLS).to_excel(w, index=False, sheet_name='Chi phí')
        n = max(len(customers) + 1, len(CATEGORIES), len(SCOPES))
        pad = lambda xs: list(xs) + [''] * (n - len(xs))
        pd.DataFrame({'Chi phí cho': pad(LEVELS), 'Tên khách hàng': pad([COMPANY] + list(customers)),
                      'Phân loại': pad(CATEGORIES), 'Hạch toán': pad(SCOPES)}).to_excel(w, index=False, sheet_name='Danh mục')
        pd.DataFrame([{'Tên khách hàng': c, 'PO khách': p} for c in customers for p in pos.get(str(c).strip().casefold(), [])],
                     columns=['Tên khách hàng', 'PO khách']).to_excel(w, index=False, sheet_name='PO theo khách')
    return buf.getvalue()

def document_confirmation_key(data, filename, rows):
    fingerprint = json.dumps((hashlib.sha256(data).hexdigest(), filename, batch_key(rows)),
                             ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(fingerprint.encode()).hexdigest()


def _check_document_period(client, rows):
    # Bypass the regular UI settings cache for the final confirmation.
    import erp_period_lock as lock
    try:
        settings = (client.table(lock.SETTINGS_TABLE).select("key,value")
                    .eq("key", lock.SETTING_KEY).execute().data or [])
    except Exception as exc:
        raise ValueError("Chưa xác minh được kỳ kế toán; thử lại trước khi lưu.") from exc
    lock_date = lock.lock_date(settings)
    if settings and str(settings[0].get("value") or "").strip() and not lock_date:
        raise ValueError("Ngày khóa kỳ không hợp lệ; chưa lưu khoản chi.")
    lock.check("crm_company_expenses", "insert", lock_date, payload=rows)


def _document_entry(st, pd, client, insert, refresh, user, today, customers, pos):
    """Reviewable PDF/Word/image import, kept separate from the existing Excel path."""
    from expense_document_import import read_document
    st.markdown('**Nhập PDF, Word hoặc ảnh khoản chi**')
    upload = st.file_uploader('Tệp khoản chi (.pdf, .doc, .docx, .png, .jpg, .webp)',
                              type=['pdf', 'doc', 'docx', 'png', 'jpg', 'jpeg', 'webp'], key='expense_document')
    if upload is None:
        return
    raw = upload.getvalue()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        source, ocr = read_document(raw, upload.name)
    except ValueError as exc:
        st.error(str(exc))
        return
    draft = pd.DataFrame(source).reindex(columns=TEMPLATE_COLS).fillna('')
    st.caption('Mỗi dòng là một khoản chi. Cột Số tiền là đơn giá; kiểm tra từng ô trước khi lưu.')
    edited = st.data_editor(draft, key='expense_document_editor_' + digest,
                            hide_index=True, width='stretch', num_rows='dynamic')
    missing = []
    for i, row in enumerate(edited.to_dict('records'), 1):
        for field in ('Phân loại', 'Chi tiết', 'Số tiền'):
            if _blank(row.get(field)):
                missing.append(f'Dòng {i}: thiếu {field}')
    good, errors = prepare(edited.to_dict('records'), customers, pos, today)
    issues = missing + [f'Dòng {i}: {message}' for i, message in errors]
    if issues:
        st.error('Chưa thể lưu: ' + ' · '.join(issues))
        return
    try:
        rows = normalize(good)
    except ValueError as exc:
        st.error(str(exc))
        return
    total = sum(Decimal(row['amount']) for row in rows)
    st.dataframe(pd.DataFrame(display_rows(rows)), hide_index=True, width='stretch')
    st.caption(f'Xem trước {len(rows)} khoản · {money(total)} VND')
    key = document_confirmation_key(raw, upload.name, rows)
    saved = st.session_state.setdefault('_expense_document_saved_previews', [])
    if key in saved:
        st.info('Đợt nhập này đã lưu. Mở sổ chi phí để kiểm tra.')
        return
    confirmed = not ocr or st.checkbox('Tôi đã đối chiếu số tiền với tệp gốc',
                                       key='expense_document_confirm_' + key)
    if st.button('💾 Lưu khoản chi từ tệp', key='expense_document_save_' + key,
                 disabled=not confirmed, type='primary'):
        if not confirmed:
            return
        try:
            _check_document_period(client, rows)
        except ValueError as exc:
            st.error(str(exc))
            return
        if _save_batch(st, client, insert, refresh, user, rows):
            st.session_state['_expense_document_saved_previews'] = (saved + [key])[-32:]
            st.session_state.update(_exp_saved_msg=True,
                                    _exp_saved_txt=f'Đã lưu {len(rows)} khoản chi từ tệp · {money(total)} VND')
            refresh()
            rerun_local(st)



def _excel_entry(st, pd, client, insert, refresh, user, today, io, base64, customers, pos):
    guide = ('1) Tải mẫu → mỗi dòng 1 khoản chi: Tên khách hàng, Phân loại, Chi tiết, Số tiền (bắt buộc); Chi phí cho = Đơn hàng / Khách hàng / Chung công ty '
               '(trống = tự suy: có PO là Đơn hàng, có khách không PO là Khách hàng, trống khách là Chung công ty; PO mới cần ghi Đơn hàng); Ngày chi trống = hôm nay, Số lượng trống = 1, '
               'Hạch toán trống = Chi bổ sung. Tên khách/PO/phân loại lấy đúng ở sheet "Danh mục", "PO theo khách". 2) Kéo file vào → kiểm tra → Lưu.')
    st.caption('Tải mẫu, điền mỗi khoản chi một dòng, sau đó tải tệp lên để kiểm tra trước khi lưu.')
    c1, c2 = grid_row(1, 3, st=st, valign='bottom')
    c1.download_button('Tải mẫu Excel', _template(pd, io, customers, pos), 'MAU_CHI_PHI.xlsx')
    upload = c2.file_uploader('Tệp chi phí (.xlsx)', type=['xlsx'], help=guide,
                              key=f"expense_excel_{st.session_state.get('_exp_up', 0)}")
    if not upload: return
    embedded_images = {}
    try:
        source = pd.read_excel(upload, sheet_name=0, dtype=object)
        source.columns = [str(c).strip() for c in source.columns]
        miss = [c for c in REQUIRED_EXCEL if c not in source.columns]
        if miss: raise ValueError(f'Excel thiếu cột {", ".join(miss)}; dùng file mẫu bên trên')
        for c in TEMPLATE_COLS:
            if c not in source.columns: source[c] = None
        source = source[TEMPLATE_COLS].copy()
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
    df = pd.DataFrame(good, columns=TEMPLATE_COLS)
    for c in ('Số lượng', 'Số tiền'): df[c] = df[c].astype(float)
    df.insert(0, 'Chọn', False)
    edited = st.data_editor(df, key='expense_editor_' + digest, hide_index=True, width='stretch', disabled=['Chi phí cho', 'Tên khách hàng', 'PO khách'],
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
            refresh(); rerun_local(st)

def _saved_panel(st, pd, client, refresh, user, record, base64):
    rid = record["id"]
    st.markdown(f"**{record['detail']}**")
    st.caption(f"{record['customer']} · {record['expense_date']} · {money(record['amount'])} VND")
    st.write(f"PO khách: {record.get('customer_po') or '—'}")
    st.write(f"Tham chiếu: {record.get('reference') or '—'}")
    with st.expander("Chứng từ và lịch sử"):
        if st.button('Mở ảnh bill', key=f"expense_bill_{rid}"):
            try:
                result = client.table('crm_company_expenses').select('bill_image').eq('id', rid).execute().data
                if result and result[0].get('bill_image'): st.image(base64.b64decode(result[0]['bill_image'],validate=True))
                else: st.info('Khoản chi này chưa có ảnh bill')
            except Exception: st.error('Chưa mở được ảnh bill. Vui lòng thử lại.')
        if st.button('Xem lịch sử khoản chi', key=f"expense_audit_{rid}"):
            try:
                history = client.table('crm_company_expense_audit').select('*').eq('expense_id', rid).order('id').execute().data
                st.dataframe(pd.DataFrame(history or []), width='stretch')
            except Exception: st.error('Chưa đọc được lịch sử khoản chi. Vui lòng thử lại.')
    targets = [record]
    saved_category = st.selectbox('Phân loại khoản đã lưu', CATEGORIES, index=CATEGORIES.index(record['category']) if record['category'] in CATEGORIES else None,
                                  key=f"expense_category_{rid}")
    if st.button('Lưu phân loại', key=f"expense_classify_{rid}", disabled=saved_category is None):
        try:
            check_saved(targets, category=saved_category)
            client.rpc('crm_classify_company_expenses', {'p_rows': [{'id': rid, 'category': record['category']}], 'p_category': saved_category, 'p_actor': user}).execute()
            refresh(); rerun_local(st)
        except ValueError as exc: st.error(str(exc))
        except Exception: st.error('Không cập nhật được phân loại; làm mới để kiểm tra dữ liệu mới nhất.')
    new_scope = st.selectbox('Hạch toán sau đối soát', SCOPES, index=SCOPES.index(record['scope']) if record['scope'] in SCOPES else None,
                             key=f"expense_reconcile_scope_{rid}")
    if st.button('Ghi nhận đối soát', key=f"expense_reconcile_{rid}", disabled=new_scope is None):
        if new_scope == INCLUDED and not record['reference']:
            st.error('Thiếu tham chiếu PO/bill')
        else:
            try:
                check_saved(targets, scope=new_scope)
                validate_actual_shipping(client, [{**record, 'scope': new_scope}])
                client.rpc('crm_reconcile_company_expenses', {'p_rows': [{'id': rid, 'scope': record['scope']}], 'p_scope': new_scope, 'p_actor': user}).execute()
                refresh(); rerun_local(st)
            except ValueError as exc: st.error(str(exc))
            except Exception: st.error('Đối soát không thành công; dữ liệu có thể đã được người khác sửa. Làm mới và thử lại.')

SUP_TAB = '🏦 Trả NCC thực tế'

def _settle_tab(st, pd, settle, today, customers_pick=None):
    """21/11 anh Alex: báo giá = chi phí dự kiến, đây = tiền thực trả NCC. Chọn PO khách -> tick 1 NCC -> nhập số thực trả + bill -> Ghi.
    PO 3 NCC: trả nhà 1 hôm nay, 2 nhà kia hôm sau quay lại đúng PO này."""
    if st.session_state.get('_exp_sup_msg_tab'): st.success(st.session_state.pop('_exp_sup_msg_tab'))
    pk = {str(c).casefold() for c in (customers_pick or [])}
    rows = [r for r in settle['pos']() if not pk or r['customer'].casefold() in pk]
    if not rows: ihint(st, 'Bắt đầu bằng: đặt PO NCC cho PO khách ở Quản lý PO – PO có PO NCC sẽ hiện ở đây để trả.'); return
    opts = {f"{r['customer']}|{r['customer_po']}": r for r in rows}
    lab = lambda k: (f"{opts[k]['customer_po']} · {opts[k]['customer']} · {opts[k]['done']}/{opts[k]['n']} NCC trả xong · {opts[k]['pct']:g}%"
                     + (' ✅' if opts[k]['done'] >= opts[k]['n'] else ''))
    keep = st.session_state.get('_exp_sup_po_last')   # sau 💾 Ghi vẫn đứng ở PO vừa trả (trả tiếp nhà khác)
    k = st.selectbox('PO khách cần trả NCC', list(opts), index=list(opts).index(keep) if keep in opts else None, format_func=lab,
                     placeholder='🔍 Gõ số PO hoặc tên khách…')
    st.session_state['_exp_sup_po_last'] = k
    if k is None:
        st.caption(f"Còn nợ NCC: {sum(r['done'] < r['n'] for r in rows)} PO."); ihint(st, "Bước tiếp: chọn PO ▸ tick NCC ▸ nhập VND thực trả + bill ▸ 💾 Ghi.")
        return
    _supplier_settle(st, pd, opts[k]['customer'], opts[k]['customer_po'], settle, today, in_tab=True)

def _supplier_settle(st, pd, cus, cpo, settle, today, in_tab=False):
    """21/11 anh Alex: trả NCC ngay ở Chi phí = ghi vào sổ trả NCC gốc (1 dữ liệu, không nhập lần 2).
    Nhiều NCC: tick từng NCC, upload bill riêng; 1 NCC: mở form luôn, upload 1 lần. % đã trả tự lên Dashboard / Việc của tôi / Trả NCC."""
    import erp_supplier_settle as SS
    sups = settle['list'](cus, cpo)
    sm = SS.po_paid_summary(sups)
    if not sups:
        st.caption('🏦 PO này chưa có PO NCC – đặt hàng NCC ở Quản lý PO trước khi trả NCC.')
        return
    st.markdown(f"**🏦 Trả NCC** · {sm['done']}/{sm['n']} NCC đã trả xong · **{sm['pct']:g}%** "
                '<span class="crm-help" title="Ghi ở đây = ghi vào sổ Trả NCC (Hóa đơn & Chứng từ › 🏦 Trả NCC). Dashboard công nợ NCC và Việc của tôi tự cập nhật, không nhập lại.">ⓘ</span>',
                unsafe_allow_html=True)
    k = f"{str(cus).casefold()}_{str(cpo).casefold()}"
    df = pd.DataFrame([{'PO NCC': g['supplier_po'], 'NCC': g['supplier'], 'Trị giá mua': g['total_vnd'] or None,
                        'Đã trả': g['paid_vnd'] or None, '% đã trả': g['pct'],
                        'Trạng thái': 'Chưa có lịch trả' if not g['stages'] else ('✅ Đã trả xong' if not g['pending'] else f"Còn {len(g['pending'])} đợt")}
                       for g in sups])
    i, right = record_workspace(
        st, df, [g["supplier_po"] for g in sups], f"exp_sup_tbl_{k}", back="Danh sách NCC",
        preview=("PO NCC", "NCC", "Trạng thái", "Trị giá mua", "Đã trả", "% đã trả"),
        cfg={**_money_cfg(st, ["Trị giá mua", "Đã trả"]),
             "% đã trả": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100)},
    )
    if i is None:
        return
    with right:
        g = sups[i]
        if g['shared']: st.caption(f"⚠️ PO NCC {g['supplier_po']} dùng chung cho nhiều PO khách – số trả tính cho cả PO NCC.")
        if g['stages'] and not g['pending']:
            st.success(f"{g['supplier']} · {g['supplier_po']}: đã trả xong {SS._f(g['paid_vnd']):,.0f} VND."); return
        labels = {str(r.get('id')): f"{r.get('stage') or 'Đợt'} · hạn {r.get('due_date') or '—'} · dự kiến {SS._f(r.get('amount_vnd_est')):,.0f}" for r in g['pending']}
        with st.form(f'exp_sup_pay_{k}_{g["supplier_po"]}'):
            pick = st.multiselect('Đợt trả', list(labels), default=list(labels), format_func=labels.get,
                                  placeholder='Chưa có lịch – sẽ tạo theo điều khoản NCC khi ghi') if labels else []
            f1, f2, f3 = grid_row(n=3)
            est = sum(SS._f(r.get('amount_vnd_est')) for r in g['pending'] if str(r.get('id')) in pick) if labels else g['total_vnd']
            actual = f1.number_input('VND thực trả *', min_value=0.0, value=float(round(est)), step=1000.0, format='%.0f')
            day = f2.date_input('Ngày trả *', value=today, max_value=today, format='DD/MM/YYYY')
            ref = f3.text_input('Số UNC')
            bills = st.file_uploader(f"Bill / UNC trả {g['supplier']}", type=['png', 'jpg', 'jpeg', 'pdf'], accept_multiple_files=True,
                                     key=f'exp_sup_bill_{k}_{g["supplier_po"]}')
            go = st.form_submit_button(f"💾 Ghi đã trả {g['supplier']}", type='primary')
        if go:
            if actual <= 0 or not day: st.error('Cần VND thực trả > 0 và ngày trả.'); return
            if labels and not pick: st.error('Chọn ít nhất 1 đợt trả.'); return
            ok, msg = settle['pay'](g, pick if labels else None, actual, day, ref, bills, cus, cpo)
            (st.success if ok else st.error)(msg)
            if ok:
                st.session_state['_exp_sup_msg_tab' if in_tab else '_exp_sup_msg'] = msg
                if in_tab: st.session_state['_exp_sup_stay'] = True   # ghi ở thẻ Trả NCC -> ở lại thẻ đó
                st.rerun()

def _comm_edit(st, cus, line, expenses, ctx):
    """21/11 anh Alex: Comm mặc định = số báo giá (End user + Buyer). Cần đối soát: tìm PO ở đây, sửa số Comm thực tế, Lưu.
    Lưu = ghi 1 khoản Comm gắn PO (Chi bổ sung, thay số báo giá); khoản Comm cũ của PO chuyển 'Đã trong giá vốn PO' (giữ nhật ký, không trừ 2 lần)."""
    if line.get('Tình trạng') != 'Đủ': return
    key = lambda v: str(v or '').strip().casefold()
    client, insert, refresh, user, today = ctx['args'][:5]
    po = line['PO khách']
    est = Decimal(str(round((line.get('End user') or 0) + (line.get('Buyer') or 0))))
    old = comm_rows(expenses).get((key(cus), key(po)), [])
    cur = sum((number(r['amount']) for r in old), Decimal(0)) if old else None
    kk = f"exp_comm_{key(cus)}_{key(po)}"
    with st.container(horizontal=True, vertical_alignment='bottom', gap='small'):
        val = st.number_input(f"💼 Comm PO {po} (VND)", min_value=0.0, step=100000.0, format='%.0f', key=kk,
                              value=float(cur if cur is not None else est), width=260,
                              help='Mặc định = End user + Buyer của báo giá. Sửa khi Comm thực tế khác; lãi, Net Profit, Dashboard dùng số mới.')
        go = st.button('💾 Lưu Comm', key=kk + '_save', width='content')
    st.caption(f"Báo giá: {money(est)} VND · đang dùng: **{money(cur if cur is not None else est)} VND** ({'thực tế đã sửa' if cur is not None else 'số báo giá'})")
    if not go: return
    new = Decimal(str(round(val)))
    if new == (cur if cur is not None else est): st.info('Không có thay đổi.'); return
    try:
        if old:   # khoản cũ không còn tính (giữ nhật ký): chuyển Đã trong giá vốn PO
            client.rpc('crm_reconcile_company_expenses', {'p_rows': [{'id': r['id'], 'scope': r['scope']} for r in old],
                                                          'p_scope': INCLUDED, 'p_actor': user}).execute()
        rows = normalize([{'Chi phí cho': FOR_PO, 'Ngày chi': today.isoformat(), 'Tên khách hàng': cus, 'Nhóm khoản chi': COMM, 'Phân loại': COMM,
                           'Chi tiết': f"Comm thực tế PO {po} (sửa {datetime.now():%d/%m %H:%M:%S})", 'Số lượng': 1, 'Số tiền': str(new),
                           'Hạch toán': ADDITIONAL, 'Tham chiếu PO/bill': f'Comm PO {po}', 'PO khách': po}])
    except Exception as exc:
        st.error(f'Chưa lưu Comm: {str(exc)[:200]}. Khoản Comm cũ thiếu tham chiếu thì đổi hạch toán ở thẻ Sổ chi phí phát sinh.'); return
    if _save_batch(st, client, insert, refresh, user, rows):
        st.session_state['_exp_sup_msg'] = f"Đã lưu Comm PO {po}: {money(new)} VND (báo giá {money(est)}). Lãi, Net Profit, Dashboard dùng số mới."
        refresh(); st.rerun()
