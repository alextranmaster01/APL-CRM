"""Carry-out OCR independent of quotation/price parsing."""
import re
import math
import unicodedata


def normalize(value):
    text = unicodedata.normalize('NFKD', str(value).lower()).replace('đ', 'd')
    return ''.join(c for c in text if c.isalnum() and not unicodedata.combining(c))


HEADERS = {k: {normalize(x) for x in v.split('|')} for k, v in {
    'item_name': 'Name|Item name|Item description|Description|Product name|Tên|Tên hàng|Tên sản phẩm|Tên thiết bị|品名|产品名称|物料名称|名称|设备名称|货物名称|品名名称',
    'qty': 'Qty|Q’ty|Quantity|SL|Số lượng|数量|数目|件数|数量pcs',
    'serial_no': 'Serial|Serial no|Serial number|S/N|SN|Số serial|Số sê ri|Số máy|序列号|序号编码|机身号|出厂编号|序列號',
    'specs': 'Specs|Specification|Specifications|Model|Model no|Part number|P/N|PN|Part no|Quy cách|Thông số|Mã hàng|Mã sản phẩm|型号|规格|规格型号|料号|物料编码|型號|規格',
}.items()}


def parse_grid(grid):
    """Read explicit headings only; never invent quantity or split serials."""
    rows, mapping = [], None
    for cells in grid:
        cells = [str(c).strip() for c in cells]
        found = {}
        for i, cell in enumerate(cells):
            for field, names in HEADERS.items():
                if any(normalize(part) in names for part in [cell, *re.split(r'[/()\n]', cell)]) and field not in found:
                    found[field] = i
        if 'item_name' in found and 'qty' in found and ('serial_no' in found or 'specs' in found):
            mapping = found
            continue
        if mapping is None:
            continue
        row = {f: cells[mapping[f]] if f in mapping and mapping[f] < len(cells) else '' for f in HEADERS}
        if not any(row.values()):
            continue
        if normalize(row['item_name']) in {'total', 'subtotal', 'tong', 'tongcong', '合计', '总计', '合計'}:
            break
        q = row['qty'].strip()
        # Preserve ambiguity of thousands separators; user verifies before saving.
        row['qty'] = float(q.replace(',', '.')) if re.fullmatch(r'\d+(?:[.,]\d{1,2})?', q) else None
        rows.append(row)
    return rows


def valid_quantity(value):
    try:
        return math.isfinite(float(value)) and float(value) > 0
    except (TypeError, ValueError):
        return False
