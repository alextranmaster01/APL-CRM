import os, sys, json
from urllib.parse import urlencode
os.environ["CRM_DEMO"]="1"
os.environ["CRM_TAB_FRAGMENT"]="1"   # 21/11: fragment tắt mặc định (crm_tab_fragment.py) – test này kiểm đường bật thử nghiệm
sys.path.insert(0,"tests-audit")
import _ramdb as fake, supabase
supabase.create_client=fake.create_client
old=fake.RPC.execute
fake.RPC.execute=lambda self:fake.Res("test-generation") if self.name=="crm_recovery_generation" else fake.Res([]) if self.name=="crm_recovery_locked_documents" else old(self)
client=fake.create_client()
client.db["crm_customers"]=[dict(id=1,short_name="TEST-UI",eng_name="TEST UI")]
from streamlit.testing.v1 import AppTest
from streamlit.testing.v1.local_script_runner import LocalScriptRunner,require_widgets_deltas,parse_tree_from_messages
from streamlit.runtime.scriptrunner_utils.script_requests import RerunData
from unittest.mock import patch
orig=LocalScriptRunner.run
store=None
manual=None
def run(self,widget_state=None,query_params=None,timeout=100,page_hash=""):
    global store,manual
    if store is None:
        t=orig(self,widget_state,query_params,timeout,page_hash)
        store=self._fragment_storage
        return t
    self._fragment_storage=store
    fid=next(iter(store._fragments))
    if manual:
        w=widget_state.widgets.add()
        w.id,w.string_value=manual
        manual=None
    self.request_rerun(RerunData(widget_states=widget_state,query_string=urlencode(query_params or {},doseq=True),fragment_id_queue=[fid],page_script_hash=page_hash))
    self.start()
    require_widgets_deltas(self,timeout)
    return parse_tree_from_messages(self.forward_msgs())

with patch.object(LocalScriptRunner,"run",run):
    at=AppTest.from_file("streamlit_app.py",default_timeout=100)
    at.secrets["supabase"]={"url":"https://fake.invalid","key":"test-only"}
    at.secrets["google_oauth"]={}
    at.query_params["s"]="tok-audit_gd"
    at.session_state["main_nav"]="Báo giá"
    at.session_state["quote_view_mode"]="editor"
    at.run()
    assert not at.exception
    at.selectbox(key="q_cust").select("TEST-UI").run()
    assert not at.exception
    editor=next(x for x in at.dataframe if "main_editor" in x.proto.id)
    manual=(editor.proto.id,json.dumps({"edited_rows":{"0":{"Item name":"Fixture valve","Q'ty":"2","AP price(VND)":"100000","Unit price(VND)":"150000","Buying price(VND)":"50000"}},"added_rows":[],"deleted_rows":[]}))
    at.run()
    print("errors:",[x.message for x in at.exception])
    print(at.session_state["quote_df"][["Item name","Q'ty","Unit price(VND)","Total price(VND)"]].to_dict("records"))
    assert not at.exception
    assert at.session_state["quote_df"].iloc[0]["Total price(VND)"]==300000
    editor=next(x for x in at.dataframe if "main_editor" in x.proto.id)
    manual=(editor.proto.id,json.dumps({"edited_rows":{"0":{"Unit price(VND)":"200000","Buyer %":10}},"added_rows":[],"deleted_rows":[]}))
    at.run()
    assert not at.exception
    row=at.session_state["quote_df"].iloc[0]
    assert row["Total price(VND)"]==400000 and row["Buyer(%)"]==40000, row
    print("PASS: quote price + cost updated in fragment, amount and buyer cost recomputed")
os.environ.pop("CRM_TAB_FRAGMENT", None)   # không để lọt sang test khác
