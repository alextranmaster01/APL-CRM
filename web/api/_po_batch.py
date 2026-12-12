import math


def po_batch_key(customer, number):
    return customer.strip().casefold(), number.strip().casefold()


def group_po_batch(rows, customers, selected_customer, parse_date, default_date, *, force=False):
    """Return groups for a multi-PO table, or [] for the existing single-PO flow."""
    names = {name.strip().casefold(): name for name in customers}
    file_customers = {r["customer"].strip().casefold() for r in rows if r["customer"].strip()}
    fallback = selected_customer or (next(iter(file_customers)) if len(file_customers) == 1 else "")
    identities = {po_batch_key(r["customer"] or fallback, r["po_no"])
                  for r in rows if r["po_no"]}
    if not force and len(identities) < 2:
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

def group_po_batch_files(files, customers, selected_customer, parse_date, default_date):
    """All-or-nothing preview for explicitly selected, independent PO spreadsheets."""
    result, sources = [], {}
    for filename, rows in files:
        if not rows:
            raise ValueError(f"{filename}: không đọc được dòng hàng. Chưa tạo bản xem trước.")
        try:
            groups = group_po_batch(rows, customers, selected_customer, parse_date, default_date, force=True)
        except ValueError as error:
            raise ValueError(f"{filename}: {error}") from error
        for group in groups:
            key = po_batch_key(group["customer"], group["poNo"])
            if key in sources:
                raise ValueError(f"PO {group['poNo']} ({group['customer']}) xuất hiện ở cả "
                                 f"{sources[key]} và {filename}. Giữ một tệp cho mỗi PO để tránh trùng dòng.")
            sources[key] = filename
            result.append(dict(group, sourceFile=filename))
    return result
