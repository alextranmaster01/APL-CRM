"""V4 deterministic cross-module drilldown regression matrix.

These checks exercise real pure functions and source/UI contracts offline.
They do not claim logged-in browser E2E or access to the user's live DB.
"""
import ast
from pathlib import Path
import pytest
from datetime import date, timedelta
from erp_v4_drilldown import (
    display_rows, tracking_groups, read_only_dossier, safe_dossier_view,
    customer_revenue, sanitize_row, identity_for_row)
from erp_v4_home import monthly_totals, profit_kpi, _sparkline
from erp_po_hub import po_key

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("i", range(200))
def test_composite_po_identity_never_crosses_customers(i):
    no = f"COMMON-{i:03d}"
    a, b = f"ALPHA-{i}", f"BETA-{i}"
    order_rows = [
        {"customer": a, "po_number": no, "item_code": "A", "total_price": 1000},
        {"customer": b, "po_number": no, "item_code": "B", "total_price": 2000},
    ]
    a_rows = display_rows("db_customer_orders", order_rows, customer=a, po=no)
    b_rows = display_rows("db_customer_orders", order_rows, customer=b, po=no)
    assert len(a_rows)==len(b_rows)==1
    assert a_rows[0]["item_code"] == "A" and b_rows[0]["item_code"] == "B"
    dataset = {
        "db_customer_orders": order_rows,
        "crm_purchases": [
            {"customer": a, "po_no": no, "item_code": "STOCK-A"},
            {"customer": b, "po_no": no, "item_code": "STOCK-B"},
        ],
        "crm_payments": [
            {"partner": a, "po_no": no, "amount": 1000},
            {"partner": b, "po_no": no, "amount": 2000}
        ],
    }
    d = read_only_dossier(a,no,dataset)
    assert [r["item_code"] for r in d["related"]["crm_purchases"]] == ["STOCK-A"]
    assert [r["amount"] for r in d["related"]["crm_payments"]] == [1000]
    assert d["related"]["db_customer_orders"][0]["customer"] == a


@pytest.mark.parametrize("i", range(200))
def test_tracking_uses_validated_local_day_and_latest_customer_record(i):
    today = date(2026,11,3)
    no=f"TRACK-{i}"
    customer=f"CLIENT-{i}"
    status = ("Shipping","Delivered","Waiting","Ordered")[i%4]
    old = {"id": 1, "order_type":"KH", "partner":customer, "po_no":no,
           "status":"Waiting","eta":(today-timedelta(days=3)).isoformat()}
    new = {"id": 5, "order_type":"KH", "partner":customer, "po_no":no,
           "status":status, "eta":(today+timedelta(days=i%6)).isoformat()}
    not_customer = {"id": 8, "order_type":"NCC","partner":customer,"po_no":no,
                    "status":"Shipping","eta":today.isoformat()}
    groups=tracking_groups([old,new,not_customer],today=today)
    assert sum(len(v) for v in groups.values()) == 1
    expected = "Đã giao" if status=="Delivered" else "Đang giao" if status=="Shipping" else "Chờ giao"
    assert len(groups[expected])==1
    assert groups[expected][0]["id"]==5


@pytest.mark.parametrize("i",range(200))
def test_dated_finance_scope_ignores_undated_and_other_month(i):
    m=i%12+1
    customer=f"TEST-{i}"
    a={"customer":customer,"po_number":f"PO-{i}","order_date":f"2026-{m:02d}-03","total_price":1000+i}
    b={"customer":customer,"po_number":f"PO-{i}-OTHER","order_date":None,"total_price":999999}
    c={"customer":"OTHER","po_number":f"PO-{i}","order_date":"2025-01-03","total_price":999999}
    rows=display_rows("db_customer_orders",[a,b,c],year=2026,month=m,customer=customer)
    assert len(rows)==1 and rows[0]==a
    vals,unknown=monthly_totals([a,b,c],"order_date","total_price",2026)
    assert vals[m]==1000+i and unknown==1
    shares=customer_revenue([a,b,c],2026,m)
    assert shares==[(customer,1000+i)]


@pytest.mark.parametrize("i",range(200))
def test_po_dossier_unresolved_rows_remain_separate(i):
    customer=f"ACME-{i}"
    po=f"NUM-{i}"
    raw = {
        "crm_documents":[
            {"id":i+1,"customer":customer,"po_no":po,"doc_type":"INV"},
            {"id":i+2,"customer":"","po_no":po,"doc_type":"UNKNOWN"},
            {"id":i+3,"customer":f"OTHER-{i}","po_no":po,"doc_type":"INV"},
        ],
        "crm_tracking":[
            {"id":i+4,"partner":customer,"po_no":po,"order_type":"KH"},
            {"id":i+5,"partner":customer,"po_no":po,"order_type":"NCC"},
        ]
    }
    result=safe_dossier_view(read_only_dossier(customer,po,raw))
    assert len(result["related"]["crm_documents"])==1
    assert result["related"]["crm_documents"][0]["id"]==i+1
    assert result["unresolved_counts"]["crm_documents"]==1
    assert len(result["related"]["crm_tracking"])==1
    assert result["related"]["crm_tracking"][0]["id"]==i+4


@pytest.mark.parametrize("i",range(100))
def test_cross_tab_source_identity_uses_right_columns(i):
    name=f"KH-{i}"
    po=f"PO-{i}"
    for table,row in (
      ("db_customer_orders",{"customer":name,"po_number":po}),
      ("crm_shared_history",{"customer":name,"po_number":po}),
      ("crm_payments",{"partner":name,"po_no":po}),
      ("crm_supplier_payments",{"customer":name,"customer_po":po}),
      ("crm_tracking",{"partner":name,"po_no":po}),
    ):
        assert identity_for_row(table,row)==(name,po)
    assert po_key(name,po)!=po_key("OTHER",po)


@pytest.mark.parametrize("i",range(100))
def test_no_secret_exposure_in_dossier_and_no_fabricated_trend(i):
    row={"po_no":f"PO-{i}","pw_hash":"x","token_hash":"y",
         "refresh_token":"z","api_key":"q","total_price":i}
    safe=sanitize_row(row)
    assert set(safe)=={"po_no","total_price"}
    assert _sparkline([100+i])==""
    chart=_sparkline([i+100,i+200,i+300])
    assert "svg" in chart and "polyline" in chart


def test_visual_is_from_canonical_theme_and_buttons_have_real_handlers():
    from streamlit_glass_theme import STAGING_GLASS_CSS
    src=(ROOT/"erp_v4_home.py").read_text(encoding="utf-8")
    style=(ROOT/"erp_v4_style.py").read_text(encoding="utf-8")
    app="\n".join(_p.read_text(encoding="utf-8") for _p in [ROOT / "streamlit_app.py", *sorted((ROOT).glob("streamlit_tab_*.py"))])
    ast.parse(src)
    for marker in ("v4_kpi_go_", "v4_kb_", "v4_track_group_",
                   "v4_customer_", "_pending_unified_po"):
        assert marker in src, marker
    render = src.split("def render_v4_home(", 1)[1]
    assert "_render_drilldown(" not in render
    assert "_render_dossier(" not in render
    assert "_drill(st," not in render
    for token in ("--sti-navy:","--sti-royal:","--sti-electric:","--sti-cyan:",
                  "--sti-ok:","--sti-warn:","--sti-bad:"):
        assert token in STAGING_GLASS_CSS
    assert "V4 VISUAL STRONG HIERARCHY" in style
    assert "fetch_related=_v4_fetch_related" in app
    assert "tracking_rows=_v4_tracking" in app
    assert 'branch="main"' not in src


def test_cross_tab_lazy_loader_is_role_scoped():
    app="\n".join(_p.read_text(encoding="utf-8") for _p in [ROOT / "streamlit_app.py", *sorted((ROOT).glob("streamlit_tab_*.py"))])
    block=app.split("def _v4_fetch_related(table):",1)[1].split("_v4_errors =",1)[0]
    for identifier in ("crm_supplier_payments","crm_payments","crm_documents",
                       "db_customer_orders","crm_purchases","db_supplier_orders"):
        assert identifier in block
    assert 'if not allowed.get(table, False)' in block
    assert "return None" in block


def test_source_layers_never_write_business_data():
    for p in ("erp_v4_home.py","erp_v4_drilldown.py","erp_v4_style.py"):
        s=(ROOT/p).read_text(encoding="utf-8")
        for token in ("db_insert(", "db_update(", "db_delete(", ".insert(", ".update(", ".delete(", ".rpc("):
            assert token not in s, f"{p}: {token}"


@pytest.mark.parametrize("i",range(100))
def test_quote_revision_customer_po_links_require_exact_evidence(i):
    from erp_v4_drilldown import verified_quote_groups
    customer=f"CLIENT-{i}"
    quote=f"QUOTE-{i}"
    logs=[
        {"customer":customer,"quote_no":quote,"item_code":"A"},
        {"customer":customer,"quote_no":quote+"-R1","item_code":"B"},
        {"customer":customer,"quote_no":quote+"-R2","item_code":"C"},
        {"customer":"OTHER","quote_no":quote+"-R1","item_code":"D"},
    ]
    won=[
        {"customer":customer,"quote_no":quote,"quote_rev":quote+"-R1",
         "status":"won","po_no":f"PO-{i}-A, PO-{i}-B"},
        {"customer":"OTHER","quote_no":quote,"quote_rev":quote+"-R1",
         "status":"won","po_no":f"FOREIGN-{i}"},
        {"customer":customer,"quote_no":quote,"status":"lost",
         "po_no":f"INVALID-{i}"},
    ]
    result=verified_quote_groups(logs,won)
    by={(x["customer"],x["quote_no"]):x for x in result}
    assert by[(customer,quote)]["linked_pos"]==[]
    assert by[(customer,quote+"-R1")]["linked_pos"]==[f"PO-{i}-A",f"PO-{i}-B"]
    assert by[(customer,quote+"-R2")]["linked_pos"]==[]
    assert by[("OTHER",quote+"-R1")]["linked_pos"]==[f"FOREIGN-{i}"]
