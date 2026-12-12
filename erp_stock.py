"""T10 – Cảnh báo tồn kho âm + kiểm kê (MISA M07-06, M23-02). Hàm thuần, không đụng DB/UI.

Tồn theo mã (đã chuẩn hoá) = Σ nhập − Σ xuất + Σ điều chỉnh:
- nhập  = SL đã nhận PO NCC (qty_received; trống + Tracking NCC Arrived/Delivered -> qty) – cùng quy tắc stock_reconcile;
- xuất  = SL dòng PO khách đã Delivered (Tracking KH);
- điều chỉnh = crm_stock_moves (dòng sinh khi Giám đốc duyệt kiểm kê, qty có dấu = diff).
"""
from __future__ import annotations
from typing import Any, Callable, Iterable, Mapping

MODES = ("warn", "block")
EPS = 1e-9


def _f(v: Any) -> float:
    try: return float(str(v).replace(",", "")) if str(v or "").strip() else 0.0
    except ValueError: return 0.0


def _s(v: Any) -> str:
    return "" if v is None else str(v).strip()


def stock_mode(value: Any) -> str:
    """crm_settings stock_negative: 'block' = chặn; mọi giá trị khác / thiếu bảng = 'warn' (mặc định)."""
    v = _s(value).lower()
    return v if v in MODES else "warn"


def _track(tracking: Iterable[Mapping], po_key: Callable) -> dict:
    return {(_s(t.get("order_type")), po_key(t.get("po_no"))): _s(t.get("status")) for t in tracking}


def stock_balance(cust_orders: Iterable[Mapping], sup_orders: Iterable[Mapping], tracking: Iterable[Mapping],
                  moves: Iterable[Mapping], key_of: Callable[[Any, Any], str], po_key: Callable) -> dict:
    """{mã: {'name', 'in', 'out', 'adj', 'qty'}}. key_of(item_code, partner) -> mã chuẩn hoá ('' = bỏ qua)."""
    tr, bal = _track(tracking, po_key), {}

    def row(k, name=""):
        r = bal.setdefault(k, {"name": "", "in": 0.0, "out": 0.0, "adj": 0.0, "qty": 0.0})
        if name and not r["name"]: r["name"] = name
        return r
    for o in sup_orders:
        k = key_of(o.get("item_code"), o.get("supplier"))
        if not k: continue
        arrived = tr.get(("NCC", po_key(o.get("po_number")))) in ("Arrived", "Delivered")
        q = max(0.0, _f(o.get("qty")))
        rec = q if arrived and _s(o.get("qty_received")) == "" else max(0.0, _f(o.get("qty_received")))
        if rec: row(k, _s(o.get("item_name")))["in"] += rec
    for o in cust_orders:
        if tr.get(("KH", po_key(o.get("po_number")))) != "Delivered": continue
        k = key_of(o.get("item_code"), o.get("customer"))
        if k: row(k, _s(o.get("item_name")))["out"] += max(0.0, _f(o.get("qty")))
    for m in moves:
        k = key_of(m.get("item_code"), "")
        if k: row(k)["adj"] += _f(m.get("qty"))
    for r in bal.values(): r["qty"] = r["in"] - r["out"] + r["adj"]
    return bal


def issue_check(balance: Mapping, lines: Iterable[Mapping], key_of: Callable, mode: str = "warn") -> tuple[str, list]:
    """Kiểm tra 1 lần xuất (các dòng PO khách sắp Delivered, CHƯA tính vào balance).
    -> ('ok' | 'warn' | 'block', [{'Mã','Tồn','Xuất','Tồn sau'}]). Xuất đúng bằng tồn -> ok."""
    need = {}
    for o in lines:
        k = key_of(o.get("item_code"), o.get("customer"))
        if k: need[k] = need.get(k, 0.0) + max(0.0, _f(o.get("qty")))
    short = []
    for k, q in need.items():
        ton = float((balance.get(k) or {}).get("qty", 0.0))
        if q > 0 and ton - q < -EPS: short.append({"Mã": k, "Tồn": ton, "Xuất": q, "Tồn sau": ton - q})
    if not short: return "ok", []
    return ("block" if stock_mode(mode) == "block" else "warn"), short


def negative_report(balance: Mapping) -> list:
    """Báo cáo 'Mã đang âm' (âm nhất lên trước)."""
    out = [{"Mã": k, "Tên": r["name"], "Nhập": r["in"], "Xuất": r["out"], "Điều chỉnh": r["adj"], "Tồn": r["qty"]}
           for k, r in balance.items() if r["qty"] < -EPS]
    return sorted(out, key=lambda x: (x["Tồn"], x["Mã"]))


def count_lines(balance: Mapping, entries: Iterable[Mapping], key_of: Callable, count_id: str, user: str, day: str) -> list:
    """Phiếu kiểm kê: SL hệ thống chốt lúc đếm; diff = thực tế − hệ thống (thừa > 0, thiếu < 0). Bỏ dòng không có mã / trùng mã (giữ dòng sau)."""
    out = {}
    for e in entries:
        k = key_of(e.get("item_code"), "")
        if not k or _s(e.get("actual_qty")) == "": continue
        sysq, act = float((balance.get(k) or {}).get("qty", 0.0)), _f(e.get("actual_qty"))
        out[k] = {"count_id": count_id, "item_code": k, "system_qty": sysq, "actual_qty": act, "diff": act - sysq,
                  "reason": _s(e.get("reason")), "counted_by": user, "date": day, "status": "pending"}
    return list(out.values())


def approve_moves(count_rows: Iterable[Mapping], approver: str, day: str) -> list:
    """Duyệt kiểm kê -> dòng điều chỉnh MỚI (qty = diff) cho dòng 'pending' có chênh lệch. Không sửa dòng cũ."""
    return [{"date": day, "item_code": _s(r.get("item_code")), "qty": _f(r.get("diff")), "kind": "Kiểm kê",
             "ref": _s(r.get("count_id")), "created_by": approver}
            for r in count_rows if _s(r.get("status")) == "pending" and abs(_f(r.get("diff"))) > EPS]


def crm_inventory_rows(balance: Mapping, query: str = "", matched_keys=()) -> list:
    """Read-only inventory view. Use the canonical balance as-is, never historical Q'ty."""
    import unicodedata
    def norm(value):
        text = unicodedata.normalize("NFD", _s(value).casefold().replace("đ", "d"))
        return "".join(c for c in text if c.isascii() and c.isalnum())
    wanted = norm(query)
    match = set(matched_keys)
    rows = []
    for code, item in balance.items():
        if not code or "qty" not in item:
            continue
        name = _s(item.get("name"))
        if wanted and code not in match and wanted not in norm(code) and wanted not in norm(name):
            continue
        rows.append({"Mã kho":code, "Tên hàng":name, "Tồn thực tế CRM":item["qty"],
                     "Đã nhập":item.get("in", 0), "Đã xuất":item.get("out", 0), "Điều chỉnh":item.get("adj", 0)})
    return sorted(rows, key=lambda row: row["Mã kho"])
