# Stub cho _po.py (Nhập PO mới): dùng lại _qm_stub + đọc lịch sử báo giá trực tiếp (thay supabase.table(...)).
from _qm_stub import *
from _qm_stub import __all__ as _A
from openpyxl import load_workbook
import collections
def po_read_quote_history():
    return sorted(fetch_all_rows("crm_quotations_log"), key=lambda r: tuple(str(r.get(k) or "") for k in ("history_id", "item_code", "specs")) + (r.get("id") or 0,))
__all__ = _A + ["load_workbook", "collections", "po_read_quote_history"]
