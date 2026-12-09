"""Read-only internal projection for goods quotes; modelled after PROFIT FORMULAR.xlsx."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

def _num(x):
    if x is None or str(x).strip() == "":
        raise ValueError("missing")
    result = Decimal(str(x))
    if not result.is_finite():
        raise ValueError("not finite")
    return result

def _rate(row, cfg, col, key):
    raw = row.get(col)
    if raw is None or str(raw).strip() in ("", "nan", "None"):
        raw = cfg.get(key)
    # VAT selectors can supply a percent sign. Canonical line amounts are numeric.
    n = _num(str(raw).strip().removesuffix("%")) / 100
    if not 0 <= n <= 1:
        raise ValueError("invalid rate")
    return n

def _zero(row, key):
    x = row.get(key)
    return Decimal(0) if x is None or str(x).strip() in ("", "nan", "None") else _num(x)

def line(row, cfg, hang_g=(False, None, "")):
    try:
        p, original, ap = (_num(row.get(k)) for k in
            ("Total price(VND)", "Total buying price(VND)", "AP total price(VND)"))
        if p <= 0 or original < 0 or ap <= 0:
            return None
        on, adjusted, issue = hang_g
        if on:
            if issue or adjusted is None or _num(adjusted) < 0:
                return None
            purchase = _num(adjusted)
        elif original > 0:
            purchase = original
        else:
            return None
        gap = p - ap
        duty = original * _rate(row, cfg, "Thuế NK %", "tax")  # Hàng G never modifies another cost.
        vat = p * _rate(row, cfg, "VAT %", "vat")
        payback_rate = _rate(row, cfg, "Payback %", "pay")
        end, buyer, mgmt = ap * Decimal(".05"), p * Decimal(".05"), p * Decimal(".10")
        pb, freight = gap * payback_rate, _zero(row, "Transportation")
        excel = p - (purchase + gap + end + buyer + duty + vat + freight + mgmt) + pb
        erp = _num(row.get("Profit(VND)")) + _zero(row, "TNDN(VND)")
        return dict(sales=p, original=original, purchase=purchase, ap=ap, gap=gap, duty=duty, vat=vat,
                    end=end, buyer=buyer, mgmt=mgmt, payback=pb, freight=freight,
                    erp_duty=_num(row.get("Import tax(%)")), erp_vat=_num(row.get("VAT")),
                    excel=excel, erp=erp, variance=excel-erp)
    except (ValueError, InvalidOperation, TypeError):
        return None

def summary(rows):
    if not rows or any(row is None for row in rows):
        return None
    out = {k: sum(row[k] for row in rows) for k in ("sales", "excel", "erp", "variance")}
    return dict(out, margin=out["excel"]/out["sales"]*100, erp_margin=out["erp"]/out["sales"]*100)

def money(x):
    return f"{x.quantize(Decimal(1), rounding=ROUND_HALF_UP):,}".replace(",", ".")+" đ"

def percent(x):
    return f"{x:.2f}".replace(".", ",")+"%"

def render(st, get_rows, cfg, *, allowed, is_active=None, hang_g_state=None, key="q_internal_profit"):
    if not allowed:
        return False
    if not st.toggle("Lãi dự kiến nội bộ", key=key, help="So sánh Excel nội bộ với cách tính ERP trước TNDN."):
        return False
    active = is_active or (lambda r: True)
    records = [r for r in get_rows() if active(r)]
    if not records:
        st.caption("Nhập một dòng hàng để xem lãi dự kiến.")
        return False
    calc = [line(r, cfg, hang_g_state(r) if hang_g_state else (False, None, "")) for r in records]
    result = summary(calc)
    st.caption("Chỉ nội bộ · Các cột so sánh đều trước TNDN · Không đưa vào báo giá gửi khách.")
    if result:
        m = st.columns(3)
        m[0].metric("Lãi dự kiến · Excel", money(result["excel"]), percent(result["margin"]), delta_color="off")
        m[1].metric("Profit ERP · trước TNDN", money(result["erp"]), percent(result["erp_margin"]), delta_color="off")
        delta = percent(result["margin"]-result["erp_margin"]).replace("%", " điểm %")
        m[2].metric("Nội bộ − ERP", money(result["variance"]), delta, delta_color="off")
    else:
        st.caption("Chưa đủ giá mua, giá bán, AP, tỷ lệ hoặc dữ liệu Hàng G ở một số dòng. Không tính tổng khi còn thiếu.")
    options = list(range(len(records)))
    idx = st.selectbox("Chi tiết theo dòng", options, key=key+"_line",
                       format_func=lambda i: f"{i+1}. {records[i].get('Item code') or records[i].get('Item name') or 'Hạng mục'}")
    if idx not in options or calc[idx] is None:
        st.info("Dòng này chưa đủ dữ liệu.")
        return True
    item = calc[idx]
    rows = [(label, money(item[k]), money(item[k_erp])) for label,k,k_erp in
            (("Thuế nhập khẩu","duty","erp_duty"),("VAT tính vào chi phí","vat","erp_vat"),("Profit trước TNDN","excel","erp"))]
    rows.extend((label,money(item[k]),"") for label,k in
                (("Tiền mua","purchase"),("GAP","gap"),("End user (5% AP)","end"),("Buyer (5% doanh thu)","buyer"),
                 ("Quản lý (10%)","mgmt"),("Vận chuyển","freight"),("Payback","payback")))
    st.dataframe([{"Khoản": label, "Dự kiến nội bộ": x, "ERP": y} for label,x,y in rows],
                 hide_index=True, width="stretch")
    return True
