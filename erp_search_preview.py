"""Compact, read-only search previews from the authorized source rows."""
from decimal import Decimal, InvalidOperation
from math import isfinite
import unicodedata

ITEM_FIELDS = ("item_code", "item_name", "specs", "sku", "part_number", "hev_code", "imv_code", "model")

def _s(value):
    return str(value).strip() if value is not None else ""

def _key(value):
    text = unicodedata.normalize("NFD", _s(value).casefold().replace("đ", "d"))
    return "".join(c for c in text if c.isascii() and c.isalnum())

def item_matches(query, row):
    tokens = [_key(w) for w in _s(query).split() if _key(w)]
    values = [_key(row.get(f)) for f in ITEM_FIELDS]
    return bool(tokens and len("".join(tokens)) >= 2
                and all(any(token in value for value in values if value) for token in tokens))

def preview_unit_price(table, row, *, see_price=False):
    if not see_price or table != "db_customer_orders":
        return None
    return _number(row.get("unit_price"))

def _number(raw):
    try:
        value = Decimal(_s(raw))
        amount = float(value)
        return amount if value.is_finite() and isfinite(amount) else None
    except (InvalidOperation, OverflowError, TypeError, ValueError):
        return None

def po_sale_rows(query, groups, *, see_price=False, customer_visible=lambda name:True,
                 parse_day=lambda value:value, limit=12):
    if not see_price or not _key(query):
        return []
    rows = []
    for group in groups:
        if group.get("source") != "PO đã lưu" or not customer_visible(group.get("customer")):
            continue
        for line in group.get("rows") or ():
            if not item_matches(query, line):
                continue
            rows.append({
                "PO khách": group["number"], "Khách": group["customer"],
                "Mã item": _s(line.get("item_code")), "Tên item": _s(line.get("item_name")),
                "Ngày PO": parse_day(line["order_date"]) if line.get("order_date") else group.get("date"),
                "Đơn giá bán (VND)": preview_unit_price("db_customer_orders", line, see_price=see_price),
            })
    rows.sort(key=lambda x: _s(x["Ngày PO"]), reverse=True)
    return rows[:limit]

def global_sale_rows(records, *, parse_day=lambda value:value, limit=12):
    rows = []
    for hit in records:
        if hit.get("table") != "db_customer_orders" or "sale_preview" not in hit:
            continue
        r = hit.get("row", {})
        rows.append({"PO khách": _s(r.get("po_number")), "Khách": _s(r.get("customer")),
                     "Mã item": _s(r.get("item_code")), "Tên item": _s(r.get("item_name")),
                     "Ngày PO": parse_day(hit.get("sale_preview_date")),
                     "Đơn giá bán (VND)": hit["sale_preview"]})
    rows.sort(key=lambda x: _s(x["Ngày PO"]), reverse=True)
    return rows[:limit]

def purchase_preview(table, row, *, see_cost=False):
    """Stored purchase unit prices, never a sale's cost inferred from another record."""
    if not see_cost or table not in {"db_supplier_orders", "crm_purchases"}:
        return None
    vnd, rmb = (_number(row.get(f)) for f in ("buying_price_vnd", "buying_price_rmb"))
    if vnd is None and rmb is None:
        return None
    ncc = table == "db_supplier_orders"
    return {
        "Mã item": _s(row.get("item_code") or row.get("sku")),
        "Tên item": _s(row.get("item_name")),
        "PO khách": _s(row.get("customer_po") if ncc else row.get("po_no")),
        "PO NCC": _s(row.get("po_number")) if ncc else "",
        "NCC": _s(row.get("supplier") if ncc else row.get("supplier_name")),
        "Ngày mua": _s(row.get("order_date") if ncc else row.get("po_date") or row.get("created_at")),
        "Nguồn giá": "PO NCC" if ncc else "Kho (tham chiếu)",
        "Đơn giá mua (VND)": vnd,
        "Đơn giá mua (RMB)": rmb,
    }

def _latest_buys(rows, parse_day, limit):
    result = [{**r, "Ngày mua": parse_day(r["Ngày mua"])} for r in rows]
    result.sort(key=lambda r: _s(r["Ngày mua"]), reverse=True)
    return result[:limit]

def global_buy_rows(records, *, parse_day=lambda value:value, limit=12):
    return _latest_buys((h["buy_preview"] for h in records
                        if h.get("table") in {"db_supplier_orders", "crm_purchases"} and h.get("buy_preview")),
                        parse_day, limit)

def po_buy_rows(query, groups, *, see_cost=False, customer_visible=lambda name:True,
                parse_day=lambda value:value, limit=12):
    if not see_cost or not _key(query):
        return []
    rows = []
    for g in groups:
        po, customer = _s(g.get("number")).casefold(), _s(g.get("customer")).casefold()
        if not po or not customer or not customer_visible(g.get("customer")):
            continue
        for r in g.get("suppliers") or ():
            if (_s(r.get("customer")).casefold(), _s(r.get("customer_po")).casefold()) != (customer, po):
                continue
            if item_matches(query, r) and (price := purchase_preview("db_supplier_orders", r, see_cost=True)):
                rows.append(price)
    return _latest_buys(rows, parse_day, limit)

def render_buy_preview(st, pd, rows):
    if not rows:
        return
    st.caption("Xem nhanh đơn giá mua đã lưu · Giá kho chỉ để tham chiếu")
    table = pd.DataFrame(rows)
    columns = ["Mã item", "Đơn giá mua (VND)", "Đơn giá mua (RMB)", "Nguồn giá",
               "NCC", "PO NCC", "PO khách", "Ngày mua", "Tên item"]
    columns = [c for c in columns if (table[c].notna() & table[c].ne("")).any()]
    config = {c: st.column_config.NumberColumn(format="localized") for c in ("Đơn giá mua (VND)", "Đơn giá mua (RMB)")}
    config["Ngày mua"] = st.column_config.DateColumn(format="DD/MM/YYYY")
    st.dataframe(table[columns], hide_index=True, width="stretch", column_config=config)
