"""Validation and formatting for supplier PO references in Streamlit."""

import re
from datetime import datetime


# Số tạm app tự cấp: TAM-<ngày>-<6 ký tự>. Không chứa tên khách nên được in nguyên trong số PO NCC.
TEMP_PO = r"TAM-[0-9]{8}-[A-Z0-9]{6}"
SUPPLIER_PO_REF = re.compile(
    r"(?:(?P<cust>(?!TAM-)[A-Z0-9]+)-)?(?P<number>" + TEMP_PO + r"|[0-9]+(?:-[0-9]+)*)-(?P<code>[A-Z0-9]+(?:-[A-Z0-9]+)*)-"
    r"(?P<index>[1-9][0-9]*)/(?P<total>[1-9][0-9]*)-(?P<date>[0-9]{2}/[0-9]{2}/[0-9]{2})",
    re.ASCII | re.IGNORECASE,
)


def numeric_customer_po(value):
    value = re.sub(r"^PO\s*(?:NO\.?\s*|:\s*)", "", value.strip(), flags=re.I)
    # Anh Alex 23/12: PO đặt bằng số tạm thì số PO NCC theo đúng số tạm đó, không rút còn mỗi ngày đặt
    if re.fullmatch(TEMP_PO, value.strip(), re.ASCII | re.I): return value.strip().upper()
    # Anh Alex 27/11: giữ các nhóm toàn số + gạch nối, bỏ nhóm có chữ (không lộ tên khách):
    # HP-APOLLO-2611-38 -> 2611-38, HMV2-261123-02 -> 261123-02
    tokens = re.split(r"[^A-Za-z0-9]+", value)
    groups = [t for t in tokens if t.isascii() and t.isdigit()]
    if not groups:  # chỉ có nhóm dính chữ (vd CHEM261028) -> lấy phần số trong đó
        groups = [d for t in tokens for d in re.findall(r"[0-9]+", t)]
    if not groups:
        raise ValueError("Số PO khách không có chữ số nào. Kiểm tra lại số PO khách.")
    return "-".join(groups)


def supplier_po_intro(categories):
    categories = set(categories)
    if "service" not in categories:
        return "Please help me order"  # Loại hàng trống/khác -> mặc định đặt hàng
    return "please help me repair" if categories == {"service"} else "Please help me order and repair"


def supplier_po_refs(customer_po, codes, order_date, start=1, total=None, customer_code=None):
    number = numeric_customer_po(customer_po)
    if customer_code is not None:  # anh Alex 27/11: <mã kín khách>-<nhóm số PO khách>-<mã kín NCC>-i/n-ngày
        customer_code = customer_code.strip().upper()
        if not re.fullmatch(r"[A-Z0-9]+", customer_code):
            raise ValueError("Thiếu hoặc sai mã kín khách hàng trong Master Data (chỉ chữ và số).")
        number = f"{customer_code}-{number}"
    total = total or len(codes)
    used = set()
    refs = {}
    for index, (supplier, code) in enumerate(codes.items(), start):
        if not code:
            raise ValueError(f"Thiếu mã kín NCC {supplier} trong Master Data.")
        if not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", code):
            raise ValueError(f"Mã kín NCC {supplier} có ký tự chưa hỗ trợ trong số PO. Kiểm tra Master Data.")
        if code.upper() in used:
            raise ValueError("Mã kín NCC bị trùng trong đơn. Kiểm tra Master Data.")
        used.add(code.upper())
        refs[supplier] = f"{number}-{code}-{index}/{total}-{order_date:%d/%m/%y}"
    return refs


def renumbered_ref(ref, customer_po, code=""):
    """Số PO NCC gợi ý khi PO khách có số chính thức: thay phần số, giữ mã kín, thứ tự i/n và ngày. '' nếu không suy ra được."""
    match = SUPPLIER_PO_REF.fullmatch(ref.strip())
    if not match: return ""
    try: number = numeric_customer_po(customer_po)
    except ValueError: return ""
    tail = f"-{match['index']}/{match['total']}-{match['date']}"
    head, cust = ref.strip()[:-len(tail)], match["cust"]
    if code.strip() and head.upper().endswith(f"-{code.strip().upper()}"):   # mã kín NCC có thể mở đầu bằng số
        code = head[-len(code.strip()):]
        cust = (re.fullmatch(rf"(?:((?!TAM-)[A-Z0-9]+)-)?(?:{TEMP_PO}|[0-9]+(?:-[0-9]+)*)", head[:-len(code) - 1], re.ASCII | re.I) or [None, ""])[1]
    else: code = match["code"]
    return "-".join(x for x in (cust, number, code) if x) + tail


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
