"""28/11 anh Alex (duyệt A+B+C): gọn kết quả 🔍 chung. Thuần, không gọi DB/Streamlit.
Nhận kết quả gsearch_hits {nhóm: [(nhãn, kind, value)]} -> nhóm theo ĐỐI TƯỢNG, 1 đối tượng = 1 dòng,
khớp chính xác mã/PO/BG lên đầu, chỉ kết quả khớp trực tiếp (không kéo dòng "cùng mã"), mỗi nhóm ≤ LIMIT dòng."""
from erp_global_search import key

LIMIT = 5
# (tên nhóm, trang mở khi "Xem tất cả") theo thứ tự hiện
TYPES = (("Báo giá", "Báo giá"), ("PO khách", "Quản lý PO"), ("PO NCC", "Quản lý PO"), ("Hóa đơn & chứng từ", "Hóa đơn & Chứng từ"),
         ("Kho hàng", "Kho hàng"), ("Mã hàng", "Master data"), ("Khách hàng", "Master data"), ("Nhà cung cấp", "Master data"),
         ("Tracking & kiện hàng", "Tracking"), ("Sửa chữa / serial", "Giao nhận & sửa chữa"), ("Dự án", "Dự án"), ("Chi phí", "Chi phí"))
PAGE = dict(TYPES)
TABLE_TYPE = {
    "crm_quotations_log": "Báo giá", "crm_shared_history": "Báo giá", "crm_quote_outcomes": "Báo giá", "crm_quote_drafts": "Báo giá",
    "db_customer_orders": "PO khách", "crm_po_files": "PO khách", "crm_po_follow": "PO khách",
    "db_supplier_orders": "PO NCC",
    "crm_payments": "Hóa đơn & chứng từ", "crm_documents": "Hóa đơn & chứng từ", "crm_supplier_payments": "Hóa đơn & chứng từ",
    "crm_receipts": "Hóa đơn & chứng từ", "crm_paid_history": "Hóa đơn & chứng từ",
    "crm_purchases": "Kho hàng", "crm_misa_stock": "Kho hàng", "crm_stock_moves": "Kho hàng", "crm_stock_counts": "Kho hàng",
    "crm_items": "Mã hàng", "crm_item_aliases": "Mã hàng", "crm_import_data": "Mã hàng", "crm_sales_history": "Mã hàng",
    "crm_customers": "Khách hàng", "crm_suppliers": "Nhà cung cấp",
    "crm_tracking": "Tracking & kiện hàng", "crm_shipments": "Tracking & kiện hàng", "crm_shipment_lines": "Tracking & kiện hàng",
    "crm_customs_decl": "Tracking & kiện hàng", "crm_customs_lines": "Tracking & kiện hàng", "crm_bill_inbox": "Tracking & kiện hàng",
    "crm_customs_valuation_lines": "Tracking & kiện hàng", "crm_customs_valuation_batches": "Tracking & kiện hàng",
    "crm_repair_jobs": "Sửa chữa / serial", "crm_delivery_logs": "Sửa chữa / serial",
    "crm_projects": "Dự án", "crm_project_items": "Dự án", "crm_project_tasks": "Dự án", "crm_project_logs": "Dự án",
    "crm_project_costs": "Dự án", "crm_issues": "Dự án", "crm_company_expenses": "Chi phí",
}
KIND_TYPE = {"📄 PO khách": "PO khách", "🏭 PO NCC": "PO NCC", "🧾 Hóa đơn": "Hóa đơn & chứng từ", "👤 Khách": "Khách hàng",
             "📦 Mã hàng": "Kho hàng", "🔧 Serial / phiếu": "Sửa chữa / serial"}
# Trường "số/mã" dùng để nhận đối tượng + khớp chính xác (không dùng tên/specs)
ID_FIELDS = ("quote_no", "po_number", "po_no", "customer_po", "supplier_po", "invoice_no", "doc_no", "sku", "item_code", "alias_code",
             "part_number", "hev_code", "imv_code", "serial_no", "job_key", "decl_no", "declaration_no", "awb", "awb_no", "bill_no",
             "tracking_no", "project_code", "short_name")


def _identity(kind_type, value, row):
    """1 đối tượng = 1 dòng: BG theo (khách, số BG), PO theo số PO, còn lại theo mã đầu tiên có."""
    c = key(row.get("customer") or row.get("customer_name") or row.get("partner"))
    if kind_type == "Báo giá" and key(row.get("quote_no")): return ("bg", c, key(row["quote_no"]))
    if kind_type == "PO khách":
        po = row.get("po_number") or row.get("po_no") or row.get("customer_po") if row else value
        if key(po): return ("po", key(po))
    if kind_type == "PO NCC" and key(row.get("po_number") if row else value): return ("ncc", key(row.get("po_number") if row else value))
    for f in ID_FIELDS:
        if key(row.get(f)): return (kind_type, f, key(row[f]))
    return (kind_type, key(value if isinstance(value, str) else ""), key(str(row)))


def _exact(q, value, row):
    k = key(q)
    return bool(k) and (any(key(row.get(f)) == k for f in ID_FIELDS) or (isinstance(value, str) and key(value) == k))


def build(q, hits, limit=LIMIT):
    """-> (exact [entry], groups [(tên, trang, tổng, [entry ≤ limit])]); entry = (nhãn, kind, value)."""
    seen, buckets, exact = {}, {}, []
    for group, entries in hits.items():
        for label, kind, value in entries:
            if kind == "record":
                if not value.get("direct", True): continue          # dòng "liên quan cùng mã/PO" -> không vào danh sách chính
                t, row = TABLE_TYPE.get(value.get("table"), group.replace("🔎 ", "")), value.get("row") or {}
            else:
                t, row = KIND_TYPE.get(group, group), {}
            ident = _identity(t, value, row) if kind == "record" else (
                ("po", key(value)) if t == "PO khách" else ("ncc", key(value)) if t == "PO NCC" else (t, key(value)))
            ex = _exact(q, value, row) if kind == "record" else key(value) == key(q)
            if ident in seen:                                       # trùng đối tượng: giữ 1, nâng lên khớp chính xác nếu có
                if ex and not seen[ident][3]:
                    seen[ident][3] = True; exact.append(tuple(seen[ident][:3]))
                continue
            e = [label, kind, value, ex]
            seen[ident] = e
            buckets.setdefault(t, []).append(e)
            if ex: exact.append(tuple(e[:3]))
    order = [t for t, _ in TYPES] + sorted(t for t in buckets if t not in PAGE)
    groups = []
    for t in order:
        rows = buckets.get(t)
        if not rows: continue
        rows = sorted(rows, key=lambda e: not e[3])
        page = PAGE.get(t) or next((e[2].get("page") for e in rows if e[1] == "record"), "")
        groups.append((t, page, len(rows), [tuple(e[:3]) for e in rows[:limit]]))
    uniq = list({id(e[2]) if isinstance(e[2], dict) else (e[1], e[2]): tuple(e) for e in exact}.values())
    return uniq, groups


def other_pages(groups, page):
    """A: đang ở 1 tab -> chỉ đếm kết quả ở trang KHÁC (nhóm thuộc trang đang mở đã có danh sách tab lọc sẵn)."""
    out = {}
    for t, p, n, _ in groups:
        if p and p != page: out.setdefault(p, []).append((t, n))
    return out
