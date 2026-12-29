"""Read-only, page-independent business search. Never indexes credentials or prices."""
import json
import re
import unicodedata

# Explicit business sources; navigation access controls which sources are loaded.
SOURCES = (
    ('crm_quotations_log', 'Báo giá', 'Báo giá'),
    ('crm_shared_history', 'Báo giá sửa chữa / dịch vụ', 'Báo giá'),
    ('crm_quote_outcomes', 'Kết quả báo giá', 'Báo giá'),
    ('crm_quote_drafts', 'Báo giá đang soạn', 'Báo giá'),
    ('db_customer_orders', 'PO khách', 'Quản lý PO'),
    ('db_supplier_orders', 'PO NCC', 'Quản lý PO'),
    ('crm_po_files', 'File PO', 'Quản lý PO'),
    ('crm_purchases', 'Kho hàng', 'Kho hàng'),
    ('crm_misa_stock', 'Tồn MISA', 'Kho hàng'),
    ('crm_stock_moves', 'Xuất nhập kho', 'Kho hàng'),
    ('crm_stock_counts', 'Kiểm kê', 'Kho hàng'),
    ('crm_items', 'Danh mục item', 'Master data'),
    ('crm_item_aliases', 'Mã bí danh', 'Master data'),
    ('crm_customers', 'Khách hàng', 'Master data'),
    ('crm_suppliers', 'Nhà cung cấp', 'Master data'),
    ('crm_import_data', 'Dữ liệu nhập khẩu', 'Master data'),
    ('crm_sales_history', 'Lịch sử giá', 'Master data'),
    ('crm_tracking', 'Tracking', 'Tracking'),
    ('crm_po_follow', 'Theo dõi PO', 'Tracking'),
    ('crm_shipments', 'Kiện hàng', 'Tracking'),
    ('crm_shipment_lines', 'Hàng trong kiện', 'Tracking'),
    ('crm_customs_decl', 'Tờ khai', 'Tracking'),
    ('crm_customs_lines', 'Hàng trên tờ khai', 'Tracking'),
    ('crm_repair_jobs', 'Sửa chữa / serial', 'Giao nhận & sửa chữa'),
    ('crm_repair_projects', 'Hồ sơ sửa chữa', 'Giao nhận & sửa chữa'),
    ('crm_delivery_logs', 'Giao nhận', 'Giao nhận & sửa chữa'),
    ('crm_payments', 'Hóa đơn / thanh toán', 'Hóa đơn & Chứng từ'),
    ('crm_documents', 'Chứng từ', 'Hóa đơn & Chứng từ'),
    ('crm_supplier_payments', 'Thanh toán NCC', 'Hóa đơn & Chứng từ'),
    ('crm_receipts', 'Phiếu thu chi', 'Hóa đơn & Chứng từ'),
    ('crm_projects', 'Dự án', 'Dự án'),
    ('crm_project_items', 'Hàng dự án', 'Dự án'),
    ('crm_project_tasks', 'Việc dự án', 'Dự án'),
    ('crm_project_logs', 'Nhật ký dự án', 'Dự án'),
    ('crm_project_costs', 'Chi phí dự án', 'Dự án'),
    ('crm_issues', 'Vấn đề dự án', 'Dự án'),
    ('crm_paid_history', 'Lịch sử thanh toán', 'Hóa đơn & Chứng từ'),
    ('crm_bill_inbox', 'Bill / vận đơn', 'Tracking'),
    ('crm_customs_valuation_lines', 'Phân bổ hàng nhập', 'Tracking'),
    ('crm_customs_valuation_batches', 'Đợt phân bổ nhập khẩu', 'Tracking'),
    ('crm_company_expenses', 'Chi phí', 'Chi phí'),
)
FIELDS = set('customer customer_name customer_po partner supplier supplier_name short_name eng_name name title number po_no po_number supplier_po item_code item_name specs specification specifications sku alias_code code hev_code imv_code part_number model serial_no job_key quote_no invoice_no doc_no doc_type file_name awb awb_no tracking_no ref_no project_code project_key project_name description note notes hs_code hs name_vn name_en cust_code supp_code customer_code tax_code brand manufacturer unit status date history_id'.split())
FIELDS.update('part_no part_no_ manufacturer_part_number item_description product_name product_code ma_hang ten_hang quy_cach hs_description declaration_no shipment_no bill_no draft_key decl_no declaration_no customer_key current_po supplier_name item_description'.split())
CODE_FIELDS = ('sku', 'item_code', 'alias_code', 'hev_code', 'imv_code', 'part_number')
NESTED = {'config_data', 'items', 'rows', 'lines', 'quote_df', 'data', 'order_data', 'full_data', 'params', 'line_items'}

def fold(value):
    text = unicodedata.normalize('NFD', str(value or '').casefold().replace('đ', 'd'))
    return ''.join(c for c in text if unicodedata.category(c) != 'Mn')

def key(value):
    return re.sub(r'[^a-z0-9]', '', fold(value))

def projection(row):
    """Only descriptive business fields; nested editor columns use the same allowlist."""
    out = {}
    for field, value in row.items():
        normalized = re.sub(r'[^a-z0-9]+', '_', fold(field)).strip('_')
        if normalized in FIELDS:
            out[field] = value
        elif normalized in NESTED:
            if isinstance(value, str):
                try: value = json.loads(value)
                except (ValueError, TypeError): continue
            if isinstance(value, dict): out[field] = projection(value)
            elif isinstance(value, list): out[field] = [projection(v) for v in value if isinstance(v, dict)]
    return out

def values(value):
    if isinstance(value, dict):
        for child in value.values(): yield from values(child)
    elif isinstance(value, list):
        for child in value: yield from values(child)
    elif value is not None:
        yield str(value)


def match(query, row):
    text = fold(' '.join(values(projection(row))))
    flat = key(text)
    tokens = fold(query).split()
    return bool(tokens) and all(t in text or (key(t) and key(t) in flat) for t in tokens)

def item_codes(row):
    codes, pending = set(), [projection(row)]
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            for field, child in value.items():
                normalized = re.sub(r'[^a-z0-9]+', '_', fold(field)).strip('_')
                if normalized in CODE_FIELDS and key(child) not in {'', 'na', 'none', 'null', 'nan', '0'}:
                    codes.add(key(child))
                elif isinstance(child, (dict, list)): pending.append(child)
        elif isinstance(value, list): pending.extend(value)
    return codes


# Read-model pages only get records directly relevant to their workspace.
RELATED_TABLES = {
    "Dashboard": {"db_customer_orders", "db_supplier_orders", "crm_payments", "crm_receipts", "crm_company_expenses"},
    "Báo cáo quản trị": {"db_customer_orders", "db_supplier_orders", "crm_payments", "crm_company_expenses"},
    "Trung tâm công việc": {"crm_tracking", "crm_po_follow", "crm_project_tasks", "crm_issues", "crm_payments"},
    "Việc hôm nay": {"crm_tracking", "crm_po_follow", "crm_project_tasks", "crm_issues", "crm_payments"},
}
def source_in_scope(scope, table, page, pages):
    if page not in pages:
        return False
    if scope == "Issue":
        return "Việc hôm nay" in pages and table == "crm_issues"
    if scope is None:
        return True  # Existing library callers may explicitly supply their own pages.
    if scope not in pages:
        return False
    return scope == "Kho hàng" or page == scope or table in RELATED_TABLES.get(scope, ())


def search(query, fetch, pages, *, scope=None, visible=lambda table, row: True, pay_supplier=False, see_price=False, see_cost=False):
    """Return all matching rows, plus references sharing an exact item/alias code.

    No global result limit. Source access and row visibility are applied BEFORE
    expanding references, so hidden rows cannot seed related results.
    """
    from erp_search_preview import item_matches, preview_unit_price, purchase_preview
    from erp_search_detail import detail_record
    if not key(query): return {}
    sources = [(t, label, page) for t, label, page in SOURCES if source_in_scope(scope, t, page, pages)
               and (t != 'crm_supplier_payments' or pay_supplier)]
    rows = {t: [r for r in fetch(t) if visible(t, r)] for t, _, _ in sources}
    codes = set()
    direct = {}
    for t, records in rows.items():
        direct[t] = [i for i, r in enumerate(records) if match(query, r)]
        for i in direct[t]:
            codes.update(item_codes(records[i]))
    # Alias -> canonical SKU -> other aliases. Exact codes only, never substring joins.
    aliases = rows.get('crm_item_aliases', [])
    changed = True
    while changed:
        before = len(codes)
        for r in aliases:
            pair = item_codes(r)
            if pair & codes: codes.update(pair)
        changed = len(codes) != before
    selected = {t: set(direct[t]) | {i for i, r in enumerate(records)
                if item_codes(r) & codes}
                for t, records in rows.items()}
    def identities(table, row):
        customer = key(row.get('customer') or row.get('customer_name') or row.get('partner'))
        if not customer: return set()
        fields = ('customer_po', 'po_no') if table == 'db_supplier_orders' else ('customer_po', 'po_no', 'po_number')
        return {(customer, key(row[f])) for f in fields if key(row.get(f))}
    def references(table, row):
        refs = {('po',) + identity for identity in identities(table, row)}
        customer = key(row.get('customer') or row.get('customer_name') or row.get('partner'))
        if customer and key(row.get('quote_no')):
            refs.add(('quote', customer, key(row['quote_no'])))
        if table.startswith('crm_project') and key(row.get('project_code')):
            refs.add(('project', key(row['project_code'])))
        if table in ('crm_shipments', 'crm_shipment_lines'):
            shipment = row.get('id') if table == 'crm_shipments' else row.get('shipment_id')
            if shipment is not None: refs.add(('shipment', str(shipment)))
        if table in ('crm_customs_decl', 'crm_customs_lines') and key(row.get('decl_no')):
            refs.add(('declaration', key(row['decl_no'])))
        return refs
    # Only typed identities are joined. A reused PO at another customer and a
    # shipment ID equal to a project's ID must never collide.
    related = set()
    row_refs = {t: [references(t, r) for r in records] for t, records in rows.items()}
    for t, records in rows.items():
        for i in selected[t]: related.update(row_refs[t][i])
    changed = True
    while changed:
        changed = False
        for t, records in rows.items():
            for i, refs in enumerate(row_refs[t]):
                if i not in selected[t] and refs & related:
                    selected[t].add(i)
                    related.update(refs)
                    changed = True
    # A saved PO's historical alias is an exact customer + registry identity,
    # not an item code or punctuation-insensitive search expansion.
    alias_hits = {}
    if 'db_customer_orders' in rows and scope in (None, "Quản lý PO", "Kho hàng"):
        exact_po = lambda v: str(v or '').strip().casefold()
        needle = exact_po(query)
        try:
            aliases = [a for a in fetch('crm_po_aliases')
                       if exact_po(a.get('alias_po')) == needle and a.get('po_uid') and a.get('customer_key')]
            if aliases:
                registry = {(str(r.get('po_uid')), exact_po(r.get('customer_key'))): exact_po(r.get('current_po'))
                            for r in fetch('crm_po_registry') if r.get('po_uid') and r.get('current_po')}
                targets = {}
                for a in aliases:
                    customer = exact_po(a.get('customer_key'))
                    current = registry.get((str(a['po_uid']), customer))
                    if current and current != needle:
                        targets[(customer, current)] = str(a['alias_po']).strip()
                for i, r in enumerate(rows['db_customer_orders']):
                    pair = (exact_po(r.get('customer')), exact_po(r.get('po_number')))
                    if pair in targets:
                        alias_hits[i] = targets[pair]
        except (KeyError, TypeError, ValueError):
            # Older/offline repositories may not have the optional registry.
            pass
    out = {}
    for t, label, page in sources:
        hits = []
        direct_ids = set(direct[t])
        for i, r in enumerate(rows[t]):
            alias = alias_hits.get(i) if t == 'db_customer_orders' else None
            if i in selected[t] or alias:
                title = ' · '.join(dict.fromkeys(str(r.get(f)) for f in
                    ('quote_no', 'po_number', 'po_no', 'invoice_no', 'sku', 'alias_code', 'item_code',
                     'item_name', 'name', 'short_name', 'project_code', 'project_key', 'project_name', 'serial_no', 'customer', 'partner', 'specs') if r.get(f)))
                hit = {'table': t, 'page': page, 'label': title or label,
                       'row': projection(r), 'query': query, 'direct': i in direct_ids or bool(alias)}
                if alias:
                    hit['renamed_from'] = alias
                    hit['label'] += f' · Số cũ: {alias}'
                if see_price and t == "db_customer_orders" and item_matches(query, r):
                    hit["sale_preview"] = preview_unit_price(t, r, see_price=True)
                    hit["sale_preview_date"] = str(r.get("order_date") or "")
                if see_cost and t in {"db_supplier_orders", "crm_purchases"} and item_matches(query, r):
                    if (buy := purchase_preview(t, r, see_cost=True)) is not None:
                        hit["buy_preview"] = buy
                if i in direct_ids and (detail := detail_record(query, t, r, see_cost=see_cost, see_price=see_price)):
                    hit["detail"] = detail
                hits.append(hit)
        if hits:
            hits.sort(key=lambda h: not h['direct'])
            out[label] = hits
    return out
