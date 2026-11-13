"""T09 (MISA M07-05): chứng từ trước thay đổi => tính lại các số phía sau chịu ảnh hưởng.
APL bán theo PO đích danh: sửa PO NCC / trả NCC (tỷ giá thực) / tờ khai HQ / phân bổ cước -> tìm PO khách dùng giá vốn đó,
so giá vốn, lãi, % lãi trước/sau, ghi lịch sử (crm_audit) và cảnh báo trên PO khách. KHÔNG đổi công thức lãi:
số tính bằng hàm có sẵn (po_profit_actual / item_landed_cost) truyền vào `calc`."""
from datetime import date, datetime

ACTION = "tính lại giá vốn"
LOCK_NOTE = "KỲ ĐÃ KHÓA – không tự sửa, chỉ cảnh báo"
SEP = " | "


def _s(v):
    return "" if v is None else str(v).strip()


def _k(v):
    return _s(v).upper()


def affected_customer_pos(sup_orders, supplier_pos=(), customer_pos=()):
    """{(khách, PO khách)} dùng giá vốn của các PO NCC `supplier_pos` (1 PO NCC có thể cho nhiều PO khách) + PO khách cho sẵn."""
    want_s, want_c = {_k(p) for p in supplier_pos if _s(p)}, {_k(p) for p in customer_pos if _s(p)}
    out = set()
    for o in sup_orders or []:
        cpo = _s(o.get("customer_po"))
        if cpo and (_k(o.get("po_number")) in want_s or _k(cpo) in want_c): out.add((_s(o.get("customer")), cpo))
    return out


def snapshot(keys, calc):
    """{(khách, PO): {cost, profit, revenue, n, date}} – calc(khách, PO) trả dict đó. Lỗi 1 PO -> bỏ PO đó (không chặn lưu)."""
    out = {}
    for cus, po in keys:
        try: out[(cus, po)] = calc(cus, po)
        except Exception: pass
    return out


def pct(profit, revenue):
    return round(profit / revenue * 100, 1) if revenue else 0.0


def is_locked(order_date, lock_until):
    """PO khách thuộc kỳ đã khóa (ngày PO <= ngày khóa). Chưa cấu hình khóa -> False."""
    return bool(lock_until and order_date and order_date <= lock_until)


def diff(before, after, lock_until=None):
    """Các PO khách có giá vốn đổi (>= 1 VND, làm tròn đồng). Bỏ PO mới (trước chưa có dòng giá vốn) – không phải sửa chứng từ cũ."""
    out = []
    for key in sorted(before, key=lambda k: (_k(k[1]), _k(k[0]))):
        b, a = before[key], after.get(key)
        if not a or not b.get("n"): continue
        oc, nc = round(b["cost"]), round(a["cost"])
        if oc == nc: continue
        old = {"cost": oc, "profit": round(b["profit"]), "pct": pct(b["profit"], b["revenue"])}
        new = {"cost": nc, "profit": round(a["profit"]), "pct": pct(a["profit"], a["revenue"])}
        out.append({"customer": key[0], "po": key[1], "old": old, "new": new,
                    "locked": is_locked(a.get("date") or b.get("date"), lock_until)})
    return out


def log_detail(ch, source):
    """Nội dung 1 dòng crm_audit: '<PO> · <khách> | Giá vốn đổi từ X → Y do <nguồn> | Lãi a → b (p% → q%)[ | KỲ ĐÃ KHÓA…]'."""
    o, n = ch["old"], ch["new"]
    parts = [f"{ch['po']} · {ch['customer']}", f"Giá vốn đổi từ {o['cost']:,.0f} → {n['cost']:,.0f} do {source}",
             f"Lãi {o['profit']:,.0f} → {n['profit']:,.0f} ({o['pct']:.1f}% → {n['pct']:.1f}%)"]
    if ch["locked"]: parts.append(LOCK_NOTE)
    return SEP.join(parts)[:500]


def _day(ts):
    t = _s(ts)[:10]
    for f in ("%Y-%m-%d", "%d/%m/%Y"):
        try: return datetime.strptime(t, f).strftime("%d/%m/%Y")
        except ValueError: pass
    return t


def warnings_for(audit_rows, customer, po, limit=5):
    """Cảnh báo trên PO khách: 'Giá vốn đổi từ X → Y do sửa PO NCC … ngày dd/mm/yyyy · Lãi …' (mới nhất trước)."""
    head = f"{_k(po)} · {_k(customer)}"
    rows = [r for r in audit_rows or [] if _s(r.get("action")) in ("", ACTION) and _s(r.get("detail"))]
    rows.sort(key=lambda r: (_s(r.get("ts")), r.get("id") or 0), reverse=True)
    out = []
    for r in rows:
        p = _s(r.get("detail")).split(SEP)
        if len(p) < 2 or _k(p[0]) != head: continue
        by = _s(r.get("username"))
        out.append(f"{p[1]} ngày {_day(r.get('ts'))}" + (f" ({by})" if by else "") + "".join(" · " + x for x in p[2:]))
        if len(out) >= limit: break
    return out


def parse_lock(v):
    """Ngày khóa kỳ từ cấu hình (YYYY-MM-DD hoặc dd/mm/yyyy); trống/sai -> None (không khóa)."""
    if isinstance(v, datetime): return v.date()
    if isinstance(v, date): return v
    for f in ("%Y-%m-%d", "%d/%m/%Y"):
        try: return datetime.strptime(_s(v)[:10], f).date()
        except ValueError: pass
    return None
