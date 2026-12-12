"""Hàng G (04/12 anh Alex) – lớp bảng Soạn thảo báo giá.

Trạng thái thật nằm trong từng dòng báo giá (khoá ẩn, lưu theo __row_id trong full_data):
  __hang_g (bật/tắt), __hang_g_amt (tiền mua điều chỉnh CẢ DÒNG, chuỗi; "" = chưa nhập, "0" = nhập 0),
  __hang_g_reason (lý do theo mẫu), __hang_g_by / __hang_g_at (ai sửa, lúc nào).
Công tắc "Hàng G" trên thanh chỉ hiện/ẩn 3 cột dưới đây, không đổi dữ liệu dòng nào.
Công thức tính nằm ở streamlit_app.hang_g_state + quote_calculate (chỉ thay khoản tiền mua của dòng bật).
"""
from datetime import datetime

ON, AMT, REASON, BY, AT = "__hang_g", "__hang_g_amt", "__hang_g_reason", "__hang_g_by", "__hang_g_at"
COL_ON, COL_AMT, COL_REASON = "Hàng G", "Tiền mua điều chỉnh cho cả dòng (VND)", "Lý do Hàng G"
COLS = (COL_ON, COL_AMT, COL_REASON)
REASONS = ["Hàng NCC tặng / không tính tiền", "Giá mua thỏa thuận riêng cho lô này", "Dùng hàng tồn đã tính chi phí trước", "Khác (ghi ở Remark)"]
LOG_KEY = "_q_hang_g_log"


def _txt(v):
    if v is None or (isinstance(v, float) and v != v):
        return ""
    s = str(v).strip()
    return "" if s.lower() in ("nan", "none", "null") else s


def _on(v):
    return v is True or (not isinstance(v, str) and v is not None and not (isinstance(v, float) and v != v) and bool(v))


def fmt_amount(raw, parse):
    """Hiện số hợp lệ kiểu 1.500.000; chuỗi sai giữ nguyên để người dùng thấy và sửa."""
    s = _txt(raw)
    if not s:
        return ""
    n = parse(s)
    return f"{int(n):,}".replace(",", ".") if n is not None else s


def snapshot(row):
    return {"on": _on(row.get(ON)), "amount": _txt(row.get(AMT)), "reason": _txt(row.get(REASON))}


def add_display(df_display, quote_df, parse):
    """Thêm 3 cột hiển thị (lấy từ khoá ẩn của đúng dòng). df_display và quote_df cùng thứ tự dòng; dòng TOTAL để trống."""
    recs = quote_df.to_dict("records")
    on, amt, rsn = [], [], []
    for i, no in enumerate(df_display["No"].tolist() if "No" in df_display else [None] * len(df_display)):
        r = recs[i] if i < len(recs) and str(no) != "TOTAL" else {}
        on.append(_on(r.get(ON)) if r else None)
        amt.append(fmt_amount(r.get(AMT), parse))
        rsn.append(_txt(r.get(REASON)))
    df_display[COL_ON], df_display[COL_AMT], df_display[COL_REASON] = on, amt, rsn
    return df_display


def column_config(st, editable):
    help_on = "Bật cho RIÊNG dòng này: lãi tính bằng tiền mua điều chỉnh của cả dòng thay cho giá mua × SL. Giá mua gốc, kho, PO không đổi."
    return {
        COL_ON: st.column_config.CheckboxColumn(COL_ON, width=70, help=help_on, disabled=not editable),
        COL_AMT: st.column_config.TextColumn("Tiền mua điều chỉnh cả dòng (VND)", width=190, disabled=not editable,
                                             help="Số tiền của CẢ DÒNG (không nhân số lượng). Nhập 0 = 0 đ. Để trống khi đang bật = lỗi, chưa lưu được."),
        COL_REASON: st.column_config.SelectboxColumn(COL_REASON, options=[" ", *REASONS], width=210, disabled=not editable,
                                                     help="Lý do điều chỉnh (bắt buộc khi bật) – ghi vào nhật ký khi lưu báo giá."),
    }


def merge(synced, edited, cfg, calc, parse, is_active, can_edit, user, state):
    """Áp ô Hàng G vừa sửa vào ĐÚNG dòng (cùng thứ tự dòng hoạt động như _merge_line_costs). Chỉ dòng có ô đổi mới bị ghi;
    không có quyền sửa chi phí -> bỏ qua. Trả bảng đã tính lại khi có thay đổi."""
    if not can_edit or synced is None or not len(synced) or not any(c in edited.columns for c in COLS):
        return synced
    active = [r for r in edited.to_dict("records") if _txt(r.get("No")) != "TOTAL" and is_active(r)]
    if len(active) != len(synced):
        return synced
    for c in (ON, AMT, REASON, BY, AT):
        if c not in synced.columns:
            synced[c] = [False if c == ON else "" for _ in range(len(synced))]
        synced[c] = synced[c].astype(object)
    changed = False
    log = state.setdefault(LOG_KEY, {})
    for idx, row in zip(synced.index, active):
        before = snapshot(synced.loc[idx])
        after = dict(before)
        if COL_ON in row and row[COL_ON] is not None:
            after["on"] = _on(row[COL_ON])
        if COL_AMT in row:
            raw = _txt(row[COL_AMT])
            n = parse(raw) if raw else None
            same = (n is not None and parse(before["amount"]) == n) or raw == before["amount"]
            if not same:
                after["amount"] = str(int(n)) if n is not None else raw
        if COL_REASON in row:
            after["reason"] = _txt(row[COL_REASON])
        if after == before:
            continue
        rid = _txt(synced.at[idx, "__row_id"]) if "__row_id" in synced.columns else ""
        synced.at[idx, ON], synced.at[idx, AMT], synced.at[idx, REASON] = after["on"], after["amount"], after["reason"]
        synced.at[idx, BY], synced.at[idx, AT] = user, datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = log.setdefault(rid, {"before": before})
        entry.update(after=after, no=_txt(synced.at[idx, "No"]), item=_txt(synced.at[idx, "Item code"] if "Item code" in synced else "")
                     or _txt(synced.at[idx, "Item name"] if "Item name" in synced else ""))
        changed = True
    return calc(synced, cfg) if changed else synced


def row_errors(rows, state_fn):
    """['Dòng 3: chưa nhập tiền mua điều chỉnh', ...] cho dòng bật Hàng G mà thiếu / sai."""
    out = []
    for r in rows:
        on, _, err = state_fn(r)
        if on and err:
            out.append(f"Dòng {_txt(r.get('No'))}: {err}")
    return out


def cost_total(rows, state_fn, parse_money):
    """Tổng tiền mua dùng tính lãi: dòng Hàng G hợp lệ = số điều chỉnh, dòng khác = Total buying price(VND)."""
    total = 0.0
    for r in rows:
        _, amount, _ = state_fn(r)
        total += amount if amount is not None else parse_money(r.get("Total buying price(VND)"))
    return total


def reset_copies(df, new_id):
    """Dòng sao chép là dòng MỚI: mã dòng mới + Hàng G mặc định tắt."""
    df = df.copy()
    if "__row_id" in df.columns:
        df["__row_id"] = [new_id() for _ in range(len(df))]
    for c in (ON, AMT, REASON, BY, AT):
        if c in df.columns:
            df[c] = [False if c == ON else "" for _ in range(len(df))]
    return df


def flush_audit(audit, rows, save_no, customer, state):
    """Sau khi lưu báo giá thành công: ghi nhật ký mỗi dòng đã đổi Hàng G (dòng, người, lúc, trạng thái, trước/sau, lý do)."""
    log = state.get(LOG_KEY) or {}
    ids = {_txt(r.get("__row_id")) for r in rows}
    n = 0
    for rid, e in list(log.items()):
        if rid not in ids or e.get("before") == e.get("after"):
            continue
        a = e["after"]
        audit("Hàng G điều chỉnh tiền mua", "crm_quotations_log",
              f"{customer} · {save_no} · dòng {e.get('no')} {e.get('item')} · {'BẬT' if a['on'] else 'TẮT'} · lý do: {a['reason'] or '-'} · row {rid}",
              before=e["before"], after=dict(a, row_id=rid, quote_no=save_no))
        n += 1
    state[LOG_KEY] = {}
    return n
