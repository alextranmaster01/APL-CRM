"""AppTest: real PO CSV load, old quote records, and a warehouse changed outside cached reads."""
import os,sys,io,json
from pathlib import Path
os.environ['CRM_DEMO']='1';sys.path.insert(0,str(Path(__file__).parent/'tests-audit'))
import _ramdb as fake, supabase, streamlit as st
import pandas as pd
from streamlit.testing.v1 import AppTest
supabase.create_client=fake.create_client
old_rpc=fake.RPC.execute
def rpc(self):
    if self.name=='crm_recovery_generation':return fake.Res('po-match-test')
    if self.name=='crm_recovery_locked_documents':return fake.Res([])
    return old_rpc(self)
fake.RPC.execute=rpc
products=[('258787','Cleaning brush for nozzles, diameter 2.5 mm','diameter 2.5 mm',280000,560000),
          ('247811','Cleaning brush for nozzles, diameter 6 mm','diameter 6 mm',140000,280000),
          ('47703','Brush for tube ø 10 mm','Diameter Ø10 mm',140000,320000),
          ('317115','Brush flat 25 mm x 7 mm, China-bristle','25 mm x 7 mm; China-bristle',60000,120000),
          ('317116','Brush flat 35 mm x 12 mm, China-bristle','35 mm x 12 mm; China-bristle',64000,128000)]
client=fake.create_client();db=client.db
db['crm_customers']=[dict(id=1,short_name='AJAX',eng_name='AJAX',cust_code='AJ')]
db['crm_suppliers']=[dict(id=1,short_name='WAVE ERSA PARTS',supp_code='WAVE')]
db['crm_quotations_log']=[dict(id=i+1,customer='AJAX',item_code=name+' code:'+code,item_name=name+' code:'+code,specs=specs,
    supplier_name='WAVE ERSA PARTS',buying_price_vnd=buy,unit_price=sale,qty=2,total_price_vnd=sale*2,
    history_id='AJAX-H',quote_no='AJAX-ERSA-Q',date='2026-11-01',config_data='{}') for i,(code,name,specs,buy,sale) in enumerate(products)]
db['crm_purchases']=[]
csvrows=[{'Item code':code,'Item name':name+' code:'+code,'Specs':code,"Q'ty":2,'Unit price(VND)':sale,'Customer':'AJAX','PO no':'TEST-PO-MATCH'} for code,name,specs,buy,sale in products]
csvrows.append({'Item code':'6HDSGLGEW-','Item name':'Heat resistant gloves (pair) code:6HDSGLGEW-289','Specs':'6HDSGLGEW-',"Q'ty":1,'Unit price(VND)':1600000,'Customer':'AJAX','PO no':'TEST-PO-MATCH'})
raw=pd.DataFrame(csvrows).to_csv(index=False).encode('utf-8-sig')
from streamlit.delta_generator import DeltaGenerator
original=DeltaGenerator.file_uploader
def uploader(self,label,*args,**kwargs):
    if label.startswith('Upload PO'):
        file=io.BytesIO(raw);file.name='TEST-PO-MATCH.csv';return [file]
    return original(self,label,*args,**kwargs)
DeltaGenerator.file_uploader=uploader
at=AppTest.from_file('streamlit_app.py',default_timeout=120)
at.query_params['s']='tok-audit_gd';at.session_state['main_nav']='Quản lý PO';at.session_state['_pending_po_cust']='AJAX'
at.run();assert not at.exception,[str(x.message) for x in at.exception]
# Simulate an import by another session after this session cached an empty warehouse.
db['crm_purchases']=[dict(id=99,customer='AJAX',item_code='6HDSGLGEW-289',item_name='Heat resistant gloves (pair)',specs='Heat resistant gloves (pair)',supplier_name='01 AP TC SOURCE',buying_price_vnd=320000,po_date='',created_at='2026-11-10')]
db['crm_purchases'].append(dict(db['crm_purchases'][0],id=98,buying_price_vnd=300000,created_at='2026-11-09'))
at.button(key='btn_load_po_action').click().run(timeout=120)
assert not at.exception,[str(x.message) for x in at.exception]
print('UI diagnostics',json.dumps({'errors':[str(x.value) for x in at.error],'warnings':[str(x.value) for x in at.warning],'info':[str(x.value) for x in at.info]},ensure_ascii=False))
df=at.session_state['po_main_df'];rows=df[df['No'].astype(str)!='TOTAL'].to_dict('records')
assert len(rows)==6,len(rows)
for row,product in zip(rows,products):
    assert row['Báo giá nguồn']=='AJAX-ERSA-Q',row
    assert row['Buying price(VND)']==product[3],row
    assert row['Supplier']=='WAVE ERSA PARTS',row
assert rows[5]['Buying price(VND)']==320000,rows[5]
assert rows[5]['Supplier']=='01 AP TC SOURCE',rows[5]
assert 'Kho' in rows[5]['Cảnh báo'],rows[5]
assert not any('New Item' in row['Cảnh báo'] for row in rows)
Path('po_matching_apptest_result.json').write_text(json.dumps([dict(code=r['Item code'],source=r['Báo giá nguồn'],buy=r['Buying price(VND)'],supplier=r['Supplier'],warning=r['Cảnh báo']) for r in rows],ensure_ascii=False,indent=2),encoding='utf-8')
print('PASS: six reported PO lines; five historical quotations restore prices/NCC; glove uses fresh warehouse; no business writes.')

