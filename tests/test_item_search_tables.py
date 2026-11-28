import sys
import unittest
from datetime import date
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from erp_item_search_tables import tables, summaries

class ItemTablesTests(unittest.TestCase):
 def setUp(self):
  self.groups=[{'customer':'A','number':'PO-1','date':'2026-11-01','rows':[
   {'item_code':'SKU-1','item_name':'Cylinder A','specs':'32mm','qty':2,'unit_price':150}],
   'suppliers':[{'item_code':'SKU-1','item_name':'Cylinder A','order_date':'2026-10-28','po_number':'NCC-1','supplier':'Vendor','buying_price_vnd':80}]},
   {'customer':'B','number':'PO-1','date':'2026-11-03','rows':[
   {'item_code':'SKU-1','item_name':'Cylinder A','qty':1,'unit_price':170},
   {'item_code':'SKU-2','item_name':'Cylinder B','qty':1,'unit_price':200}], 'suppliers':[]}]
 def test_all_items_and_all_customer_po_lines(self):
  items,sales,buys=tables('Cylinder',self.groups)
  self.assertEqual(len(items),2);self.assertEqual(len(sales),3)
  self.assertEqual({r['Khách hàng'] for r in sales},{'A','B'})
  self.assertEqual(sales[0]['Ngày bán'],date(2026,11,3))
  a=next(r for r in sales if r['Khách hàng']=='A')
  self.assertEqual(a['Giá mua gần nhất (VND)'],80)
  self.assertEqual(a['Giá bán (VND)'],150)
  self.assertEqual(buys[0]['PO NCC'],'NCC-1')
 def test_spec_match_in_master_and_alias_finds_sales(self):
  master=[{'sku':'SKU-1','item_name':'Cylinder','specs':'SPECIAL 99mm'}]
  items,sales,_=tables('99mm',self.groups,masters=master)
  self.assertEqual(len(sales),2)
  _,sales,_=tables('HEV999',self.groups,masters=master,aliases=[{'sku':'SKU-1','alias_code':'HEV-999'}])
  self.assertEqual(len(sales),2)
 def test_unsold_items_and_all_results(self):
  master=[{'sku':f'CY-{i}','item_name':'Cylinder'} for i in range(1001)]
  items,sales,_=tables('Cylinder',[],masters=master)
  self.assertEqual(len(items),1001);self.assertEqual(len(sales),1001)
  self.assertEqual(sales[0]['PO khách'],'');self.assertIsNone(sales[0]['Giá bán (VND)'])
 def test_missing_prices_stay_blank_and_permissions_apply(self):
  groups=[{'customer':'A','number':'P','rows':[{'item_name':'Cylinder'}],'suppliers':[]}]
  _,sales,_=tables('Cylinder',groups)
  self.assertIsNone(sales[0]['Giá bán (VND)']);self.assertIsNone(sales[0]['Giá mua gần nhất (VND)'])
  _,sales,buys=tables('Cylinder',self.groups,see_cost=False,see_price=False)
  self.assertEqual(buys,[])
  self.assertTrue(all('Giá bán (VND)' not in r and 'Giá mua gần nhất (VND)' not in r for r in sales))
 def test_placeholder_codes_keep_different_specs_separate(self):
  master=[{'item_code':'N/A','item_name':'Cylinder','specs':s} for s in ('32mm','50mm')]
  self.assertEqual(len(tables('Cylinder',[],masters=master)[0]),2)
 def test_ambiguous_alias_does_not_merge_two_skus(self):
  aliases=[{'alias_code':'PART','sku':s} for s in ('S1','S2')]
  master=[{'sku':s,'item_name':'Cylinder'} for s in ('S1','S2')]
  self.assertEqual(len(tables('Cylinder',[],masters=master,aliases=aliases)[0]),2)
 def test_purchase_history_and_latest_date_are_explicit(self):
  purchases=[{'item_code':'SKU-1','item_name':'Cylinder','buying_price_vnd':99,'po_date':'2026-11-10','supplier_name':'New vendor'},
             {'item_code':'SKU-1','item_name':'Cylinder','buying_price_vnd':50,'supplier_name':'Undated vendor'}]
  _,sales,buys=tables('Cylinder',self.groups,purchases)
  a=next(r for r in sales if r['Khách hàng']=='A')
  self.assertEqual(a['Giá mua gần nhất (VND)'],99)
  self.assertEqual(a['NCC tham chiếu'],'New vendor')
  self.assertEqual(len(buys),3)
 def test_nested_quote_only_item_is_visible(self):
  quotes=[{'config_data':{'full_data':[{'Item Code':'Q-7','Item Name':'Cylinder only quoted','SPECS':'77mm'}]}}]
  items,sales,_=tables('77mm',[],quotations=quotes)
  self.assertEqual(items[0]['Mã item'],'Q-7');self.assertEqual(sales[0]['PO khách'],'')

class SummaryTests(unittest.TestCase):
 setUp=ItemTablesTests.setUp
 def test_summary_is_one_row_per_item_and_counts_customer_po_identity(self):
  items,sales,buys=tables('Cylinder',self.groups)
  summary=summaries(items,sales,buys)
  self.assertEqual(len(summary),2)
  first=next(r for r in summary if r['Mã item']=='SKU-1')
  self.assertEqual(first['Số PO bán'],2)
  self.assertEqual(first['Số khách'],2)
  self.assertEqual(first['Ngày PO gần nhất'],date(2026,11,3))
 def test_summary_no_sales_is_explicit_and_no_price_leak(self):
  items,sales,buys=tables('Cylinder',[],masters=[{'sku':'X','item_name':'Cylinder'}],see_cost=False)
  row=summaries(items,sales,buys,see_cost=False)[0]
  self.assertEqual(row['Số PO bán'],0)
  self.assertIsNone(row['Ngày PO gần nhất'])
  self.assertNotIn('Giá mua gần nhất (VND)',row)

class TableWiringTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  import ast
  cls.ast=ast
  cls.source=(Path(__file__).resolve().parents[1]/'streamlit_app.py').read_text(encoding='utf8')
  cls.tree=ast.parse(cls.source)
 def test_tables_render_outside_header_popover(self):
  node=next(n for n in self.tree.body if isinstance(n,self.ast.FunctionDef) and n.name=='render_gsearch')
  self.assertNotIn('render_item_history',self.ast.unparse(node))
  self.assertIn('_GS_ONLY = render_gsearch_results(_gs_q, gs_mode(_nav, _gs_q, _sb_prev)',self.source)   # 28/11 A+B+C
 def test_item_selection_callback_scopes_and_clears_details(self):
  from types import SimpleNamespace
  node=next(n for n in self.tree.body if isinstance(n,self.ast.FunctionDef) and n.name=='_gs_item_pick')
  state={'table':{'selection':{'rows':[1]}}}
  env={'st':SimpleNamespace(session_state=state),'sel_row':lambda value:value['selection']['rows'][0] if value['selection']['rows'] else None}
  exec(compile(self.ast.Module([node],[]),'streamlit_app.py','exec'),env)
  env['_gs_item_pick']('table',['first','second'],'Cylinder')
  self.assertEqual(state['_gs_item_selected'],{'query':'Cylinder','item':'second'})
  state['table']['selection']['rows']=[]
  env['_gs_item_pick']('table',['first','second'],'Cylinder')
  self.assertEqual(state['_gs_item_selected'],{})

 def test_selecting_a_table_row_opens_its_record(self):
  from types import SimpleNamespace
  node=next(n for n in self.tree.body if isinstance(n,self.ast.FunctionDef) and n.name=='_gs_table_pick')
  chosen=[]
  env={'st':SimpleNamespace(session_state={'table':{'selection':{'rows':[1]}}}),
       'sel_row':lambda value:value['selection']['rows'][0],
       '_gs_pick':lambda kind,value:chosen.append((kind,value))}
  exec(compile(self.ast.Module([node],[]),'streamlit_app.py','exec'),env)
  env['_gs_table_pick']('table',[('first','po','P1'),('second','record',{'id':2})])
  self.assertEqual(chosen,[('record',{'id':2})])

if __name__=='__main__':unittest.main()
