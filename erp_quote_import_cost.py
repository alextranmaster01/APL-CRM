"""Purchase costs recorded by the inventory-to-quotation history import."""
from collections import defaultdict
from decimal import Decimal, InvalidOperation
import math

UNIT_COSTS = ("buying_price_rmb", "buying_price_vnd")
TOTAL_COSTS = ("total_buying_price_rmb", "total_buying_price_vnd")
NUMERIC_FIELDS = UNIT_COSTS + TOTAL_COSTS + ("exchange_rate",)


def number(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        parsed = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None
    return parsed if parsed.is_finite() else None


def history_import_cost_fields(row):
    """Uniform DB payload; no currency inference or cost from another row."""
    result = {}
    for col in NUMERIC_FIELDS:
        parsed = number(row.get(col))
        amount = float(parsed) if parsed is not None and parsed >= 0 else 0.0
        result[col] = amount if math.isfinite(amount) else 0.0
    result["supplier_name"] = str(row.get("supplier_name") or "").strip()
    return result


def _text(value):
    return " ".join(str(value or "").split()).casefold()


def is_inventory_history(row):
    return str(row.get("history_id") or "").startswith("IMP-KHO-")


def needs_stock_reference(row):
    return is_inventory_history(row) and all(
        number(row.get(name)) in (None, 0) for name in UNIT_COSTS + TOTAL_COSTS
    )


def _key(row, stock=False):
    date = str(row.get("po_date" if stock else "date") or "")[:10]
    customer = _text(row.get("customer"))
    ref = _text(row.get("po_no" if stock else "quote_no"))
    code = (_text(row.get("hev_code")) or _text(row.get("item_code"))) if stock else _text(row.get("item_code"))
    specs = _text(row.get("specs"))
    qty = number(row.get("qty"))
    sell = number(row.get("po_unit_price_vnd" if stock else "unit_price"))
    if not (customer and ref and code and date and qty and qty > 0 and sell and sell > 0):
        return None
    return customer, ref, date, code, specs, qty, sell


def matched_import_costs(history_rows, stock_rows):
    """Unique, same-transaction stock references, never values to save on a quote."""
    lookups = [_key(row) if needs_stock_reference(row) else None for row in history_rows]
    wanted = set(lookups) - {None}
    candidates = defaultdict(list)
    if wanted:
        for row in stock_rows:
            key = _key(row, stock=True)
            if key in wanted:
                candidates[key].append(row)
    result = []
    for key in lookups:
        matches = candidates.get(key, ())
        row = history_import_cost_fields(matches[0]) if len(matches) == 1 else {}
        result.append(row if any(row.get(k, 0) > 0 for k in UNIT_COSTS) else {})
    return result


def carry_inventory_history_costs(entries, source_rows, customer_map):
    """Copy only amounts from the exact line that produced each quote log."""
    def key(customer, quote, date, code, name, specs, qty, price):
        return tuple(map(_text, (customer, quote or "GIÁ CŨ", date, code, name, specs))) + (number(qty), number(price))

    references = defaultdict(list)
    for row in source_rows:
        customer = customer_map.get(row.get("customer") or "KHO")
        if customer:
            ident = key(customer, row.get("quote_no"), row.get("date"), row.get("code"),
                        row.get("name"), row.get("specs"), row.get("qty"), row.get("unit_price"))
            references[ident].append(history_import_cost_fields(row))
    result = []
    for entry in entries:
        ident = key(entry.get("customer"), entry.get("quote_no"), entry.get("date"), entry.get("item_code"),
                    entry.get("item_name"), entry.get("specs"), entry.get("qty"), entry.get("unit_price"))
        candidates = references.get(ident, ())
        compatible = candidates and all(row == candidates[0] for row in candidates)
        result.append({**entry, **(candidates[0] if compatible else history_import_cost_fields({}))})
    return result
