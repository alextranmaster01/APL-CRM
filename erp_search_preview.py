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
    try:
        value = Decimal(_s(row.get("unit_price")))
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
