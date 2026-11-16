"""16/11 anh Alex: giá nhập khai = giá bán − (5% profit + thuế NK%) (% profit sửa được). Ví dụ: bán 100tr, mua 80tr, thuế NK PO 8tr (10%):
khai = 100 × (1 − 5% − 10%) = 85tr, thuế theo khai 8,5tr; lãi HQ = lý thuyết + (80+8) − (85+8,5) = lý thuyết − 5,5tr. Hải quan = Chi phí = Dashboard."""
import json, unittest
from decimal import Decimal as D
import erp_customs_profit as H
from erp_expenses import cost_report

def it(code, sale, buy, tax, qty=1):
    return {'Item code': code, 'Item name': code, "Q'ty": qty, 'Total price(VND)': sale, 'Total buying price(VND)': buy, 'GAP': 0, 'End user(%)': 0,
            'Buyer(%)': 0, 'Management fee(%)': 0, 'Import tax(%)': tax, 'VAT': 0, 'Transportation': 0, 'Payback(%)': 0, 'Profit(VND)': sale - buy - tax}

def hist(items=None):
    items = items or [it('A1', 100_000_000, 80_000_000, 8_000_000, 2)]
    return [{'customer': 'ACME', 'quote_no': 'KH-9', 'date': '2026-11-01', 'profit_vnd': sum(i['Profit(VND)'] for i in items),
             'total_price_vnd': sum(i['Total price(VND)'] for i in items), 'config_data': json.dumps({'full_data': items})}]

class CustomsProfit(unittest.TestCase):
    def test_example_numbers(self):
        dv, dt = H.declared(it('A1', 100_000_000, 80_000_000, 8_000_000))
        self.assertEqual((round(dv), round(dt)), (85_000_000, 8_500_000))
        self.assertEqual(H.gap(it('A1', 100_000_000, 80_000_000, 8_000_000)), -5_500_000)

    def test_excel_example_333000_3pct(self):
        dv, _ = H.declared(it('A1', 333_000, 100_000, 3_000))     # thuế NK 3%
        self.assertEqual(round(dv), 306_360)                        # 333.000 × (95% − 3%)

    def test_rate_adjustable_and_all_tabs_same(self):
        rates = {('acme', 'kh-9'): D('0.9')}
        r = cost_report(hist(), [], hq_rates=rates)
        dash = sum(D(str(h['profit_vnd'])) for h in H.with_hq(hist(), rates=rates))
        _, t = H.po_view(hist(), 'acme', 'kh-9', rate=D('0.9'))
        self.assertEqual((r['net_theory'], r['net']), (12_000_000, 12_000_000))   # 10% profit: khai 80tr = giá mua
        self.assertEqual(dash, r['net']); self.assertEqual(t['Lãi theo HQ'], float(r['net']))
        self.assertAlmostEqual(float(r['total']['Tiền mua NCC'] + r['total']['Thuế NK']), 88_000_000, delta=1)

    def test_saved_rate_from_formula(self):
        self.assertEqual(H.saved_rates([{'customer': 'ACME', 'customer_po': 'KH-9', 'formula': '=SALE*(1-8%-T)'},
                                        {'customer': 'X', 'customer_po': 'Y', 'formula': '=BUY*95%'}]), {('acme', 'kh-9'): D('0.92')})

    def test_no_cost_table_untouched(self):
        h = [{'profit_vnd': None, 'config_data': float('nan')}, {'profit_vnd': float('nan'), 'config_data': hist()[0]['config_data']}]
        out = H.with_hq(h)
        self.assertIsNone(out[0]['profit_vnd']); self.assertNotEqual(out[1]['profit_vnd'], out[1]['profit_vnd'])
