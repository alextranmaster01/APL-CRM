import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from erp_global_search import search, match, SOURCES

class GlobalSearchTests(unittest.TestCase):
    def setUp(self):
        self.db = {
            'crm_items': [{'sku':'SKU-1', 'item_name':'Xi lanh', 'specs':'CYLINDER 32 mm'}],
            'crm_item_aliases': [{'sku':'SKU-1', 'alias_code':'HEV-999'}],
            'crm_purchases': [{'item_code':'SKU-1', 'customer':'A', 'po_no':'PO-1'}],
            'db_customer_orders': [{'item_code':'SKU-1', 'customer':'A', 'po_number':'PO-1'}],
            'crm_quotations_log': [{'quote_no':'BG-1', 'item_code':'HEV-999', 'customer':'A'}],
            'crm_tracking': [{'po_no':'PO-1', 'partner':'A', 'status':'Delivered'},
                             {'po_no':'PO-1', 'partner':'B', 'status':'SECRET'}],
        }
        self.pages = {p for _, _, p in SOURCES}
    def run_search(self, q, **kwargs):
        return search(q, lambda t: self.db.get(t, []), self.pages, **kwargs)
    def test_specs_aliases_and_related_records(self):
        for q in ('CYLINDER', 'xi lanh', 'XI LANH 32', 'HEV999', 'SKU 1'):
            hits = self.run_search(q)
            for group in ('Danh mục item', 'Mã bí danh', 'Kho hàng', 'PO khách', 'Báo giá', 'Tracking'):
                self.assertIn(group, hits, (q, group))
            self.assertEqual(len(hits['Tracking']), 1)
            self.assertEqual(hits['Tracking'][0]['row']['partner'], 'A')
    def test_nested_specs_editor_columns_and_json(self):
        for v in ({'full_data':[{'Item Code':'P-77', 'SPECS':'Van khí nén'}]},
                  '{"items":[{"Item Code":"P-77","SPECS":"Van khí nén"}]}'):
            self.assertTrue(match('p77 khi nen', {'config_data':v}))
    def test_does_not_match_column_names_or_secrets_or_prices(self):
        row = {'item_name':'Van', 'password':'SECRET', 'unit_price':123456}
        for q in ('item_name', 'SECRET', '123456', '---', ''):
            self.assertFalse(match(q, row))
    def test_all_results_not_only_first_six_or_thirty(self):
        self.db['crm_items'] = [{'sku':f'S-{i}', 'specs':'CYLINDER'} for i in range(1001)]
        self.assertEqual(len(self.run_search('CYLINDER')['Danh mục item']), 1001)
    def test_access_before_reference_expansion(self):
        hits = self.run_search('SECRET', visible=lambda t,r: r.get('partner') != 'B')
        self.assertEqual(hits, {})
        calls=[]
        search('CYLINDER', lambda t: calls.append(t) or self.db.get(t, []), ['Báo giá'])
        self.assertEqual(set(calls), {'crm_quotations_log', 'crm_quote_drafts', 'crm_shared_history', 'crm_quote_outcomes'})
    def test_every_source_independent_of_active_page(self):
        for table, label, _ in SOURCES:
            db = {table:[{'item_name':'UNIQUE-NEEDLE'}]}
            hits=search('unique needle', lambda t:db.get(t, []), self.pages, pay_supplier=True)
            self.assertIn(label,hits,table)
    def test_nested_item_specs_find_stock_and_project_parent(self):
        self.db['crm_quotations_log']=[{'config_data':{'full_data':[{'Item Code':'PN-7','SPECS':'Special Needle'}]}}]
        self.db['crm_purchases']=[{'item_code':'PN-7'}]
        self.db['crm_project_items']=[{'item_code':'PN-7','project_code':'P-1'}]
        self.db['crm_projects']=[{'project_code':'P-1','project_name':'Related project'}]
        hits=self.run_search('Special Needle')
        for group in ('Kho hàng','Hàng dự án','Dự án'):self.assertIn(group,hits)

    def test_placeholder_codes_do_not_join_unrelated_items(self):
        self.db['crm_items'] = [{'item_code':'N/A','item_name':'CYLINDER'}]
        self.db['crm_purchases'] = [{'item_code':'N/A','item_name':'Unrelated'}]
        self.assertNotIn('Kho hàng',self.run_search('CYLINDER'))

    def test_finance_source_permission(self):
        self.db['crm_supplier_payments']=[{'supplier':'UNIQUE'}]
        self.assertNotIn('Thanh toán NCC', self.run_search('UNIQUE'))
        self.assertIn('Thanh toán NCC', self.run_search('UNIQUE',pay_supplier=True))

if __name__ == '__main__': unittest.main()
