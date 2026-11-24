import math


def po_batch_key(customer, number):
    return customer.strip().casefold(), number.strip().casefold()


def group_po_batch(rows, customers, selected_customer, parse_date, default_date):
    """Return groups for a multi-PO table, or [] for the existing single-PO flow."""
    names = {name.strip().casefold(): name for name in customers}
    file_customers = {r["customer"].strip().casefold() for r in rows if r["customer"].strip()}
    fallback = selected_customer or (next(iter(file_customers)) if len(file_customers) == 1 else "")
    identities = {po_batch_key(r["customer"] or fallback, r["po_no"])
                  for r in rows if r["po_no"]}
    if len(identities) < 2:
        return []

    groups = {}
    for i, row in enumerate(rows, 1):
        number = row["po_no"].strip()
        customer = row["customer"].strip() or fallback
        customer = names.get(customer.casefold(), "")
        if not number or not customer:
            raise ValueError(f"Multi PO · dòng hàng {i}: cần Số PO và Khách hàng trong danh mục.")
        key = po_batch_key(customer, number)
        group = groups.setdefault(key, dict(poNo=number, customer=customer, poDate="", items=[]))
        if row["po_date"]:
            date = parse_date([row["po_date"]])
            if not date:
                raise ValueError(f"PO {number} · dòng hàng {i}: ngày PO không hợp lệ.")
            if group["poDate"] and group["poDate"] != date.isoformat():
                raise ValueError(f"PO {number} · {customer}: có nhiều ngày PO khác nhau.")
            group["poDate"] = date.isoformat()
        qty, price = row["qty"], row["unit_price"]
        if not math.isfinite(qty) or qty <= 0 or not math.isfinite(price) or price < 0 or not math.isfinite(qty * price):
            raise ValueError(f"PO {number} · dòng hàng {i}: số lượng hoặc đơn giá không hợp lệ.")
        group["items"].append(dict(code=row["code"], name=row["name"], specs=row["specs"],
                                   qty=float(qty), price=float(price)))
    for group in groups.values():
        group["poDate"] = group["poDate"] or default_date
    return list(groups.values())
