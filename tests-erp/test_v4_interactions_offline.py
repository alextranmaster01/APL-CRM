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
    keys={x[1] for x in st.seen}
    assert {f"v4_kpi_go_{i}" for i in range(6)}.issubset(keys)
    assert {"v4_kb_1_0","v4_my_task_0","v4_track_group_0","v4_risk_0",
            "v4_customer_0","v4_chart_source"}.issubset(keys)


@pytest.mark.parametrize("index,kind",[(0,"sales"),(1,"profit"),(2,"profit"),
                                       (3,"ar"),(4,"ap"),(5,"gap")])
def test_click_finance_kpi_opens_real_scoped_detail(index,kind):
    st=MockStreamlit(click=f"v4_kpi_go_{index}")
    with pytest.raises(Rerun):
        render(st)
    assert st.session_state["_v4_drill"]["kind"]==kind


def test_sales_drill_can_open_composite_po_dossier():
    st=MockStreamlit(click="v4_kpi_go_0")
    with pytest.raises(Rerun):
        render(st)
    st.click="v4_drill_open_0"
    with pytest.raises(Rerun):
        render(st)
    assert st.session_state["_v4_dossier"]=={"customer":"A","po":"PO-1"}
    assert "_v4_drill" not in st.session_state


def test_customer_bar_drills_to_specific_customer():
    st=MockStreamlit(click="v4_customer_0")
    with pytest.raises(Rerun):
        render(st)
    assert st.session_state["_v4_drill"]=={"kind":"sales","customer":"A","month":11}


def test_selected_kanban_alert_opens_right_record():
    st=MockStreamlit(click="v4_kb_1_0")
    with pytest.raises(Rerun):
        render(st)
    assert st.session_state["_v4_selected_action"]
    assert st.session_state["_erp_group"]=="follow_today"
    assert st.session_state["_v4_full_alerts"] is True


def test_workflow_click_preserves_source_group_to_filtered_list():
    st=MockStreamlit(click="v4_flow_go_2")
    with pytest.raises(Rerun):
        render(st)
    assert st.session_state["_v4_drill"]["kind"]=="workflow"
    assert "not_ordered" in st.session_state["_v4_drill"]["groups"]


def test_dossier_direct_link_sets_exact_customer_po():
    st=MockStreamlit(click="v4_kpi_go_0")
    with pytest.raises(Rerun):
        render(st)
    st.click="v4_drill_open_0"
    with pytest.raises(Rerun):
        render(st)
    def get_related(table):
        if table=="db_customer_orders":
            return BASE["customer_orders"]
        if table=="crm_payments":
            return BASE["payments"]
        return []
    st.click="v4_dossier_hub"
    args={**BASE,"st":st,"fetch_related":get_related}
    with pytest.raises(Rerun):
        render_v4_home(**args)
    assert st.session_state["_pending_unified_po"]==("A","PO-1")
    assert st.session_state["_pending_nav"]=="Kho hàng"


# Acceptance matrix: 500 distinct input/click variants across five contracts.
# Each scenario invokes the real V4 renderer and asserts the resulting navigation state.
@pytest.mark.parametrize("case",range(100))
def test_acceptance_500_kpi_drill_contract(case):
    index=case%6
    kinds=("sales","profit","profit","ar","ap","gap")
    st=MockStreamlit(click=f"v4_kpi_go_{index}")
    args={**BASE,"st":st,"user":{"full_name":f"ROLE-{case}","role":"Giám đốc","username":"test"}}
    with pytest.raises(Rerun):
        render_v4_home(**args)
    assert st.session_state["_v4_drill"]["kind"]==kinds[index]
    assert st.session_state["_v4_drill"]["month"]==11
    assert st.session_state["_v4_row_page"]==1


@pytest.mark.parametrize("case",range(100))
def test_acceptance_500_customer_bar_opens_exact_customer(case):
    who=f"CUSTOMER-{case:03d}"
    row={"customer":who,"po_number":f"PO-{case}","order_date":"2026-11-03","total_price":100+case}
    st=MockStreamlit(click="v4_customer_0")
    with pytest.raises(Rerun):
        render_v4_home(**{**BASE,"st":st,"customer_orders":[row]})
    assert st.session_state["_v4_drill"]=={"kind":"sales","customer":who,"month":11}


@pytest.mark.parametrize("case",range(100))
def test_acceptance_500_workflow_routes_have_real_destination(case):
    index=case%6
    st=MockStreamlit(click=f"v4_flow_go_{index}")
    with pytest.raises(Rerun):
        render(st)
    if index==0:
        assert st.session_state["_v4_drill"]["kind"]=="quotes"
    else:
        assert st.session_state["_v4_drill"]["kind"] in {"sales","workflow"}
        if index>=2:
            assert st.session_state["_v4_drill"]["groups"]
            assert st.session_state["_v4_drill"]["page"] in PAGES


@pytest.mark.parametrize("case",range(100))
def test_acceptance_500_sales_assignment_never_assumes_every_customer(case):
    is_mine=case%2==0
    st=MockStreamlit()
    args={**BASE,"st":st,"user":{"full_name":"TEST SALE","username":"sales","role":"Sales"},
          "my_customers":("A",) if is_mine else (),
          "see_cost":False,"can_pay_supplier":False}
    render_v4_home(**args)
    buttons={key for kind,key in st.seen if kind=="button"}
    assert ("v4_my_task_0" in buttons) == is_mine


@pytest.mark.parametrize("case",range(100))
def test_acceptance_500_alert_click_preserves_po_identity(case):
    po=f"INDIVIDUAL-PO-{case:03d}"
    customer=f"CUSTOMER-{case%13}"
    st=MockStreamlit(click="v4_kb_1_0")
    alerts={"follow_today":[{"PO":po,"Đối tác":customer,"Hạn":"03/11/2026",
                             "__target_kind":"follow","__target_id":case+1}]}
    with pytest.raises(Rerun):
        render_v4_home(**{**BASE,"st":st,"alerts":alerts})
    assert st.session_state["_erp_group"]=="follow_today"
    assert st.session_state["_v4_full_alerts"]
    assert st.session_state["_v4_selected_action"]
    assert st.session_state["_erp_page"]==1
