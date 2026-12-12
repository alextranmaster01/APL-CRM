from pathlib import Path
from datetime import date

import pandas as pd
from streamlit.testing.v1 import AppTest

def test_erp_controls_confirm_cancel_overwrite_new_version_and_stale(monkeypatch, request):
    import sys
    from types import ModuleType

    import supabase
    import streamlit as st
    # The production memo deliberately survives reruns. Each fake database must
    # get its own memo so the next AppTest cannot see our synthetic customers.
    monkeypatch.setitem(sys.modules, "_apl_crm_memo", ModuleType("_apl_crm_memo"))
    st.cache_resource.clear()
    st.cache_data.clear()
    request.addfinalizer(st.cache_resource.clear)
    request.addfinalizer(st.cache_data.clear)
    root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(root))
    monkeypatch.syspath_prepend(str(root/'tests-audit'))
    import _ramdb as fake
    monkeypatch.setattr(fake, "D", "/no-synthetic-fixture-dir")
    monkeypatch.setattr(fake,"_CLIENT",None)
    monkeypatch.setattr(supabase, "create_client", fake.create_client)
    monkeypatch.setenv("CRM_DEMO","1")
    db = fake.create_client().db
    db["crm_customers"]=[{"id": 777,"short_name":"QA-OVERWRITE","cust_code":"QAO"}]
    no = "QUOTE_QA-OVERWRITE-TEST-20261210"
    def saved(version, qty):
        return {"id":None,"winrate_row_id":100+version,"history_id":f"qa-history-{version}",
          "quote_no":f"{no}-R{version}","date":"2026-08-01","customer":"QA-OVERWRITE","created_by":"audit_gd",
          "item_code":"QA-A","item_name":"QA synthetic item","specs":"1 mm","qty":qty,"unit_price":100000,
          "config_data":"{}"}
    db["crm_quotations_log"]=[saved(1,4),saved(2,8)]
    old_rpc = fake.Client.rpc
    calls=[]
    def rpc(self,name,args=None,**kw):
        if name != "crm_quote_overwrite_v1": return old_rpc(self,name,args,**kw)
        hits=[r for r in db["crm_quotations_log"] if r["history_id"]==args["p_history_id"]]
        assert hits==args["p_expected"]
        calls.append(args)
        wanted = [dict(r, winrate_row_id=hits[i]["winrate_row_id"],id=None)
                  for i,r in enumerate(args["p_rows"])]
        db["crm_quotations_log"][:] = [r for r in db["crm_quotations_log"] if r not in hits]+wanted
        return type("Rpc", (), {"execute":lambda self: fake.Res({"rows":len(wanted),"history_id":args["p_history_id"],"backup_id":1})})()
    monkeypatch.setattr(fake.Client,"rpc",rpc)
    a=AppTest.from_file(str(root/"streamlit_app.py"),default_timeout=35)
    a.secrets["supabase"]={"url":"https://fake.invalid","key":"test-only"}
    a.secrets["google_oauth"]={}
    a.query_params["s"]="tok-audit_gd"
    a.query_params["p"]="Báo giá"
    a.session_state["quote_view_mode"]="editor"
    a.session_state["_pending_nav"]="Báo giá"
    a.session_state["_pending_q_cust"]="QA-OVERWRITE"
    a.session_state["_pending_q_no"]=f"{no}-R1"
    def ok():
        assert not a.exception, [e.message for e in a.exception]
    def run():
        a.run(); ok()
    def btn(label):
        found=[b for b in a.button if str(b.label).startswith(label) or b.key==label]
        assert len(found)==1,(label," | ".join(str(b.label) for b in a.button))
        return found[0]
    run()
    if any(str(b.label).startswith("+ Tạo mới báo giá") for b in a.button):
        btn("+ Tạo mới báo giá").click(); run()
        a.session_state["_pending_q_cust"]="QA-OVERWRITE"
        a.session_state["_pending_q_no"]=f"{no}-R1"
    def fill(qty, remark):
        a.session_state["quote_df"] = pd.DataFrame([{"Select":False,"No":1,"Item code":"QA-A",
            "Item name":"QA synthetic item","Specs":"1 mm","Q'ty":qty,
            "Buying price(VND)":10000,"Unit price(VND)":100000,"Note":remark}])
        run()
    def save(day=date(2026,8,1)):
        if a.date_input(key="q_issue_date").value != day:
            a.date_input(key="q_issue_date").set_value(day).run(); ok()
        btn("q_btn_save").click(); run()
    def q1_qty():
        return next(r["qty"] for r in db["crm_quotations_log"] if r["history_id"]=="qa-history-1")
    fill(6,"edited")
    save()
    assert q1_qty()==4 and not calls and len(db["crm_quotations_log"])==2, [e.value for e in a.error]
    btn("btn_q_overwrite_no").click(); run()
    assert q1_qty()==4 and len(db["crm_quotations_log"])==2
    btn("q_btn_export").click(); run()
    assert a.session_state["_q_confirm_save"].export
    btn("btn_q_overwrite_no").click(); run()
    assert q1_qty()==4 and len(db["crm_quotations_log"])==2
    save()
    btn("btn_q_overwrite_yes").click(); run()
    assert q1_qty()==6 and len(calls)==1,[e.value for e in a.error]
    assert next(r["qty"] for r in db["crm_quotations_log"] if r["history_id"]=="qa-history-2")==8
    fill(10,"new draft")
    save(date(2026,9,18))
    assert btn("btn_q_overwrite_yes").proto.disabled and len(calls)==1 and q1_qty()==6
    btn("btn_q_overwrite_version").click(); run()
    assert any(r["quote_no"]==f"{no}-R3" and r["qty"]==10 and r["date"]=="2026-09-18"
               for r in db["crm_quotations_log"]),[e.value for e in a.error]
    assert q1_qty()==6 and len(calls)==1
    fill(11,"stale attempt")
    save()
    next(r for r in db["crm_quotations_log"] if r["history_id"]=="qa-history-1")["qty"]=12
    btn("btn_q_overwrite_yes").click(); run()
    assert q1_qty()==12 and len(calls)==1
    assert any("đã thay đổi" in str(e.value) for e in a.error),[e.value for e in a.error]
