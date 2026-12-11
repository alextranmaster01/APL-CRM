"""Conservative PO NCC/AWB extraction from structured Excel and Word tables."""
from hashlib import sha256
import io
import json
import re
import unicodedata
import zipfile
from xml.etree import ElementTree as ET


def _label(value):
    value = unicodedata.normalize("NFKD", str(value or "").replace("đ", "d").replace("Đ", "D"))
    return re.sub(r"[^a-z0-9]", "", value.lower())


def _kind(value):
    label = _label(value)
    if label in {"poncc", "supplierpo", "supplierpono"}:
        return "po"
    if label in {"awb", "awbno", "waybill", "waybillno", "trackingno", "trackingnumber", "mavandon", "sovandon"}:
        return "awb"
    return None


def _tables(data, name):
    if name.lower().endswith(".xlsx"):
        from openpyxl import load_workbook
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        try:
            for sheet in book:
                rows = []
                for line in sheet.iter_rows():
                    values = []
                    for cell in line:
                        value = cell.value
                        if isinstance(value, int) and re.fullmatch(r"0{8,20}", cell.number_format or ""):
                            values.append(f"{value:0{len(cell.number_format)}d}")
                        else:
                            values.append(str(value).strip() if value is not None else "")
                    rows.append(values)
                yield rows
        finally:
            book.close()
    elif name.lower().endswith(".docx"):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            root = ET.fromstring(archive.read("word/document.xml"))
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        for table in root.findall(".//w:tbl", ns):
            yield [["".join(t.text or "" for t in cell.findall(".//w:t", ns)).strip()
                    for cell in row.findall("w:tc", ns)] for row in table.findall("w:tr", ns)]
    else:
        raise ValueError("Chỉ hỗ trợ .xlsx và .docx; .xls/.doc chưa được hỗ trợ.")


def extract_pair(data, name, parse_po):
    """Return one explicit same-row pair; reject every conflicting or unlabelled candidate."""
    if not data or len(data) > 10_000_000:
        raise ValueError("Tệp vượt quá 10 MB.")
    pairs = []
    try:
        for table in _tables(data, name):
            for index, row in enumerate(table):
                kinds = [_kind(cell) for cell in row]
                if not ("po" in kinds and "awb" in kinds):
                    continue
                if kinds.count("po") != 1 or kinds.count("awb") != 1:
                    raise ValueError("Tệp có nhiều cột PO NCC hoặc AWB; không thể chọn chắc chắn.")
                po_col, awb_col = kinds.index("po"), kinds.index("awb")
                for values in table[index + 1:]:
                    po_raw = values[po_col].strip() if po_col < len(values) else ""
                    awb = values[awb_col].strip().upper() if awb_col < len(values) else ""
                    if not po_raw and not awb:
                        continue
                    po = parse_po(po_raw)
                    if not po or not re.fullmatch(r"[A-Z0-9-]{8,20}", awb):
                        raise ValueError("Có dòng PO NCC/AWB thiếu hoặc không đọc chắc chắn.")
                    pairs.append((po, awb))
                break
    except (OSError, KeyError, ET.ParseError, zipfile.BadZipFile) as exc:
        raise ValueError("Không đọc được cấu trúc tệp Excel/Word.") from exc
    if len(pairs) != 1:
        raise ValueError("Tệp phải có đúng một cặp PO NCC–AWB ở cùng dòng, dưới cột ghi rõ.")
    return pairs[0]


def unique_supplier_record(records, po):
    matches = [row for row in records if str(row.get("po_no", "")).casefold() == po.casefold()]
    if (len(matches) != 1 or matches[0].get("id") is None
            or str(matches[0].get("order_type", "")).upper() != "NCC"):
        raise ValueError("PO NCC không khớp duy nhất với một ID trong Tracking.")
    return matches[0]


IDENTITY_FIELDS = ("id", "order_type", "po_no", "status", "awb", "carrier")


def _snapshot(row):
    return tuple(row.get(field) for field in IDENTITY_FIELDS)


def office_confirmation_key(data, name, row, carrier):
    fingerprint = json.dumps((sha256(data).hexdigest(), name, _snapshot(row), carrier),
                             ensure_ascii=False, separators=(",", ":"), default=str)
    return sha256(fingerprint.encode()).hexdigest()


def save_office_pair(client, preview, pair, carrier, bill_at, local_date, open_states, transit_states):
    """Bind only an explicitly confirmed, still-current supplier row."""
    po, awb = pair
    if not re.fullmatch(r"[A-Z0-9/-]{1,100}", po, re.ASCII | re.IGNORECASE):
        raise ValueError("Mã PO NCC không hợp lệ.")
    # Use an uncached query: regular tracking reads can return a shared snapshot.
    rows = (client.table("crm_tracking").select(",".join(IDENTITY_FIELDS))
            .ilike("po_no", po).limit(2).execute().data or [])
    current = unique_supplier_record(rows, po)
    if _snapshot(preview) != _snapshot(current):
        raise ValueError("PO NCC đã thay đổi; kiểm tra lại trước khi gán.")
    previous_awb = str(current.get("awb") or "").strip().upper()
    if previous_awb and previous_awb != awb:
        raise ValueError("PO NCC đã có vận đơn khác; dùng luồng sửa hiện tại để kiểm tra.")
    if previous_awb == awb and current.get("carrier") == carrier:
        return current["id"]
    load = {"awb": awb, "carrier": carrier, "bill_note": "Nhập Excel/Word",
            "bill_at": bill_at, "last_update": local_date}
    if current.get("status") in open_states and current.get("status") not in transit_states:
        load["status"] = "Shipping"
    update = client.table("crm_tracking").update(load)
    for field in IDENTITY_FIELDS:
        value = current[field] if field in current else None
        update = update.is_(field, "null") if value is None else update.eq(field, value)
    response = update.execute().data or []
    if len(response) != 1 or any(response[0].get(key) != value for key, value in (
        ("id", current["id"]), ("order_type", current["order_type"]), ("po_no", current["po_no"]),
        ("awb", awb), ("carrier", carrier),
    )):
        raise ValueError("Chưa xác nhận được cập nhật vận đơn; tải lại Tracking trước khi thử lại.")
    return current["id"]
