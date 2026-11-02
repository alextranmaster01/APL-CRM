"""Cross-tab PO dossier. Pure matching and guards; never mutate monetary values.

Identity is always (customer, PO), not PO alone. Unscoped matches are
shown as unresolved rather than silently attached to the wrong customer.
"""
from __future__ import annotations
from collections import defaultdict
from typing import Any, Mapping, Iterable


def norm(x: Any) -> str:
    return ' '.join(str(x or '').strip().upper().split())


def po_key(customer: Any, po: Any) -> tuple[str, str]:
    return norm(customer), norm(po)


def group_stock(rows: Iterable[Mapping[str, Any]]) -> dict[tuple[str, str], list[dict]]:
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for item in rows:
        key = po_key(item.get('customer'), item.get('po_no'))
        if all(key):
            groups[key].append(dict(item))
    return dict(groups)


# Exact, pair-scoped relationships only. No matching solely by PO number.
RELATION_FIELDS = {
    'db_customer_orders': ('customer', 'po_number'),
    'db_supplier_orders': ('customer', 'customer_po'),
    'crm_po_follow': ('customer', 'po_no'),
    'crm_documents': ('customer', 'po_no'),
    'crm_po_files': ('customer', 'customer_po'),
    'crm_supplier_payments': ('customer', 'customer_po'),
    'crm_quote_outcomes': ('customer', 'po_no'),
    'crm_payments': ('partner', 'po_no'),
    'crm_tracking': ('partner', 'po_no'),
}


def dossier(customer: str, po: str, datasets: Mapping[str, Iterable[Mapping[str, Any]]]) -> dict:
    key = po_key(customer, po)
    if not all(key):
        raise ValueError('Cần cả khách hàng và số PO; không được đối chiếu chỉ theo PO.')
    result = {'customer': customer, 'po': po, 'related': {}, 'unresolved': {}}
    stock = [dict(x) for x in datasets.get('crm_purchases', []) if po_key(x.get('customer'), x.get('po_no')) == key]
    result['related']['crm_purchases'] = stock
    for table, (cust_col, po_col) in RELATION_FIELDS.items():
        matches = [dict(x) for x in datasets.get(table, []) if po_key(x.get(cust_col), x.get(po_col)) == key
                   and (table != 'crm_tracking' or norm(x.get('order_type')) in ('KH', 'CUSTOMER', ''))]
        result['related'][table] = matches
    # Older rows without customer cannot safely be claimed, even if their PO matches.
    for table, (cust_col, po_col) in RELATION_FIELDS.items():
        unknowns = [dict(x) for x in datasets.get(table, []) if norm(x.get(po_col)) == key[1] and not norm(x.get(cust_col))]
        if unknowns:
            result['unresolved'][table] = unknowns
    return result


def impact(customer: str, po: str, datasets: Mapping[str, Iterable[Mapping[str, Any]]]) -> dict:
    d = dossier(customer, po, datasets)
    linked = {name: len(rows) for name, rows in d['related'].items() if name != 'crm_purchases' and rows}
    unresolved = {name: len(rows) for name, rows in d['unresolved'].items() if rows}
    return {
        'stock_rows': len(d['related']['crm_purchases']),
        'linked': linked,
        'unresolved': unresolved,
        'may_rename_stock_only': bool(d['related']['crm_purchases']) and not linked and not unresolved,
    }


def quote_from_stock(rows: Iterable[Mapping[str, Any]], customer: str, po: str) -> list[dict]:
    key = po_key(customer, po)
    result: list[dict] = []
    seen: set[int] = set()
    for x in rows:
        if po_key(x.get('customer'), x.get('po_no')) != key:
            raise ValueError('PO có item thuộc khách hàng khác; không được trộn chung báo giá.')
        rid = x.get('id')
        if rid is None or int(rid) in seen:
            raise ValueError('Thiếu hoặc trùng ID kho; không thể tạo báo giá có truy vết.')
        seen.add(int(rid))
        q = x.get('qty')
        try: qty = float(q)
        except (ValueError, TypeError): qty = 0
        if qty <= 0:
            raise ValueError('Số lượng phải dương trước khi đưa vào báo giá.')
        result.append(dict(x))
    if not result:
        raise ValueError('PO không có item hợp lệ.')
    return result



def quote_selection_from_stock(all_rows: Iterable[Mapping[str, Any]], *,
                               selected_ids: Iterable[int] | None = None,
                               anchor_id: int | None = None) -> dict:
    """Resolve warehouse quotation selection against original rows, never compact display rows.

    selected_ids: quote exactly checked warehouse records (one customer + PO).
    anchor_id: quote ALL records sharing the clicked item's customer + PO.
    """
    if (selected_ids is None) == (anchor_id is None):
        raise ValueError('Chọn đúng một phương thức: tick các dòng HOẶC click một dòng của PO.')
    original = list(all_rows)
    by_id = {}
    for row in original:
        try:
            row_id = int(row.get('id'))
        except (ValueError, TypeError):
            continue
        if row_id in by_id:
            raise ValueError('Kho có ID bị trùng; không thể xác định item để báo giá.')
        by_id[row_id] = row
    if anchor_id is not None:
        try:
            anchor = by_id[int(anchor_id)]
        except (KeyError, ValueError, TypeError):
            raise ValueError('Dòng vừa click không còn trong kho; hãy tải lại dữ liệu.') from None
        customer, po = po_key(anchor.get('customer'), anchor.get('po_no'))
        if not customer or not po:
            raise ValueError('Item chưa có đủ Khách hàng + PO. Cần gán khách/PO chính xác trước khi báo giá.')
        picked = [row for row in original if po_key(row.get('customer'), row.get('po_no')) == (customer, po)]
        mode = 'all_po'
    else:
        try:
            ids = [int(x) for x in selected_ids]
        except (ValueError, TypeError):
            raise ValueError('Danh sách item đã tick chứa ID không hợp lệ.') from None
        if not ids or len(set(ids)) != len(ids):
            raise ValueError('Cần tick ít nhất một dòng, không được trùng ID.')
        if any(i not in by_id for i in ids):
            raise ValueError('Một số item đã chọn không còn trong kho; hãy tải lại.')
        chosen = set(ids)
        picked = [row for row in original if int(row.get('id')) in chosen]
        pairs = {po_key(row.get('customer'), row.get('po_no')) for row in picked}
        if len(pairs) != 1:
            raise ValueError('Các dòng tick phải cùng Khách hàng + Số PO. Bỏ tick PO khác rồi thử lại.')
        customer, po = next(iter(pairs))
        if not customer or not po:
            raise ValueError('Có item chưa có Khách hàng + Số PO; cần bổ sung trước khi báo giá.')
        mode = 'selected'
    validated = quote_from_stock(picked, customer, po)
    return {'customer': customer, 'po': po, 'stock_ids': [int(x['id']) for x in validated], 'mode': mode}

def customer_identity(customer: str, customers: Iterable[Mapping[str, Any]]) -> str:
    matches = [norm(x.get('cust_code')) for x in customers if norm(x.get('short_name')) == norm(customer)]
    codes = set(matches)
    if len(matches) != 1 or not codes or '' in codes:
        raise ValueError('Không xác định duy nhất mã khách hàng nội bộ; cần bổ sung trong Master Data.')
    return matches[0]
