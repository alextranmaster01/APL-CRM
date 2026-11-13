"""Render every app page with an isolated fake backend; never reads real secrets."""
import json,os,sys
from pathlib import Path
os.environ['CRM_DEMO']='1'
sys.path.insert(0,str(Path(__file__).parent/'tests-audit'))
import _ramdb as fake
import supabase
supabase.create_client=fake.create_client
old_execute=fake.RPC.execute
def execute(self):
    if self.name=='crm_recovery_locked_documents':return fake.Res([])
    if self.name=='crm_recovery_generation':return fake.Res('test-generation')
    return old_execute(self)
fake.RPC.execute=execute
from streamlit.testing.v1 import AppTest
client=fake.create_client()
client.db['crm_customers']=[dict(id=1,short_name='TEST-UI',eng_name='TEST UI')]
client.db['crm_suppliers']=[dict(id=1,short_name='SUP',supp_code='SUP')]
client.db['db_customer_orders']=[dict(id=1,customer='TEST-UI',po_number='P-1',item_code='A1',item_name='Valve',qty=1,unit_price=100,total_price=100,order_date='2026-11-10')]
pages=['Trung tâm công việc','Việc hôm nay','Dashboard','Kho hàng','Báo giá','Quản lý PO','Tracking','Hóa đơn & Chứng từ','Dự án','Giao nhận & sửa chữa','Master data','Người dùng']
results=[]
for page in pages:
    try:
        at=AppTest.from_file('streamlit_app.py',default_timeout=100)
        at.query_params['s']='tok-audit_gd';at.session_state['main_nav']=page
        at.run(timeout=100)
        errors=[str(x.message)[:240] for x in at.exception]
        results.append(dict(page=page,exceptions=errors,logged_in='auth_user' in at.session_state,
                            reset_buttons=[x.label for x in at.button if x.key and x.key.endswith('_preview')],
                            shown_errors=[str(x.value)[:200] for x in at.error]))
    except Exception as error:results.append(dict(page=page,exceptions=[type(error).__name__+': '+str(error)[:200]]))
    Path('all_tabs_ui.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'pages':len(results),'failures':sum(bool(r['exceptions']) or not r.get('logged_in') for r in results)},ensure_ascii=False))

