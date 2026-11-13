"""Báo cáo giao dịch theo kỳ (Dashboard, anh Alex 08/11/2026):
tháng/năm -> đơn hàng khách (PO, item, giá bán) + mua NCC (PO NCC, giá mua) + trả NCC, xuất Excel.
Hàm thuần, tính thẳng từ bảng gốc (không lưu bản sao). Helper đọc ngày/số/khách truyền vào để dùng chung luật với app."""
from datetime import date


def period_range(kind, today, year=None, month=None):
    """'Tháng này' / 'Tháng trước' / 'Năm nay' / 'Năm trước' / 'Chọn' (year, month=None -> cả năm) -> (từ ngày, đến ngày, nhãn)."""
    if kind == "Tháng trước":
        y, m = (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)
    elif kind == "Năm nay": y, m = today.year, None
    elif kind == "Năm trước": y, m = today.year - 1, None
    elif kind == "Chọn": y, m = int(year or today.year), (int(month) if month else None)
    else: y, m = today.year, today.month
    if m is None: return date(y, 1, 1), date(y, 12, 31), f"Năm {y}"
    nxt = date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)
    return date(y, m, 1), date.fromordinal(nxt.toordinal() - 1), f"Tháng {m:02d}/{y}"


def period_trade_report(sales_rows, sup_orders, sup_pays, kho_by_id, d0, d1, *, pdate, num, s, cmatch,
                        customer="", supplier="", text="", done_status="Đã trả"):
    """sales_rows = dòng PO khách (app + Kho, dạng db_customer_orders; dòng Kho có _stock_id).
    Trả dict DataFrame-ready (list[dict]): items, orders, sup_lines, pays, by_supplier, summary."""
    inr = lambda d: d is not None and d0 <= d <= d1
    up = lambda v: s(v).strip().upper()
    low = lambda v: s(v).strip().lower()
    t = low(text)

    def want_cust(c): return not customer or cmatch(customer, c)
    def want_sup(x): return not supplier or low(x) == low(supplier)

    # --- PO NCC: theo PO khách (để nối giá mua vào dòng bán) + chi phí đã trả theo PO NCC ---
    paid, plan = {}, {}
    for p in sup_pays:
        k = up(p.get("supplier_po"))
        plan[k] = plan.get(k, 0.0) + num(p.get("amount_vnd_est"))
        if s(p.get("status")) == done_status: paid[k] = paid.get(k, 0.0) + num(p.get("amount_vnd_paid"))
    sup_by_cpo = {}
    for o in sup_orders: sup_by_cpo.setdefault(up(o.get("customer_po")), []).append(o)

    items, used = [], set()
    for o in sales_rows:
        d = pdate(o.get("order_date"))
        if not inr(d) or not want_cust(o.get("customer")): continue
        po, qty = s(o.get("po_number")), num(o.get("qty"))
        row = {"Ngày PO": d, "Khách hàng": s(o.get("customer")), "PO khách": po, "Mã hàng": s(o.get("item_code")),
               "Tên hàng": s(o.get("item_name")), "Specs": s(o.get("specs")), "SL": qty, "Đơn giá bán": num(o.get("unit_price")),
               "Thành tiền bán": num(o.get("total_price")), "NCC": "", "PO NCC": "", "Giá mua / 1": 0.0, "Thành tiền mua": 0.0,
               "Nguồn": "Kho (PO cũ)" if s(o.get("source")) == "KHO" else "PO trong app"}
        if row["Nguồn"].startswith("Kho"):
            k = kho_by_id.get(str(o.get("_stock_id"))) or {}
            bp = num(k.get("buying_price_vnd"))
            row.update({"NCC": s(k.get("supplier_name")), "Giá mua / 1": bp, "Thành tiền mua": round(bp * qty) if bp else 0.0})
        else:
            cands = [x for x in sup_by_cpo.get(up(po), []) if id(x) not in used and (not s(x.get("customer")) or cmatch(row["Khách hàng"], x.get("customer")))]
            lk, code = s(o.get("line_key")), up(o.get("item_code"))
            # line_key là liên kết chính; dòng NCC đã gắn line_key của dòng khác thì không lấy theo mã hàng (tránh 1 dòng ôm giá mua của dòng khác)
            hit = [x for x in cands if lk and s(x.get("line_key")) == lk] or [x for x in cands if code and up(x.get("item_code")) == code
                                                                            and not (lk and s(x.get("line_key")) and s(x.get("line_key")) != lk)]
            if hit:
                for x in hit: used.add(id(x))
                buy = sum(num(x.get("total_vnd")) for x in hit); q = sum(num(x.get("qty")) for x in hit)
                row.update({"NCC": ", ".join(dict.fromkeys(s(x.get("supplier")) for x in hit)),
                            "PO NCC": ", ".join(dict.fromkeys(s(x.get("po_number")) for x in hit)),
                            "Giá mua / 1": buy / q if q else 0.0, "Thành tiền mua": buy})
        items.append(row)
    # dòng PO NCC thuộc PO khách trong kỳ nhưng không khớp item nào -> vẫn tính vào giá mua của PO
    # 2 khách có thể trùng số PO: xét từng cặp (PO, khách), không chỉ dòng đầu tiên của số PO đó
    in_pos = {}
    for r in items:
        if r["Nguồn"] == "PO trong app": in_pos.setdefault((up(r["PO khách"]), r["Khách hàng"].lower()), r)
    for (cpo, _), c in in_pos.items():
        for x in sup_by_cpo.get(cpo, []):
            if id(x) in used: continue
            if s(x.get("customer")) and not cmatch(c["Khách hàng"], x.get("customer")): continue
            used.add(id(x))
            items.append({"Ngày PO": c.get("Ngày PO"), "Khách hàng": c.get("Khách hàng", s(x.get("customer"))), "PO khách": c.get("PO khách", s(x.get("customer_po"))),
                          "Mã hàng": s(x.get("item_code")), "Tên hàng": s(x.get("item_name")), "Specs": s(x.get("specs")), "SL": num(x.get("qty")),
                          "Đơn giá bán": 0.0, "Thành tiền bán": 0.0, "NCC": s(x.get("supplier")), "PO NCC": s(x.get("po_number")),
                          "Giá mua / 1": num(x.get("buying_price_vnd")), "Thành tiền mua": num(x.get("total_vnd")), "Nguồn": "Chỉ có ở PO NCC"})
    if supplier: items = [r for r in items if any(want_sup(n.strip()) for n in r["NCC"].split(","))]
    if t: items = [r for r in items if any(t in low(r[c]) for c in ("Khách hàng", "PO khách", "Mã hàng", "Tên hàng", "Specs", "NCC", "PO NCC"))]
    for r in items:
        both = r["Thành tiền mua"] and r["Thành tiền bán"]
        r["Lãi gộp"] = r["Thành tiền bán"] - r["Thành tiền mua"] if both or r["Nguồn"] == "Chỉ có ở PO NCC" else 0.0   # dòng chỉ có ở PO NCC (cước, phụ kiện) trừ vào lãi PO
    items.sort(key=lambda r: (r["Ngày PO"] or d0, r["Khách hàng"], r["PO khách"]))

    # --- Đơn hàng khách (gộp theo PO) ---
    orders = {}
    for r in items:
        po_k = up(r["PO khách"]) or f"#{r['Ngày PO']}"          # dòng Kho không số PO: gom theo khách + ngày PO, không gộp cả năm
        g = orders.setdefault((po_k, r["Khách hàng"].lower()), {"Ngày PO": r["Ngày PO"], "Khách hàng": r["Khách hàng"], "PO khách": r["PO khách"] or "(không số PO)",
                                                                           "Số dòng": 0, "Doanh số": 0.0, "Giá mua NCC": 0.0, "Lãi gộp": 0.0, "_n": [], "_p": [], "Nguồn": r["Nguồn"]})
        g["Số dòng"] += 1; g["Doanh số"] += r["Thành tiền bán"]; g["Giá mua NCC"] += r["Thành tiền mua"]; g["Lãi gộp"] += r["Lãi gộp"]
        g["_n"] += [x.strip() for x in r["NCC"].split(",") if x.strip()]; g["_p"] += [x.strip() for x in r["PO NCC"].split(",") if x.strip()]
    order_rows = []
    for g in orders.values():
        g["NCC"] = ", ".join(dict.fromkeys(g.pop("_n"))); g["PO NCC"] = ", ".join(dict.fromkeys(g.pop("_p")))
        g["% lãi"] = round(g["Lãi gộp"] / g["Doanh số"] * 100, 1) if g["Doanh số"] and g["Giá mua NCC"] else None
        order_rows.append(g)
    order_rows.sort(key=lambda r: (r["Ngày PO"] or d0, r["Khách hàng"]))

    # --- PO NCC đặt trong kỳ (theo ngày đặt PO NCC) ---
    sup_lines = []
    for o in sup_orders:
        d = pdate(o.get("order_date"))
        if not inr(d) or not want_sup(o.get("supplier")) or not want_cust(o.get("customer")): continue
        r = {"Ngày đặt": d, "NCC": s(o.get("supplier")), "PO NCC": s(o.get("po_number")), "Khách hàng": s(o.get("customer")), "PO khách": s(o.get("customer_po")),
             "Mã hàng": s(o.get("item_code")), "Tên hàng": s(o.get("item_name")), "Specs": s(o.get("specs")), "SL": num(o.get("qty")),
             "Giá mua (RMB)": num(o.get("buying_price_rmb")), "Tỷ giá": num(o.get("exchange_rate")), "Giá mua (VND)": num(o.get("buying_price_vnd")),
             "Thành tiền (VND)": num(o.get("total_vnd"))}
        if t and not any(t in low(r[c]) for c in ("NCC", "PO NCC", "Khách hàng", "PO khách", "Mã hàng", "Tên hàng", "Specs")): continue
        sup_lines.append(r)
    sup_lines.sort(key=lambda r: (r["Ngày đặt"], r["NCC"], r["PO NCC"]))

    # --- Trả NCC: đã trả (theo ngày trả) + chờ trả đến hạn trong kỳ (theo hạn trả) ---
    pays = []
    for p in sup_pays:
        done = s(p.get("status")) == done_status
        d = pdate(p.get("paid_date")) if done else pdate(p.get("due_date"))
        if not inr(d) or not want_sup(p.get("supplier")) or not want_cust(p.get("customer")): continue
        r = {"NCC": s(p.get("supplier")), "PO NCC": s(p.get("supplier_po")), "Khách hàng": s(p.get("customer")), "PO khách": s(p.get("customer_po")),
             "Đợt": s(p.get("stage")), "Hạn trả": pdate(p.get("due_date")), "Ngày trả": pdate(p.get("paid_date")) if done else None,
             "Trạng thái": s(p.get("status")) or "Chờ trả", "Tiền tệ": s(p.get("currency")), "Số tiền ngoại tệ": num(p.get("amount_fc")),
             "Dự kiến (VND)": num(p.get("amount_vnd_est")), "Đã trả (VND)": num(p.get("amount_vnd_paid")) if done else 0.0,
             "Số chứng từ": s(p.get("ref_no")), "Ghi chú": s(p.get("note"))}
        if t and not any(t in low(r[c]) for c in ("NCC", "PO NCC", "Khách hàng", "PO khách", "Số chứng từ")): continue
        pays.append(r)
    pays.sort(key=lambda r: (r["Ngày trả"] or r["Hạn trả"] or d0, r["NCC"]))

    # --- Theo NCC ---
    by = {}
    def g(n): return by.setdefault(n or "(chưa rõ NCC)", {"NCC": n or "(chưa rõ NCC)", "Số PO NCC đặt": set(), "Giá trị đặt mua (VND)": 0.0,
                                                          "Giá mua cho đơn khách trong kỳ": 0.0, "Đã trả trong kỳ": 0.0, "Chờ trả đến hạn trong kỳ": 0.0})
    for r in sup_lines: x = g(r["NCC"]); x["Số PO NCC đặt"].add(up(r["PO NCC"])); x["Giá trị đặt mua (VND)"] += r["Thành tiền (VND)"]
    for r in items:
        if r["Thành tiền mua"]:
            names = [n.strip() for n in r["NCC"].split(",") if n.strip()] or [""]
            for n in names: g(n)["Giá mua cho đơn khách trong kỳ"] += r["Thành tiền mua"] / len(names)
    for r in pays:
        if r["Ngày trả"]: g(r["NCC"])["Đã trả trong kỳ"] += r["Đã trả (VND)"]
        else: g(r["NCC"])["Chờ trả đến hạn trong kỳ"] += r["Dự kiến (VND)"]
    by_supplier = sorted(({**v, "Số PO NCC đặt": len(v["Số PO NCC đặt"])} for v in by.values()),
                         key=lambda r: -(r["Đã trả trong kỳ"] + r["Giá mua cho đơn khách trong kỳ"] + r["Giá trị đặt mua (VND)"]))

    rev = sum(r["Thành tiền bán"] for r in items); buy = sum(r["Thành tiền mua"] for r in items)
    gp_base = sum(r["Thành tiền bán"] for r in items if r["Thành tiền mua"] and r["Thành tiền bán"])
    summary = {"Số PO khách": len(order_rows), "Số dòng hàng": len(items), "Doanh số": rev, "Giá mua NCC": buy,
               "Lãi gộp": sum(r["Lãi gộp"] for r in items), "Doanh số có giá mua": gp_base,
               "Dòng chưa có giá mua": sum(1 for r in items if r["Thành tiền bán"] and not r["Thành tiền mua"]),
               "Đặt mua NCC": sum(r["Thành tiền (VND)"] for r in sup_lines), "Đã trả NCC": sum(r["Đã trả (VND)"] for r in pays),
               "Chờ trả đến hạn": sum(r["Dự kiến (VND)"] for r in pays if not r["Ngày trả"])}
    return {"items": items, "orders": order_rows, "sup_lines": sup_lines, "pays": pays, "by_supplier": by_supplier, "summary": summary}


def to_xlsx(sheets):
    """{tên sheet: DataFrame} -> .xlsx: ngày dd/mm/yyyy, số có dấu phân cách, cố định dòng tiêu đề, độ rộng cột vừa chữ."""
    import io
    import pandas as pd
    from openpyxl.utils import get_column_letter
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine="openpyxl", date_format="DD/MM/YYYY", datetime_format="DD/MM/YYYY") as xw:
        for name, df in sheets.items():
            df.to_excel(xw, sheet_name=name[:31], index=False)
            ws = xw.sheets[name[:31]]; ws.freeze_panes = "A2"
            for i, col in enumerate(df.columns, 1):
                vals = df[col].head(300)
                width = max([len(str(col))] + [len(str(v)) for v in vals if v is not None]) + 2
                ws.column_dimensions[get_column_letter(i)].width = min(max(width, 8), 45)
                if pd.api.types.is_numeric_dtype(df[col]) and col not in ("SL", "Số dòng", "% lãi", "Tỷ giá", "Số PO NCC đặt"):
                    for c in ws[get_column_letter(i)][1:]: c.number_format = "#,##0"
    return out.getvalue()
