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
