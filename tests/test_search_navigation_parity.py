import ast
from pathlib import Path
from types import SimpleNamespace

APP=Path("streamlit_app.py").read_text(encoding="utf-8")
TREE=ast.parse(APP)

def nav(state):
    f={"search_clear","_gsearch_go","_gsearch_cancel_on_page_change"}
    ns={"st":SimpleNamespace(session_state=state),"safe_str":lambda x:str(x or ""),"NAV_PAGES":["Báo giá","Kho hàng","Quản lý PO"]}
    exec(compile(ast.Module([n for n in TREE.body if isinstance(n,ast.FunctionDef) and n.name in f],[]),"streamlit_app.py","exec"),ns)
    return ns

def test_clear_restores_prior_quote_view_and_keeps_draft():
    state={"main_nav":"Báo giá","quote_view_mode":"create","gsearch":"QA-1","quote_df":object(),"_page_search_keys":{"Báo giá":{"qh_f":"Tìm"}}}
    draft=state["quote_df"]
    api=nav(state)
    api["_gsearch_go"]()
    state["quote_view_mode"]="history"
    api["search_clear"]("qh_f")
    assert state["quote_view_mode"]=="create"
    assert state["quote_df"] is draft
    assert state["gsearch"]==""
    assert not state.get("_gsearch_origin")

def test_changing_tab_cancels_old_query_and_keeps_target_filter():
    state={"main_nav":"Kho hàng","gsearch":"QA-1","_page_search_keys":{"Kho hàng":{"stock_q":"X"},"Báo giá":{"quote_q":"X"}},"quote_q":"KEEP"}
    api=nav(state)
    api["_gsearch_go"]()
    api["_gsearch_cancel_on_page_change"](state,"Báo giá")
    assert state["gsearch"]==""
    assert state["stock_q"]==""
    assert state["quote_q"]=="KEEP"

def test_escape_search_uses_same_clear_control_as_click():
    assert "crm-search-escape" in APP
    assert 'key="gs_header_clear", on_click=search_clear' in APP
    assert "cancel.click();" in APP
