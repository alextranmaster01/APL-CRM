"""Read-only delivery planning, shared with the future staging commit RPC."""
from decimal import Decimal, InvalidOperation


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
        result.append(dict(id=rid, po_no=row['po_no'], item_code=row.get('item_code'),
                           item_name=row.get('item_name'), qty=qty, remaining=left-qty,
                           amount=value*qty/ordered))
    return result
