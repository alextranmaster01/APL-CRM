"""21/11 anh Alex: trả NCC ngay trong tab Chi phí = ghi thẳng vào sổ trả NCC (crm_supplier_payments), không nhập lần 2.
PO khách nhiều NCC -> tách từng NCC, mỗi NCC 1 bill; 1 NCC -> 1 lần. % đã trả đọc lại từ chính sổ này (Dashboard, Việc của tôi, Trả NCC).
Hàm thuần (không gọi DB); ghi DB do streamlit_app.supplier_settle_ctx làm."""
from erp_cost_match import split_int

DONE = "Đã trả"


def _s(v):
    return "" if v is None else str(v).strip()


def _k(v):
    return _s(v).upper()


def _f(v):
    try: return float(str(v).replace(",", "")) if _s(v) else 0.0
    except ValueError: return 0.0


def paid_pct(stages):
    """% đã trả = Σ đợt Đã trả / Σ mọi đợt, theo VND dự kiến (nhiều PO NCC -> đúng tỉ trọng tiền); thiếu VND -> theo % điều khoản."""
    if not stages: return 0.0
    done = lambda r: _s(r.get("status")) == DONE
    for f in ("amount_vnd_est", "percent"):
        if all(_f(r.get(f)) > 0 for r in stages):
            return round(100 * sum(_f(r.get(f)) for r in stages if done(r)) / sum(_f(r.get(f)) for r in stages), 1)
    return round(100 * sum(1 for r in stages if done(r)) / len(stages), 1)


def po_suppliers(customer, customer_po, sup_orders, pays):
    """Các NCC của 1 PO khách: [{supplier_po, supplier, total_vnd, paid_vnd, pct, pending[], stages[], shared}] theo thứ tự NCC.
    Nguồn: db_supplier_orders (PO NCC thuộc PO khách) + crm_supplier_payments (đợt trả). shared = PO NCC dùng chung nhiều PO khách."""
    ck, pk = _s(customer).casefold(), _k(customer_po)
    owners, out = {}, {}
    for o in sup_orders:
        spo = _s(o.get("po_number"))
        if not spo: continue
        owners.setdefault(_k(spo), set()).add(_k(o.get("customer_po")))
        if _k(o.get("customer_po")) != pk or (ck and _s(o.get("customer")).casefold() not in ("", ck)): continue
        g = out.setdefault(_k(spo), {"supplier_po": spo, "supplier": _s(o.get("supplier")), "total_vnd": 0.0, "total_rmb": 0.0})
        g["total_vnd"] += _f(o.get("total_vnd")); g["total_rmb"] += _f(o.get("total_rmb"))
    for k, g in out.items():
        st_ = sorted([r for r in pays if _k(r.get("supplier_po")) == k], key=lambda r: (_s(r.get("due_date"))[6:10], _s(r.get("due_date"))[3:5], _s(r.get("due_date"))[:2], r.get("id") or 0))
        g["stages"], g["pending"] = st_, [r for r in st_ if _s(r.get("status")) != DONE]
        g["paid_vnd"] = sum(_f(r.get("amount_vnd_paid")) for r in st_ if _s(r.get("status")) == DONE)
        g["pct"] = paid_pct(st_)
        g["shared"] = len(owners.get(k, set()) - {""}) > 1
    return sorted(out.values(), key=lambda g: (g["supplier"].casefold(), g["supplier_po"]))


def po_paid_summary(sups):
    """% đã trả NCC của cả PO khách (theo trị giá từng NCC) + số NCC đã trả xong."""
    if not sups: return {"pct": None, "done": 0, "n": 0}
    w = [g["total_vnd"] or sum(_f(r.get("amount_vnd_est")) for r in g["stages"]) for g in sups]
    tot = sum(w)
    pct = round(sum(g["pct"] * x for g, x in zip(sups, w)) / tot, 1) if tot else round(sum(g["pct"] for g in sups) / len(sups), 1)
    return {"pct": pct, "done": sum(1 for g in sups if g["stages"] and not g["pending"]), "n": len(sups)}


def allocate(stages, actual_vnd):
    """Chia số VND thực trả cho các đợt chọn theo VND dự kiến (thiếu thì theo %), đúng từng đồng -> [(id, VND)]."""
    w = [_f(r.get("amount_vnd_est")) or _f(r.get("percent")) for r in stages]
    return list(zip([r.get("id") for r in stages], split_int(int(round(actual_vnd)), w)))


def pay_payloads(stages, actual_vnd, paid_date, ref, user):
    """Payload ghi Đã trả cho từng đợt (cùng format form Trả NCC: amount_vnd_paid, rate_paid, paid_date dd/mm/yyyy, ref_no)."""
    by_id = {r.get("id"): r for r in stages}
    out = []
    for rid, vnd in allocate(stages, actual_vnd):
        fc = _f(by_id[rid].get("amount_fc"))
        out.append((rid, {"status": DONE, "paid_date": paid_date, "amount_vnd_paid": float(vnd),
                          "rate_paid": round(vnd / fc, 2) if fc else 0.0, "ref_no": _s(ref), "paid_by": _s(user)}))
    return out


def customer_pos(sup_orders, pays):
    """21/11 anh Alex: thẻ 🏦 Trả NCC trong Chi phí – mọi PO khách có PO NCC: [{customer, customer_po, n, done, pct}], PO còn nợ NCC lên đầu."""
    seen = {}
    for o in sup_orders:
        cpo = _s(o.get("customer_po"))
        if cpo and _s(o.get("po_number")): seen.setdefault((_s(o.get("customer")).casefold(), _k(cpo)), (_s(o.get("customer")), cpo))
    out = []
    for cus, cpo in seen.values():
        sm = po_paid_summary(po_suppliers(cus, cpo, sup_orders, pays))
        out.append({"customer": cus, "customer_po": cpo, "n": sm["n"], "done": sm["done"], "pct": sm["pct"] or 0.0})
    return sorted(out, key=lambda r: (r["done"] >= r["n"], r["customer"].casefold(), r["customer_po"]))
