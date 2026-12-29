import ast
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from erp_global_search import key, SOURCES

class SearchWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / 'streamlit_app.py'
        tree=ast.parse(path.read_text(encoding='utf-8'))
        names={'_gs_business_hits','gsearch_hits','_gs_pick','_gs_open_record','gs_quote_display','po_open'}
        cls.nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    def setUp(self):
        self.db={'crm_items':[{'sku':'SKU-9','specs':'CYLINDER'}],
                 'crm_quotations_log':[{'quote_no':'Q-9','item_code':'SKU-9','customer':'A'}]}
        self.state={'main_nav':'Dashboard','gsearch':'CYLINDER'}
        self.ns={'st':SimpleNamespace(session_state=self.state),
                 'CURRENT_USER':{'role':'Admin'},'MY_CUSTOMERS':[],
                 'NAV_PAGES':{p for _,_,p in SOURCES},'can':lambda p:True,
                 'is_true':bool, 'safe_str':lambda v: '' if v is None else str(v),
                 'norm_key':key,'po_key':key,'_gs_groups':lambda:[],
                 'po_register_key':lambda c,p:(c.strip().casefold(),p.strip().casefold()),
                 'fetch_all_rows':lambda t:self.db.get(t,[]),
                 'fetch_rows':lambda t,cols=None,filters=None:[r for r in self.db.get(t,[]) if all(r.get(k)==v for k,v in (filters or {}).items())],'global_search':lambda q:[],
                 'customer_match':lambda a,b:key(a)==key(b),
                 'clear_quote_history_selection':lambda:[self.state.pop(k,None) for k in ('qh_sel','_qh_sel_seen')]}
        exec(compile(ast.Module(self.nodes,[]),'streamlit_app.py','exec'),self.ns)
    def test_header_global_sources_available_only_from_warehouse(self):
        self.state['main_nav'] = 'Kho hàng'
        hits = self.ns['gsearch_hits']('CYLINDER')
        self.assertIn('🔎 Danh mục item', hits)
        self.assertIn('🔎 Báo giá', hits)
        for page in ('Dashboard', 'Master data', 'Quản lý PO', 'Tracking'):
            self.state['main_nav'] = page
            self.assertNotIn('🔎 Báo giá', self.ns['gsearch_hits']('CYLINDER'))
        self.state['main_nav'] = 'Master data'
        self.assertIn('🔎 Danh mục item', self.ns['gsearch_hits']('CYLINDER'))
    def test_click_preview_then_open_quote_uses_exact_identifier(self):
        self.state['main_nav'] = 'Kho hàng'
        hit=self.ns['gsearch_hits']('CYLINDER')['🔎 Báo giá'][0]
        _,kind,value=hit
        self.ns['_gs_pick'](kind,value)
        self.assertEqual(self.state['_gs_record']['row']['quote_no'],'Q-9')
        self.ns['_gs_open_record'](value)
        self.assertEqual(self.state['_pending_nav'],'Báo giá')
        self.assertEqual(self.state['_panel_q'],'history')
        self.assertEqual(self.state['gsearch'],'Q-9')
        self.assertEqual(self.state['qh_sel'],'None | A | Quote: Q-9')
    def test_open_imported_quote_goes_straight_to_detail(self):
        # 28/11: dòng IMP-KHO bị ẩn ở danh sách -> bấm Mở Báo giá phải vào thẳng chi tiết, không ra 'Không tìm thấy'
        self.db['crm_quotations_log']=[{'history_id':'IMP-KHO-1','date':'2026-09-26','quote_no':'VTN00001461','customer':'NEXGA','item_code':'LEVER F'},
                                       {'history_id':'X','date':'2026-01-01','quote_no':'VTN00001461','customer':'OTHER'}]
        self.ns['_gs_open_record']({'page':'Báo giá','query':'KLJ','row':{'history_id':'IMP-KHO-1','quote_no':'VTN00001461','customer':'NEXGA'}})
        self.assertEqual(self.state['qh_sel'],'2026-09-26 | NEXGA | Quote: VTN00001461')
        self.ns['_gs_open_record']({'page':'Báo giá','query':'KLJ','row':{'quote_no':'VTN00001461'}})
        self.assertEqual(self.state['qh_sel'],'2026-09-26 | NEXGA | Quote: VTN00001461')
    def test_open_po_record_opens_dossier(self):
        self.ns['_gs_open_record']({'page':'Quản lý PO','query':'x','row':{'po_number':'PO-NCC-1','customer_po':'PO-1'}})
        self.assertEqual(self.state['_po_open'],'PO-NCC-1')
        self.assertEqual(self.state['_pending_nav'],'Quản lý PO')
    def test_open_old_po_alias_targets_exact_current_customer_and_po(self):
        self.ns['_gs_open_record']({'page':'Quản lý PO','query':'OLD-1','renamed_from':'OLD-1',
                                    'row':{'po_number':'NEW-1','customer':'A'}})
        self.assertEqual(self.state['_po_hub_identity'],('a','new-1'))
        self.assertEqual(self.state['_po_kw_next'],'NEW-1')
        self.assertNotIn('_po_open',self.state)
    def test_sales_hidden_customer_cannot_seed_related_results(self):
        self.ns['CURRENT_USER']={'role':'Sales'}
        self.ns['MY_CUSTOMERS']=['B']
        self.assertNotIn('Báo giá',self.ns['_gs_business_hits']('CYLINDER'))

if __name__ == '__main__':unittest.main()
