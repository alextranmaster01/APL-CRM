"""Validation and formatting for supplier PO references in Streamlit."""

import re
from datetime import datetime


SUPPLIER_PO_REF = re.compile(
    r"(?P<number>[0-9]+)-(?P<code>[A-Z0-9]+(?:-[A-Z0-9]+)*)-"
    r"(?P<index>[1-9][0-9]*)/(?P<total>[1-9][0-9]*)-(?P<date>[0-9]{2}/[0-9]{2}/[0-9]{2})",
    re.ASCII | re.IGNORECASE,
)


def numeric_customer_po(value):
    value = re.sub(r"^PO\s*(?:NO\.?\s*|:\s*)", "", value.strip(), flags=re.I)
    numbers = re.findall(r"\d+", value)
    if len(numbers) != 1 or not numbers[0].isascii():
        raise ValueError("Cần xác nhận phần số PO khách: chỉ tự tạo PO NCC khi có đúng một dãy số.")
    return numbers[0]


def supplier_po_intro(categories, supplier, new_categories):
    categories = set(categories)
    if not categories or categories - (set(new_categories) | {"service"}):
        raise ValueError(f"Cần xác nhận Loại hàng cho từng dòng của NCC {supplier}.")
    if "service" not in categories:
        return "Please help me order"
    if categories == {"service"}:
        return "please help me repair"
    raise ValueError(f"NCC {supplier} có cả Service và hàng mới. Cần xác nhận cách xuất TXT trước khi đặt.")


def supplier_po_refs(customer_po, codes, order_date):
    number = numeric_customer_po(customer_po)
    total = len(codes)
    used = set()
    refs = {}
    for index, (supplier, code) in enumerate(codes.items(), 1):
        if not code:
            raise ValueError(f"Thiếu mã kín NCC {supplier} trong Master Data.")
        if not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", code):
            raise ValueError(f"Mã kín NCC {supplier} có ký tự chưa hỗ trợ trong số PO. Kiểm tra Master Data.")
        if code.upper() in used:
            raise ValueError("Mã kín NCC bị trùng trong đơn. Kiểm tra Master Data.")
        used.add(code.upper())
        refs[supplier] = f"{number}-{code}-{index}/{total}-{order_date:%d/%m/%y}"
    return refs


def parse_supplier_po_ref(value):
    match = SUPPLIER_PO_REF.fullmatch(value)
    if not match:
        return ""
    index, total = match["index"], match["total"]
    if (len(index), index) > (len(total), total):
        return ""
    try:
        datetime.strptime(match["date"], "%d/%m/%y")
    except ValueError:
        return ""
    return value
