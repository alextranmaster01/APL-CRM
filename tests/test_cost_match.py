"""Đối soát thực chi ↔ dự kiến (15/11): không trùng, không lệch 1 đồng."""
from datetime import date
import erp_cost_match as M

FULL = [{'Item code': f'A{i}', 'Item name': f'Item {i}', "Q'ty": 1, 'Total price(VND)': 100_000_000, 'Profit(VND)': 20_000_000} for i in range(10)]
FOLLOW = [{'item_code': f'A{i}', 'status': 'delivered', 'delivered_date': f'2026-10-{10 + i:02d}'} for i in range(10)]

def test_split_exact():
    for total in (1, 7, 1_000_001, -5, 333):
        assert sum(M.split_int(total, [1, 1, 1])) == total
        assert sum(M.split_int(total, [0, 0])) == total

def test_10_item_8_paid_then_rest_no_double():
    items = M.po_items(FULL, FOLLOW, actual_cost=808_000_000)          # thực tế chi nhiều hơn dự kiến 8 triệu
    assert sum(i['Chi phí'] for i in items) == 808_000_000
    colls = [(date(2026, 11, 5), 800_000_000)]                         # T11 khách trả 8 item
    t11 = M.recognize(items, colls, '2026-11')
    assert sum(1 for i in t11 if i['Tình trạng'] == 'Đã trả đủ') == 8
    assert sum(i['Ghi nhận CP'] for i in t11) == 646_400_000
    assert sum(i['Chờ ghi nhận'] for i in t11) == 161_600_000
    colls.append((date(2026, 12, 3), 200_000_000))
    t12 = M.recognize(items, colls, '2026-12')
    assert sum(i['Ghi nhận CP'] for i in t11) + sum(i['Ghi nhận CP'] for i in t12) == 808_000_000
    t11b = M.recognize(items, colls, '2026-11')                         # xem lại T11 sau khi có tiền T12: không đổi
    assert [i['Ghi nhận CP'] for i in t11b] == [i['Ghi nhận CP'] for i in t11]
    assert sum(i['Ghi nhận CP'] for i in M.recognize(items, colls + [(date(2027, 1, 1), 50_000_000)], '2027-01')) == 0   # thu vượt: không cộng thêm

def test_locked_month_then_cost_change_goes_to_next_month():
    items = M.po_items(FULL, FOLLOW, actual_cost=800_000_000)
    colls = [(date(2026, 11, 5), 800_000_000)]
    t11 = M.recognize(items, colls, '2026-11')
    snap = M.snapshot_rows('2026-11', {('KH', 'PO1'): t11}, 'u')
    locked, months = M.locked_sums([dict(r, voided=False) for r in snap], '2026-12')
    items2 = M.po_items(FULL, FOLLOW, actual_cost=810_000_000)          # sau khi chốt T11, số thực tăng 10 triệu
    colls.append((date(2026, 12, 3), 200_000_000))
    t12 = M.recognize(items2, colls, '2026-12', locked[('kh', 'PO1')], months)
    assert sum(r['cost'] for r in snap) + sum(i['Ghi nhận CP'] for i in t12) == 810_000_000

def test_ledger_ties_to_source_totals():
    lines = [{'ref': 'N1|a', 'spo': 'N1', 'customer': 'KH', 'customer_po': 'PO1', 'supplier': 'SMC', 'value': 300},
             {'ref': 'N1|b', 'spo': 'N1', 'customer': 'KH2', 'customer_po': 'PO2', 'supplier': 'SMC', 'value': 700}]
    sp = [{'id': 1, 'supplier_po': 'N1', 'status': 'Đã trả', 'paid_date': '05/11/2026', 'amount_vnd_paid': 1_000_001},
          {'id': 2, 'supplier_po': 'XX', 'status': 'Đã trả', 'paid_date': '06/11/2026', 'amount_vnd_paid': 22_500_000, 'supplier': 'Autonics'},
          {'id': 3, 'supplier_po': 'N1', 'status': 'Chờ trả', 'paid_date': '', 'amount_vnd_paid': 5}]
    dc = [{'id': 9, 'kind': 'IMP', 'decl_no': 'TK1', 'reg_date': '2026-11-07', 'supplier_pos': 'N1', 'import_tax': 1001, 'vat': 333, 'freight_vnd': 0},
          {'id': 10, 'kind': 'IMP', 'decl_no': 'TK2', 'reg_date': '2026-11-08', 'supplier_pos': '', 'import_tax': 500, 'vat': 0, 'freight_vnd': 0}]
    ex = [{'id': 5, 'expense_date': '2026-11-09', 'customer': 'KH', 'customer_po': 'PO1', 'category': 'Vận chuyển', 'amount': 777, 'scope': 'Chi bổ sung'},
          {'id': 6, 'expense_date': '2026-11-09', 'customer': 'Toàn công ty', 'customer_po': '', 'category': 'Khác', 'amount': 100, 'scope': 'Chi bổ sung'},
          {'id': 7, 'expense_date': '2026-11-09', 'customer': 'KH', 'customer_po': 'POX', 'category': 'Khác', 'amount': 50, 'scope': 'Chi bổ sung'}]
    led = M.cash_ledger(lines, sp, dc, [], ex, {('kh', 'PO1'), ('kh2', 'PO2')})
    src = M.source_totals(sp, dc, ex, '2026-11')
    assert sum(r['Số tiền'] for r in led) == sum(src.values())
    unl = [r for r in led if r['Gắn'] == M.UNLINKED]
    assert {r['_id'] for r in unl} == {2, 10, 7}
    po1 = sum(r['Số tiền'] for r in led if r['PO khách'] == 'PO1' and r['Nguồn'] == M.NCC)
    assert po1 == 300_000 and sum(r['Số tiền'] for r in led if r['Nguồn'] == M.NCC) == 23_500_001
    iss = M.issues(led, {}, {}, today=date(2026, 11, 20))
    assert len(iss) == 3 and all(i['Quá hạn'] for i in iss if i['Ngày'] <= date(2026, 11, 12))

def test_variance_and_accept():
    full = [{'Total buying price(VND)': 1_000_000, 'Import tax(%)': 0, 'Transportation': 0, 'VAT': 0}]
    landed = [{'_paid_all': True, '_decl': False, 'Giá mua': 1_050_000, 'Thuế NK': 0, 'Cước': 0}]
    cmp_ = {('KH', 'PO1'): (M.compare_po(full, landed), date(2026, 11, 5))}
    iss = M.issues([], cmp_, {}, today=date(2026, 11, 6))
    assert len(iss) == 1 and iss[0]['Số tiền'] == 50_000
    adj = [{'issue_key': iss[0]['key'], 'amount': 50_000, 'voided': False}]
    assert M.issues([], cmp_, {}, adj, today=date(2026, 11, 6)) == []
    landed[0]['Giá mua'] = 1_060_000                                   # số lệch đổi -> việc hiện lại
    assert len(M.issues([], {('KH', 'PO1'): (M.compare_po(full, landed), date(2026, 11, 5))}, {}, adj)) == 1
    landed[0]['_paid_all'] = False                                     # NCC chưa trả đủ: chưa coi là lệch
    assert M.issues([], {('KH', 'PO1'): (M.compare_po(full, landed), date(2026, 11, 5))}, {}) == []

def test_collections_receipts_and_full():
    pays = [{'id': 1, 'partner': 'KH', 'po_no': 'PO1', 'amount': 1000, 'payment_status': 'Đã nhận thanh toán', 'payment_date': '05/11/2026'},
            {'id': 2, 'partner': 'KH', 'po_no': 'PO2', 'amount': 1000, 'payment_status': 'Đã nhận thanh toán', 'payment_date': '20/11/2026'}]
    recs = [{'payment_id': 2, 'receipt_date': '2026-10-01', 'amount_vnd': 400}, {'payment_id': 2, 'receipt_date': '2026-11-20', 'amount_vnd': 600},
            {'payment_id': 2, 'receipt_date': '2026-11-21', 'amount_vnd': 999, 'deleted': True}, {'payment_id': None, 'amount_vnd': 50, 'receipt_date': '2026-11-01'}]
    c = M.collections(pays, recs)
    assert sum(a for *_, a in c) == 2000 and len(c) == 3
