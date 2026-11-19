"""Read-only delivery planning, shared with the future staging commit RPC."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from copy import deepcopy


def number(value):
    try:
        d = Decimal(str(0 if value is None or value == '' else value))
    except (InvalidOperation, ValueError):
        raise ValueError('Số lượng hoặc giá trị không hợp lệ') from None
    if not d.is_finite():
        raise ValueError('Số lượng hoặc giá trị không hữu hạn')
    return d


def remaining(row):
    ordered = number(row.get('qty'))
    delivered = ordered if row.get('status') == 'delivered' else number(row.get('delivered_qty'))
    if ordered < 0 or delivered < 0 or delivered > ordered:
        raise ValueError('Dữ liệu số lượng không nhất quán')
    return ordered - delivered


def plan(rows, customer, picks):
    """Validate exact line IDs, quantities, and customer; never mutate input."""
    customer = str(customer or '').strip()
    if not customer or not picks:
        raise ValueError('Chọn khách hàng và ít nhất một dòng')
    index = {}
    for row in rows:
        rid = row.get('id')
        if rid in index:
            raise ValueError('Trùng ID dòng PO')
        index[rid] = row
    result = []
    for rid, raw in picks.items():
        row = index.get(rid)
        if row is None or str(row.get('customer') or '').strip() != customer:
            raise ValueError('Dòng PO không thuộc khách hàng đã chọn')
        if not str(row.get('po_no') or '').strip():
            raise ValueError('Dòng chưa có số PO')
        qty = number(raw)
        left = remaining(row)
        if qty <= 0 or qty > left:
            raise ValueError('Số lượng giao phải lớn hơn 0 và không vượt số còn lại')
        ordered = number(row.get('qty'))
        value = number(row.get('amount'))
        if value < 0:
            raise ValueError('Giá trị PO âm cần đối soát')
        previous = ordered-left
        cumulative = previous+qty
        prior_value = value if previous == ordered else (value*previous/ordered).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        new_value = value if cumulative == ordered else (value*cumulative/ordered).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        result.append(dict(id=rid, po_no=row['po_no'], item_code=row.get('item_code'),
                           item_name=row.get('item_name'), qty=qty, remaining=left-qty,
                           amount=new_value-prior_value))
    return result


def prepare(snapshot, customer, picks, day, actor, folder, names, urgent=False):
    """Build exact optimistic transaction without modifying the source snapshot."""
    from datetime import date
    date.fromisoformat(day)
    if not actor or not folder or not names:
        raise ValueError('Thiếu người giao hoặc chứng từ giao hàng')
    after = deepcopy(snapshot)
    lines = plan(snapshot['crm_po_follow'], customer, picks)
    by_id = {r['id']: r for r in after['crm_po_follow']}
    totals = {}
    for line in lines:
        row = by_id[line['id']]
        total = number(row['qty']) - line['remaining']
        row.update(delivered_qty=float(total), status='delivered' if not line['remaining'] else 'partial',
                   delivered_date=day, delivered_by=actor, proof_folder=folder, proof_files=names)
        try:
            row['late_days'] = max(0, (date.fromisoformat(day)-date.fromisoformat(row['deadline'])).days)
        except (ValueError, KeyError, TypeError):
            row['late_days'] = 0
        totals[line['po_no']] = totals.get(line['po_no'], Decimal(0))+line['amount']
    for po, delta in totals.items():
        matches = [p for p in after['crm_payments'] if p.get('partner')==customer and p.get('po_no')==po]
        waits = [p for p in matches if p.get('payment_status')=='Đợi xuất hóa đơn']
        if len(waits)>1:
            raise ValueError('Nhiều phiếu chờ hóa đơn; cần đối soát')
        if waits:
            p=waits[0]
            p.update(amount=float(number(p['amount'])+delta), delivered_date=date.fromisoformat(day).strftime('%d/%m/%Y'))
            if urgent: p['source']='giao gấp'
        else:
            after['crm_payments'].append(dict(po_no=po,partner=customer,amount=float(delta),payment_status='Đợi xuất hóa đơn',
                delivered_date=date.fromisoformat(day).strftime('%d/%m/%Y'),eta_payment='',source='giao gấp' if urgent else 'giao hàng'))
        rows=[r for r in after['crm_po_follow'] if r.get('customer')==customer and r.get('po_no')==po]
        if all(r.get('status')=='delivered' for r in rows):
            for r in after['crm_tracking']:
                if r.get('order_type')=='KH' and r.get('partner')==customer and r.get('po_no')==po:
                    r.update(status='Delivered',delivered_on=day,last_update=date.fromisoformat(day).strftime('%d/%m/%Y'),proof_folder=folder,proof_files=names)
    return after, lines


def stock_out_lines(orders, tracking, follow):
    """Quantity actually delivered by exact customer+PO, including legacy tracking-only POs."""
    owner = lambda r, key, cust: (str(r.get(cust) or '').strip().casefold(), str(r.get(key) or '').strip().casefold())
    covered = {owner(r,'po_no','customer') for r in follow}
    closed = {owner(r,'po_no','partner') for r in tracking if r.get('order_type')=='KH' and r.get('status')=='Delivered'}
    out=[]
    for r in follow:
        if not r.get('customer') or not r.get('po_no'):
            continue
        q=number(r.get('qty'))-remaining(r)
        if q>0:
            out.append(dict(customer=r['customer'],item_code=r.get('item_code'),item_name=r.get('item_name'),qty=float(q)))
    for r in orders:
        k=owner(r,'po_number','customer')
        if k in closed and k not in covered:
            out.append(r)
    return out


def stock_need_lines(orders, tracking, follow):
    owner = lambda r, key, cust: (str(r.get(cust) or '').strip().casefold(), str(r.get(key) or '').strip().casefold())
    covered = {owner(r,'po_no','customer') for r in follow}
    closed = {owner(r,'po_no','partner') for r in tracking if r.get('order_type')=='KH' and r.get('status')=='Delivered'}
    need=[]
    for r in follow:
        q=remaining(r)
        if q>0:
            need.append(dict(customer=r.get('customer'),po_number=r.get('po_no'),item_code=r.get('item_code'),qty=float(q)))
    for r in orders:
        k=owner(r,'po_number','customer')
        if k not in covered and k not in closed:
            need.append(r)
    return need
