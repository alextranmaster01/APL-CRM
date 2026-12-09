from decimal import Decimal
from erp_po_internal_reconciliation import baseline, receipts, paid_ncc, result, render

ROW={"Item code":"A","Item name":"Motor","Specs":"A1","Q'ty":2,"Total price(VND)":7000000,
     "Total buying price(VND)":3000000, "AP total price(VND)":6000000,"Thuế NK %":10,"VAT %":8,
     "Payback %":50,"Transportation":0,"Profit(VND)":1013454.545,"Import tax(%)":604545.455,"VAT":532000}
PO={"quote_ref":"APL-1-R2","customer":"Khách A","item_code":"A","item_name":"Motor","specs":"A1","qty":1}
LOG={"history_id":"v2","customer":"Khách A","quote_no":"APL-1-R2","config_data":{"entity":"APL","full_data":[ROW]}}
PAY={"id":7,"po_no":"PO-1","partner":"Khách A","invoice_no":"HD1","amount":7000000}
DOC={"entity":"APL","po_no":"PO-1","customer":"Khách A","doc_no":"HD1","doc_type":"HD"}
R={"id":9,"payment_id":7,"po_no":"PO-1","partner":"Khách A","amount_vnd":5000000,"receipt_date":"2026-12-01"}
SUP={"po_number":"S1","customer_po":"PO-1","customer":"Khách A","supplier":"NCC"}
PAY_NCC={"id":11,"supplier_po":"S1","supplier":"NCC","customer_po":"PO-1","customer":"Khách A","status":"Đã trả","paid_date":"01/12/2026","amount_vnd_paid":2200000}
def test_partial_keeps_r2_even_if_r3_exists():
    r3={**LOG,"history_id":"v3","quote_no":"APL-1-R3","config_data":{"entity":"APL","full_data":[{**ROW,"Total price(VND)":9900000}]}}
    x=baseline([PO],[LOG,r3])
    assert (x["entity"],x["profit"],x["revs"])==("APL",645000,("APL-1-R2",))
def test_refuse_ambiguous_revision_or_entity():
    assert baseline([PO],[LOG,{**LOG,"history_id":"v2-copy"}]) is None
    x={**PO,"quote_ref":"NEXGA-1-R2"}
    l={**LOG,"quote_no":"NEXGA-1-R2","config_data":{**LOG["config_data"],"entity":"NEXGA"}}
    assert baseline([PO,x],[LOG,l]) is None
    assert baseline([PO,PO,PO],[LOG]) is None
def test_receipts_require_scope_and_exclude_void_and_unallocated():
    out=receipts("Khách A","PO-1","APL",[PAY],[R,{**R,"id":10,"deleted":True},{**R,"id":11,"payment_id":None}],[DOC])
    assert (out["received"],out["invoice_balance"])==(5000000,2000000)
    assert receipts("Khách A","PO-1","APL",[PAY],[R],[DOC,{**DOC,"entity":"NEXGA"}]) is None
    assert receipts("Khách A","PO-1","APL",[PAY],[{**R,"partner":"Khách B"}],[DOC]) is None
def test_no_supplier_duplicate_or_shared_po_attribution():
    assert paid_ncc("Khách A","PO-1",[SUP],[PAY_NCC,PAY_NCC])==2200000
    assert paid_ncc("Khách A","PO-1",[SUP,{**SUP,"customer_po":"PO-2"}],[PAY_NCC]) is None
def test_actual_and_cash_require_explicit_complete_values():
    z=result(7000000,5510000,700000,500000,5000000,5510000,0)
    assert z=={"actual":Decimal(1290000),"cash":Decimal(-510000)}
    assert result(7000000,5510000,700000,None,5000000,5510000,None)=={"actual":None,"cash":None}
def test_no_financial_load_without_permission_or_open_panel():
    def spill(): raise AssertionError("hidden data read")
    class UI:
        def toggle(self,*a,**k): return False
    assert not render(UI(),spill,allowed=True)
    assert not render(object(),spill,allowed=False)
