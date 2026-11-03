"""APL CRM V4 command center. Read-only views; all writes remain in owner tabs.

No independent status mutation. Identity of a PO is (customer, PO).
No figures in the concept screenshot are used as defaults.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import datetime, date
from html import escape
from typing import Mapping, Iterable
import re
from streamlit_glass_theme import STAGING_GLASS_CSS

def _approved_color(token):
    """Resolve chart colors from the user's current ZIP theme, never from a V4 palette."""
    match = re.search(r"--sti-" + re.escape(token) + r":(#[0-9A-Fa-f]{6})\s*;", STAGING_GLASS_CSS)
    if match is None:
        raise RuntimeError("Missing canonical theme color: " + token)
    return match.group(1)

from erp_workflow import action_queue
from erp_alert_ui import identity, bucket_for, PAGE_SIZE


def _str(v):
    return str(v or "").strip()


def _num(v):
    try:
        return float(str(v or "0").replace(",", ""))
    except (ValueError, TypeError):
        return 0.0


def _day(v):
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    raw = _str(v)
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(raw[:10], fmt).date()
        except ValueError:
            pass
    return None


def monthly_totals(rows: Iterable[Mapping], date_key: str, amount_key: str, year: int):
    """Group only dated rows. Missing dates cannot be assigned to this month."""
    totals = {m: 0.0 for m in range(1, 13)}
    unknown = 0
    for r in rows or ():
        d = _day(r.get(date_key))
        if d is None:
            unknown += 1
        elif d.year == year:
            totals[d.month] += _num(r.get(amount_key))
    return totals, unknown


def profit_kpi(rows: Iterable[Mapping], year: int, month: int):
    """Identical row scope for profit numerator and margin denominator."""
    eligible = []
    for r in rows or ():
        d = _day(r.get("date"))
        if d and d.year == year and d.month == month and r.get("profit_vnd") is not None and r.get("total_price_vnd") is not None and _num(r.get("total_price_vnd")) > 0:
            eligible.append(r)
    if not eligible:
        return None, None, 0
    value = sum(_num(r.get("profit_vnd")) for r in eligible)
    base = sum(_num(r.get("total_price_vnd")) for r in eligible)
    return value, (value / base * 100 if base > 0 else None), len(eligible)


def actual_target(rows: Iterable[Mapping], year: int):
    """Use only explicit month targets; do not infer a forecast from an annual goal."""
    out = {}
    for r in rows or ():
        try:
            if int(_num(r.get("year"))) != year:
                continue
            month = int(_num(r.get("month")))
        except (TypeError, ValueError):
            continue
        if 1 <= month <= 12 and r.get("target_vnd") is not None:
            out[month] = _num(r.get("target_vnd"))
    return out


def task_groups(actions):
    result = {"Quá hạn / khẩn": [], "Hôm nay": [], "Sắp đến hạn": [], "Cần hoàn thiện": []}
    for a in actions:
        group = _str(a.get("_group"))
        if group in ("follow_today",):
            key = "Hôm nay"
        elif group in ("follow_soon", "due_soon", "order_soon", "pay_soon", "supplier_pay_soon"):
            key = "Sắp đến hạn"
        elif _str(a.get("Mức")) == "Nghiêm trọng":
            key = "Quá hạn / khẩn"
        else:
            key = "Cần hoàn thiện"
        result[key].append(a)
    return result


def unique_customer_pos(rows):
    return len({(_str(r.get("customer")).casefold(), _str(r.get("po_number")).casefold())
                for r in rows or () if _str(r.get("customer")) and _str(r.get("po_number"))})


def _fmt(v):
    if v is None:
        return "—"
    av = abs(v)
    if av >= 1_000_000_000:
        return f"{v / 1_000_000_000:,.2f} tỷ"
    if av >= 1_000_000:
        return f"{v / 1_000_000:,.1f} tr"
    return f"{v:,.0f}"


def _go(st, page, pages, action=None):
    if page not in pages:
        return
    if action is not None:
        st.session_state["_workflow_focus"] = {
            "po": _str(action.get("PO")),
            "customer": _str(action.get("Đối tác")),
            "kind": _str(action.get("_target_kind")),
            "group": _str(action.get("_group")),
            "next": _str(action.get("Hành động tiếp")),
        }
    else:
        st.session_state.pop("_workflow_focus", None)
    st.session_state["_pending_nav"] = page
    st.rerun()


def _open_detail(st, action, actions):
    """Open exactly the selected alert, including beyond first page and old filters."""
    key = identity(action)
    group = _str(action.get("_group"))
    same_group = [a for a in actions if _str(a.get("_group")) == group]
    index = next((i for i, a in enumerate(same_group) if identity(a) == key), 0)
    st.session_state["_erp_selected"] = key
    st.session_state["_erp_group"] = group
    st.session_state["_erp_bucket"] = bucket_for(group)
    st.session_state["_erp_page"] = index // PAGE_SIZE + 1
    st.session_state["_erp_find_task"] = ""
    st.session_state["_erp_only_mine"] = False
    st.session_state["_v4_full_alerts"] = True
    st.rerun()


def render_v4_home(st, *, user, pages, alerts, customer_orders=None,
                   history=None, payments=None, supplier_payments=None,
                   targets=None, notices=(), drive_error="", data_errors=(),
                   my_customers=(), see_price=False, see_cost=False,
                   can_pay_supplier=False, today=None):
    """Display V4; inputs read from the already-authorized staging app, never DB writes."""
    import pandas as pd
    pages = tuple(pages)
    now = today or date.today()
    actions = action_queue(alerts or {}, pages)
    groups = task_groups(actions)
    errors = set(data_errors or ())
    full_name = _str((user or {}).get("full_name") or (user or {}).get("username") or "đồng nghiệp")
    short = escape(full_name.split()[-1])
    with st.container(key="v4_command_home"):
        st.markdown(
            f'<div class="v4-welcome"><div><span class="v4-eyebrow">APL CRM / SMART COMMAND CENTER</span>'
            f'<h1>Chào mừng, {short} 👋</h1>'
            f'<span class="v4-muted">Việc cần xử lý · Dòng tiền · Đơn hàng · Giao nhận</span></div>'
            f'<span class="v4-date">{now:%d/%m/%Y}</span></div>', unsafe_allow_html=True)
        if errors:
            st.error("Chưa đọc đủ nguồn dữ liệu: " + ", ".join(sorted(errors)) +
                     ". Chỉ số và cảnh báo có thể thiếu; không coi trống là hoàn thành.")
        if drive_error:
            st.warning("Google Drive chưa xác thực; chứng từ không được coi là đầy đủ.")
        # Gated and verified financial overview: not an executive budget estimate.
        month = now.month
        valid_sales = customer_orders is not None and "db_customer_orders" not in errors
        valid_hist = history is not None and "crm_shared_history" not in errors
        valid_pay = payments is not None and "crm_payments" not in errors
        monthly, unknown = monthly_totals(customer_orders or (), "order_date", "total_price", now.year)
        prof, margin, covered = profit_kpi(history or (), now.year, month)
        paid_status = "Đã nhận thanh toán"
        ar_rows = [r for r in (payments or ()) if _str(r.get("payment_status")) != paid_status]
        ar = sum(_num(r.get("amount")) for r in ar_rows) if valid_pay else None
        ap_rows = [r for r in (supplier_payments or ()) if _str(r.get("status")) != "Đã trả"]
        ap = sum(_num(r.get("amount_vnd_est")) for r in ap_rows) if supplier_payments is not None else None

        kpis = [
            ("Doanh số PO T" + str(month), _fmt(monthly[month]) if see_price and valid_sales else "🔒" if not see_price else "—", "PO khách đã lưu · VND", "teal"),
            ("Lãi sau phí T" + str(month), _fmt(prof) if see_price and see_cost and valid_hist else "🔒" if not (see_price and see_cost) else "—", f"{covered} dòng có chi phí xác thực", "violet"),
            ("Biên lợi nhuận", f"{margin:.1f}%" if margin is not None and see_price and see_cost and valid_hist else "🔒" if not (see_price and see_cost) else "—", "Chỉ trên các dòng đủ dữ liệu", "green"),
            ("Phải thu chưa xác nhận", _fmt(ar) if see_price and valid_pay else "🔒" if not see_price else "—", "Theo trạng thái bảng thanh toán · VND", "blue"),
            ("Kế hoạch trả NCC", _fmt(ap) if can_pay_supplier and ap is not None else "🔒" if not can_pay_supplier else "—", "Ước tính chưa trả · VND", "purple"),
            ("Cash Gap 30 ngày", "—", "Chưa có mô hình dòng tiền kiểm chứng", "red"),
        ]
        with st.container(key="v4_kpi_row"):
            cols = st.columns(len(kpis), gap="small")
            for i, (label, value, note, color) in enumerate(kpis):
                with cols[i]:
                    st.markdown(f'<div class="v4-kpi v4-{color}"><small>{escape(label)}</small>'
                                f'<strong>{escape(value)}</strong><span>{escape(note)}</span></div>', unsafe_allow_html=True)
        if unknown and see_price and valid_sales:
            st.caption(f"⚠️ {unknown} dòng PO khách không có ngày hợp lệ; không tự cộng vào doanh số tháng.")

        # Real actions from the existing ERP alert engine: no fictitious deadlines/assignees.
        a, b = st.columns([1.25, 1], gap="medium")
        with a:
            with st.container(key="v4_priority"):
                st.markdown(f"### <span class='v4-ico'>🎯</span> Công việc ưu tiên ({len(actions)})", unsafe_allow_html=True)
                _labels = ("Quá hạn / khẩn", "Hôm nay", "Sắp đến hạn", "Cần hoàn thiện")
                segments = st.columns(4, gap="small")
                selected = st.session_state.get("_v4_task_bucket", "Quá hạn / khẩn")
                for c, name in zip(segments, _labels):
                    with c:
                        if st.button(f"{name} · {len(groups[name])}", key="v4_bucket_"+str(_labels.index(name)),
                                     type="primary" if selected == name else "secondary", width="stretch"):
                            st.session_state["_v4_task_bucket"] = name
                            st.rerun()
                selected = st.session_state.get("_v4_task_bucket", "Quá hạn / khẩn")
                rows = groups.get(selected, [])
                if not rows:
                    st.caption("Chưa có việc thuộc nhóm này trong những nguồn dữ liệu đọc được.")
                for i, item in enumerate(rows[:4]):
                    po = escape(_str(item.get("PO")) or "Chưa có mã PO")
                    partner = escape(_str(item.get("Đối tác")) or "Chưa xác định")
                    label = escape(_str(item.get("Công việc")))
                    due = escape(_str(item.get("Hạn / tình trạng")) or "Chưa xác minh hạn")
                    with st.container(key=f"v4_alert_line_{i}"):
                        x, y = st.columns([4, 1], vertical_alignment="center", gap="small")
                        with x:
                            st.markdown(f"<div class='v4-task'><b>{label}</b><small>{po} · {partner} · {due}</small></div>", unsafe_allow_html=True)
                        with y:
                            if st.button("Xem →", key=f"v4_task_view_{i}", width="stretch"):
                                _open_detail(st, item, actions)
                if len(rows) > 4:
                    st.caption(f"Và {len(rows)-4} việc khác trong nhóm.")
                if st.button("Xem tất cả công việc và hồ sơ PO →", key="v4_all_alerts", width="stretch"):
                    st.session_state["_v4_full_alerts"] = not st.session_state.get("_v4_full_alerts", False)
                    st.rerun()
        with b:
            with st.container(key="v4_my_today"):
                st.markdown("### 👤 Việc của tôi hôm nay")
                mine = { _str(x).casefold() for x in (my_customers or ()) }
                if _str((user or {}).get("role")) == "Sales" and mine:
                    my_actions = [r for r in actions if _str(r.get("Đối tác")).casefold() in mine]
                else:
                    my_actions = actions
                for i, item in enumerate(my_actions[:5]):
                    title = _str(item.get("Công việc"))
                    po = _str(item.get("PO")) or "Chưa xác định"
                    route = _str(item.get("Trang xử lý"))
                    x, y = st.columns([3.5, 1], gap="small", vertical_alignment="center")
                    x.caption(f"▫ {title} · {po}")
                    if y.button("Xử lý", key=f"v4_my_work_{i}", disabled=route not in pages):
                        _go(st, route, pages, item)
                if not my_actions:
                    st.caption("Chưa có việc trong phạm vi quyền và nguồn dữ liệu hiện có.")
                if _str((user or {}).get("role")) == "Sales" and not mine:
                    st.caption("Chưa xác minh được danh sách khách hàng phụ trách; đang hiển thị việc được phân quyền, không coi là phân công cá nhân.")

        with st.container(key="v4_workflow"):
            st.markdown("### 🔗 Luồng xử lý PO · Từ báo giá đến thanh toán")
            st.caption("Các nút mở chức năng thực tế. Không suy ra trạng thái PO chỉ từ số cảnh báo.")
            steps = [("Báo giá", "Báo giá"), ("PO khách / NCC", "Quản lý PO"),
                     ("Hàng về", "Tracking"), ("Giao hàng", "Tracking"),
                     ("Hóa đơn / AR", "Hóa đơn & Chứng từ"), ("Báo cáo", "Dashboard")]
            allowed = [(label, page) for label, page in steps if page in pages]
            if allowed:
                cs = st.columns(len(allowed), gap="small")
                for i, ((label, page), col) in enumerate(zip(allowed, cs)):
                    with col:
                        if st.button(label + " →", key=f"v4_workflow_{i}", width="stretch"):
                            _go(st, page, pages)
            if valid_sales:
                st.caption(f"PO khách đã lưu có mã PO & khách hàng: {unique_customer_pos(customer_orders)}. "
                           "Không suy đoán số PO hoàn thành khi chưa đối chiếu giao hàng và thanh toán.")

        c1, c2, c3 = st.columns([1, 1, 1.18], gap="small")
        with c1:
            with st.container(key="v4_tracking"):
                st.markdown("### 🚚 Tracking / Giao hàng")
                if "Tracking" in pages:
                    for label, grp in (("Giao khách quá hạn", "overdue"),
                                       ("Giao khách sắp hạn", "due_soon"),
                                       ("Hàng sẵn cần giao", "ready"),
                                       ("NCC giao trễ", "late_ncc")):
                        a, b = st.columns([4, 1], vertical_alignment="center")
                        a.caption(label)
                        b.markdown(f"**{len((alerts or {}).get(grp, []))}**")
                    if st.button("Mở Tracking →", key="v4_open_tracking", width="stretch"):
                        _go(st, "Tracking", pages)
                else:
                    st.caption("Không có quyền xem Tracking.")
        with c2:
            with st.container(key="v4_customer_share"):
                st.markdown("### 📊 Khách hàng / Doanh số")
                if see_price and valid_sales:
                    totals = defaultdict(float)
                    for r in customer_orders:
                        d = _day(r.get("order_date"))
                        if d and (d.year, d.month) == (now.year, now.month):
                            who = _str(r.get("customer"))
                            if who:
                                totals[who] += _num(r.get("total_price"))
                    top = sorted(totals.items(), key=lambda x: x[1], reverse=True)[:5]
                    if top:
                        st.bar_chart(pd.DataFrame(top, columns=["Khách hàng", "VND"]).set_index("Khách hàng"), height=172, color=_approved_color("cyan"))
                    else:
                        st.caption("Chưa có dữ liệu doanh số khách hàng trong tháng.")
                else:
                    st.caption("Không có quyền xem doanh số hoặc dữ liệu chưa sẵn sàng.")
        with c3:
            with st.container(key="v4_fin_trend"):
                st.markdown("### 📈 Actual / Target · Xu hướng")
                if see_price and valid_sales:
                    actual, _ = monthly_totals(customer_orders, "order_date", "total_price", now.year)
                    target = actual_target(targets or (), now.year) if targets is not None else {}
                    months = list(range(1, now.month + 1))
                    df = pd.DataFrame({"Tháng": [f"T{m}" for m in months],
                                       "Actual": [actual[m] for m in months]}).set_index("Tháng")
                    if target:
                        df["Target"] = [target.get(m, float("nan")) for m in months]
                    st.line_chart(df, height=172, color=[_approved_color("electric"), _approved_color("gold")] if "Target" in df.columns else [_approved_color("electric")])
                    st.caption("PO đã lưu · VND. Forecast chưa có nguồn xác thực; Target không phải Forecast.")
                else:
                    st.caption("Không có quyền xem hoặc nguồn doanh số chưa sẵn sàng.")

        d1, d2 = st.columns([1.35, 1], gap="small")
        with d1:
            with st.container(key="v4_recent"):
                st.markdown("### 🕘 Thông báo & cập nhật gần đây")
                items = list(notices or ())[:4]
                for msg in items:
                    text = escape(_str(msg.get("text") if isinstance(msg, dict) else msg))
                    st.markdown("<div class='v4-notice'>• " + text + "</div>", unsafe_allow_html=True)
                if not items:
                    st.caption("Chưa có thông báo phiên làm việc. Đây không phải nhật ký ghi thay đổi.")
        with d2:
            with st.container(key="v4_status"):
                st.markdown("### 🛡️ Tình trạng kết nối")
                st.caption("Supabase: " + ("⚠️ Có nguồn không đọc được" if errors else "Đã đọc các nguồn được yêu cầu"))
                st.caption("Google Drive: " + ("⚠️ Chưa xác thực" if drive_error else "Không phát hiện lỗi kiểm tra kết nối"))
                st.caption("Chứng từ: chỉ xác nhận đủ sau khi đối chiếu hồ sơ thực.")

        with st.container(key="v4_shortcuts"):
            st.markdown("### ⚡ Thao tác nhanh")
            quick = [("📝 Tạo báo giá", "Báo giá"), ("🛒 Mở PO", "Quản lý PO"), ("📦 Kho hàng", "Kho hàng"),
                     ("🚚 Giao hàng", "Tracking"), ("🧾 Chứng từ", "Hóa đơn & Chứng từ"), ("📊 Báo cáo", "Dashboard")]
            quick = [(label, page) for label, page in quick if page in pages]
            if quick:
                cols = st.columns(len(quick), gap="small")
                for i, ((label, page), col) in enumerate(zip(quick, cols)):
                    with col:
                        if st.button(label, key=f"v4_quick_{i}", width="stretch"):
                            _go(st, page, pages)
        if actions:
            next_action = actions[0]
            st.info("💡 Cần ưu tiên: " + _str(next_action.get("Công việc")) + " · "
                    + _str(next_action.get("PO")) + ". Mở mục Công việc ưu tiên để xử lý.")
    return actions
