"""Đối soát chi phí THỰC ↔ DỰ KIẾN (15/11 anh Alex). Hàm thuần, chỉ đọc bảng gốc (không sổ riêng):
- Tiền thật = trả NCC (đã trả, VND thực) + tờ khai (thuế NK, VAT NK, cước) + sổ Chi phí. Mỗi đồng gắn tới khách / PO khách / NCC / PO NCC
  theo CÙNG luật chia của item_landed_cost (theo trị giá dòng PO NCC); không gắn được -> "Chưa gắn đơn".
- Ghi nhận chi phí vào lãi theo ITEM khách đã trả: tiền thu luỹ kế của PO phủ item theo thứ tự đã giao (giao trước trả trước),
  phần chưa trả = "Chờ ghi nhận". Luỹ kế tối đa 100% chi phí item -> cộng các tháng không bao giờ vượt (không tính trùng).
- Tháng đã chốt (crm_cost_recognition) giữ nguyên; tháng sau chỉ cộng phần còn lại (kể cả điều chỉnh khi số thực đổi).
Tiền tính bằng đồng (int), chia bằng phần dư lớn nhất -> tổng các phần = tổng gốc, lệch 0 đồng."""
from erp_hint import hint as ihint  # 23/11: chữ giải thích → nút ⓘ
from datetime import date
import json

NCC, TAX, VAT, FREIGHT, EXP = 'Trả NCC', 'Thuế NK', 'VAT NK', 'Cước tờ khai', 'Sổ chi phí'
FOR_PO, FOR_CUS, FOR_CO, UNLINKED = 'Đơn hàng', 'Khách hàng', 'Chung công ty', 'Chưa gắn đơn'
SUP_DONE = 'Đã trả'
PAID = 'Đã nhận thanh toán'
REC_TABLE, ADJ_TABLE = 'crm_cost_recognition', 'crm_cost_adjustments'
STALE_DAYS = 7
# Lệch nhỏ hơn ngưỡng = làm tròn, không thành việc (anh Alex: không treo issue vô nghĩa).
TOL_VND, TOL_PCT = 1000, 0.005
COMPARE = [('Tiền mua NCC', 'buy', 'Total buying price(VND)'), ('Thuế NK', 'tax', 'Import tax(%)'),
           ('Cước / vận chuyển', 'ship', 'Transportation'), ('VAT NK', 'vat', 'VAT')]


def K(v): return str(v or '').strip().upper()
def C(v): return str(v or '').strip().casefold()


def vnd(v):
    """Số -> đồng (int); trống/sai -> 0."""
    try: f = float(str(v).replace(',', '')) if v not in (None, '') else 0.0
    except (TypeError, ValueError): return 0
    return int(round(f)) if f == f and abs(f) != float('inf') else 0


def day(v):
    """dd/mm/YYYY | YYYY-mm-dd(...) -> date | None."""
    if isinstance(v, date): return v
    s = str(v or '').strip()[:10]
    try:
        if len(s) == 10 and s[4] == '-': return date.fromisoformat(s)
        d, m, y = s.split('/'); return date(int(y), int(m), int(d))
    except (ValueError, IndexError): return None


def month(d): return f'{d.year:04d}-{d.month:02d}' if d else ''


def split_int(total, weights):
    """Chia total (int) theo weights, tổng các phần == total đúng từng đồng (phần dư lớn nhất)."""
    n = len(weights)
    if not n: return []
    w = [max(float(x or 0), 0.0) for x in weights]
    s = sum(w)
    if s <= 0: w, s = [1.0] * n, float(n)
    raw = [total * x / s for x in w]
    out = [int(r // 1) if total >= 0 else -int((-r) // 1) for r in raw]
    left = total - sum(out)
    order = sorted(range(n), key=lambda i: -(abs(raw[i] - out[i])))
    step = 1 if left > 0 else -1
    for i in order[:abs(left)]: out[i] += step
    return out


def _row(d, src, khoan, customer, po, supplier, spo, amount, table, rid, level, note=''):
    return {'Ngày': d, 'Tháng': month(d), 'Nguồn': src, 'Khoản': khoan, 'Khách': str(customer or '').strip(), 'PO khách': str(po or '').strip(),
            'NCC': str(supplier or '').strip(), 'PO NCC': str(spo or '').strip(), 'Số tiền': amount, '_table': table, '_id': rid,
            'Gắn': level, 'Ghi chú': note}


def _targets_by_spo(lines):
    """{PO NCC: [(khách, PO khách, NCC, trị giá)]} – gộp theo PO khách trong 1 PO NCC."""
    out = {}
    for l in lines:
        g = out.setdefault(K(l['spo']), {})
        k = (C(l['customer']), K(l['customer_po']))
        t = g.setdefault(k, [l['customer'], l['customer_po'], l.get('supplier', ''), 0.0, 0])
        t[3] += float(l.get('value') or 0); t[4] += 1
    return {spo: list(g.values()) for spo, g in out.items()}


def _spread(rows, total, targets, make):
    """Chia 1 khoản cho nhiều PO khách theo trị giá; không có đích -> make(None)."""
    if not targets: rows.append(make(None, total)); return
    ws = [t[3] for t in targets]
    if sum(ws) <= 0: ws = [t[4] for t in targets]
    for t, a in zip(targets, split_int(total, ws)):
        if a: rows.append(make(t, a))


def cash_ledger(lines, sup_pays, decls, decl_lines, expenses, known_pos=None, refkey=None):
    """Mọi khoản tiền THẬT đã chi, mỗi dòng gắn 1 đích (hoặc Chưa gắn đơn).
    lines: dòng PO NCC [{ref, spo, customer, customer_po, supplier, value}] (từ supplier_lines_ref).
    decls/decl_lines: tờ khai NHẬP + dòng; refkey(PO NCC, line_key) = _ref_norm của app (cùng luật item_landed_cost).
    known_pos: {(khách casefold, PO upper)} PO khách đang có -> sổ chi phí gắn PO lạ = Chưa gắn đơn."""
    refkey = refkey or (lambda po, k: f'{K(po)}|{str(k or "").strip()}')
    by_spo, by_ref = _targets_by_spo(lines), {l['ref']: l for l in lines}
    rows = []
    for p in sup_pays or []:
        if str(p.get('status') or '').strip() != SUP_DONE: continue
        d, amt = day(p.get('paid_date')), vnd(p.get('amount_vnd_paid'))
        if not amt: continue
        spo = K(p.get('supplier_po'))
        tg = [t for t in by_spo.get(spo, []) if str(t[1] or '').strip()] or None
        if not tg and str(p.get('customer_po') or '').strip():   # PO NCC chưa gắn PO khách: dùng PO khách ghi trên dòng trả NCC (nút Gắn)
            tg = [[p.get('customer'), p.get('customer_po'), p.get('supplier'), 1.0, 1]]
        note = ' · '.join(x for x in (str(p.get('stage') or ''), 'UNC ' + str(p['ref_no']) if p.get('ref_no') else '') if x)
        _spread(rows, amt, tg, lambda t, a, p=p, d=d, note=note: _row(
            d, NCC, NCC, t[0] if t else p.get('customer'), t[1] if t else '', p.get('supplier'), p.get('supplier_po'), a,
            'crm_supplier_payments', p.get('id'), FOR_PO if t else UNLINKED, note or ('PO NCC chưa có trong hệ thống' if not t else '')))
    lines_by_decl = {}
    for l in decl_lines or []: lines_by_decl.setdefault(str(l.get('decl_no') or ''), []).append(l)
    for d_ in decls or []:
        if d_.get('kind') != 'IMP': continue
        d, no = day(d_.get('reg_date')), str(d_.get('decl_no') or '')
        linked = list(dict.fromkeys(K(x) for x in str(d_.get('supplier_pos') or '').split(',') if x.strip()))
        for i, (khoan, col) in enumerate(((TAX, 'import_tax'), (FREIGHT, 'freight_vnd'), (VAT, 'vat'))):
            total = int(round(float(d_.get(col) or 0)))
            if not total: continue
            parts, left = [], float(d_.get(col) or 0)   # (đích [khách, PO, NCC, w, n, PO NCC] | None, số float)
            for l in lines_by_decl.get(no, []):         # dòng tờ khai đã nối dòng PO NCC -> đúng PO khách của dòng đó
                if not (str(l.get('supplier_po') or '').strip() and str(l.get('supplier_line_key') or '').strip()): continue
                x = float(l.get(col) or 0); left -= x
                t = by_ref.get(refkey(l.get('supplier_po'), l.get('supplier_line_key')))
                parts.append(([t['customer'], t['customer_po'], t.get('supplier', ''), 1.0, 1, t['spo']] if t else None, x))
            if linked:                                  # phần còn lại: chia các PO NCC gắn tờ khai theo trị giá (như item_landed_cost)
                base = [(s, sum(t[3] for t in by_spo.get(s, []))) for s in linked]
                tot = sum(b for _, b in base)
                for s, b in base:
                    share = left * (b / tot if tot else 1.0 / len(base))
                    tg = by_spo.get(s)
                    if not tg: parts.append((None, share)); continue
                    sw = sum(t[3] for t in tg)
                    for t in tg: parts.append((t[:5] + [s], share * (t[3] / sw if sw else 1.0 / len(tg))))
            elif abs(left) >= 0.5: parts.append((None, left))
            merged = {}
            for t, x in parts:
                m = merged.setdefault((C(t[0]), K(t[1]), K(t[5])) if t else None, [t, 0.0]); m[1] += x
            items = list(merged.values())
            for (t, _), a in zip(items, split_int(total, [abs(x) for _, x in items])):
                if a: rows.append(_row(d, 'Tờ khai', khoan, t[0] if t else '', t[1] if t else '', t[2] if t else d_.get('exporter'),
                                       t[5] if t else d_.get('supplier_pos'), a, 'crm_customs_decl', d_.get('id'),
                                       FOR_PO if t else UNLINKED, f'Tờ khai {no}' + ('' if t else ' · chưa gắn PO NCC')))
    for e in expenses or []:
        amt, d = vnd(e.get('amount')), day(e.get('expense_date'))
        cus, po = str(e.get('customer') or '').strip(), str(e.get('customer_po') or '').strip()
        lv = FOR_CO if (not cus or cus == 'Toàn công ty') else FOR_PO if po else FOR_CUS
        note = str(e.get('scope') or '')
        if lv == FOR_PO and known_pos is not None and (C(cus), K(po)) not in known_pos:
            lv, note = UNLINKED, 'PO khách không có trong hệ thống'
        rows.append(_row(d, EXP, str(e.get('category') or ''), '' if lv == FOR_CO else cus, po, '', '', amt,
                         'crm_company_expenses', e.get('id'), lv, note))
    for r in rows:   # dòng PO NCC chưa gắn PO khách -> tiền đó chưa thuộc đơn nào
        if r['Gắn'] == FOR_PO and not r['PO khách']: r['Gắn'], r['Ghi chú'] = UNLINKED, (r['Ghi chú'] + ' · PO NCC chưa gắn PO khách').strip(' ·')
    return rows


def source_totals(sup_pays, decls, expenses, month_=None):
    """Tổng THEO BẢNG GỐC (tính độc lập với cash_ledger) – để kiểm Σ ledger == Σ gốc, lệch 0 đồng."""
    inm = lambda d: d is not None and (not month_ or month(d) == month_)
    out = {NCC: 0, TAX: 0, FREIGHT: 0, VAT: 0, EXP: 0}
    for p in sup_pays or []:
        if str(p.get('status') or '').strip() == SUP_DONE and inm(day(p.get('paid_date'))): out[NCC] += vnd(p.get('amount_vnd_paid'))
    for d in decls or []:
        if d.get('kind') == 'IMP' and inm(day(d.get('reg_date'))):
            for k, c in ((TAX, 'import_tax'), (FREIGHT, 'freight_vnd'), (VAT, 'vat')): out[k] += int(round(float(d.get(c) or 0)))
    for e in expenses or []:
        if inm(day(e.get('expense_date'))): out[EXP] += vnd(e.get('amount'))
    return out


def collections(payments, receipts):
    """Tiền KHÁCH TRẢ theo PO: dòng công nợ có phiếu thu -> từng phiếu (ngày, số); không có phiếu mà đã thu đủ -> ngày thu.
    [(ngày, khách, PO khách, số đồng)]. Phiếu trả trước chưa cấn HĐ không gắn PO -> bỏ qua (chưa phải tiền của đơn nào)."""
    live = [r for r in receipts or [] if str(r.get('deleted')).lower() not in ('true', '1')]
    by_pid = {}
    for r in live:
        if str(r.get('payment_id') or '').strip(): by_pid.setdefault(str(r['payment_id']).strip(), []).append(r)
    out = []
    for p in payments or []:
        rs = by_pid.get(str(p.get('id') or '').strip())
        if rs:
            for r in rs:
                d, a = day(r.get('receipt_date')), vnd(r.get('amount_vnd'))
                if d and a: out.append((d, p.get('partner'), p.get('po_no'), a))
        elif str(p.get('payment_status') or '').strip() == PAID and day(p.get('payment_date')) and vnd(p.get('amount')):
            out.append((day(p.get('payment_date')), p.get('partner'), p.get('po_no'), vnd(p.get('amount'))))
    return out


def po_items(full, follow=(), actual_cost=None, extra=0):
    """Item của 1 PO: trị giá bán, chi phí (thực nếu có): chi phí dự kiến từng item (giá bán − lãi) + phần chênh thực−dự kiến
    và chi phí phát sinh gắn PO chia theo trị giá. Thứ tự: đã giao trước (theo ngày giao) -> trả trước."""
    items, seen = [], {}
    for n, r in enumerate(full or []):
        code, name = str(r.get('Item code') or '').strip(), str(r.get('Item name') or '').strip()
        i = seen[(code, name)] = seen.get((code, name), 0) + 1
        rev = vnd(r.get('Total price(VND)'))
        items.append({'key': f'{code}|{name}|{i}', 'Mã hàng': code, 'Tên hàng': name, 'SL': r.get("Q'ty"), 'Trị giá bán': rev,
                      'Chi phí dự kiến': rev - vnd(r.get('Profit(VND)')), '_n': n})
    if not items: return []
    est = sum(i['Chi phí dự kiến'] for i in items)
    target = (est if actual_cost is None else int(round(actual_cost))) + int(extra or 0)
    for i, a in zip(items, split_int(target - est, [i['Trị giá bán'] for i in items])):
        i['Chi phí'] = i['Chi phí dự kiến'] + a
    dd = {}
    for f in follow or []:
        if str(f.get('status') or '') == 'delivered' and (d := day(f.get('delivered_date'))):
            dd.setdefault(str(f.get('item_code') or '').strip().upper(), []).append(d)
    for v in dd.values(): v.sort()
    for i in items:
        lst = dd.get(i['Mã hàng'].upper())
        i['Ngày giao'] = lst.pop(0) if lst else None
    items.sort(key=lambda i: (i['Ngày giao'] or date.max, i['_n']))
    return items


def _cum(items, paid):
    """Phần đã ghi nhận luỹ kế của từng item khi khách đã trả `paid` đồng (giao trước trả trước, tối đa 100%)."""
    out, start = [], 0
    for i in items:
        v = i['Trị giá bán']
        f = 1.0 if v <= 0 and paid >= start else max(0.0, min(1.0, (paid - start) / v)) if v > 0 else 0.0
        out.append((f, int(round(i['Trị giá bán'] * f)), int(round(i['Chi phí'] * f))))
        start += max(v, 0)
    return out


def recognize(items, colls, month_, locked=None, locked_months=()):
    """Ghi nhận tháng month_ cho 1 PO. locked: {item key: (doanh thu, chi phí) đã chốt các tháng TRƯỚC}.
    Tháng đầu sau tháng chốt = luỹ kế − đã chốt (nhận cả điều chỉnh), các tháng sau = luỹ kế(tháng) − luỹ kế(tháng trước)."""
    locked = locked or {}
    paid_to = lambda m: sum(a for d, a in colls if month(d) <= m)
    prev_m = _prev(month_)
    last_lock = max(locked_months) if locked_months else ''
    now, before = _cum(items, paid_to(month_)), _cum(items, paid_to(prev_m))
    out = []
    for i, (f, r, c), (_, r0, c0) in zip(items, now, before):
        lr, lc = locked.get(i['key'], (0, 0))
        if prev_m <= last_lock: r0, c0 = lr, lc
        out.append(dict(i, **{'Đã trả %': f, 'Ghi nhận DT': r - r0, 'Ghi nhận CP': c - c0, 'CP luỹ kế': c,
                              'Chờ ghi nhận': i['Chi phí'] - c, 'Tình trạng': 'Đã trả đủ' if f >= 1 else 'Trả 1 phần' if f > 0 else 'Chưa trả'}))
    return out


def _prev(m):
    y, mm = int(m[:4]), int(m[5:7])
    return f'{y - 1:04d}-12' if mm == 1 else f'{y:04d}-{mm - 1:02d}'


def compare_po(full, landed, extra_ship=None):
    """Dự kiến (bảng chi phí PO) vs thực (item_landed_cost) theo khoản, CHỈ khi số thực đã chốt
    (NCC trả đủ / có tờ khai) – chưa chốt thì không coi là lệch."""
    est = {k: sum(float(r.get(c) or 0) for r in full or []) for _, k, c in COMPARE}
    act, final = {}, {}
    if landed and all(i.get('_paid_all') for i in landed):
        act['buy'], final['buy'] = sum(i['Giá mua'] for i in landed), True
    if landed and any(i.get('_decl') for i in landed):
        act['tax'], final['tax'] = sum(i['Thuế NK'] for i in landed), True
        act['ship'], final['ship'] = sum(i['Cước'] for i in landed), True
    if extra_ship is not None: act['ship'], final['ship'] = float(extra_ship), True
    out = []
    for label, k, _ in COMPARE:
        e = int(round(est[k]))
        a = int(round(act[k])) if k in act else None
        out.append({'Khoản': label, 'Dự kiến': e, 'Thực tế': a, 'Chênh': (a - e) if a is not None else None, '_final': k in final})
    return out


def is_off(diff, base):
    return diff is not None and abs(diff) > max(TOL_VND, abs(base or 0) * TOL_PCT)


def issues(ledger, compares, nocost, adjustments=(), today=None, pending=()):
    """Danh sách việc cần xử lý (1 dòng = 1 việc, tự mất khi xử lý xong):
    U = tiền chi chưa gắn đơn · V = PO lệch dự kiến ở 1 khoản (đã có số thực chốt) · N = PO có tiền thu/chi nhưng chưa có bảng chi phí.
    Lệch đã 'chấp nhận' (crm_cost_adjustments, cùng số tiền) -> không còn là việc; số lệch đổi -> hiện lại."""
    today = today or date.today()
    ok = {}
    for a in adjustments or []:
        if str(a.get('voided')).lower() in ('true', '1'): continue
        ok[str(a.get('issue_key'))] = vnd(a.get('amount'))
    out = []
    for r in ledger:
        if r['Gắn'] != UNLINKED: continue
        out.append({'key': f"U|{r['_table']}|{r['_id']}|{r['Khoản']}", 'Loại': 'Tiền chi chưa gắn đơn', 'Khách': r['Khách'], 'PO khách': r['PO khách'],
                    'NCC': r['NCC'], 'Khoản': r['Khoản'] if r['Nguồn'] == r['Khoản'] else f"{r['Nguồn']} · {r['Khoản']}", 'Số tiền': r['Số tiền'], 'Ngày': r['Ngày'],
                    'Cách xử lý': 'Gắn PO', '_row': r})
    for (cus, po), (rows, d) in compares.items():
        for c in rows:
            if not c['_final'] or not is_off(c['Chênh'], c['Dự kiến']): continue
            k = f"V|{C(cus)}|{K(po)}|{c['Khoản']}"
            if k in ok and abs(ok[k] - c['Chênh']) <= 1: continue
            out.append({'key': k, 'Loại': 'Lệch dự kiến', 'Khách': cus, 'PO khách': po, 'NCC': '', 'Khoản': c['Khoản'],
                        'Số tiền': c['Chênh'], 'Ngày': d, 'Cách xử lý': 'Sửa / chấp nhận',
                        'Dự kiến': c['Dự kiến'], 'Thực tế': c['Thực tế']})
    for (cus, po), (amt, d) in nocost.items():
        out.append({'key': f'N|{C(cus)}|{K(po)}', 'Loại': 'PO chưa có bảng chi phí', 'Khách': cus, 'PO khách': po, 'NCC': '', 'Khoản': 'Khách đã trả',
                    'Số tiền': amt, 'Ngày': d, 'Cách xử lý': 'Lưu bảng chi phí'})
    for e in pending or []:   # sổ chi phí 'Chờ đối soát': tiền đã chi nhưng chưa biết có trong giá vốn PO không -> chưa trừ lãi
        out.append({'key': f"P|{e.get('id')}", 'Loại': 'Chi phí chờ đối soát', 'Khách': str(e.get('customer') or ''), 'PO khách': str(e.get('customer_po') or ''),
                    'NCC': '', 'Khoản': f"Sổ chi phí · {e.get('category') or ''}", 'Số tiền': vnd(e.get('amount')), 'Ngày': day(e.get('expense_date')),
                    'Cách xử lý': 'Hạch toán', '_exp': e})
    for i in out:
        i['Số ngày'] = (today - i['Ngày']).days if i['Ngày'] else 0
        i['Quá hạn'] = i['Số ngày'] > STALE_DAYS
    return sorted(out, key=lambda i: (-i['Số ngày'], i['Loại']))


def snapshot_rows(month_, per_po, user):
    """Dòng chốt tháng (1 dòng / item có ghi nhận ≠ 0) cho crm_cost_recognition."""
    out = []
    for (cus, po), items in per_po.items():
        for i in items:
            if i['Ghi nhận DT'] or i['Ghi nhận CP']:
                out.append({'period': month_, 'customer': cus, 'customer_po': po, 'item_key': i['key'], 'item_code': i['Mã hàng'],
                            'revenue': i['Ghi nhận DT'], 'cost': i['Ghi nhận CP'], 'paid_pct': round(i['Đã trả %'] * 100, 2), 'created_by': user})
    return out


def locked_sums(recs, before_month):
    """{(khách, PO): {item key: (Σ DT, Σ CP)}} các tháng đã chốt < before_month (dòng chưa huỷ)."""
    out, months = {}, set()
    for r in recs or []:
        if str(r.get('voided')).lower() in ('true', '1'): continue
        m = str(r.get('period') or '')
        months.add(m)
        if m >= before_month: continue
        g = out.setdefault((C(r.get('customer')), K(r.get('customer_po'))), {})
        a = g.get(r.get('item_key'), (0, 0))
        g[r.get('item_key')] = (a[0] + vnd(r.get('revenue')), a[1] + vnd(r.get('cost')))
    return out, sorted(months)


def full_of(hrows):
    from erp_customs_profit import po_items
    return po_items(hrows)   # 16/11: bỏ bảng full_data lặp giữa các dòng cùng PO


# ======================= GIAO DIỆN (thẻ "💸 Thực chi & ghi nhận tháng" ở tab Chi phí) =======================
REASONS = ['Phí ngân hàng', 'Chênh tỷ giá', 'Làm tròn', 'NCC giảm giá / tăng giá', 'Khác']


def month_view(data, month_, customers=None):
    """Mọi số của 1 tháng (thuần, test được): thực chi, ghi nhận theo item, chờ ghi nhận, kiểm tổng."""
    pick = {C(c) for c in customers} if customers else None
    keep = lambda cus: pick is None or C(cus) in pick
    led = [r for r in data['ledger'] if keep(r['Khách'])]
    cash = [r for r in led if r['Tháng'] == month_]
    locked, months = locked_sums(data.get('recs') or [], month_)
    is_locked = month_ in months
    per_po = {}
    for (cus, po), items in data['items'].items():
        if not keep(cus): continue
        colls = data['colls_by'].get((cus, po), [])
        if is_locked:
            snap = {r['item_key']: r for r in data.get('recs') or [] if str(r.get('period')) == month_ and str(r.get('voided')).lower() not in ('true', '1')
                    and C(r.get('customer')) == C(cus) and K(r.get('customer_po')) == K(po)}
            rec = recognize(items, colls, month_, locked.get((C(cus), K(po))), months)
            for i in rec:
                s_ = snap.get(i['key'])
                i['Ghi nhận DT'], i['Ghi nhận CP'] = (vnd(s_['revenue']), vnd(s_['cost'])) if s_ else (0, 0)
        else:
            rec = recognize(items, colls, month_, locked.get((C(cus), K(po))), [m for m in months if m < month_])
        per_po[(cus, po)] = rec
    period = [(d, lv, cus, a) for d, lv, cus, a in data.get('period_cost') or [] if month(d) == month_ and (lv == FOR_CO and pick is None or lv != FOR_CO and keep(cus))]
    rec_cost = sum(i['Ghi nhận CP'] for v in per_po.values() for i in v) + sum(a for *_, a in period)
    rec_rev = sum(i['Ghi nhận DT'] for v in per_po.values() for i in v)
    wait = sum(i['Chờ ghi nhận'] for v in per_po.values() for i in v)
    src = source_totals(data['sup_pays'], data['decls'], data['expenses'], month_) if pick is None else None
    groups = {}
    for r in cash: groups[r['Gắn']] = groups.get(r['Gắn'], 0) + r['Số tiền']
    return dict(cash=cash, ledger=led, per_po=per_po, rec_cost=rec_cost, rec_rev=rec_rev, wait=wait, src=src, groups=groups,
                total=sum(r['Số tiền'] for r in cash), locked=is_locked, months=months, period=period)


def _df(pd, rows, cols):
    return pd.DataFrame([{c: r.get(c) for c in cols} for r in rows], columns=cols)


def render(st, pd, data, year, customers, ctx):
    """ctx: user, today, can_lock, can_unlock, insert(table, rows), update(table, payload, col, val), refresh(), open_po(po, cus),
    picked(st, pd, df, key, money_cols, hint) = erp_expenses._picked, money(v), money_short(v), focus (dict | None)."""
    money, short = ctx['money'], ctx['money_short']
    today = ctx['today']
    ms = sorted({r['Tháng'] for r in data['ledger'] if r['Tháng']} | {month(d) for d, *_ in data['colls'] if d} | {month(today)}, reverse=True)
    if year: ms = [m for m in ms if m[:4] == str(year)] or [f'{year}-12']
    ms = [m for m in ms if m <= month(today)] or ms
    m_ = st.selectbox('Tháng', ms, key='cm_month', format_func=lambda m: f'Tháng {int(m[5:])}/{m[:4]}', width=220, help='Thực chi = tiền ra thật (trả NCC đã trả, tờ khai, sổ chi phí), tiền ra ngày nào tính tháng đó. '
               'Ghi nhận vào lãi = chi phí của item khách đã trả trong tháng (giao trước trả trước). Phần đã chi mà khách chưa trả = Chờ ghi nhận. '
               'Tháng đã chốt giữ nguyên, không cộng lại.')
    v = month_view(data, m_, customers)
    iss = issues(v['ledger'], {k: x for k, x in data['compares'].items() if not customers or C(k[0]) in {C(c) for c in customers}},
                 {k: x for k, x in data['nocost'].items() if not customers or C(k[0]) in {C(c) for c in customers}},
                 data.get('adjs') or [], today, [e for e in data.get('pending') or [] if not customers or C(e.get('customer')) in {C(c) for c in customers}])
    end = f'{m_}-31'
    due = [i for i in iss if not i['Ngày'] or i['Ngày'].isoformat() <= end]
    issue_pick = st.session_state.get("cm_issue__pick")
    focus = ctx.get("focus") or {}
    if any(i["key"] == issue_pick for i in due) or (
        focus.get("po") and ctx.get("_focus_done") is None
        and any(K(i["PO khách"]) == K(focus["po"]) for i in due)
    ):
        _issues_panel(st, pd, due, data, ctx)
        return
    rows = []
    cash_po, cum_po = {}, {}
    for r in v['ledger']:
        if r['Gắn'] != FOR_PO: continue
        k = (C(r['Khách']), K(r['PO khách']))
        if r['Tháng'] == m_: cash_po[k] = cash_po.get(k, 0) + r['Số tiền']
        if r['Tháng'] <= m_: cum_po[k] = cum_po.get(k, 0) + r['Số tiền']
    keys = {(C(c), K(p)): (c, p) for c, p in v['per_po']} | {k: k for k in cash_po if k not in {(C(c), K(p)) for c, p in v['per_po']}}
    for k, (cus, po) in keys.items():
        its = v['per_po'].get((cus, po), [])
        rev = sum(i['Trị giá bán'] for i in its)
        paid = sum(a for d, a in data['colls_by'].get((cus, po), []) if month(d) <= m_)
        rec = sum(i['Ghi nhận CP'] for i in its)
        if not (cash_po.get(k) or rec or (its and any(0 < i['Đã trả %'] < 1 for i in its))): continue
        est, act = sum(i['Chi phí dự kiến'] for i in its), sum(i['Chi phí'] for i in its)
        rows.append({'PO khách': po, 'Khách': cus, 'Chi phí dự kiến': est, 'Chi phí thực': act, 'Chênh': act - est, 'Thực chi tháng': cash_po.get(k, 0),
                     'Thực chi luỹ kế': cum_po.get(k, 0), 'Khách đã trả': f"{sum(1 for i in its if i['Đã trả %'] >= 1)}/{len(its)} item · {min(paid / rev, 1) * 100:.0f}%" if rev else 'Chưa có bảng chi phí',
                     'Ghi nhận tháng': rec, 'Chờ ghi nhận': sum(i['Chờ ghi nhận'] for i in its)})
    mcols = ['Chi phí dự kiến', 'Chi phí thực', 'Chênh', 'Thực chi tháng', 'Thực chi luỹ kế', 'Ghi nhận tháng', 'Chờ ghi nhận']
    from erp_expenses import record_workspace
    ordered = sorted(rows, key=lambda r: -r["Thực chi tháng"])
    ids = [(r["Khách"], r["PO khách"]) for r in ordered]
    if st.session_state.get("cm_po__pick") not in ids:
        unl = sum(r['Số tiền'] for r in v['cash'] if r['Gắn'] == UNLINKED)
        if due: st.markdown(f'**Bước tiếp:** {len(due)} việc cần xử lý ở mục ④ bên dưới (xử lý xong tự mất) ▸')
        elif v['locked']: st.markdown(f'**Tháng {int(m_[5:])} đã chốt** 🔒 · số ghi nhận giữ nguyên.')
        else: st.markdown('**Bước tiếp:** không còn dòng lệch · bấm 🔒 Chốt ghi nhận tháng ở cuối ▸')
        k1, k2, k3, k4 = st.columns(4)
        k1.metric('① Thực chi tháng', money(v['total']), f"{short(v['total'])} · {len(v['cash'])} khoản", delta_color='off', delta_arrow='off')
        k2.metric('② Chi phí ghi nhận vào lãi', money(v['rec_cost']), f"DT ghi nhận {short(v['rec_rev'])}", delta_color='off', delta_arrow='off')
        k3.metric('③ Chờ ghi nhận', money(v['wait']), 'đã/ sẽ chi, khách chưa trả', delta_color='off', delta_arrow='off')
        k4.metric('④ Chưa gắn đơn', money(unl), f"{sum(1 for r in v['cash'] if r['Gắn'] == UNLINKED)} khoản", delta_color='off', delta_arrow='off')
        g = v['groups']
        parts = ' + '.join(f'{k} {money(g.get(k, 0))}' for k in (FOR_PO, FOR_CUS, FOR_CO, UNLINKED) if g.get(k))
        if v['src'] is not None:
            src_sum, diff = sum(v['src'].values()), sum(v['src'].values()) - v['total']
            line = ' + '.join(f'{k} {money(x)}' for k, x in v['src'].items() if x)
            (st.success if diff == 0 else st.error)(f"{'✓' if diff == 0 else '✗'} Kiểm tổng: {line or '0'} = **{money(src_sum)}** · chia theo đơn: {parts or '0'} · lệch {money(diff)} đ")
        elif parts: st.caption(f'Theo đơn: {parts}')
        by = {}
        for r in v['cash']:
            b = by.setdefault((r['Nguồn'], r['Khoản']), {'Nguồn': r['Nguồn'], 'Khoản': r['Khoản'], 'Số khoản': 0, 'Thực chi': 0}); b['Số khoản'] += 1; b['Thực chi'] += r['Số tiền']
        with st.expander(f'① Thực chi theo khoản · {len(by)} nhóm', expanded=False):   # 22/11 Single-Task: bảng phụ thu gọn, giữ ② là bảng chính
            if by: st.dataframe(pd.DataFrame(sorted(by.values(), key=lambda b: -b['Thực chi'])), hide_index=True, width='stretch', column_config=ctx['money_cfg'](['Thực chi']))
            else: st.caption('Bắt đầu bằng: ghi trả NCC (Hóa đơn › Trả NCC), tờ khai, hoặc thẻ Nhập chi phí.')
        st.markdown('**② Theo PO khách · dự kiến ↔ thực tế ↔ ghi nhận**')
    if ordered:
        df = pd.DataFrame(ordered)
        cur, right = record_workspace(
            st, df, ids, "cm_po", back="Danh sách PO",
            preview=("PO khách", "Khách", "Chi phí dự kiến", "Chi phí thực", "Chênh", "Thực chi tháng",
                     "Thực chi luỹ kế", "Khách đã trả", "Ghi nhận tháng", "Chờ ghi nhận"), cfg=ctx["money_cfg"](mcols),
        )
        if cur is not None:
            with right:
                r = df.iloc[cur]
                its = v['per_po'].get((r['Khách'], r['PO khách']), [])
                if its:
                    idf = pd.DataFrame([{'Mã hàng': i['Mã hàng'], 'Tên hàng': i['Tên hàng'], 'Trị giá bán': i['Trị giá bán'], 'Chi phí dự kiến': i['Chi phí dự kiến'],
                                         'Chi phí thực': i['Chi phí'], 'Khách trả': i['Tình trạng'], 'Ghi nhận tháng': i['Ghi nhận CP'], 'Chờ ghi nhận': i['Chờ ghi nhận'],
                                         'Ngày giao': i['Ngày giao'].strftime('%d/%m/%Y') if i['Ngày giao'] else ''} for i in its])
                    st.dataframe(idf, hide_index=True, width='stretch', column_config=ctx['money_cfg'](['Trị giá bán', 'Chi phí dự kiến', 'Chi phí thực', 'Ghi nhận tháng', 'Chờ ghi nhận']))
                cmp_ = data['compares'].get((r['Khách'], r['PO khách']))
                if cmp_:
                    st.dataframe(pd.DataFrame([{k_: c[k_] for k_ in ('Khoản', 'Dự kiến', 'Thực tế', 'Chênh')} for c in cmp_[0]]), hide_index=True, width='stretch',
                                 column_config=ctx['money_cfg'](['Dự kiến', 'Thực tế', 'Chênh']))
                pl = [x for x in v['cash'] if C(x['Khách']) == C(r['Khách']) and K(x['PO khách']) == K(r['PO khách'])]
                if pl: st.dataframe(_df(pd, [dict(x, Ngày=x['Ngày'].strftime('%d/%m/%Y') if x['Ngày'] else '') for x in pl],
                                        ['Ngày', 'Nguồn', 'Khoản', 'NCC', 'PO NCC', 'Số tiền', 'Ghi chú']), hide_index=True, width='stretch', column_config=ctx['money_cfg'](['Số tiền']))
            return
    else: st.caption('Tháng này chưa có PO nào phát sinh tiền chi hoặc khách trả.')
    nb = {}
    for r in v['ledger']:
        if r['Nguồn'] != NCC or r['Tháng'] > m_: continue
        b = nb.setdefault(C(r['NCC']), {'NCC': r['NCC'] or '(chưa ghi NCC)', 'PO NCC': set(), 'Đã trả tháng': 0, 'Đã trả luỹ kế': 0})
        b['PO NCC'].add(K(r['PO NCC'])); b['Đã trả luỹ kế'] += r['Số tiền']
        if r['Tháng'] == m_: b['Đã trả tháng'] += r['Số tiền']
    nrows = [dict(b, **{'PO NCC': len(b['PO NCC'])}) for b in nb.values() if b['Đã trả tháng']]
    with st.expander(f'③ Theo NCC · {len(nrows)} NCC', expanded=False):   # 22/11 Single-Task
      if nrows: st.dataframe(pd.DataFrame(sorted(nrows, key=lambda b: -b['Đã trả tháng'])), hide_index=True, width='stretch', column_config=ctx['money_cfg'](['Đã trả tháng', 'Đã trả luỹ kế']))
      else: st.caption('Tháng này chưa trả NCC.')
    _issues_panel(st, pd, due, data, ctx)
    _lock_panel(st, m_, v, due, data, ctx)


def _issues_panel(st, pd, due, data, ctx):
    focus = ctx.get('focus') or {}
    with st.expander(f"④ Việc cần xử lý ({len(due)})" + (f" · {sum(1 for i in due if i['Quá hạn'])} quá {STALE_DAYS} ngày" if any(i['Quá hạn'] for i in due) else ''),
                     expanded=bool(focus) or bool(st.session_state.get('cm_issue__pick'))):
        if not due: st.caption('✅ Không còn tiền chi chưa gắn đơn hay PO lệch dự kiến.'); return
        df = pd.DataFrame([{'Việc': i['key'], 'Loại': i['Loại'], 'Khách': i['Khách'], 'PO khách': i['PO khách'], 'NCC': i['NCC'], 'Khoản': i['Khoản'],
                            'Số tiền': i['Số tiền'], 'Ngày': i['Ngày'].strftime('%d/%m/%Y') if i['Ngày'] else '', 'Số ngày': i['Số ngày'], 'Cách xử lý': i['Cách xử lý']} for i in due])
        if focus.get('po') and ctx.get('_focus_done') is None:
            hit = [i for i in due if K(i['PO khách']) == K(focus['po'])]
            if hit and not st.session_state.get('cm_issue__pick'): st.session_state['cm_issue__pick'] = hit[0]['key']
        from erp_expenses import record_workspace
        cur, right = record_workspace(
            st, df, [item["key"] for item in due], "cm_issue", back="Danh sách việc",
            preview=("Loại", "Khách", "PO khách", "NCC", "Khoản", "Số tiền", "Ngày", "Số ngày", "Cách xử lý"),
            cfg={"Việc": None, **ctx["money_cfg"](["Số tiền"])},
            on_back=lambda: ctx.update({"_focus_done": True}),
        )
        if cur is None:
            return
        with right:
            i = due[cur]
            if i['Loại'] == 'Tiền chi chưa gắn đơn': _fix_unlinked(st, i, ctx)
            elif i['Loại'] == 'Lệch dự kiến': _fix_variance(st, i, ctx)
            elif i['Loại'] == 'Chi phí chờ đối soát': _fix_pending(st, i, ctx)
            else:
                st.caption('PO này khách đã trả nhưng chưa có bảng chi phí nên chưa ghi nhận được chi phí.')
                if st.button('✏️ Mở Sửa PO để lưu bảng chi phí', key='cm_open_nocost', type='primary'): ctx['open_po'](i['PO khách'], i['Khách'])


def _fix_unlinked(st, i, ctx):
    r = i['_row']
    pos = ctx['po_options']()
    if r['_table'] == 'crm_supplier_payments':
        st.caption(f"Trả NCC {r['NCC']} · PO NCC {r['PO NCC'] or '(trống)'} · {ctx['money'](r['Số tiền'])} đ chưa thuộc PO khách nào.")
        pick = st.selectbox('Gắn vào PO khách', pos, index=None, key='cm_fix_po', placeholder='Gõ số PO hoặc tên khách…', format_func=lambda x: f'{x[1]} · {x[0]}')
        if st.button('🔗 Gắn', key='cm_fix_go', type='primary', disabled=pick is None):
            ctx['update']('crm_supplier_payments', {'customer': pick[0], 'customer_po': pick[1]}, 'id', r['_id'])
            ctx['done'](f'Đã gắn {ctx["money"](r["Số tiền"])} đ vào PO {pick[1]}')
    elif r['_table'] == 'crm_customs_decl':
        st.caption(f"{r['Ghi chú']} · {r['Khoản']} {ctx['money'](r['Số tiền'])} đ chưa gắn PO NCC.")
        sp = ctx['spo_options']()
        pick = st.multiselect('Gắn tờ khai vào PO NCC', sp, key='cm_fix_spo', placeholder='Chọn PO NCC của tờ khai…')
        if st.button('🔗 Gắn', key='cm_fix_go', type='primary', disabled=not pick):
            ctx['update']('crm_customs_decl', {'supplier_pos': ', '.join(pick)}, 'id', r['_id'])
            ctx['done'](f"Đã gắn {r['Ghi chú']} vào {', '.join(pick)}")
    else:
        st.caption(f"Sổ chi phí ghi PO {r['PO khách']} của {r['Khách']} nhưng PO này không có. Tạo PO khách đó, hoặc nhập lại khoản chi đúng PO.")
        if st.button('✏️ Mở hồ sơ PO', key='cm_fix_open'): ctx['open_po'](r['PO khách'], r['Khách'])


def _fix_variance(st, i, ctx):
    st.caption(f"PO {i['PO khách']} · {i['Khoản']}: dự kiến {ctx['money'](i['Dự kiến'])} · thực tế {ctx['money'](i['Thực tế'])} · chênh {ctx['money'](i['Số tiền'])} đ. "
               'Lãi ghi nhận đã dùng số THỰC TẾ; chọn 1 cách để đóng việc.')
    a, b = st.columns(2)
    if a.button('✏️ Sửa dự kiến theo thực tế (mở Sửa PO)', key='cm_var_edit', width='stretch'): ctx['open_po'](i['PO khách'], i['Khách'])
    with b:
        reason = st.selectbox('Lý do chênh', REASONS, key='cm_var_reason')
        note = st.text_input('Ghi chú', key='cm_var_note', placeholder='vd UNC 0812 phí 22.000') if reason == 'Khác' else ''
        if st.button('✔ Chấp nhận chênh lệch', key='cm_var_ok', type='primary', width='stretch', disabled=reason == 'Khác' and not note.strip()):
            ok = ctx['insert'](ADJ_TABLE, [{'issue_key': i['key'], 'customer': i['Khách'], 'customer_po': i['PO khách'], 'item': i['Khoản'],
                                            'amount': i['Số tiền'], 'reason': f'{reason}: {note}'.strip(': '), 'created_by': ctx['user']}])
            if ok: ctx['done'](f"Đã ghi chênh lệch {ctx['money'](i['Số tiền'])} đ PO {i['PO khách']} ({reason})")


def _fix_pending(st, i, ctx):
    e = i['_exp']
    st.caption(f"Khoản chi {ctx['money'](i['Số tiền'])} đ ({e.get('detail', '')}) đang 'Chờ đối soát' nên chưa trừ lãi. Chọn hạch toán:")
    scope = st.radio('Hạch toán', ['Chi bổ sung', 'Đã trong giá vốn PO'], key='cm_pend_scope', horizontal=True,
                     captions=['trừ thêm vào lãi', 'đã nằm trong bảng chi phí PO, không trừ lần 2'])
    if st.button('💾 Lưu hạch toán', key='cm_pend_go', type='primary'):
        err = ctx['reconcile'](e, scope)
        if err: st.error(err)
        else: ctx['done'](f'Đã hạch toán {scope}')


def _lock_panel(st, m_, v, due, data, ctx):
    recs = data.get('recs')
    label = f'Tháng {int(m_[5:])}/{m_[:4]}'
    if recs is None:
        st.caption('🔒 Chốt tháng chưa bật: cần chạy 1 lần file sql/20261115_doi_soat_thuc_chi.sql.')
        return
    prev_open = [m for m in sorted({x['Tháng'] for x in data['ledger'] if x['Tháng']}) if m < m_ and m not in v['months'] and v['months'] and m > max(v['months'])]
    if v['locked']:
        n = sum(1 for r in recs if str(r.get('period')) == m_ and str(r.get('voided')).lower() not in ('true', '1'))
        st.caption(f'🔒 {label} đã chốt: {n} dòng item có dấu "Đã ghi nhận {label}" – tháng sau không cộng lại.')
        if ctx['can_unlock'] and m_ == max(v['months']):
            with st.popover('🔓 Mở khoá tháng'):
                why = st.text_input('Lý do mở khoá *', key='cm_unlock_why')
                if st.button('Mở khoá', key='cm_unlock_go', disabled=not why.strip()):
                    ctx['unlock'](m_, why.strip()); ctx['done'](f'Đã mở khoá {label}')
        return
    block = f'còn {len(due)} việc ở mục ④' if due else f'chốt tháng trước trước: {prev_open[0]}' if prev_open else ''
    ihint(st, f'Chốt {label}: lưu dấu "Đã ghi nhận" cho từng item, sau này không cộng lại.')
    if block: st.caption(f'Chưa chốt được: {block}.')
    if st.button(f'🔒 Chốt ghi nhận {label}', key='cm_lock', type='primary', disabled=bool(block) or not ctx['can_lock']):
        rows = snapshot_rows(m_, v['per_po'], ctx['user'])
        if ctx['insert'](REC_TABLE, rows or [{'period': m_, 'customer': '', 'customer_po': '', 'item_key': '(tháng trống)', 'item_code': '',
                                               'revenue': 0, 'cost': 0, 'paid_pct': 0, 'created_by': ctx['user']}]):
            ctx['done'](f'Đã chốt {label}: {len(rows)} dòng item')
