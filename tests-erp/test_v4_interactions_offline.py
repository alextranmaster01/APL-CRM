"""Offline interaction regression for V4 home (no Streamlit Cloud or database writes)."""
from datetime import date
import pytest
from erp_v4_home import render_v4_home


class Rerun(Exception):
    pass


@pytest.fixture(autouse=True)
def _fake_pandas_for_ui_only(monkeypatch):
    """Pure UI tests run before runtime dependencies are installed in CI."""
    import importlib.util
    import types, sys
    if importlib.util.find_spec("pandas") is None:
        class DataFrame:
            def __init__(self, rows=None, *args, **kwargs):
                self.rows = rows
                self.columns = list(rows.keys()) if isinstance(rows, dict) else []
            def set_index(self, *args, **kwargs):
                return self
            def __setitem__(self, key, value):
                if key not in self.columns:
                    self.columns.append(key)
            def __contains__(self, key):
                return key in self.columns
        monkeypatch.setitem(sys.modules, "pandas", types.SimpleNamespace(DataFrame=DataFrame))


class MockStreamlit:
    def __init__(self, click=None):
        self.session_state={}
        self.click=click
        self.seen=[]
    def __enter__(self):
        return self
    def __exit__(self,*args):
        return False
    def container(self,*args,**kwargs):
        return self
    def expander(self,*args,**kwargs):
        return self
    def popover(self,*args,**kwargs):
        return self
    def text_input(self,*args,**kwargs):
        return ""
    def columns(self,spec,**kwargs):
        return [self]*(spec if isinstance(spec,int) else len(spec))
    def button(self,label,*args,**kw):
        key=kw.get("key")
        self.seen.append(("button",key))
        return key==self.click and not kw.get("disabled",False)
    def markdown(self,*args,**kwargs):
        pass
    def caption(self,*args,**kwargs):
        pass
    def warning(self,*args,**kwargs):
        pass
    def error(self,*args,**kwargs):
        pass
    def info(self,*args,**kwargs):
        pass
    def write(self,*args,**kwargs):
        pass
    def json(self,*args,**kwargs):
        pass
    def dataframe(self,*args,**kwargs):
        pass
    def line_chart(self,*args,**kwargs):
        pass
    def selectbox(self,label,options,*args,**kwargs):
        return options[kwargs.get("index",0)]
    def rerun(self):
        raise Rerun()


PAGES=("Trung tâm công việc","Kho hàng","Quản lý PO","Báo giá",
       "Tracking","Hóa đơn & Chứng từ","Dashboard","Người dùng")
BASE={
  "st":None,"user":{"full_name":"TEST USER","username":"test","role":"Giám đốc"},
  "pages":PAGES,
  "alerts":{"follow_today":[{"PO":"PO-1","Đối tác":"A","Hạn":"03/11/2026",
                              "__target_kind":"follow","__target_id":11}]},
  "customer_orders":[{"customer":"A","po_number":"PO-1","order_date":"2026-11-03","total_price":100}],
  "history":[{"customer":"A","po_number":"PO-1","date":"2026-11-03",
              "profit_vnd":10,"total_price_vnd":100}],
  "payments":[{"partner":"A","po_no":"PO-1","payment_status":"Chưa thu","amount":100}],
  "supplier_payments":[{"customer":"A","customer_po":"PO-1","status":"Chờ trả","amount_vnd_est":50}],
  "targets":[{"year":2026,"month":11,"target_vnd":200}],
  "tracking_rows":[{"partner":"A","po_no":"PO-1","order_type":"KH",
                    "status":"Shipping","eta":"2026-11-04","id":4}],
  "today":date(2026,11,3),"see_price":True,"see_cost":True,"can_pay_supplier":True,
  "data_errors":(),"notices":(),"drive_error":"",
}


def render(st):
    args={**BASE,"st":st}
    render_v4_home(**args)


def test_home_smoke_all_primary_cards_and_widgets_render():
    st=MockStreamlit()
    render(st)
    keys={key for kind,key in st.seen if kind == "button"}
    assert {f"v4_kpi_go_{i}" for i in range(6)}.issubset(keys)
    assert {"v4_kb_1_0", "v4_my_task_0", "v4_track_group_0",
            "v4_customer_0", "v4_chart_source", "v4_recent_po_open_0"}.issubset(keys)
    assert "_v4_drill" not in st.session_state
    assert st.session_state["_v4_full_alerts"] is False


def _click(key, **changes):
    st=MockStreamlit(click=key)
    with pytest.raises(Rerun):
        render_v4_home(**{**BASE, "st": st, **changes})
    assert "_v4_drill" not in st.session_state
    assert "_v4_dossier" not in st.session_state
    assert not st.session_state["_v4_full_alerts"]
    return st


@pytest.mark.parametrize("index,owner", [
    (0, "Quản lý PO"), (1, "Dashboard"), (2, "Dashboard"),
    (3, "Hóa đơn & Chứng từ"), (4, "Hóa đơn & Chứng từ"),
])
def test_finance_kpis_open_real_owning_tab(index, owner):
    st=_click(f"v4_kpi_go_{index}")
    assert st.session_state["_pending_nav"] == owner


def test_unverified_cash_kpi_is_disabled_not_fabricated():
    st=MockStreamlit(click="v4_kpi_go_5")
    render(st)
    assert "_pending_nav" not in st.session_state


def test_recent_po_opens_composite_hub_not_inline_detail():
    st=_click("v4_recent_po_open_0")
    assert st.session_state["_pending_unified_po"]==("A","PO-1")
    assert st.session_state["_pending_nav"]=="Kho hàng"


def test_customer_ranking_opens_po_owner_not_inline_dossier():
    st=_click("v4_customer_0")
    assert st.session_state["_pending_nav"]=="Quản lý PO"


def test_kanban_alert_opens_owner_and_preserves_exact_record():
    st=_click("v4_kb_1_0")
    assert st.session_state["_pending_nav"]=="Tracking"
    focus=st.session_state["_workflow_focus"]
    assert focus["po"]=="PO-1"
    assert focus["customer"]=="A"
    assert focus["kind"]=="follow"
    assert focus["group"]=="follow_today"


def test_workflow_opens_owner_without_inline_table():
    st=_click("v4_flow_go_2")
    assert st.session_state["_pending_nav"]=="Tracking"


# 600 deterministic interaction scenarios validating the new R1 contract.
# These checks use actual Python renderer and mocked Streamlit controls only;
# browser pixels, live credentials and database mutations are out of scope.
@pytest.mark.parametrize("case", range(100))
def test_acceptance_600_kpi_goes_to_verified_owner(case):
    index=case % 5
    owner=("Quản lý PO","Dashboard","Dashboard","Hóa đơn & Chứng từ",
           "Hóa đơn & Chứng từ")[index]
    st=_click(f"v4_kpi_go_{index}",
              user={"full_name":f"ROLE-{case}","role":"Giám đốc","username":"test"})
    assert st.session_state["_pending_nav"]==owner


@pytest.mark.parametrize("case", range(100))
def test_acceptance_600_customer_bar_no_detail_on_home(case):
    who=f"CUSTOMER-{case:03d}"
    row={"customer":who,"po_number":f"PO-{case}","order_date":"2026-11-03",
         "total_price":100+case}
    st=_click("v4_customer_0",customer_orders=[row])
    assert st.session_state["_pending_nav"]=="Quản lý PO"


@pytest.mark.parametrize("case", range(100))
def test_acceptance_600_workflow_routes_to_real_module(case):
    index=case%6
    st=_click(f"v4_flow_go_{index}")
    expected=("Báo giá","Quản lý PO","Tracking","Tracking","Tracking","Tracking")[index]
    assert st.session_state["_pending_nav"]==expected


@pytest.mark.parametrize("case", range(100))
def test_acceptance_600_sales_assignment_respects_customer_scope(case):
    is_mine=case%2==0
    st=MockStreamlit()
    render_v4_home(**{**BASE,"st":st,
        "user":{"full_name":"TEST SALE","username":"sales","role":"Sales"},
        "my_customers":("A",) if is_mine else (),
        "see_cost":False,"can_pay_supplier":False})
    buttons={key for kind,key in st.seen if kind=="button"}
    assert ("v4_my_task_0" in buttons) == is_mine


@pytest.mark.parametrize("case", range(100))
def test_acceptance_600_alert_goes_to_correct_po_and_customer(case):
    po=f"INDIVIDUAL-PO-{case:03d}"
    customer=f"CUSTOMER-{case%13}"
    alerts={"follow_today":[{"PO":po,"Đối tác":customer,"Hạn":"03/11/2026",
                             "__target_kind":"follow","__target_id":case+1}]}
    st=_click("v4_kb_1_0",alerts=alerts)
    focus=st.session_state["_workflow_focus"]
    assert st.session_state["_pending_nav"]=="Tracking"
    assert (focus["po"],focus["customer"],focus["kind"])==(po,customer,"follow")


@pytest.mark.parametrize("case", range(100))
def test_acceptance_600_recent_po_composite_identity(case):
    who=f"CLIENT-{case:03d}"
    po=f"SHARED-PO-{case%11:02d}"
    orders=[{"customer":who,"po_number":po,"order_date":"2026-11-03","total_price":100},
            {"customer":"OTHER","po_number":po,"order_date":"2026-10-01","total_price":900}]
    st=_click("v4_recent_po_open_0",customer_orders=orders)
    assert st.session_state["_pending_unified_po"]==(who,po)
    assert st.session_state["_pending_nav"]=="Kho hàng"
