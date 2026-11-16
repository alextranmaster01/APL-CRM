"""Chi phí rev2: chi phí chuẩn từ PO + chi phát sinh → tổng chi phí phải trả → Net Profit, không trừ trùng."""
import json, random, unittest
from decimal import Decimal as D
from erp_customs_profit import with_hq
from erp_expenses import cost_report, normalize, ADDITIONAL, PENDING, INCLUDED, ACTUAL_SHIP

def item(total, buy, gap, end, buyer, mgmt, tax=0, vat=0, ship=0, pay=0):
    profit = total - (buy + gap + end + buyer + tax + vat + ship + mgmt) + pay
    return {'Total price(VND)': total, 'Total buying price(VND)': buy, 'GAP': gap, 'End user(%)': end, 'Buyer(%)': buyer,
            'Management fee(%)': mgmt, 'Import tax(%)': tax, 'VAT': vat, 'Transportation': ship, 'Payback(%)': pay, 'Profit(VND)': profit}

def po(customer, no, items, day='2026-11-01', as_string=True):
    cfg = json.dumps({'full_data': items})
    rows = [{'customer': customer, 'quote_no': no, 'date': day, 'profit_vnd': it['Profit(VND)'], 'total_price_vnd': it['Total price(VND)'],
             'config_data': (json.dumps(cfg) if as_string else cfg) if i == 0 else '{}'} for i, it in enumerate(items)]
    return rows

def exp(customer, amount, scope=ADDITIONAL, category='Khác', po_no='', day='2026-11-05'):
    return normalize([{'Ngày chi': day, 'Tên khách hàng': customer, 'Nhóm khoản chi': '', 'Phân loại': category, 'Chi tiết': 'x',
                       'Số lượng': 1, 'Số tiền': amount, 'Hạch toán': scope, 'Tham chiếu PO/bill': 'B1', 'PO khách': po_no}])[0]

class CostReport(unittest.TestCase):
    def setUp(self):
        self.hist = po('ACME', 'PO1', [item(1000, 500, 50, 30, 20, 10, ship=40), item(500, 200, 0, 10, 5, 5, pay=10)]) \
                  + po('BETA', 'PO2', [item(2000, 1200, 100, 0, 0, 20)], day='2025-03-01')

    def test_standard_parts_from_each_po(self):
        r = cost_report(self.hist, [])
        t = r['total']
        # 16/11 anh Alex: sổ sách = giá bán − giá khai − thuế NK theo khai; End user/Buyer/GAP/quản lý/VAT/cước/payback KHÔNG là chi phí sổ sách
        self.assertEqual((t['Tiền mua NCC'], t['GAP'], t['End user'], t['Buyer'], t['Quản lý'], t['Vận chuyển tạm tính'], t['Hoàn lại (payback)']), (3325, 0, 0, 0, 0, 0, 0))
        self.assertEqual(r['net'], 3500 - 3325)                       # = 5% giá bán (thuế 0)
        self.assertEqual(r['net_theory'], 350 + 290 + 680)            # lãi theo báo giá (profit thật) giữ nguyên
        self.assertTrue(r['complete'])
        self.assertEqual(r['net'], t['Lãi PO'])                       # không có chi phát sinh: Net = Σ lãi PO
        self.assertEqual(r['cost'] + r['net'], t['Doanh thu'])

    def test_additional_expense_reduces_net_once(self):
        base = cost_report(self.hist, [])['net']
        r = cost_report(self.hist, [exp('ACME', 70), exp('ACME', 999, INCLUDED), exp('ACME', 5, PENDING)])
        self.assertEqual(r['net'], base - 70)                         # Đã trong giá vốn PO, Chờ đối soát: không trừ
        self.assertTrue(r['complete']); self.assertFalse(r['final'])  # còn chờ đối soát → chưa chốt

    def test_actual_shipping_replaces_estimate(self):
        r = cost_report(self.hist, [exp('ACME', 55, ACTUAL_SHIP, 'Vận chuyển', 'PO1')])
        self.assertEqual(r['net'], cost_report(self.hist, [])['net'] - 15)   # 55 thực thay 40 tạm tính
        self.assertEqual(r['cost'] + r['net'], r['total']['Doanh thu'])

    def test_customer_and_year_filter(self):
        r = cost_report(self.hist, [exp('ACME', 70), exp('BETA', 30, day='2025-04-01')], customers=['acme'])
        self.assertEqual(r['total']['Doanh thu'], 1500); self.assertEqual(r['scopes'][ADDITIONAL], 70)
        r = cost_report(self.hist, [exp('ACME', 70), exp('BETA', 30, day='2025-04-01')], year='2025')
        self.assertEqual(r['total']['Doanh thu'], 2000); self.assertEqual(r['scopes'][ADDITIONAL], 30)

    def test_missing_data_is_not_zero(self):
        bad = dict(item(800, 300, 0, 0, 0, 0)); bad.pop('GAP')
        hist = self.hist + po('GAMMA', 'PO3', [bad]) + [{'customer': 'DELTA', 'quote_no': 'PO4', 'date': '2026-11-02', 'profit_vnd': 5, 'total_price_vnd': 10, 'config_data': '{}'}]
        r = cost_report(hist, [])
        self.assertFalse(r['complete'])
        self.assertEqual({m['PO khách']: m['Tình trạng'] for m in r['missing']}, {'PO3': 'Thiếu GAP', 'PO4': 'Chưa có bảng chi phí PO'})
        self.assertEqual(r['total']['Doanh thu'], 3500)               # PO thiếu không cộng vào tổng

    def test_saved_profit_mismatch_flagged(self):
        hist = po('ACME', 'PO9', [item(1000, 500, 0, 0, 0, 0)]); hist[0]['profit_vnd'] = 1
        self.assertEqual(cost_report(hist, [])['missing'][0]['Tình trạng'], 'Lãi đã lưu lệch bảng chi phí')

    def test_dict_config_and_unlinked_actual_ship(self):
        hist = po('ACME', 'PO1', [item(1000, 500, 0, 0, 0, 0, ship=40)], as_string=False)
        self.assertTrue(cost_report(hist, [])['complete'])
        r = cost_report(hist, [exp('ACME', 50, ACTUAL_SHIP, 'Vận chuyển', 'NOPO')])
        self.assertFalse(r['complete']); self.assertTrue(r['ship_error'])

    def test_random_identity_matches_dashboard_formula_1000(self):
        rnd = random.Random(13)
        for _ in range(1000):
            hist, exps = [], []
            for p in range(rnd.randint(1, 4)):
                hist += po(f'C{p % 2}', f'P{p}', [item(*(rnd.randint(0, 10**6) for _ in range(6)), ship=rnd.randint(0, 9999), pay=rnd.randint(0, 99)) for _ in range(rnd.randint(1, 3))])
            for _ in range(rnd.randint(0, 3)): exps.append(exp(f'C{rnd.randint(0, 1)}', rnd.randint(0, 10**5), rnd.choice([ADDITIONAL, PENDING, INCLUDED])))
            r = cost_report(hist, exps)
            dash = sum(D(str(h['profit_vnd'])) for h in with_hq(hist)) - sum(D(e['amount']) for e in exps if e['scope'] == ADDITIONAL)
            if r['total']['Doanh thu'] > 0 and r['complete']:
                self.assertEqual(r['net'], dash); self.assertEqual(r['net_theory'], dash - sum(D(str(h['profit_vnd'])) for h in with_hq(hist)) + sum(D(str(h['profit_vnd'])) for h in hist))
                self.assertEqual(r['cost'] + r['net'], r['total']['Doanh thu'])

if __name__ == '__main__': unittest.main()
