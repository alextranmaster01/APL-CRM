from erp_global_search import search
from erp_search_view import build, view_row

def test_exact_historical_po_resolves_only_visible_customer_and_uid():
    db={
      "crm_po_aliases":[{"customer_key":"A", "alias_po":"TAM-12", "po_uid":"1"},
                        {"customer_key":"B", "alias_po":"TAM-12", "po_uid":"2"},
                        {"customer_key":"A", "alias_po":"TAM12", "po_uid":"3"}],
      "crm_po_registry":[{"customer_key":"A", "current_po":"FINAL-1", "po_uid":"1"},
                         {"customer_key":"B", "current_po":"FINAL-2", "po_uid":"2"},
                         {"customer_key":"A", "current_po":"FINAL-3", "po_uid":"3"}],
      "db_customer_orders":[{"customer":"A","po_number":"FINAL-1","item_code":"P"},
                            {"customer":"B","po_number":"FINAL-2","item_code":"P"},
                            {"customer":"A","po_number":"FINAL-3","item_code":"P"},
                            {"customer":"A","po_number":"UNRELATED","item_code":"P"}],
    }
    fetch=lambda t:db.get(t,[])
    hits=search("tam-12",fetch,{"Quản lý PO"},scope="Quản lý PO",visible=lambda t,r:r.get("customer")=="A")
    assert [(h["row"]["customer"],h["row"]["po_number"],h["renamed_from"]) for h in hits["PO khách"]]==[("A","FINAL-1","TAM-12")]
    entry=(hits["PO khách"][0]["label"],"record",hits["PO khách"][0])
    exact, groups=build("tam-12",{"🔎 PO khách":[entry]})
    assert exact and "TAM-12" in view_row(entry,"PO khách")["Nội dung"]

def test_alias_lookup_not_used_outside_po_or_warehouse():
    fetched=[]
    def fetch(t):
        fetched.append(t); return []
    assert search("TAM-12",fetch,{"Quản lý PO","Tracking"},scope="Tracking")=={}
    assert not {"crm_po_registry","crm_po_aliases"} & set(fetched)

def test_same_current_po_number_under_distinct_customers_is_not_deduplicated():
    hs=[{"table":"db_customer_orders","page":"Quản lý PO","direct":True,"row":{"customer":x,"po_number":"NEW"},"renamed_from":"OLD"} for x in ("A","B")]
    _, groups = build("OLD",{"🔎 PO khách":[("NEW · "+h["row"]["customer"],"record",h) for h in hs]})
    assert groups[0][2]==2
