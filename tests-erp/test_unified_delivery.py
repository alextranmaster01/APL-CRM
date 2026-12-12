import ast
from pathlib import Path
from delivery_batch import plan, prepare, remaining, stock_out_lines

APP = next(p/"streamlit_app.py" for p in Path(__file__).resolve().parents if (p/"streamlit_app.py").exists())

def test_five_then_three_reopens_with_two_and_stock_deducts_once():
    target = dict(id=1,customer="A",po_no="P",item_code="X",qty=5,amount=500,status="open")
    other = dict(id=2,customer="B",po_no="P",item_code="X",qty=5,amount=700,status="open")
    snap = dict(crm_po_follow=[target,other], crm_payments=[], crm_tracking=[
        dict(customer="A",partner="A",po_no="P",order_type="KH",status="Waiting"),
        dict(customer="B",partner="B",po_no="P",order_type="KH",status="Waiting")])
    posted, lines = prepare(snap,"A",{1:3},"2026-12-08","QA","folder","proof")
    assert lines[0]["remaining"]==2 and posted["crm_po_follow"][0]["status"]=="partial"
    assert remaining(posted["crm_po_follow"][0])==2
    assert posted["crm_po_follow"][1]==other
    assert 5-sum(v["qty"] for v in stock_out_lines([],posted["crm_tracking"],posted["crm_po_follow"]))==2
    final,_=prepare(posted,"A",{1:2},"2026-12-09","QA","folder","proof-2")
    assert remaining(final["crm_po_follow"][0])==0 and final["crm_tracking"][0]["status"]=="Delivered"
    assert 5-sum(v["qty"] for v in stock_out_lines([],final["crm_tracking"],final["crm_po_follow"]))==0

def test_normal_po_action_uses_same_atomic_delivery_screen_and_print_stays_separate():
    tree=ast.parse(APP.read_text(encoding="utf-8"))
    follow=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=="render_po_follow")
    old = ast.unparse(follow)
    assert "render_delivery_batch_preview(show, selected=selected" in old
    assert "render_po_print_preview(selected, sel or show)" in old
    assert "btn_pf_deliver" not in old and "invoice_rows_topup" not in old
    writer=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=="render_delivery_batch_preview")
    source=ast.unparse(writer)
    assert "selected=None" in source and "preselected_ids=()" in source
    assert "crm_delivery_batch_apply" in source and "chưa ghi giao" in source

def test_scoped_delivery_shows_two_remaining_without_posting(monkeypatch):
    from contextlib import nullcontext
    from datetime import date
    import sys
    from types import ModuleType, SimpleNamespace
    import pandas as pd

    accessed, tables = [], []
    class UI:
        session_state = {}
        column_config=SimpleNamespace(CheckboxColumn=lambda *a,**k:None, NumberColumn=lambda *a,**k:None)
        def container(self,*a,**k): return nullcontext()
        def data_editor(self, rows, **kw):
            assert len(rows)==1 and rows.iloc[0]["Mã"]=="SKU-1"
            assert rows.iloc[0]["SL còn"]==5
            rows=rows.copy();rows.at[0,"SL giao"]=3
            return rows
        def dataframe(self,rows,**kw): tables.append(rows)
        def metric(self,*a,**kw): pass
        def caption(self,*a,**kw): pass
        def date_input(self,*a,value,**kw): return value
        def file_uploader(self,*a,**kw): return ["proof"]
        def button(self,label,**kw): accessed.append((label,kw["disabled"]));return False
        def error(self,v): raise AssertionError(v)
        warning=error
    es = ModuleType("erp_stock")
    es.issue_check = lambda *a:("warn",[])
    monkeypatch.setitem(sys.modules,"erp_stock",es)
    tr=ast.parse(APP.read_text(encoding="utf-8"))
    node=next(x for x in tr.body if isinstance(x,ast.FunctionDef) and x.name=="render_delivery_batch_preview")
    namespace=dict(st=UI(), pd=pd, CURRENT_USER={"role":"Giám đốc"}, safe_str=lambda v:str(v or ""),
                   po_key=lambda p:p.strip().upper(), ihint=lambda *a,**k:None, vn_now=lambda:date(2026,12,8),
                   table_has_col=lambda *a:True, urgent_box=lambda *a:False, qc_confirm=lambda *a:True,
                   stock_now=lambda:({"SKU-1":{"qty":5}},lambda code,cus:code),
                   stock_setting_mode=lambda:"warn", to_float=lambda v:float(v or 0))
    from datetime import datetime
    namespace["vn_now"]=lambda:datetime(2026,12,8)
    exec(compile(ast.Module([node],[]),str(APP),"exec"),namespace)
    rows=[dict(id=1,customer="A",po_no="P",item_code="SKU-1",qty=5,amount=500,status="open"),
          dict(id=2,customer="B",po_no="P",item_code="NEVER",qty=5,amount=700,status="open")]
    namespace[node.name](rows,selected=("A","P"))
    assert tables[0].iloc[0]["SL còn sau giao"]==2
    assert tables[1].iloc[0]["Tồn dự kiến sau giao"]==2
    assert accessed==[("Xác nhận giao hàng",False)]
    assert rows[0]["status"]=="open"
