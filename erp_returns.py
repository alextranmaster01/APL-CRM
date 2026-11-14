"""T08 (MISA M04-03, M05-03): trả lại hàng / giảm giá hàng bán và hàng mua.
Lớp CỘNG THÊM: không sửa crm_payments, PO, quote_calculate hay po_profit_actual. Bảng crm_returns chưa tạo -> ẩn tính năng."""
from decimal import Decimal, ROUND_HALF_UP
from datetime import date, datetime
import re

TABLE = "crm_returns"
SALE, PURCHASE = "sale", "purchase"
KIND_VI = {SALE: "Hàng bán bị trả lại / giảm giá", PURCHASE: "Trả hàng NCC / được giảm giá"}

def _s(v): return "" if v is None or str(v).strip().lower() in ("nan", "none", "nat") else str(v).strip()
def _f(v):
    try: x = float(str(v).replace(",", "")) if _s(v) else 0.0
    except ValueError: return 0.0
    return x if x == x and abs(x) != float("inf") else 0.0
def _k(v): return _s(v).upper()
def _code(v): return re.sub(r"[^A-Z0-9]", "", _s(v).upper())
def _cust(v): return re.sub(r"[^a-z0-9]", "", _s(v).lower())
def _same_cust(a, b): x, y = _cust(a), _cust(b); return not x or not y or x == y or (len(x) >= 3 and x in y)
def vnd(x): return int(Decimal(str(x)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
def _true(v): return v is True or _s(v).lower() in ("true", "1", "t", "yes")
def live(rows): return [r for r in rows or [] if not _true(r.get("deleted"))]

def po_lines(kind, po, customer, cust_orders=(), sup_orders=(), tracking=()):
    """Dòng gộp theo mã hàng của 1 PO: SL tối đa được trả (bán: SL PO khách; mua: SL đã nhận), đơn giá (tiền gốc + VND), tỷ giá."""
    out, key = {}, _k(po)
    if kind == SALE:
        for o in cust_orders:
            if _k(o.get("po_number")) != key or not _same_cust(customer, o.get("customer")): continue
            g = out.setdefault(_code(o.get("item_code")) or _s(o.get("item_name")), {"item_code": _s(o.get("item_code")), "item_name": _s(o.get("item_name")),
                               "cap": 0.0, "value_vnd": 0.0, "value": 0.0, "currency": "VND", "rate": 1.0, "customer_po": _s(o.get("po_number")), "customer": _s(o.get("customer"))})
            g["cap"] += max(0.0, _f(o.get("qty"))); g["value_vnd"] += _f(o.get("total_price")); g["value"] = g["value_vnd"]
    else:
        arrived = {_k(t.get("po_no")) for t in tracking if _s(t.get("order_type")) == "NCC" and _s(t.get("status")) in ("Arrived", "Delivered")}
        for o in sup_orders:
            if _k(o.get("po_number")) != key: continue
            q = max(0.0, _f(o.get("qty")))
            rec = q if key in arrived and _s(o.get("qty_received")) == "" else max(0.0, _f(o.get("qty_received")))   # cùng luật stock_reconcile
            rate = _f(o.get("exchange_rate")) or 1.0
            g = out.setdefault(_code(o.get("item_code")) or _s(o.get("item_name")), {"item_code": _s(o.get("item_code")), "item_name": _s(o.get("item_name")),
                               "cap": 0.0, "qty": 0.0, "value_vnd": 0.0, "value": 0.0, "currency": _s(o.get("currency")) or ("CNY" if rate != 1.0 else "VND"),
                               "rate": rate, "customer_po": _s(o.get("customer_po")), "customer": _s(o.get("customer"))})
            g["cap"] += min(rec, q); g["qty"] += q; g["value_vnd"] += _f(o.get("total_vnd"))
            g["value"] += _f(o.get("total_rmb")) or _f(o.get("buying_price_rmb")) * q
    for g in out.values():
        n = g.get("qty", g["cap"]) or 0.0
        g["unit_vnd"] = g["value_vnd"] / n if n else 0.0
        g["unit_price"] = g["value"] / n if n else 0.0
    return out

def returned_qty(returns, kind, po, item_code):
    return sum(_f(r.get("qty")) for r in live(returns) if r.get("kind") == kind and _k(r.get("po_no")) == _k(po) and _code(r.get("item_code")) == _code(item_code))

def make_return(kind, po, line, qty, amount, rate, reason, doc_date, user, returns=(), lines=None, currency="VND"):
    """Kiểm + dựng 1 phiếu. qty>0: trả hàng, tiền = qty × giá dòng (VND = qty × đơn giá VND dòng). qty=0: giảm giá, tiền = amount × tỷ giá.
    Chặn: âm, SL vượt (đã nhận/giao − đã trả), tổng điều chỉnh vượt giá trị PO, ngày sai, thiếu lý do."""
    if kind not in (SALE, PURCHASE): raise ValueError("Sai loại phiếu")
    qty, amount = _f(qty), _f(amount)
    if qty < 0 or amount < 0: raise ValueError("Không nhận số âm")
    if not _s(reason): raise ValueError("Cần ghi lý do")
    try: d = doc_date if isinstance(doc_date, date) else date.fromisoformat(_s(doc_date)[:10])
    except ValueError: raise ValueError("Ngày chứng từ không hợp lệ") from None
    lines = lines or {}
    if qty > 0:
        if not line: raise ValueError("Chọn dòng hàng để trả")
        left = line["cap"] - returned_qty(returns, kind, po, line["item_code"])
        if qty > left + 1e-9:
            raise ValueError(f"SL trả {qty:g} vượt SL còn được trả {max(left, 0):g} ({'đã giao' if kind == SALE else 'đã nhận'} {line['cap']:g})")
        currency, rate, unit = line["currency"], line["rate"], line["unit_price"]
        amount, amount_vnd = qty * unit, vnd(qty * line["unit_vnd"])
    else:
        rate = _f(rate) or 1.0
        if rate <= 0 or amount <= 0: raise ValueError("Giảm giá: nhập số tiền > 0 và tỷ giá > 0")
        unit, amount_vnd = 0.0, vnd(amount * (1.0 if _k(currency) == "VND" else rate))
    po_val = sum(g["value_vnd"] for g in lines.values())
    used = sum(_f(r.get("amount_vnd")) for r in live(returns) if r.get("kind") == kind and _k(r.get("po_no")) == _k(po))
    if lines and amount_vnd + used > vnd(po_val):
        raise ValueError(f"Tổng trả/giảm {amount_vnd + used:,.0f} vượt giá trị PO {po_val:,.0f} VND")
    first = line or (next(iter(lines.values()), {}) if lines else {})
    return {"kind": kind, "po_no": _s(po), "customer_po": _s(first.get("customer_po")) or (_s(po) if kind == SALE else ""),
            "customer": _s(first.get("customer")), "item_code": _s((line or {}).get("item_code")), "qty": qty,
            "unit_price": unit, "amount": round(amount, 2), "currency": _s(currency) or "VND", "rate": rate, "amount_vnd": amount_vnd,
            "reason": _s(reason)[:500], "doc_date": d.isoformat(), "created_by": _s(user), "deleted": False}

def po_adjust(returns):
    """{PO khách (HOA): {'rev': Σ doanh thu giảm, 'cost': Σ giá vốn giảm}} theo amount_vnd, bỏ phiếu đã xóa."""
    out = {}
    for r in live(returns):
        g = out.setdefault(_k(r.get("customer_po")), {"rev": 0, "cost": 0})
        g["rev" if r.get("kind") == SALE else "cost"] += vnd(_f(r.get("amount_vnd")))
    return out

def adjusted_profit(profit, adj):
    """Lãi PO hiển thị = lãi cũ − doanh thu giảm + giá vốn giảm."""
    return profit - adj.get("rev", 0) + adj.get("cost", 0)

def add_profit_cols(rows, returns, profit_col="Lãi thực"):
    """Thêm cột vào bảng Lãi theo PO, chỉ khi có phiếu (không phiếu -> trả đúng bảng cũ)."""
    adj = po_adjust(returns)
    if not adj: return rows
    out = []
    for r in rows:
        a = adj.get(_k(r.get("PO")), {})
        out.append({**r, "Trả/giảm bán": a.get("rev", 0), "Trả/giảm mua": a.get("cost", 0), "Lãi sau trả hàng": adjusted_profit(r[profit_col], a)})
    return out

def add_debt_cols(rows, returns):
    """Thêm 'phải thu / phải trả NCC sau điều chỉnh' vào bảng đối soát công nợ (không sửa crm_payments)."""
    adj = po_adjust(returns)
    if not adj: return rows
    return [{**r, "Phải thu sau điều chỉnh": r["Còn phải thu"] - adj.get(_k(r.get("PO")), {}).get("rev", 0),
             "Phải trả NCC sau điều chỉnh": r["Còn phải trả NCC"] - adj.get(_k(r.get("PO")), {}).get("cost", 0)} for r in rows]

def read_returns(client):
    """None = bảng chưa tạo (chưa chạy sql/20261113_tra_lai_hang.sql) -> ẩn tính năng, app chạy như cũ."""
    try: return client.table(TABLE).select("*").execute().data or []
    except Exception: return None

def render(st, pd, client, user, returns, cust_orders, sup_orders, tracking, can_sale, can_purchase, refresh, verify=None):
    """Phiếu trả hàng / giảm giá: chọn loại → PO → dòng (hoặc giảm giá) → lưu; danh sách phiếu + xóa (xóa mềm)."""
    kinds = [k for k, ok in ((SALE, can_sale), (PURCHASE, can_purchase)) if ok]
    if not kinds: return
    with st.expander("↩️ Trả lại hàng / giảm giá (MISA)", expanded=False):
        kind = st.radio("Loại", kinds, format_func=KIND_VI.get, horizontal=True, key="ret_kind")
        pos = sorted({_s(o.get("po_number")) for o in (cust_orders if kind == SALE else sup_orders)} - {""})
        po = st.selectbox("PO khách" if kind == SALE else "PO NCC", pos, index=None, key=f"ret_po_{kind}")
        if po:
            cus = next((_s(o.get("customer")) for o in cust_orders if _k(o.get("po_number")) == _k(po)), "") if kind == SALE else ""
            lines = po_lines(kind, po, cus, cust_orders, sup_orders, tracking)
            opts = ["— Giảm giá (không trả hàng) —"] + list(lines)
            pick = st.selectbox("Dòng hàng", opts, key=f"ret_line_{kind}",
                                format_func=lambda k: k if k == opts[0] else f"{lines[k]['item_code']} · {lines[k]['item_name'][:40]} · còn trả "
                                f"{lines[k]['cap'] - returned_qty(returns, kind, po, lines[k]['item_code']):g}")
            line = lines.get(pick)
            c = st.columns(4)
            qty = c[0].number_input("SL trả", min_value=0.0, step=1.0, key="ret_qty", disabled=line is None)
            amt = c[1].number_input("Số tiền giảm", min_value=0.0, step=1000.0, key="ret_amt", disabled=line is not None)
            cur = c[2].text_input("Tiền tệ", "VND", key="ret_cur", disabled=line is not None)
            rate = c[3].number_input("Tỷ giá", min_value=0.0, value=1.0, key="ret_rate", disabled=line is not None)
            d = st.date_input("Ngày chứng từ", format="DD/MM/YYYY", key="ret_date")
            why = st.text_input("Lý do", key="ret_why")
            if st.button("Lưu phiếu", key="ret_save", type="primary"):
                try:
                    row = make_return(kind, po, line, qty if line else 0, 0 if line else amt, rate, why, d, user, returns, lines, cur)
                    client.table(TABLE).insert(row).execute(); refresh(); st.success(f"Đã lưu phiếu {row['amount_vnd']:,.0f} VND"); st.rerun()
                except ValueError as e: st.error(str(e))
        mine = [r for r in live(returns) if r.get("kind") in kinds]
        if mine:
            df = pd.DataFrame([{"ID": r.get("id"), "Loại": KIND_VI.get(r.get("kind")), "PO": r.get("po_no"), "PO khách": r.get("customer_po"),
                                "Mã hàng": r.get("item_code"), "SL": _f(r.get("qty")), "Tiền": _f(r.get("amount")), "Tiền tệ": r.get("currency"),
                                "Tỷ giá": _f(r.get("rate")), "VND": _f(r.get("amount_vnd")), "Ngày": r.get("doc_date"), "Lý do": r.get("reason"),
                                "Người lập": r.get("created_by")} for r in mine])
            ev = st.dataframe(df, hide_index=True, width="stretch", on_select="rerun", selection_mode="multi-row", key="ret_tbl",
                              column_config={c_: st.column_config.NumberColumn(format="localized") for c_ in ("SL", "Tiền", "VND")})
            ids = [mine[i].get("id") for i in ((ev.get("selection") or {}).get("rows") or []) if 0 <= i < len(mine)]
            if ids:   # tick dòng -> mới hiện nút xoá + mật khẩu
                with st.popover(f"🗑 Xóa {len(ids)} phiếu"):
                    pw = st.text_input("Mật khẩu của bạn", type="password", key="ret_del_pw")
                    if st.button("🗑 Xóa", key="ret_del_btn", type="primary"):
                        if verify and not verify(pw): st.error("Sai mật khẩu – chưa xóa.")
                        else:
                            client.table(TABLE).update({"deleted": True, "deleted_by": _s(user), "deleted_at": datetime.now().strftime("%Y-%m-%d %H:%M")}).in_("id", ids).execute()
                            refresh(); st.rerun()
            else: st.caption("☐ Tick phiếu để xóa.")
        st.caption("Không sửa Công nợ / PO / công thức lãi: phải thu, phải trả, lãi PO sau điều chỉnh hiện thêm cột trong 2 bảng của Báo cáo quản trị.")
