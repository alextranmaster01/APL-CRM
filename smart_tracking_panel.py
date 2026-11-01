"""APL Smart Tracking — read-only Streamlit component; no database connection or AI API.
Embed inside the existing Tracking tab after data has already been loaded:
    from smart_tracking_panel import render_smart_tracking
    render_smart_tracking(existing_tracking_rows)
Accepts a list of dicts / pandas DataFrame, with columns po_no, order_type, partner,
eta, status, awb, ordered_at. Dates can be YYYY-MM-DD or DD/MM/YYYY.
"""
from datetime import datetime, date
from typing import Any

def _date(value: Any):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    txt = str(value or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(txt[:10], fmt).date()
        except ValueError:
            pass
    return None

def analyze(rows, today=None):
    today = today or date.today()
    if hasattr(rows, "to_dict"):
        rows = rows.to_dict("records")
    result = []
    for r in rows:
        kind = str(r.get("order_type") or "").upper().strip()
        status = str(r.get("status") or "").strip()
        eta = _date(r.get("eta"))
        days = (eta - today).days if eta else None
        issue = None
        if kind == "NCC" and status in ("", "Waiting", "Chờ đặt NCC") and not str(r.get("ordered_at") or "").strip():
            issue = "Chưa xác nhận đặt hàng NCC"
        elif kind == "NCC" and status == "Shipping" and not str(r.get("awb") or "").strip():
            issue = "Đang vận chuyển, thiếu AWB"
        elif days is None:
            issue = "Thiếu/không rõ hạn giao"
        elif days < 0:
            issue = "Quá hạn"
        elif days <= 3:
            issue = "Sắp đến hạn"
        result.append({"po_no": r.get("po_no"), "order_type": kind,
                       "partner": r.get("partner"), "days": days, "issue": issue,
                       "overdue": days is not None and days < 0})
    return result

def render_smart_tracking(rows):
    import streamlit as st
    data = analyze(rows)
    alerts = [r for r in data if r["issue"]]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Cần kiểm tra", len(alerts))
    c2.metric("Quá hạn", sum(r["overdue"] for r in data))
    c3.metric("PO khách hàng", sum(r["order_type"] == "KH" for r in data))
    c4.metric("PO nhà cung cấp", sum(r["order_type"] == "NCC" for r in data))
    with st.expander(f"⚠️ Việc cần kiểm tra ({len(alerts)})", expanded=bool(alerts)):
        if alerts:
            st.dataframe(sorted(alerts, key=lambda x: x["days"] if x["days"] is not None else 999999), use_container_width=True, hide_index=True)
        else:
            st.info("Chưa phát hiện cảnh báo theo quy tắc cơ bản.")
    st.caption("Bảng cảnh báo chỉ đọc. Chưa bao gồm xác minh QC, hóa đơn, PO mua và hàng mượn; không dùng để tự chốt trạng thái.")
