"""T06 Khóa kỳ (MISA M01-02): chặn tạo / sửa / xóa chứng từ có ngày <= ngày khóa (crm_settings.period_locked_until).
Hàm thuần (không gọi DB) – streamlit_app.py gọi trước mọi lệnh ghi; sql/20261113_khoa_ky.sql chặn lại ở database.

Ngày chứng từ (anh Alex chốt 13/11/2026):
- db_customer_orders (PO khách), db_supplier_orders (PO NCC): order_date (ngày PO)
- crm_payments: invoice_date (ngày HĐ) cho phần hóa đơn; payment_date (ngày thu) cho phần thu tiền
  -> HĐ tháng đã khóa vẫn ghi thu được bằng ngày thu sau ngày khóa (chỉ đổi payment_status / payment_date)
- crm_supplier_payments: paid_date (ngày trả), chỉ dòng status = 'Đã trả'
- crm_company_expenses: expense_date (ngày chi)
- crm_customs_decl: reg_date (ngày tờ khai); crm_customs_lines: reg_date của tờ khai cùng decl_no
"""
from datetime import date, datetime

SETTING_KEY = "period_locked_until"
SETTINGS_TABLE = "crm_settings"
SUP_PAY_DONE = "Đã trả"
PAY_COLS = frozenset({"payment_status", "payment_date"})   # phần "thu tiền" của crm_payments
# bảng -> [(cột ngày, nhóm cột thuộc chứng từ đó: None = mọi cột, "rest" = mọi cột trừ PAY_COLS)]
RULES = {
    "db_customer_orders": [("order_date", None)],
    "db_supplier_orders": [("order_date", None)],
    "crm_payments": [("invoice_date", "rest"), ("payment_date", PAY_COLS)],
    "crm_supplier_payments": [("paid_date", None)],
    "crm_company_expenses": [("expense_date", None)],
    "crm_customs_decl": [("reg_date", None)],
    "crm_customs_lines": [("reg_date", None)],   # lấy từ tờ khai (decl_date)
}
IGNORE_COLS = frozenset({"id", "created_at", "updated_at"})


class PeriodLocked(ValueError):
    pass


def to_date(v):
    """dd/mm/YYYY | YYYY-mm-dd (có giờ) | date -> date; sai / rỗng -> None."""
    if isinstance(v, datetime): return v.date()
    if isinstance(v, date): return v
    s = str(v or "").strip()[:10]
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
        try: return datetime.strptime(s, fmt).date()
        except ValueError: pass
    return None


def lock_date(settings_rows):
    """Ngày khóa từ các dòng crm_settings; rỗng / chưa có bảng -> None (không khóa)."""
    for r in settings_rows or []:
        if str(r.get("key") or "") == SETTING_KEY: return to_date(r.get("value"))
    return None


def message(lock):
    return f"Kỳ đến {lock:%d/%m/%Y} đã khóa – nhờ Giám đốc mở khóa"


def _doc_date(table, row, col, decl_date=None):
    if table == "crm_customs_lines": return to_date(decl_date(row.get("decl_no"))) if decl_date else None
    if table == "crm_supplier_payments" and str(row.get("status") or "").strip() != SUP_PAY_DONE: return None
    return to_date(row.get(col))


def _in_group(group, cols):
    if group is None or "*" in cols: return bool(cols)
    if group == "rest": return bool(set(cols) - PAY_COLS)
    return bool(set(cols) & group)


def _hit(table, row, lock, cols, decl_date):
    for col, group in RULES[table]:
        d = _doc_date(table, row, col, decl_date)
        if d and d <= lock and _in_group(group, cols): return d
    return None


def check(table, op, lock, old_rows=(), payload=None, decl_date=None):
    """Raise PeriodLocked nếu lệnh ghi đụng chứng từ thuộc kỳ đã khóa. op: insert|upsert|update|delete.
    old_rows: dòng hiện có bị sửa / xóa; payload: dict (update) hoặc list dòng mới (insert/upsert)."""
    if not lock or table not in RULES: return
    if op == "delete":
        for r in old_rows:
            if _hit(table, r, lock, {"*"}, decl_date): raise PeriodLocked(message(lock))
        return
    if op in ("insert", "upsert"):
        rows = payload if isinstance(payload, list) else [payload] if isinstance(payload, dict) else []
        olds = {str(r.get("id")): r for r in old_rows if r.get("id") is not None}
        for r in rows:
            old = olds.get(str(r.get("id"))) if isinstance(r, dict) else None
            if old is not None: check(table, "update", lock, [old], r, decl_date)
            elif isinstance(r, dict) and _hit(table, r, lock, {"*"}, decl_date): raise PeriodLocked(message(lock))
        return
    if op == "update" and isinstance(payload, dict):
        for old in old_rows:
            new = {**old, **payload}
            changed = {c for c in payload if c not in IGNORE_COLS and str(old.get(c) if old.get(c) is not None else "") != str(payload[c] if payload[c] is not None else "")}
            if not changed: continue                      # ghi lại y hệt -> không phải sửa
            if _hit(table, old, lock, changed, decl_date) or _hit(table, new, lock, changed, decl_date): raise PeriodLocked(message(lock))
