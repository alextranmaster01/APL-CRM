"""Real Streamlit UI: multiple Cylinder items, purchase prices and customer PO history."""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
os.chdir(ROOT);sys.path[:0]=[str(ROOT/'tests-audit'),str(ROOT)]
import _ramdb as fake
import supabase
from streamlit.testing.v1 import AppTest
supabase.create_client=fake.create_client
db=fake.create_client().db
db.update({
'crm_items':[{'id':i,'sku':f'CY-{i}','item_name':f'Cylinder {i}','specs':f'{i}mm','unit':'pcs'} for i in range(1,9)],
'crm_item_aliases':[{'id':1,'sku':'CY-1','alias_code':'HEV-CYL'}],
'db_customer_orders':[{'id':i,'customer':c,'po_number':'PO-SAME','item_code':'CY-1','item_name':'Cylinder 1','order_date':d,'qty':i,'unit_price':p,'total_price':i*p} for i,c,d,p in [(1,'ACME','2026-11-01',150),(2,'BETA','2026-11-03',170)]],
'db_supplier_orders':[{'id':1,'customer':'ACME','customer_po':'PO-SAME','po_number':'NCC-1','supplier':'VENDOR','item_code':'CY-1','item_name':'Cylinder 1','order_date':'2026-10-28','buying_price_vnd':80,'qty':2}],
'crm_purchases':[{'id':1,'item_code':'CY-1','item_name':'Cylinder 1','supplier_name':'RECENT VENDOR','po_date':'2026-11-10','buying_price_vnd':99,'qty':1}],
})
class RPC(fake.RPC):
 def execute(self):
  if self.name=='crm_company_expense_snapshot':return fake.Res([])
  return super().execute()
fake.Client.rpc=lambda self,name,args=None,**kwargs:RPC(name,args)

def clean(at):
 assert not at.exception,[e.message for e in at.exception]
 for m in at.multiselect:m.set_value([])
 for m in at.get('button_group'):m.set_value([])
 return at

def new(page='Dashboard',user='audit_gd'):
 at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=120)
 at.secrets.update({'supabase':{'url':'https://offline.invalid','key':'offline'},'google_oauth':{},'auto_image':False,'telegram':{'worker':False}})
 at.query_params['s']=f'tok-{user}';at.session_state['main_nav']=page
 return clean(at.run())

for page in ('Dashboard','Báo giá'):
 at=new(page)
 clean(at.text_input(key='gsearch').set_value('Cylinder').run())
 summary=next(d.value for d in at.dataframe if {'Tên item','Số PO bán','Số khách'}<=set(d.value.columns))
 assert len(summary)==8,(page,summary)
 assert set(summary['Mã item'])=={f'CY-{i}' for i in range(1,9)}
 row=summary[summary['Mã item']=='CY-1'].iloc[0]
 assert row['Số PO bán']==2 and row['Số khách']==2 and row['Giá mua gần nhất (VND)']==99
 assert not any('Giá bán (VND)' in d.value.columns or 'Giá mua (VND)' in d.value.columns for d in at.dataframe)
 print('PASS compact first screen: 8 item rows, exact PO/customer counts; detail histories hidden until selection from',page,flush=True)
 # AppTest has no dataframe row-click API. Seed the same selection produced by
 # the separately tested real dataframe callback, then verify the rendered detail.
 at.session_state['_gs_item_selected']={'query':'Cylinder','item':'code:cy1'}
 clean(at.run())
 sold=next(d.value for d in at.dataframe if {'PO khách','Ngày PO khách','Giá bán (VND)'}<=set(d.value.columns))
 assert len(sold)==2 and set(sold['Khách hàng'])=={'ACME','BETA'}
 assert set(sold['Giá bán (VND)'])=={150,170}
 assert len(set(str(v) for v in sold['Ngày PO khách']))==2
 buys=next(d.value for d in at.dataframe if {'Giá mua (VND)','PO NCC','NCC'}<=set(d.value.columns))
 assert set(buys['Giá mua (VND)'])=={80,99}
 clean(at.text_input(key='gsearch').set_value('Cylinder 2').run())
 assert not any('Giá bán (VND)' in d.value.columns or 'Giá mua (VND)' in d.value.columns for d in at.dataframe)
 print('PASS selected item detail is scoped; changing query hides the old selection',flush=True)
 next(b for b in at.button if b.key=='gs_table_clear').click().run();clean(at)
 assert at.session_state['gsearch']==''
 print('PASS clear removes search tables',flush=True)

at=new('Hóa đơn & Chứng từ','audit_kt')
clean(at.text_input(key='gsearch').set_value('Cylinder').run())
assert all('Giá mua gần nhất (VND)' not in d.value.columns and 'Giá mua (VND)' not in d.value.columns for d in at.dataframe)
print('PASS account without see_cost cannot see purchase price columns',flush=True)
print('ALL ITEM SEARCH TABLE APPTESTS PASSED',flush=True)
