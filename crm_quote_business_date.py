"""Quotation issue dates are civil dates, not save timestamps or local server time."""
from datetime import date, datetime
import re
import unicodedata

_MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()


def parse_quote_business_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None
    raw = value.strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
            return date.fromisoformat(raw)
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}[T ].+", raw):
            return datetime.fromisoformat(raw).date()
        if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", raw):
            return datetime.strptime(raw, "%d/%m/%Y").date()
    except ValueError:
        return None
    return None


def quote_history_path(customer, quote_folder, value):
    day = parse_quote_business_date(value)
    if day is None:
        raise ValueError("Ngày báo giá không hợp lệ.")
    return ["QUOTATION_HISTORY", customer, str(day.year), _MONTHS[day.month - 1], quote_folder]


def _label_key(value):
    text = unicodedata.normalize("NFD", value.casefold().replace("đ", "d"))
    return "".join(c for c in text if c.isascii() and c.isalnum())


def put_quote_business_date(ws, day, *, header_row):
    """Fill explicitly labelled quote-date fields before the line-item header."""
    from openpyxl.cell.cell import MergedCell

    found = False
    labels = {"date", "quotedate", "quotationdate", "ngay", "ngaybaogia", "ngaydatedate",
              "ngaydate", "datengay", "ngaybaogiaquotationdate", "quotationdatengaybaogia"}
    for row in list(ws.iter_rows(max_row=header_row - 1)):
        for cell in row:
            if isinstance(cell, MergedCell) or not isinstance(cell.value, str):
                continue
            match = re.match(r"^(.*?)(?:\s*[:：]\s*(.*))?$", cell.value.strip())
            label, current = match.groups()
            if _label_key(label) not in labels:
                continue
            if current:
                cell.value = f"{label.strip()}: {day:%d/%m/%Y}"
            else:
                end = next((m.max_col for m in ws.merged_cells.ranges if cell.coordinate in m), cell.column)
                target = ws.cell(cell.row, end + 1)
                if isinstance(target, MergedCell):
                    cell.value = f"{label.strip()}: {day:%d/%m/%Y}"
                else:
                    target.value, target.number_format = day, "dd/mm/yyyy"
            found = True
    if not found:
        # Preserve unknown customer templates instead of replacing an unidentified cell.
        ws.append(["Ngày báo giá / Quotation date", day])
        ws.cell(ws.max_row, 2).number_format = "dd/mm/yyyy"


def unique_quote_folder(root_id, path, list_child_ids):
    """Resolve exact existing dossier read-only. Missing or ambiguous never creates a folder."""
    parent = root_id
    for name in path:
        children = list_child_ids(parent, name)
        if len(children) != 1:
            raise ValueError("Không tìm được duy nhất thư mục Drive của báo giá.")
        (parent,) = children
    return parent
