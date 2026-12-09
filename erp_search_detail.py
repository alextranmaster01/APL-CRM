"""Read-only item rows for the scoped ERP search."""

from erp_search_preview import _number, item_matches
from erp_global_search import key, projection

LABELS={
    "crm_quotations_log":"Báo giá", "db_customer_orders":"PO khách", "db_supplier_orders":"PO NCC",
    "crm_purchases":"Kho (giá tham chiếu)", "crm_items":"Danh mục hàng",
    "crm_item_aliases":"Mã hàng", "crm_tracking":"Tracking", "crm_repair_jobs":"Sửa chữa",
    "crm_project_items":"Dự án", "crm_shipment_lines":"Kiện hàng",
    "crm_customs_lines":"Tờ khai", "crm_misa_stock":"Tồn MISA",
    "crm_stock_moves":"Xuất nhập kho", "crm_stock_counts":"Kiểm kê"
}

def _s(x):
    return str(x).strip() if x is not None else ""

def detail_record(q,t,r,*,see_cost=False,see_price=False,linked=False):
    if t not in LABELS or (not linked and not item_matches(q,r)):
        return None
    not_item=not any(_s(r.get(k)) for k in ("item_code","sku","item_name","part_number","hev_code"))
    if not_item:
        return None
    supplier=t=="db_supplier_orders"
    d={"Mã item":_s(r.get("item_code") or r.get("sku") or r.get("part_number") or r.get("hev_code")),
       "Tên item":_s(r.get("item_name")), "Quy cách":_s(r.get("specs")),
       "Nguồn":LABELS[t], "Báo giá":_s(r.get("quote_no") or r.get("quote_ref")),
       "PO khách":_s(r.get("customer_po") if supplier else r.get("po_no") or r.get("po_number") or r.get("customer_po")),
       "PO NCC":_s((r.get("po_number") if supplier else r.get("supplier_po"))),
       "NCC":_s(r.get("supplier") or r.get("supplier_name")),
       "Khách hàng":_s(r.get("customer") or r.get("customer_name") or r.get("partner"))}
    if see_cost and t in {"crm_quotations_log","db_supplier_orders","crm_purchases","db_customer_orders"}:
        from erp_quote_import_cost import is_inventory_history
        vnd, rmb = _number(r.get("buying_price_vnd")), _number(r.get("buying_price_rmb"))
        if t == "crm_quotations_log" and is_inventory_history(r):
            vnd, rmb = (None if vnd == 0 else vnd), (None if rmb == 0 else rmb)
        d.update({"Giá mua (VND)":vnd, "Giá mua (RMB)":rmb})
    if see_price and t in {"crm_quotations_log","db_customer_orders"}:
        d["Giá bán (VND)"]=_number(r.get("unit_price"))
    return d


def linked_quote_pos(q,hits,fetch,visible,*,see_cost=False,see_price=False,limit=12):
    """Only read exact (customer, saved quote) pairs and keep the same line identity."""
    lookups={}
    for h in hits:
        if h.get("table")!="crm_quotations_log" or not h.get("direct",True):
            continue
        r=h.get("row",{})
        customer,number=_s(r.get("customer")),_s(r.get("quote_no"))
        if customer and number and detail_record(q,"crm_quotations_log",r):
            identity=key(r.get("item_code") or r.get("sku"))
            if identity:
                lookups.setdefault((customer,number),set()).add(identity)
    out=[]
    for (customer,number),items in list(lookups.items())[:limit]:
        try:
            orders=fetch("db_customer_orders",None,{"customer":customer,"quote_ref":number})
        except Exception:
            continue
        for r in orders:
            if (key(r.get("customer"))!=key(customer) or _s(r.get("quote_ref")).casefold()!=number.casefold()
                or key(r.get("item_code") or r.get("sku")) not in items
                or not r.get("po_number") or not visible("db_customer_orders",r)):
                continue
            d=detail_record(q,"db_customer_orders",r,see_cost=see_cost,see_price=see_price,linked=True)
            if d:
                out.append({"table":"db_customer_orders","page":"Quản lý PO","label":d["PO khách"],
                            "row":projection(r),"query":q,"direct":False,"detail":d})
    return out


def matched_details(hits):
    rows,entries,seen=[],[],set()
    for group in hits.values():
        for entry in group:
            _,kind,h=entry
            if kind!="record" or not h.get("detail"):
                continue
            row=h["detail"]
            fingerprint=tuple(row.items())
            if fingerprint not in seen:
                seen.add(fingerprint);rows.append(row); entries.append(entry)
    return rows,entries
