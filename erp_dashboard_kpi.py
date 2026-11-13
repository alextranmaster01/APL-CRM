"""T12 – Thẻ KPI Dashboard (MISA M22-02, M22-03): lợi nhuận gộp, dòng tiền, phải thu/phải trả, tồn kho.
Hàm thuần, KHÔNG có công thức mới: chỉ cộng số đã có (profit_vnd của quote_calculate trong crm_shared_history,
crm_payments đã thu, sổ trả NCC, sổ chi phí công ty, receivable_aging, tồn kho MISA import).
Mỗi thẻ trả kèm danh sách chi tiết: số trên thẻ = tổng cột tiền của danh sách."""


def _vnd(v):
    return int(round(float(v or 0)))


def gross_profit(cust_orders, hist, d0, d1, *, pdate, num, s, cmatch):
    """Σ lợi nhuận (profit_vnd) các PO khách có ngày PO trong [d0, d1]; cùng luật nối với po_profit_actual."""
    pos = {}
    for o in cust_orders:
        d = pdate(o.get("order_date"))
        if d is None or not d0 <= d <= d1 or not s(o.get("po_number")).strip(): continue
        g = pos.setdefault((s(o.get("customer")), s(o.get("po_number")).strip()), {"d": d, "rev": 0.0})
        g["rev"] += num(o.get("total_price")); g["d"] = min(g["d"], d)
    by_po = {}
    for h in hist: by_po.setdefault(s(h.get("quote_no")).strip().upper(), []).append(h)
    rows = []
    for (cus, po), g in sorted(pos.items(), key=lambda x: (x[1]["d"], x[0][1])):
        hs = [h for h in by_po.get(po.upper(), []) if cmatch(cus, h.get("customer"))]
        rows.append({"PO": po, "Khách": cus, "Ngày PO": g["d"], "Doanh số": _vnd(g["rev"]),
                     "Lợi nhuận gộp": _vnd(sum(num(h.get("profit_vnd")) for h in hs)), "Có bảng chi phí": "Có" if hs else "Chưa"})
    return {"value": sum(r["Lợi nhuận gộp"] for r in rows), "rows": rows, "missing": sum(r["Có bảng chi phí"] == "Chưa" for r in rows)}


def cash_flow(payments, sup_pays, expenses, d0, d1, *, pdate, num, s, is_paid, done_status):
    """Dòng tiền kỳ = Σ đã thu (crm_payments đã nhận, theo payment_date) − Σ đã trả NCC (amount_vnd_paid, theo paid_date)
    − Σ chi phí công ty đã chi (expense_date). Trả danh sách từng khoản: thu dương, chi âm."""
    inr = lambda v: (d := pdate(v)) is not None and d0 <= d <= d1
    rows = []
    for p in payments:
        if is_paid(p) and inr(p.get("payment_date")):
            rows.append({"Ngày": pdate(p.get("payment_date")), "Loại": "Thu khách", "Đối tác": s(p.get("partner")),
                         "Chứng từ": s(p.get("invoice_no")) or s(p.get("po_no")), "Số tiền": _vnd(num(p.get("amount")))})
    for p in sup_pays:
        if s(p.get("status")) == done_status and inr(p.get("paid_date")):
            rows.append({"Ngày": pdate(p.get("paid_date")), "Loại": "Trả NCC", "Đối tác": s(p.get("supplier")),
                         "Chứng từ": s(p.get("supplier_po")), "Số tiền": -_vnd(num(p.get("amount_vnd_paid")))})
    for e in expenses:
        if inr(e.get("expense_date")):
            rows.append({"Ngày": pdate(e.get("expense_date")), "Loại": "Chi phí công ty", "Đối tác": s(e.get("customer")),
                         "Chứng từ": s(e.get("detail")), "Số tiền": -_vnd(num(e.get("amount")))})
    rows.sort(key=lambda r: (r["Ngày"], r["Loại"]))
    tot = lambda t: sum(r["Số tiền"] for r in rows if r["Loại"] == t)
    return {"value": sum(r["Số tiền"] for r in rows), "rows": rows, "in": tot("Thu khách"), "out_sup": -tot("Trả NCC"), "out_exp": -tot("Chi phí công ty")}


def receivable(aging_rows, buckets):
    """Phải thu theo nhóm tuổi nợ: dùng nguyên kết quả receivable_aging (không tính lại)."""
    return {"value": _vnd(sum(r["Tổng nợ"] for r in aging_rows)), "rows": list(aging_rows),
            "buckets": {b: _vnd(sum(r.get(b, 0) for r in aging_rows)) for b in buckets}}


def payable(sup_pays, *, pdate, num, s, done_status):
    """Phải trả NCC = các đợt trong sổ trả NCC chưa 'Đã trả' (số dự kiến VND)."""
    rows = [{"NCC": s(p.get("supplier")), "PO NCC": s(p.get("supplier_po")), "Hạn trả": pdate(p.get("due_date")),
             "Còn phải trả (VND)": _vnd(num(p.get("amount_vnd_est")))} for p in sup_pays if s(p.get("status")) != done_status]
    rows.sort(key=lambda r: (r["Hạn trả"] is None, r["Hạn trả"] or 0))
    return {"value": sum(r["Còn phải trả (VND)"] for r in rows), "rows": rows}


def stock(snap, *, pdate, num, s):
    """Tồn kho theo bản import MISA mới nhất (as_of): số mã (SL > 0), giá trị tồn theo giá nhập MISA."""
    days = {s(r.get("as_of")): pdate(r.get("as_of")) for r in snap}
    if not days: return {"value": 0, "n_sku": 0, "as_of": "", "rows": []}
    last = max(days, key=lambda k: (days[k] is not None, days[k] or 0, k))
    rows = [{"Mã hàng": s(r.get("sku")), "Tên hàng": s(r.get("item_name") or r.get("name")), "Kho": s(r.get("warehouse")),
             "SL tồn": num(r.get("qty")), "Giá trị tồn": _vnd(num(r.get("value")))} for r in snap if s(r.get("as_of")) == last]
    rows.sort(key=lambda r: -r["Giá trị tồn"])
    return {"value": sum(r["Giá trị tồn"] for r in rows), "n_sku": len({r["Mã hàng"] for r in rows if r["SL tồn"] > 0}), "as_of": last, "rows": rows}
