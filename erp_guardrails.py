"""Read-only operational exceptions. No price, amount, tax, margin or PO mutations.

'Chưa xác minh' is deliberate: absence of linked records is NOT evidence that a
commercial, customs or payment step never happened outside the system.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import date, datetime
from typing import Any, Iterable, Mapping
import re
import unicodedata


def norm(value: Any) -> str:
    return unicodedata.normalize('NFKC', str(value or '')).strip().casefold()


def dt(value: Any) -> date | None:
    if isinstance(value, datetime): return value.date()
    if isinstance(value, date): return value
    raw = str(value or '').strip().split('T')[0].split(' ')[0]
    for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y'):
        try: return datetime.strptime(raw, fmt).date()
        except ValueError: continue
    return None


def make(group: str, po: Any, partner: Any, detail: str, row_id: Any = None, kind: str = '') -> dict:
    return {'_group': group, 'PO': str(po or '').strip(), 'Đối tác': str(partner or '').strip(),
            'Hạn': detail, '__target_id': row_id, '__target_kind': kind}


def _documents_for_po(rows: Iterable[Mapping[str, Any]]) -> dict[str, list[Mapping[str, Any]]]:
    result: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for r in rows:
        if r.get('deleted') in (True, 1, 'true', 'True') or r.get('purged') in (True, 1, 'true', 'True'):
            continue
        for po in re.split(r'[;,]', str(r.get('po_no') or '')):
            if norm(po): result[norm(po)].append(r)
    return result


def document_exceptions(payments: Iterable[Mapping[str, Any]],
                        documents: Iterable[Mapping[str, Any]]) -> dict[str, list[dict]]:
    """Only check documentary evidence of *recorded* delivered/payment transactions.

    A pending invoice is not automatically a missing invoice PDF; the existing
    invoice workflow already owns that transition.
    """
    by_po = _documents_for_po(documents)
    output: dict[str, list[dict]] = defaultdict(list)
    seen: set[tuple[str, str]] = set()
    for p in payments:
        po = str(p.get('po_no') or '').strip()
        who = str(p.get('partner') or '').strip()
        if not po: continue
        docs = by_po.get(norm(po), [])
        types = {str(d.get('doc_type') or '') for d in docs}
        problems = []
        if 'Biên bản giao hàng' not in types:
            problems.append('chưa thấy biên bản giao hàng đã lưu')
        invoice = str(p.get('invoice_no') or '').strip()
        if invoice and not any(d.get('doc_type') == 'Hóa đơn GTGT' and
                               norm(d.get('doc_no')) == norm(invoice) for d in docs):
            problems.append('chưa thấy file hóa đơn GTGT khớp số HĐ')
        if problems and (norm(po), norm(who)) not in seen:
            seen.add((norm(po), norm(who)))
            output['doc_review'].append(make('doc_review', po, who,
                 'Chưa xác minh: ' + '; '.join(problems), p.get('id'), 'payment'))
    return dict(output)


def customer_payment_exceptions(payments: Iterable[Mapping[str, Any]]) -> dict[str, list[dict]]:
    output: dict[str, list[dict]] = defaultdict(list)
    for p in payments:
        po = p.get('po_no')
        if not po: continue
        state = norm(p.get('payment_status'))
        if state == norm('Đợi thanh toán') and not dt(p.get('eta_payment')):
            output['customer_due_unknown'].append(make('customer_due_unknown', po,
                p.get('partner'), 'Chưa xác minh hạn phải thu', p.get('id'), 'payment'))
        if state == norm('Đã nhận thanh toán') and not dt(p.get('payment_date')):
            output['customer_paid_unverified'].append(make('customer_paid_unverified', po,
                p.get('partner'), 'Đánh dấu đã thu nhưng thiếu ngày nhận', p.get('id'), 'payment'))
    return dict(output)


def supplier_payment_exceptions(supplier_payments: Iterable[Mapping[str, Any]],
                                supplier_orders: Iterable[Mapping[str, Any]],
                                tracking: Iterable[Mapping[str, Any]],
                                today: date, horizon: int = 7) -> dict[str, list[dict]]:
    output: dict[str, list[dict]] = defaultdict(list)
    plans = set()
    for r in supplier_payments:
        po = str(r.get('supplier_po') or '').strip()
        if not po: continue
        plans.add(norm(po))
        if norm(r.get('status')) == norm('Đã trả'):
            if not dt(r.get('paid_date')) or not str(r.get('ref_no') or '').strip():
                output['supplier_paid_unverified'].append(make('supplier_paid_unverified', po,
                      r.get('supplier'), 'Đã trả nhưng thiếu ngày trả hoặc số UNC', r.get('id'), 'supplier_payment'))
            continue
        due = dt(r.get('due_date'))
        if not due:
            group, detail = 'supplier_due_unknown', 'Chưa có hạn trả NCC'
        elif due < today:
            group, detail = 'supplier_pay_overdue', f'Quá hạn trả NCC {(today - due).days} ngày'
        elif (due - today).days <= horizon:
            group, detail = 'supplier_pay_soon', f'Còn {(due - today).days} ngày đến hạn trả NCC'
        else:
            continue
        output[group].append(make(group, po, r.get('supplier'), detail, r.get('id'), 'supplier_payment'))
    # Only order-confirmed NCC with incomplete delivery belongs to this queue.
    waiting = {norm(r.get('po_no')) for r in tracking if norm(r.get('order_type')) == 'ncc'
               and norm(r.get('status')) not in ('arrived', 'delivered', 'cancelled')}
    suppliers = {}
    for row in supplier_orders:
        po = str(row.get('po_number') or '').strip()
        if po and norm(po) in waiting:
            suppliers.setdefault(norm(po), (po, row))
    for key, (po, row) in suppliers.items():
        if key not in plans:
            output['supplier_plan_review'].append(make('supplier_plan_review', po, row.get('supplier'),
                 'Chưa có lịch trả NCC trong hệ thống; cần kiểm tra điều khoản trước khi lập lịch', row.get('id'), 'supplier_payment'))
    return dict(output)


def missing_delivery_dates(follow: Iterable[Mapping[str, Any]]) -> dict[str, list[dict]]:
    result, seen = [], set()
    for r in follow:
        po, customer = str(r.get('po_no') or '').strip(), str(r.get('customer') or '').strip()
        key = (norm(po), norm(customer))
        if not po or norm(r.get('status')) == 'delivered' or dt(r.get('deadline')) or key in seen:
            continue
        seen.add(key)
        result.append(make('delivery_due_unknown', po, customer,
              'Chưa xác minh ngày phải giao; không thể cảnh báo quá hạn', r.get('id'), 'follow'))
    return {'delivery_due_unknown': result} if result else {}


def customs_exceptions(shipments: Iterable[Mapping[str, Any]],
                       declarations: Iterable[Mapping[str, Any]]) -> dict[str, list[dict]]:
    """Check only shipments explicitly in customs workflow; don't classify all NCC as imports."""
    output: dict[str, list[dict]] = defaultdict(list)
    declarations_by_invoice = {norm(d.get('invoice_no')): d for d in declarations
                               if norm(d.get('kind')) == 'imp' and norm(d.get('invoice_no'))}
    for p in shipments:
        if norm(p.get('phase')) not in ('customs pending', 'customs clearance'):
            continue
        bill = str(p.get('bill_no') or '').strip()
        inv = str(p.get('invoice_no') or '').strip()
        gaps = []
        if not inv: gaps.append('số invoice nhập khẩu')
        if not p.get('customs_provider'): gaps.append('đơn vị khai báo')
        if not bill: gaps.append('mã bill/kiện')
        decl = declarations_by_invoice.get(norm(inv)) if inv else None
        if inv and not decl: gaps.append('liên kết tờ khai ECUS (kiểm tra hoặc tải tờ khai)')
        if decl and not decl.get('release_date'):
            gaps.append('ngày thông quan chưa xác nhận')
        if gaps:
            output['customs_review'].append(make('customs_review',
                bill or '(kiện chưa có bill)', p.get('customs_provider') or 'Đơn vị khai báo chưa rõ',
                'Cần xác minh: ' + ', '.join(gaps), p.get('id'), 'customs'))
    for d in declarations:
        if norm(d.get('kind')) != 'imp' or not d.get('decl_no'): continue
        gaps = []
        if not d.get('invoice_no'): gaps.append('invoice thương mại')
        if not d.get('supplier_pos'): gaps.append('liên kết PO NCC')
        if not d.get('file_name'): gaps.append('file tờ khai nguồn')
        if gaps:
            output['customs_review'].append(make('customs_review',
                d.get('supplier_pos') or d.get('decl_no'), d.get('importer'),
                'Tờ khai ' + str(d.get('decl_no')) + ': cần xác minh ' + ', '.join(gaps),
                d.get('id'), 'customs'))
    return dict(output)


def merge_alerts(*parts: Mapping[str, list[dict]]) -> dict[str, list[dict]]:
    result: dict[str, list[dict]] = defaultdict(list)
    for part in parts:
        for key, value in (part or {}).items(): result[key].extend(value)
    return dict(result)
