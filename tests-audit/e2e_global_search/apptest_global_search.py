"""Exercise the real app's global search with an in-memory database only."""
import os
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path[:0]=[str(ROOT/'tests-audit'),str(ROOT)]
import _ramdb as fake
import supabase
from streamlit.testing.v1 import AppTest
supabase.create_client=fake.create_client
db=fake.create_client().db
db.update({
 'crm_items':[{'id':1,'sku':'SKU-9','item_name':'Xi lanh','specs':'CYLINDER 32 mm','unit':'pcs'}],
 'crm_item_aliases':[{'id':1,'sku':'SKU-9','alias_code':'HEV-999'}],
 'crm_quotations_log':[{'id':1,'history_id':'H-1','date':'2026-11-12','quote_no':'BG-9','customer':'ACME','item_code':'HEV-999','item_name':'Part','qty':1,'total_price_vnd':100}],
 'db_customer_orders':[{'id':1,'customer':'ACME','po_number':'PO-9','item_code':'SKU-9','item_name':'Part','order_date':'2026-11-12','qty':1,'unit_price':100,'total_price':100}],
 'crm_purchases':[{'id':1,'customer':'ACME','po_no':'PO-9','item_code':'SKU-9','item_name':'Part','qty':1,'specs':'CYLINDER 32 mm'}],
 'crm_tracking':[{'id':1,'po_no':'PO-9','partner':'ACME','order_type':'KH','status':'Pending'}],
})
class RPC(fake.RPC):
 def execute(self):
  if self.name=='crm_company_expense_snapshot':return fake.Res([])
  return super().execute()
fake.Client.rpc=lambda self,name,args=None,**kwargs:RPC(name,args)

def new(page):
 at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=90)
 at.secrets.update({'supabase':{'url':'https://offline.invalid','key':'offline'},'google_oauth':{},'auto_image':False,'telegram':{'worker':False}})
 at.query_params['s']='tok-audit_gd'
 at.session_state['main_nav']=page
 at=at.run()
 clean(at)
 return at

def clean(at):
 assert not at.exception,[e.message for e in at.exception]
 # Clear optional formatted multiselects that AppTest 1.52 cannot serialize.
 for m in at.multiselect: m.set_value([])
 for m in at.get("button_group"): m.set_value([])

def captions(at):return '\n'.join(m.value for m in at.markdown)
def button(at,key):return next(b for b in at.button if b.key==key)

for page in ('Dashboard','Báo giá','Quản lý PO','Kho hàng','Master data','Tracking','Dự án','Hóa đơn & Chứng từ','Giao nhận & sửa chữa'):
 at=new(page);clean(at)
 at.text_input(key='gsearch').set_value('CYLINDER').run();clean(at)
 text=captions(at)
 for group in ('Danh mục item','Báo giá','PO khách','Kho hàng','Tracking'):
  assert f'🔎 {group} (' in text,(page,group,text[-1000:])
 print('PASS specs searches across unopened sources from',page,flush=True)

at=new('Dashboard')
at.text_input(key='gsearch').set_value('HEV999').run();clean(at)
assert any('SKU-9' in b.label for b in at.button)
quote=next(b for b in at.button if (b.key or '').startswith('gs_record_') and 'BG-9' in b.label)
quote.click().run();clean(at)
button(at,'gs_record_open').click().run();clean(at)
assert at.session_state['main_nav']=='Báo giá'
assert at.session_state['gsearch']=='BG-9'
assert at.session_state['qh_qno']=='BG-9'
print('PASS alias search -> preview -> open correct quote history',flush=True)

at=new('Báo giá')
at.text_input(key='gsearch').set_value('CYLINDER').run();clean(at)
button(at,'tool_q_hist').click().run();clean(at)
assert at.session_state['qh_qno']=='CYLINDER'
assert any(b.key=='qh_qno__x' for b in at.button)
print('PASS late-opened history receives shared query',flush=True)
print('ALL GLOBAL SEARCH APPTESTS PASSED',flush=True)
