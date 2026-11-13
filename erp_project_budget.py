"""T11 – Ngân sách dự án vs thực tế (MISA M19-02). Hàm thuần, không đọc DB.

Thực tế = Σ giá vốn PO NCC (db_supplier_orders.total_vnd, PO khách thuộc po_refs dự án)
        + Σ chi phí công ty (crm_company_expenses gắn PO khách của dự án, trừ 'Đã trong giá vốn PO' để không tính 2 lần).
Chênh lệch = Ngân sách − Thực tế. % = Thực tế / Ngân sách (ngân sách 0 -> None, hiện "–").
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

WARN_PCT = 80    # >= ngưỡng: vàng
OVER_PCT = 100   # > ngưỡng: đỏ
EXCLUDED_SCOPES = {'Đã trong giá vốn PO'}


def _key(v):
    return str(v or '').strip().casefold()


def _vnd(v):
    try: n = Decimal(str(v).replace(',', '')) if str(v or '').strip() else Decimal(0)
    except (InvalidOperation, ValueError): return Decimal(0)
    return n if n.is_finite() else Decimal(0)


def _dead(r):
    return any(str(r.get(c) or '').strip().lower() in ('true', '1', 'yes') for c in ('deleted', 'purged', 'void'))


def po_refs(project):
    return {_key(x) for x in str(project.get('po_refs') or '').split(',') if x.strip()}


def actual_sources(project, supplier_orders, expenses):
    """-> [(nguồn, chứng từ, số tiền VND)] các khoản thực tế của dự án."""
    refs = po_refs(project)
    if not refs: return []
    out = [('PO NCC', str(o.get('po_number') or '').strip(), _vnd(o.get('total_vnd')))
           for o in supplier_orders or [] if _key(o.get('customer_po')) in refs and not _dead(o)]
    out += [('Chi phí công ty', f"{str(e.get('customer_po') or '').strip()} · {str(e.get('detail') or '').strip()}", _vnd(e.get('amount')))
            for e in expenses or [] if _key(e.get('customer_po')) in refs and not _dead(e) and e.get('scope') not in EXCLUDED_SCOPES]
    return out


def level(pct, warn=WARN_PCT, over=OVER_PCT):
    if pct is None: return 'na'
    return 'bad' if pct > over else 'warn' if pct >= warn else 'ok'


def budget_vs_actual(project, supplier_orders, expenses, warn=WARN_PCT, over=OVER_PCT):
    src = actual_sources(project, supplier_orders, expenses)
    budget = _vnd(project.get('budget_vnd')).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    actual = sum((a for _, _, a in src), Decimal(0)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    pct = (actual / budget * 100) if budget > 0 else None
    return dict(budget=budget, actual=actual, diff=budget - actual, pct=pct, level=level(pct, warn, over), sources=src)


def pct_text(pct):
    return '–' if pct is None else f'{pct:.1f}%'
