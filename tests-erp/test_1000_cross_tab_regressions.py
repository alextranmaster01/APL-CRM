"""1000 deterministic cross-tab regression cases. NO DB writes, NOT browser E2E.
Real E2E must separately test deployed Streamlit and isolated staging DB.
"""
import sys
from pathlib import Path
from datetime import date, timedelta
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from erp_po_hub import dossier, impact, quote_selection_from_stock, customer_identity
from erp_workflow import cross_customer_conflicts, po_customers_for_number, follow_delivery_alerts, action_queue

@pytest.mark.parametrize("i", range(100))
def test_001_100_anchor_preserves_all_items_same_po(i):
    po = f"PO-{i:05d}"
    rows = [{"id": i*10+j+1,"customer":"ACME","po_no":po,"qty":j+1} for j in range(3)]
    rows += [{"id":i*10+8,"customer":"OTHER","po_no":po,"qty":7},
             {"id":i*10+9,"customer":"ACME","po_no":po+"X","qty":8}]
    out=quote_selection_from_stock(rows,anchor_id=i*10+2)
    assert out["stock_ids"] == [i*10+1,i*10+2,i*10+3]
    assert out["mode"] == "all_po"

@pytest.mark.parametrize("i", range(100))
def test_101_200_tick_only_selected_items(i):
    rows=[{"id":i*10+j+1,"customer":"ACME","po_no":"P","qty":j+1} for j in range(4)]
    result=quote_selection_from_stock(rows,selected_ids=[i*10+4,i*10+2])
    assert result["stock_ids"]==[i*10+2,i*10+4]
    assert result["mode"]=="selected"

@pytest.mark.parametrize("i", range(100))
def test_201_300_cross_customer_selection_rejected(i):
    rows=[{"id":1,"customer":"A","po_no":str(i),"qty":1},
          {"id":2,"customer":"B","po_no":str(i),"qty":1}]
    with pytest.raises(ValueError):
        quote_selection_from_stock(rows, selected_ids=[1,2])

@pytest.mark.parametrize("i", range(100))
def test_301_400_invalid_quantity_rejected(i):
    bad = [0,-1,None,"invalid"][i%4]
    rows=[{"id":1,"customer":"A","po_no":f"P{i}","qty":bad}]
    with pytest.raises(ValueError):
        quote_selection_from_stock(rows,anchor_id=1)

@pytest.mark.parametrize("i", range(100))
def test_401_500_missing_po_prevents_quote(i):
    rows=[{"id":1,"customer":"A","po_no":["",None,"  "][i%3],"qty":2}]
    with pytest.raises(ValueError):
        quote_selection_from_stock(rows,anchor_id=1)

@pytest.mark.parametrize("i", range(100))
def test_501_600_unscoped_docs_never_assigned(i):
    po=f"P-{i}"
    data={"crm_purchases":[{"id":1,"customer":"A","po_no":po,"qty":1}],
          "crm_documents":[{"customer":"","po_no":po,"id":8},
                           {"customer":"B","po_no":po,"id":9}]}
    d=dossier("A",po,data)
    assert d["related"]["crm_documents"]==[]
    assert len(d["unresolved"]["crm_documents"])==1
    assert impact("A",po,data)["may_rename_stock_only"] is False

@pytest.mark.parametrize("i", range(100))
def test_601_700_linked_po_never_renamed_stock_only(i):
    po=f"PO-{i}"
    data={"crm_purchases":[{"id":1,"customer":"A","po_no":po,"qty":1}],
          "db_customer_orders":[{"customer":"A","po_number":po,"id":90}]}
    assert impact("A",po,data)["may_rename_stock_only"] is False

@pytest.mark.parametrize("i", range(100))
def test_701_800_cross_customer_duplicate_warning(i):
    po=f"PO-{i}"
    rows=[{"po_number":po,"customer":"A","item_code":"1"},
          {"po_number":po,"customer":"A","item_code":"2"},
          {"po_number":po,"customer":"B","item_code":"3"}]
    conflicts=cross_customer_conflicts(rows)
    assert len(conflicts)==1 and conflicts[0]["Số khách"]==2
    assert po_customers_for_number(rows,po,"A")==["B"]

@pytest.mark.parametrize("i", range(100))
def test_801_900_internal_customer_code_unambiguous(i):
    customers=[{"short_name":"A","cust_code":f"K{i:04d}"},
               {"short_name":"B","cust_code":"B001"}]
    assert customer_identity("A",customers)==f"K{i:04d}"
    with pytest.raises(ValueError):
        customer_identity("A",customers+[{"short_name":"A","cust_code":"OTHER"}])

@pytest.mark.parametrize("i", range(100))
def test_901_1000_tracking_follow_is_customer_scoped(i):
    po=f"PO-{i}"
    today=date(2026,11,3)
    due=today+timedelta(days=(i%12)-3)
    rows=[{"id":1,"customer":"A","po_no":po,"deadline":due.isoformat(),"status":"open"},
          {"id":2,"customer":"A","po_no":po,"deadline":due.isoformat(),"status":"delivered"},
          {"id":3,"customer":"B","po_no":po,"deadline":(today+timedelta(days=50)).isoformat(),"status":"open"}]
    alerts=follow_delivery_alerts(rows,today)
    found=[r for group in alerts.values() for r in group]
    expected=1 if (due-today).days<=7 else 0
    assert len(found)==expected
    assert all(r["Đối tác"]=="A" for r in found)
    actions=action_queue(alerts,{"Tracking","Hóa đơn & Chứng từ"})
    assert len(actions)==expected
