"""28/11 anh Alex: popup 🔎 Kết quả tìm kiếm gọn, chữ người dùng hiểu. Thuần (không gọi DB/Streamlit).
card(table, row, raw) -> (loại, [(nhãn, giá trị)], [dòng item]) ; ẩn trường kỹ thuật (id, draft_key, history_id, config_data...)."""
import json

LABELS = (
    ("quote_no", "Số báo giá"), ("po_number", "Số PO"), ("po_no", "Số PO"), ("customer_po", "PO khách"), ("supplier_po", "PO NCC"),
    ("invoice_no", "Số hóa đơn"), ("doc_no", "Số chứng từ"), ("doc_type", "Loại chứng từ"),
    ("customer", "Khách"), ("customer_name", "Khách"), ("partner", "Đối tác"), ("short_name", "Tên viết tắt"), ("eng_name", "Tên"),
    ("supplier", "NCC"), ("supplier_name", "NCC"), ("date", "Ngày"), ("status", "Trạng thái"),
    ("sku", "SKU"), ("item_code", "Mã item"), ("alias_code", "Mã bí danh"), ("part_number", "Part number"),
    ("item_name", "Tên item"), ("specs", "Specs"), ("brand", "Hãng"), ("unit", "ĐVT"), ("hs_code", "HS code"),
    ("serial_no", "Serial"), ("job_key", "Phiếu"), ("project_code", "Mã dự án"), ("project_name", "Tên dự án"),
    ("awb", "Vận đơn"), ("awb_no", "Vận đơn"), ("tracking_no", "Mã vận đơn"), ("bill_no", "Số bill"),
    ("decl_no", "Số tờ khai"), ("declaration_no", "Số tờ khai"), ("shipment_no", "Số kiện"),
    ("quote_mode", "Loại"), ("file_name", "File"), ("title", "Tiêu đề"), ("description", "Mô tả"), ("note", "Ghi chú"), ("notes", "Ghi chú"),
)
KIND = {"crm_quote_drafts": "Báo giá nháp (chưa lưu)", "crm_quotations_log": "Báo giá đã lưu", "crm_shared_history": "Báo giá sửa chữa / dịch vụ",
        "crm_quote_outcomes": "Kết quả báo giá", "db_customer_orders": "PO khách", "db_supplier_orders": "PO NCC"}
ITEM_LISTS = ("rows", "items", "lines", "full_data", "line_items", "quote_df")
MAX_TEXT, MAX_ITEMS = 140, 5


def _short(value):
    text = " ".join(str(value).split())
    return text if len(text) <= MAX_TEXT else text[:MAX_TEXT - 1] + "…"


def _blank(value):
    return value is None or isinstance(value, (dict, list)) or str(value).strip().lower() in ("", "none", "nan", "null")


def _nested(row):
    """Dict lồng (data / config_data dạng JSON) -> dict; bỏ qua nếu không đọc được."""
    for field in ("data", "config_data", "order_data", "full_data"):
        value = row.get(field)
        if isinstance(value, str):
            try: value = json.loads(value)
            except (ValueError, TypeError): continue
        if isinstance(value, dict): yield value


def card(table, row, raw=None):
    """row: bản ghi (đã projection); raw: bản ghi gốc nếu có (nháp cần owner/updated_at)."""
    src = dict(raw or row)
    merged = dict(src)
    for inner in _nested(src):
        for k, v in inner.items(): merged.setdefault(k, v)
    pairs, seen = [], set()
    for field, label in LABELS:
        value = merged.get(field)
        if _blank(value) or label in seen: continue
        seen.add(label); pairs.append((label, _short(value)))
    items = []
    for inner in [merged] + list(_nested(src)):
        for field in ITEM_LISTS:
            value = inner.get(field)
            if isinstance(value, str):
                try: value = json.loads(value)
                except (ValueError, TypeError): value = None
            if isinstance(value, list) and value and not items:
                items = [r for r in value if isinstance(r, dict)]
    lines = []
    for r in items[:MAX_ITEMS]:
        get = lambda *ks: next((r[k] for k in ks if not _blank(r.get(k))), "")
        text = " · ".join(str(x) for x in (get("Item code", "item_code"), get("Item name", "item_name"), get("Specs", "specs")) if x)
        qty = get("Q'ty", "qty")
        if text: lines.append(_short(text + (f" · SL {qty}" if qty != "" else "")))
    if items: pairs.append(("Số item", str(len(items))))
    if table == "crm_quote_drafts":
        if not _blank(merged.get("owner")): pairs.append(("Người soạn", _short(merged["owner"])))
        if not _blank(src.get("updated_at")): pairs.append(("Cập nhật", _short(str(src["updated_at"])[:16].replace("T", " "))))
    return KIND.get(table, ""), pairs, lines
