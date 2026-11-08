"""V4 drilldown: read-only, role-gated record grouping and PO dossier.

Navigation never guesses that identical PO numbers refer to the same customer.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import date, datetime
from typing import Iterable, Mapping
from erp_po_hub import dossier as unified_dossier, po_key


def text(v):
    return str(v or "").strip()


def number(v):
    try:
        return float(str(v or "0").replace(",", ""))
    except (ValueError, TypeError):
        return 0.0


def parse_day(v):
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(text(v)[:10], fmt).date()
        except ValueError:
            pass
    return None


def identity_for_row(table, row):
    fields = {
        "db_customer_orders": ("customer", "po_number"),
        "crm_shared_history": ("customer", "po_number"),
        "crm_payments": ("partner", "po_no"),
        "crm_supplier_payments": ("customer", "customer_po"),
        "crm_tracking": ("partner", "po_no"),
        "crm_documents": ("customer", "po_no"),
    }
    cols = fields.get(table)
    if cols is None:
        return "", ""
    who, po = text(row.get(cols[0])), text(row.get(cols[1]))
    # Historical cost records have used several explicit PO header names.
    # A fallback is safe only with the customer key still present.
    if table == "crm_shared_history" and not po:
        po = text(row.get("customer_po") or row.get("po_no"))
    return who, po


def display_rows(table, rows, *, year=None, month=None, customer="", po="", max_rows=None):
    """Return verified, scoped detail records; no fuzzy PO-only matching."""
    if table not in {"db_customer_orders", "crm_shared_history", "crm_payments",
                     "crm_supplier_payments", "crm_tracking", "crm_documents"}:
        return []
    result = []
    for r in rows or ():
        who, number_po = identity_for_row(table, r)
        if customer and po and po_key(who, number_po) != po_key(customer, po):
            continue
        if customer and not po and po_key(who, "x")[0] != po_key(customer, "x")[0]:
            continue
        if year is not None and table in ("db_customer_orders", "crm_shared_history"):
            d = parse_day(r.get("order_date") if table == "db_customer_orders" else r.get("date"))
            if d is None or d.year != year or (month is not None and d.month != month):
                continue
        result.append(dict(r))
        if max_rows is not None and len(result) >= max_rows:
            break
    return result


def customer_revenue(rows: Iterable[Mapping], year, month):
    totals = defaultdict(float)
    for row in rows or ():
        d = parse_day(row.get("order_date"))
        who = text(row.get("customer"))
        if d is not None and (d.year, d.month) == (year, month) and who:
            totals[who] += number(row.get("total_price"))
    return sorted(totals.items(), key=lambda r: (-r[1], r[0].casefold()))


def tracking_groups(rows, today=None):
    """Deduplicate customer PO statuses, preserve a single latest source row."""
    today = today or date.today()
    groups = {}
    for row in rows or ():
        if text(row.get("order_type")).upper() not in {"KH", "CUSTOMER"}:
            continue
        customer, po = identity_for_row("crm_tracking", row)
        key = po_key(customer, po)
        if not all(key):
            continue
        candidate = dict(row)
        previous = groups.get(key)
        # Prefer the largest ID when both IDs are comparable; otherwise source order.
        if previous is None:
            groups[key] = candidate
        else:
            try:
                newest = float(candidate.get("id"))
                older = float(previous.get("id"))
            except (TypeError, ValueError):
                newest, older = 1.0, 0.0
            if newest >= older:
                groups[key] = candidate
    by = {"Đã giao": [], "Đang giao": [], "Chờ giao": [], "Quá hạn": []}
    for row in groups.values():
        status = text(row.get("status")).casefold()
        due = parse_day(row.get("eta"))
        if status == "delivered":
            grp = "Đã giao"
        elif due and due < today:
            grp = "Quá hạn"
        elif status in {"shipping", "shipped", "in transit", "in_transit"}:
            grp = "Đang giao"
        else:
            grp = "Chờ giao"
        by[grp].append(row)
    return by


def read_only_dossier(customer, po, datasets):
    """Reuse ERP matching, including explicit multi-PO documents of same customer."""
    import re
    result = unified_dossier(customer, po, datasets)
    desired = po_key(customer, po)
    existing = result["related"]["crm_documents"]
    for doc in datasets.get("crm_documents", []) or []:
        if po_key(doc.get("customer"), po)[0] != desired[0]:
            continue
        linked = [po_key(customer, x)[1] for x in re.split(r"[;,]", text(doc.get("po_no")))]
        if desired[1] in linked and not any(x.get("id") == doc.get("id") for x in existing):
            existing.append(dict(doc))
    return result


def sanitize_row(row):
    """Hide operational/auth secrets even in an authorized dossier."""
    banned = {"pw_hash", "token_hash", "password", "secret", "refresh_token",
              "access_token", "api_key", "client_secret", "authorization"}
    return {k: v for k, v in row.items() if k.casefold() not in banned}


def safe_dossier_view(d):
    related = {table: [sanitize_row(r) for r in records]
               for table, records in d["related"].items()}
    return {
        "customer": d["customer"], "po": d["po"],
        "related": related,
        "unresolved_counts": {table: len(rows) for table, rows in d["unresolved"].items()},
    }


def verified_quote_groups(logs, outcomes):
    """Quote -> item lines -> customer PO links, without PO-number-only inference.

    A won outcome may reference multiple customer POs, so split its PO list
    and require exact customer identity. Quote revisions do not create
    fictional PO links for an unrelated customer.
    """
    import re
    groups = {}
    for row in logs or ():
        customer, quote = text(row.get("customer")), text(row.get("quote_no"))
        if not customer or not quote:
            continue
        key = (customer.casefold(), quote.casefold())
        block = groups.setdefault(key, {
            "customer": customer, "quote_no": quote, "items": [], "linked_pos": []
        })
        block["items"].append(dict(row))
    for item in groups.values():
        cust, quote = item["customer"], item["quote_no"]
        quote_base = re.sub(r"-R\d+$", "", quote, flags=re.IGNORECASE).casefold()
        pairs = {}
        for row in outcomes or ():
            if text(row.get("customer")).casefold() != cust.casefold():
                continue
            if text(row.get("status")).casefold() != "won":
                continue
            candidate_rev = text(row.get("quote_rev"))
            candidate_no = text(row.get("quote_no"))
            # Missing revision evidence cannot be copied to every R1/R2 version.
            valid = candidate_rev.casefold() == quote.casefold() if candidate_rev else (
                candidate_no.casefold() == quote.casefold()
            )
            if not valid:
                continue
            for po in re.split(r"[,;]", text(row.get("po_no"))):
                po = po.strip()
                if po:
                    pairs[po_key(cust, po)] = po
        item["linked_pos"] = sorted(pairs.values(), key=str.casefold)
    return sorted(groups.values(), key=lambda g: (g["customer"].casefold(), g["quote_no"].casefold()))
