"""17/11 anh Alex: D = P(1−M)/(1+T), Duty = D·T, VAT = (D+Duty)·V, VAT_Cost = VAT(1−R), Profit = P − (C + Duty + VAT_Cost + K + E).
Ví dụ: bán 100tr, mua 80tr, thuế NK PO 8tr (10%), M 5%: D = 95/1,1 = 86,36tr, thuế 8,64tr; Net = lý thuyết + 8 − 8,64. Hải quan = Chi phí = Dashboard."""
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
        self.assertEqual((round(dv), round(dt)), (86_363_636, 8_636_364))
        self.assertEqual(round(H.gap(it('A1', 100_000_000, 80_000_000, 8_000_000))), -636_364)

    def test_vi_du_anh_alex_vat_8_va_10(self):
        """Ví dụ anh Alex 17/11: mua 10.000, bán 20.000, thuế NK 10%, M 5%, K 10%, R 0, E 0."""
        for V, vat, total, profit, margin in ((D('0.08'), '1520.00', '15247.27', '4752.73', '23.76'), (D('0.10'), '1900.00', '15627.27', '4372.73', '21.86')):
            r = H.net_profit(20_000, 10_000, D('0.10'), D('0.05'), D('0.10'), V, 0, 0)
            q = lambda x: str(x.quantize(D('0.01')))
            self.assertEqual((q(r['D']), q(r['Duty']), q(r['Customer_Cost'])), ('17272.73', '1727.27', '2000.00'))
            self.assertEqual((q(r['VAT']), q(r['Total_Cost']), q(r['Profit']), q(r['Profit_Margin'])), (vat, total, profit, margin))
            self.assertEqual(r['D'] + r['Duty'], D(19_000))   # D + Duty = P(1−M)
        self.assertEqual(H.net_profit(20_000, 10_000, D('0.10'), V=D('0.08'), R=1)['VAT_Cost'], 0)   # khấu trừ hết: VAT không vào chi phí

    def test_vi_du_qua_bang_chi_phi_po(self):
        """Cùng ví dụ, đi qua dòng full_data (End user 2.000 = K) -> Net Profit mọi tab = 4.752,73."""
        i = dict(it('A1', 20_000, 10_000, 1_000), **{'End user(%)': 2_000, 'Thuế NK %': 10, 'VAT %': 8, 'VAT': 800})
        i['Profit(VND)'] = 20_000 - 10_000 - 1_000 - 800 - 2_000
        self.assertEqual(round(H.item_net(i)[0], 2), D('4752.73'))
        self.assertEqual(round(H.hq_item(i)['Profit(VND)'], 2), D('4752.73'))

    def test_rate_adjustable_and_all_tabs_same(self):
        rates = {('acme', 'kh-9'): D('0.9')}
        r = cost_report(hist(), [], hq_rates=rates)
        dash = sum(D(str(h['profit_vnd'])) for h in H.with_hq(hist(), rates=rates))
        _, t = H.po_view(hist(), 'acme', 'kh-9', rate=D('0.9'))
        duty = D(100_000_000) * D('0.9') / D('1.1') * D('0.1')
        self.assertEqual(r['net_theory'], 12_000_000); self.assertAlmostEqual(float(r['net']), float(12_000_000 + 8_000_000 - duty), delta=1)
        self.assertAlmostEqual(float(dash), float(r['net']), delta=1); self.assertAlmostEqual(t['Lãi theo HQ'], float(r['net']), delta=1)
        self.assertAlmostEqual(float(r['total']['Tiền mua NCC'] + r['total']['Thuế NK']), float(80_000_000 + duty), delta=1)

    def test_saved_rate_from_formula(self):
        self.assertEqual(H.saved_rates([{'customer': 'A', 'customer_po': 'B', 'item_code': 'X', 'formula': '=SALE*(1-5%)/(1+3%)'}]),
                         {('a', 'b'): D('0.95'), ('a', 'b', 'x'): D('0.03')})
        self.assertEqual(H.saved_rates([{'customer': 'ACME', 'customer_po': 'KH-9', 'formula': '=SALE*(1-8%-T)'},
                                        {'customer': 'X', 'customer_po': 'Y', 'formula': '=BUY*95%'}]), {('acme', 'kh-9'): D('0.92')})

    def test_no_cost_table_untouched(self):
        h = [{'profit_vnd': None, 'config_data': float('nan')}, {'profit_vnd': float('nan'), 'config_data': hist()[0]['config_data']}]
        out = H.with_hq(h)
        self.assertIsNone(out[0]['profit_vnd']); self.assertNotEqual(out[1]['profit_vnd'], out[1]['profit_vnd'])
