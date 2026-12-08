"""Read-only document dossier indexing and confirmed Drive links."""
import re
import unicodedata

UNC = "Ủy nhiệm chi (trả NCC)"
_DRIVE_ID = re.compile(r"[A-Za-z0-9_-]+")
_YEAR = re.compile(r"(?:^([0-9]{4})(?=-)|([0-9]{4})$)")

def _s(value):
    return str(value).strip() if value is not None else ""

def _key(value):
    return _s(value).casefold()

def _search(value):
    chars = unicodedata.normalize("NFD", _key(value).replace("đ", "d"))
    return "".join(c for c in chars if c.isascii() and c.isalnum())

def _marked(value):
    return _key(value) in {"true", "t", "1", "yes", "y", "on", "x"}

def _active(row):
    return not (_marked(row.get("deleted")) or _marked(row.get("purged")))

def _positions(value):
    return dict.fromkeys(_s(pos).upper() for pos in re.split(r"[;,]", _s(value)) if _s(pos))

def dossier_key(po, customer, entity):
    return (_s(po).upper(), _key(customer), _key(entity))

def folder_url(row):
    folder = _s(row.get("folder_id"))
    if _active(row) and _DRIVE_ID.fullmatch(folder) and _DRIVE_ID.fullmatch(_s(row.get("file_id"))):
        return "https://drive.google.com/drive/folders/" + folder
    return ""

def build_dossiers(orders, payments, docs, entities):
    entries, scope = {}, {}
    allowed = {_key(v): v for v in entities}

    def get(po, customer, entity):
        k = dossier_key(po, customer, entity)
        return entries.setdefault(k, dict(key=k, po=k[0], customer=_s(customer), entity=_s(entity),
                                          docs=[], invoices=set(), years=set(), payments=[]))

    def date_into(entry, date):
        m = _YEAR.search(_s(date))
        if m:
            entry["years"].add(m[1] or m[2])

    for o in orders:
        po, customer = o.get("po_number"), o.get("customer")
        if not (_s(po) and _s(customer)):
            continue
        entity = allowed.get(_key(_s(o.get("quote_ref")).split("-")[0]), "")
        entry = get(po, customer, entity)
        scope.setdefault(entry["key"][:2], set()).add(entity)
        date_into(entry, o.get("po_date") or o.get("created_at"))
    for d in docs:
        if not _active(d):
            continue
        for po in (_positions(d.get("po_no")) or [""]):
            entry = get(po, d.get("customer"), d.get("entity"))
            entry["docs"].append(d)
            date_into(entry, d.get("doc_date"))
            if d.get("doc_type") == "Hóa đơn GTGT" and _s(d.get("doc_no")):
                entry["invoices"].add(_s(d.get("doc_no")))
    for p in payments:
        po, customer = p.get("po_no"), p.get("partner")
        if not (_s(po) and _s(customer)):
            continue
        known = scope.get(dossier_key(po, customer, "")[:2], set())
        entity = allowed.get(_key(p.get("entity")), "") or (next(iter(known)) if len(known) == 1 else "")
        entry = get(po, customer, entity)
        entry["payments"].append(p)
        if _s(p.get("invoice_no")):
            entry["invoices"].add(_s(p.get("invoice_no")))
        date_into(entry, p.get("invoice_date"))
        date_into(entry, p.get("delivered_date"))
    return sorted(entries.values(), key=lambda e: (not e["po"], _key(e["customer"]), e["po"], _key(e["entity"])))

def search_dossiers(entries, query="", entity="", year=""):
    q = _search(query)
    return [e for e in entries if (not entity or _key(e["entity"]) == _key(entity))
            and (not year or _s(year) in e["years"])
            and (not q or any(q in _search(v) for v in
                              [e["po"], e["customer"], *e["invoices"], *(d.get(field) for d in e["docs"] for field in ("doc_no", "orig_name", "file_name", "note", "doc_type")) ]))]

def matching_saved_folders(rows, *, po, customer, entity, doc_no, doc_date, note, hashes):
    identity = dossier_key(po, customer, entity)
    if not all(identity) or not hashes:
        return []
    by_hash = {}
    for r in rows:
        h = _s(r.get("sha256"))
        if h not in hashes or not _active(r) or identity[0] not in _positions(r.get("po_no")):
            continue
        if dossier_key(po, r.get("customer"), r.get("entity")) != identity:
            continue
        if (r.get("doc_type") != UNC or _s(r.get("doc_no")) != _s(doc_no)
                or _s(r.get("doc_date")) != _s(doc_date) or _s(r.get("note")) != _s(note)):
            continue
        by_hash.setdefault(h, set()).add(folder_url(r))
    if set(by_hash) != hashes or any(len(v) != 1 or "" in v for v in by_hash.values()):
        return []
    return sorted({next(iter(v)) for v in by_hash.values()})

def resolve_document_entity(positions, customer, explicit, orders, allowed_entities):
    """Return a verified legal entity, or blank when the caller must resolve it."""
    valid = {_key(x): x for x in allowed_entities}
    stated = valid.get(_key(explicit))
    if not _key(customer) or (_s(explicit) and not stated):
        return ""
    wanted = {_s(p).upper() for p in positions if _s(p)}
    groups = {p: [] for p in wanted}
    for o in orders:
        po = _s(o.get("po_number")).upper()
        if po in groups:
            groups[po].append(o)
    all_entities = set()
    for group in groups.values():
        owned = [o for o in group if _key(o.get("customer")) == _key(customer)]
        if group and not owned:
            return ""
        found = {valid.get(_key(_s(o.get("quote_ref")).split("-")[0])) for o in owned}
        found.discard(None)
        if len(found) > 1 or (stated and found and stated not in found):
            return ""
        if not found and not stated:
            return ""
        all_entities.update(found)
    if len(all_entities) > 1:
        return ""
    return stated or next(iter(all_entities), "")

def supplier_document_orders(suppliers, customer_orders):
    """Project a supplier PO onto the exact customer's parent PO entity, without first-match fallbacks."""
    by_parent = {}
    for o in customer_orders:
        k = (_s(o.get("po_number")).upper(), _key(o.get("customer")))
        if all(k):
            by_parent.setdefault(k, []).append(o)
    contexts = []
    for o in suppliers:
        parents = by_parent.get((_s(o.get("customer_po")).upper(), _key(o.get("customer"))), [])
        for row in parents or [{}]:
            contexts.append(dict(po_number=o.get("po_number"), customer=o.get("customer"),
                                 quote_ref=row.get("quote_ref")))
    return contexts

def same_document_scope(row, expected):
    """Deduplication cannot attach a document owned by another customer, entity, or year."""
    if not folder_url(row):
        return False
    for field in ("customer", "entity"):
        if not _key(expected.get(field)) or _key(row.get(field)) != _key(expected.get(field)):
            return False
    old, new = (_YEAR.search(_s(r.get("doc_date"))) for r in (row, expected))
    return bool(old and new and (old[1] or old[2]) == (new[1] or new[2]))
