from erp_search_preview import po_sale_rows, preview_unit_price

def test_read_exact_item_price_not_po_total_or_other_item():
    g = dict(number="PO-7", customer="A", source="PO đã lưu", rows=[
        dict(item_code="ABC-123", item_name="Máy", unit_price="12000.25", total_price=24000.5, qty=2),
        dict(item_code="OTHER", unit_price=99999),
    ])
    result = po_sale_rows("abc123", [g], see_price=True, customer_visible=lambda c:c=="A")
    assert len(result) == 1
    assert result[0]["Đơn giá bán (VND)"] == 12000.25
    assert not po_sale_rows("PO-7", [g], see_price=True)

def test_pricing_permission_and_legacy_source():
    row = dict(item_code="ABC-123", unit_price=500)
    g = dict(number="PO-7", customer="B", source="PO đã lưu", rows=[row])
    assert not po_sale_rows("ABC-123", [g], see_price=False)
    assert not po_sale_rows("ABC-123", [g], see_price=True, customer_visible=lambda c:c=="A")
    assert not po_sale_rows("ABC-123", [{**g,"source":"Chỉ PO NCC"}], see_price=True)
    assert preview_unit_price("db_supplier_orders", row, see_price=True) is None

def test_zero_is_distinct_from_missing_and_nonfinite_price():
    for value, expected in ((0,0), ("0",0), (None,None), ("",None), ("NaN",None), ("inf",None)):
        assert preview_unit_price("db_customer_orders", {"unit_price":value, "total_price":9999}, see_price=True) == expected
    assert preview_unit_price("db_customer_orders", {"unit_price":500}, see_price=False) is None

def test_two_customers_with_same_po_keep_separate_prices():
    entries = [dict(number="PO-7", customer=c, source="PO đã lưu", rows=[dict(item_code="ABC-123", unit_price=p)]) for c,p in (("A",50),("B",75))]
    assert {(row["Khách"],row["Đơn giá bán (VND)"]) for row in po_sale_rows("ABC-123", entries, see_price=True)} == {("A",50),("B",75)}

def test_global_preview_applies_scope_before_publishing_price_and_only_to_real_item_hits():
    from erp_global_search import search
    from erp_search_preview import global_sale_rows
    rows = [
        dict(po_number="PO-1", customer="A", item_code="ITEM-1", unit_price=90, order_date="2026-12-08"),
        dict(po_number="PO-1", customer="B", item_code="ITEM-1", unit_price=191),
        dict(po_number="PO-1", customer="A", item_code="OTHER", unit_price=599),
    ]
    fetch = lambda table:rows if table=="db_customer_orders" else []
    def run(q, see_price):
        hits = search(q, fetch, ["Quản lý PO"], visible=lambda table, row:row["customer"]=="A", see_price=see_price)
        return [hit for records in hits.values() for hit in records]
    assert global_sale_rows(run("ITEM-1", False)) == []
    assert global_sale_rows(run("PO-1", True)) == []
    result = global_sale_rows(run("ITEM-1", True))
    assert [(r["PO khách"],r["Khách"],r["Đơn giá bán (VND)"]) for r in result] == [("PO-1","A",90)]
    assert result[0]["Ngày PO"] == "2026-12-08"

def test_purchase_preview_uses_only_authorized_stored_unit_prices():
    from erp_global_search import search
    from erp_search_preview import global_buy_rows
    orders = [
        dict(po_number="NCC-1", customer_po="PO-1", customer="A", supplier="Supplier A",
             item_code="Vòi phun 3510", buying_price_vnd=87000, buying_price_rmb=18, total_vnd=870000),
        dict(po_number="NCC-2", customer_po="PO-1", customer="B", supplier="Supplier B",
             item_code="Vòi phun 3510", buying_price_vnd=999999),
        dict(po_number="NCC-1", customer_po="PO-1", customer="A", supplier="Supplier A",
             item_code="Không liên quan", buying_price_vnd=777777),
    ]
    stock = [dict(po_no="KHO-1",customer="A",supplier_name="Supplier Kho",
                  item_code="Vòi phun 3510", buying_price_vnd=95000, po_date="2026-11-01")]
    def run(perms, pages):
        hits = search("Vòi phun 3510", lambda t:{"db_supplier_orders":orders,"crm_purchases":stock}.get(t,[]),
                      pages, see_cost=perms, visible=lambda t,r:r.get("customer")=="A")
        return [h for matches in hits.values() for h in matches]
    assert global_buy_rows(run(False, ["Quản lý PO","Kho hàng"])) == []
    ncc = global_buy_rows(run(True, ["Quản lý PO"]))
    assert len(ncc) == 1 and ncc[0]["Đơn giá mua (VND)"] == 87000
    assert ncc[0]["Đơn giá mua (RMB)"] == 18 and ncc[0]["PO NCC"] == "NCC-1"
    assert {r["Nguồn giá"] for r in global_buy_rows(run(True, ["Quản lý PO","Kho hàng"]))} == {"PO NCC","Kho (tham chiếu)"}

def test_po_local_preview_never_labels_another_customer_cost_as_this_po():
    from erp_search_preview import po_buy_rows
    shared = dict(item_code="3510", customer_po="PO-1", buying_price_rmb=10, buying_price_vnd=None, total_vnd=400)
    group = dict(number="PO-1", customer="A", suppliers=[
        {**shared, "customer":"B","po_number":"B-8"},
        {**shared, "customer":"A","po_number":"A-1"},
        {**shared, "customer":"A","po_number":"A-2","customer_po":"PO-2"},
    ])
    assert po_buy_rows("3510", [group], see_cost=False) == []
    assert po_buy_rows("3510", [group], see_cost=True, customer_visible=lambda c:False) == []
    b = po_buy_rows("3510", [group], see_cost=True)
    assert len(b) == 1 and b[0]["PO NCC"] == "A-1"
    assert b[0]["Đơn giá mua (RMB)"] == 10
    assert b[0]["Đơn giá mua (VND)"] is None

def test_valid_zero_or_blank_in_purchase_price():
    from erp_search_preview import purchase_preview
    assert purchase_preview("db_customer_orders", {"buying_price_vnd":1}, see_cost=True) is None
    assert purchase_preview("db_supplier_orders", {"buying_price_vnd":0}, see_cost=True)["Đơn giá mua (VND)"] == 0
    assert purchase_preview("db_supplier_orders", {"total_vnd":12345}, see_cost=True) is None

def test_purchase_preview_renders_price_currency_and_source_without_expanding_history():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_string("""
import pandas as pd
import streamlit as st
from datetime import date
from erp_search_preview import purchase_preview, render_buy_preview
r = purchase_preview("db_supplier_orders", {"item_code":"3510","buying_price_vnd":3500,"po_number":"NCC-1"}, see_cost=True)
r["Ngày mua"] = date(2026,11,22)
render_buy_preview(st, pd, [r])
""").run()
    assert not at.exception
    data = at.dataframe[0].value
    assert data.loc[0,"Nguồn giá"] == "PO NCC"
    assert data.loc[0,"Đơn giá mua (VND)"] == 3500
    assert "Đơn giá mua (RMB)" not in data
