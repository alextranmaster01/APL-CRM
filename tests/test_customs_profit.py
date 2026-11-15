"""15/11 giá mua khai HQ = 95% giá mua PO; Net Profit theo HQ khớp giữa Hải quan (po_view), Chi phí (cost_report), Dashboard (with_hq)."""
import json, unittest
from decimal import Decimal as D
import erp_customs_profit as H
from erp_expenses import cost_report

def hist():
    it = [{'Item code': 'A1', 'Item name': 'Motor', "Q'ty": 2, 'Total price(VND)': 1000, 'Total buying price(VND)': 600, 'GAP': 0, 'End user(%)': 0,
           'Buyer(%)': 0, 'Management fee(%)': 0, 'Import tax(%)': 0, 'VAT': 0, 'Transportation': 0, 'Payback(%)': 0, 'Profit(VND)': 400},
          {'Item code': 'B2', 'Item name': 'Sensor', "Q'ty": 1, 'Total price(VND)': 500, 'Total buying price(VND)': 200, 'GAP': 0, 'End user(%)': 0,
           'Buyer(%)': 0, 'Management fee(%)': 0, 'Import tax(%)': 0, 'VAT': 0, 'Transportation': 0, 'Payback(%)': 0, 'Profit(VND)': 300}]
    return [{'customer': 'ACME', 'quote_no': 'PO1', 'date': '2026-11-01', 'profit_vnd': 400, 'total_price_vnd': 1000, 'config_data': json.dumps({'full_data': it})},
            {'customer': 'ACME', 'quote_no': 'PO1', 'date': '2026-11-01', 'profit_vnd': 300, 'total_price_vnd': 500, 'config_data': '{}'}]

class CustomsProfit(unittest.TestCase):
    def test_po_view_95(self):
        rows, t = H.po_view(hist(), 'acme', 'po1')
        self.assertEqual([r['Giá mua khai HQ'] for r in rows], [570, 190])
        self.assertEqual((t['Lãi lý thuyết'], t['Lãi theo HQ']), (700, 740))

    def test_all_tabs_same_net(self):
        net_dash = sum(D(str(h['profit_vnd'])) for h in H.with_hq(hist()))
        r = cost_report(hist(), [])
        self.assertEqual((r['net'], r['net_theory'], net_dash), (740, 700, 740))
        self.assertEqual(H.po_view(hist(), 'ACME', 'PO1')[1]['Lãi theo HQ'], float(r['net']))

    def test_no_cost_table_untouched(self):
        h = [{'profit_vnd': None, 'config_data': float('nan')}, {'profit_vnd': float('nan'), 'config_data': hist()[0]['config_data']}]
        out = H.with_hq(h)
        self.assertIsNone(out[0]['profit_vnd']); self.assertNotEqual(out[1]['profit_vnd'], out[1]['profit_vnd'])

    def test_apptest_panel(self):
        from streamlit.testing.v1 import AppTest
        def app():
            import json, streamlit as st, pandas as pd, erp_customs_profit as H
            st.session_state.setdefault('hq_price_po', None)
            H.render_po(st, pd, st.session_state['_h'])
        at = AppTest.from_function(app); at.session_state['_h'] = hist(); at.run()
        self.assertIn('Bước tiếp', at.caption[0].value); self.assertEqual(len(at.dataframe), 0)
        at.selectbox[0].select(('ACME', 'PO1')).run()
        self.assertFalse(at.exception)
        self.assertEqual([m.value for m in at.metric], ['800', '760', '700', '740'])
        self.assertEqual(len(at.dataframe), 1)
