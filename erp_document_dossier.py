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

def order_entity(order, allowed_entities):
    """Pháp nhân của 1 dòng PO khách: cột entity đã chọn, trống thì theo tiền tố số báo giá gốc. Không rõ -> ''."""
    valid = {_key(x): x for x in allowed_entities}
    return valid.get(_key(order.get("entity"))) or valid.get(_key(_s(order.get("quote_ref")).split("-")[0]), "")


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
        entity = order_entity(o, entities)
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
        if not owned and (group or len(wanted) > 1):
            return ""
        found = {order_entity(o, allowed_entities) for o in owned} - {""}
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
                                 quote_ref=row.get("quote_ref"), entity=row.get("entity")))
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

SHORTCUT_MIME = "application/vnd.google-apps.shortcut"
_FOLDER_MIME = "application/vnd.google-apps.folder"

def document_positions(row):
    return tuple(_positions(row.get("po_no")))

def _drive_children(srv, parent, predicate, fields):
    if not _DRIVE_ID.fullmatch(parent):
        raise ValueError("invalid Drive parent")
    token = None
    seen = set()
    while True:
        page = srv.files().list(q=f"'{parent}' in parents and trashed=false and {predicate}",
                                fields=f"nextPageToken,files({fields})", pageSize=1000, pageToken=token).execute()
        yield from page.get("files", [])
        token = page.get("nextPageToken")
        if not token:
            return
        if token in seen:
            raise ValueError("Drive repeated its page token")
        seen.add(token)

def find_drive_folder(srv, root, path, escape):
    current = root
    for segment in path:
        q = f"mimeType='{_FOLDER_MIME}' and name='{escape(segment)}'"
        ids = {f.get("id") for f in _drive_children(srv, current, q, "id")}
        if len(ids) != 1:
            return ""
        current = next(iter(ids)) or ""
        if not _DRIVE_ID.fullmatch(current):
            return ""
    return current

def _shortcut_id(srv, folder, file_id):
    q = f"mimeType='{SHORTCUT_MIME}'"
    ids = (r.get("id", "") for r in _drive_children(srv, folder, q, "id,shortcutDetails(targetId)")
           if (r.get("shortcutDetails") or {}).get("targetId") == file_id)
    return next((i for i in ids if _DRIVE_ID.fullmatch(i)), "")

def ensure_drive_shortcut(srv, folder, file_id, name):
    if not _DRIVE_ID.fullmatch(file_id) or file_id == folder:
        raise ValueError("invalid original")
    if (existing := _shortcut_id(srv, folder, file_id)):
        return existing
    row = srv.files().create(body={"name": name, "mimeType": SHORTCUT_MIME, "parents": [folder],
                                   "shortcutDetails": {"targetId": file_id}},
                             fields="id,shortcutDetails(targetId)").execute()
    if (not _DRIVE_ID.fullmatch(row.get("id", "")) or
            (row.get("shortcutDetails") or {}).get("targetId") != file_id):
        raise ValueError("Drive did not confirm the shortcut target")
    return row["id"]

def document_po_folder(srv, root, path, file_id, escape):
    """Read-only; do not return a folder unless it contains this file or its shortcut."""
    if not _DRIVE_ID.fullmatch(file_id):
        return ""
    folder = find_drive_folder(srv, root, path, escape)
    if not folder:
        return ""
    original = srv.files().get(fileId=file_id, fields="parents,trashed").execute()
    if original.get("trashed"):
        return ""
    return folder if folder in original.get("parents", []) or _shortcut_id(srv, folder, file_id) else ""

def ensure_document_po_folders(srv, root, row, positions, path_for, create_private_folder, escape, legacy_path_for=None):
    """One original with verified shortcut targets, preserving all previously linked PO numbers."""
    old_positions = document_positions(row)
    first = old_positions[0] if old_positions else ""
    if not first or not folder_url(row):
        raise ValueError("missing original location")
    canonical = row["folder_id"]
    original = srv.files().get(fileId=row["file_id"], fields="parents,trashed").execute()
    if original.get("trashed") or canonical not in original.get("parents", []):
        raise ValueError("original had moved or is not active")
    info = srv.files().get(fileId=canonical, fields="name,parents,trashed").execute()
    # Use the original's verified parent to keep old PO shortcut groups together.
    # Do not migrate originals or mint links outside the document's known scope.
    base = ""
    for path_candidate in (path_for, legacy_path_for):
        if path_candidate is None:
            continue
        parent = find_drive_folder(srv, root, path_candidate(first)[:-1], escape)
        names = {path_candidate(p)[-1] for p in old_positions} | {path_candidate(row.get("po_no"))[-1]}
        if (parent and parent in info.get("parents", []) and not info.get("trashed")
                and info.get("name") in names):
            base, path_for = parent, path_candidate
            break
    if not base:
        raise ValueError("original is outside the expected customer/year/entity path")
    result = {}
    for po in positions:
        target = path_for(po)
        folder = find_drive_folder(srv, base, target[-1:], escape)
        if not folder:
            # Reject duplicate same-name folders instead of silently writing in the first.
            q = f"mimeType='{_FOLDER_MIME}' and name='{escape(target[-1])}'"
            if any(_drive_children(srv, base, q, "id")):
                raise ValueError("ambiguous destination folder")
            folder = create_private_folder(target)
        if folder != canonical:
            ensure_drive_shortcut(srv, folder, row["file_id"], row.get("file_name") or "Chứng từ")
        result[po] = folder
    return result

def document_folder_members(srv, root, path, escape):
    """On dossier open, resolve the only matching folder and read its shortcut targets once."""
    folder = find_drive_folder(srv, root, path, escape)
    if not folder:
        return "", set()
    q = f"mimeType='{SHORTCUT_MIME}'"
    ids = {(x.get("shortcutDetails") or {}).get("targetId") for x in
           _drive_children(srv, folder, q, "id,shortcutDetails(targetId)") if x.get("id")}
    return folder, ids


def verified_document_folder(srv, root, paths, row, escape, cache):
    """Resolve a new or old PO folder only when it has this original/shortcut."""
    for candidate in dict.fromkeys(map(tuple, paths)):
        if candidate not in cache:
            try:
                cache[candidate] = document_folder_members(srv, root, candidate, escape) if srv else ("", set())
            except Exception:
                cache[candidate] = ("", set())
        folder, targets = cache[candidate]
        if folder and (folder == row["folder_id"] or row["file_id"] in targets):
            return folder
    return ""
