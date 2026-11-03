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
    st.session_state["_v4_selected_action"] = key
    st.session_state["_v4_full_alerts"] = True
    st.rerun()


def _sparkline(values):
    """Only draw a trend when backed by actual dated rows, not placeholder estimates."""
    nums = [float(v) for v in values]
    if len(nums) < 2:
        return ""
    lo, hi = min(nums), max(nums)
    spread = hi - lo or 1.0
    points = " ".join(f"{i * 100/(len(nums)-1):.2f},{19-(v-lo)/spread*16:.2f}" for i, v in enumerate(nums))
    return f'<svg class="v4-spark" viewBox="0 0 100 23" preserveAspectRatio="none" aria-label="Xu hướng từ dữ liệu thực"><polyline points="{points}"/></svg>'


def _drill(st, kind, **filters):
    st.session_state["_v4_drill"] = {"kind": kind, **filters}
    st.session_state["_v4_row_page"] = 1
    st.session_state.pop("_v4_dossier", None)
    st.rerun()


def _dossier(st, customer, po):
    """Never navigate into a PO based on number alone."""
    if not customer or not po:
        st.warning("Thiếu mã khách hàng hoặc PO. Không ghép hồ sơ để tránh trùng dữ liệu.")
        return
    st.session_state["_v4_dossier"] = {"customer": customer, "po": po}
    st.session_state.pop("_v4_drill", None)
    st.rerun()


def _render_record_list(st, *, title, records, table, pages, year=None, month=None, customer=""):
    """Drilldown list → selected exact source row → composite-key PO dossier."""
    from erp_v4_drilldown import identity_for_row, sanitize_row
    st.markdown(f"#### {title} · {len(records)} dòng")
    if not records:
        st.info("Không có bản ghi phù hợp trong nguồn được xác minh.")
        return
    size = 12
    pages_count = max(1, (len(records) + size - 1)//size)
    page = max(1, min(int(st.session_state.get("_v4_row_page",1)), pages_count))
    st.caption(f"Trang {page}/{pages_count} · {len(records)} dòng. Bấm Chi tiết để mở đúng hồ sơ PO.")
    for i, row in enumerate(records[(page-1)*size:page*size],start=(page-1)*size):
        who, po = identity_for_row(table, row)
        detail = sanitize_row(row)
        with st.container(key=f"v4_drill_item_{i}"):
            c1, c2 = st.columns([4, 1], gap="small", vertical_alignment="center")
            with c1:
                st.caption(f"**{po or 'Chưa có số PO'}** · {who or 'Chưa có khách hàng'}"
                           f" · {str(row.get('order_date') or row.get('date') or row.get('due_date') or '')[:16]}")
            with c2:
                if st.button("Chi tiết ↗", key=f"v4_drill_open_{i}", width="stretch"):
                    if who and po and "Kho hàng" in pages:
                        _dossier(st, who, po)
                    else:
                        st.session_state["_v4_source_row"] = detail
                        st.session_state["_v4_source_table"] = table
                        st.rerun()
    if pages_count > 1:
        p, n = st.columns(2)
        if p.button("← Trang trước",key="v4_rows_prev",disabled=page<=1):
            st.session_state["_v4_row_page"]=page-1;st.rerun()
        if n.button("Trang sau →",key="v4_rows_next",disabled=page>=pages_count):
            st.session_state["_v4_row_page"]=page+1;st.rerun()
    if st.session_state.get("_v4_source_table") == table and st.session_state.get("_v4_source_row"):
        with st.expander("Bằng chứng nguồn chưa nối được PO", expanded=True):
            st.warning("Không đủ (khách hàng, số PO) để mở hồ sơ thống nhất; không được tự ghép theo PO.")
            st.json(st.session_state["_v4_source_row"], expanded=False)


def _render_dossier(st, pages, fetch_related, see_cost=False, see_price=False):
    import pandas as pd
    from erp_v4_drilldown import read_only_dossier, safe_dossier_view, display_rows
    choice = st.session_state.get("_v4_dossier")
    if not choice:
        return
    customer, po = str(choice.get("customer") or "").strip(), str(choice.get("po") or "").strip()
    with st.container(key="v4_dossier"):
        h, close = st.columns([5, 1], vertical_alignment="center")
        h.markdown(f"### 🔗 Hồ sơ liên động · {escape(po)} · {escape(customer)}")
        if close.button("✕ Đóng", key="v4_dossier_close"):
            st.session_state.pop("_v4_dossier", None)
            st.rerun()
        if not customer or not po or "Kho hàng" not in pages:
            st.error("Không có đầy đủ khóa PO hoặc quyền truy cập hồ sơ.")
            return
        # Source permission is checked by the caller on EVERY dataset request.
        tables = ("crm_purchases", "db_customer_orders", "db_supplier_orders",
                  "crm_po_follow", "crm_documents", "crm_po_files",
                  "crm_supplier_payments", "crm_quote_outcomes", "crm_payments", "crm_tracking")
        datasets = {}
        unavailable = []
        for table in tables:
            rows = fetch_related(table) if fetch_related else None
            if rows is None:
                unavailable.append(table)
            else:
                datasets[table] = rows
        report = safe_dossier_view(read_only_dossier(customer, po, datasets))
        if unavailable:
            st.caption("Nguồn không có quyền/không khả dụng: " + ", ".join(unavailable) + ". Không coi là 0 bản ghi.")
        counts = {k: len(v) for k, v in report["related"].items() if k in datasets}
        st.caption(" · ".join(f"{k}: {n}" for k, n in counts.items()))
        if report["unresolved_counts"]:
            st.warning("Có bản ghi trùng số PO nhưng thiếu khách hàng: " + str(report["unresolved_counts"]) +
                       ". Không ghép chúng vào hồ sơ này.")
        c1, c2, c3 = st.columns(3)
        if c1.button("📦 Mở hồ sơ thống nhất ở Kho", key="v4_dossier_hub"):
            st.session_state["_pending_unified_po"] = (customer, po)
            st.session_state["_pending_nav"] = "Kho hàng"
            st.rerun()
        if c2.button("🚚 Mở Tracking", key="v4_dossier_track", disabled="Tracking" not in pages):
            _go(st, "Tracking", pages, {"PO": po, "Đối tác": customer, "_target_kind": "follow"})
        if c3.button("🧾 Chứng từ / công nợ", key="v4_dossier_fin",
                     disabled="Hóa đơn & Chứng từ" not in pages):
            # Open the already pair-filtered evidence in-place, not a generic tab.
            st.session_state["_v4_dossier_focus"] = "finance"
            st.rerun()
        for table, rows in report["related"].items():
            if table not in datasets or not rows:
                continue
            # Read-only provenance. Price/cost fields never leak to unauthorized roles.
            clean = []
            for row in rows:
                if not see_cost:
                    row = {k: v for k, v in row.items() if not any(
                        word in k.casefold() for word in ("buying", "cost", "supplier_price",
                                                         "price_rmb", "commission", "profit"))}
                if not see_price:
                    row = {k: v for k, v in row.items() if not any(
                        word in k.casefold() for word in ("unit_price", "total_price",
                                                         "selling_price", "amount", "revenue"))}
                clean.append(row)
            focus_finance = st.session_state.get("_v4_dossier_focus") == "finance"
            with st.expander(f"{table} · {len(clean)} dòng",
                             expanded=focus_finance and table in
                             ("crm_documents", "crm_payments", "crm_supplier_payments")):
                st.dataframe(pd.DataFrame(clean), width="stretch", hide_index=True)


def _render_drilldown(st, pages, customer_orders, history, payments,
                      supplier_payments, tracking_rows, alerts, now, see_price,
                      see_cost, can_pay_supplier, fetch_related=None):
    from erp_v4_drilldown import display_rows, tracking_groups
    request = st.session_state.get("_v4_drill")
    if not request:
        return
    kind = request.get("kind")
    month = int(request.get("month") or now.month)
    customer = str(request.get("customer") or "")
    with st.container(key="v4_drilldown"):
        h, close = st.columns([5, 1], vertical_alignment="center")
        h.markdown("### 🔎 Phân tích chi tiết · " + {
            "quotes": "Báo giá / các item / PO khách liên kết",
            "sales": "Doanh số / PO", "profit": "Lợi nhuận theo hồ sơ",
            "ar": "Phải thu", "ap": "Trả NCC", "gap": "Cash Gap",
            "tracking": "Tracking", "workflow": "Giai đoạn workflow",
            "activity": "Thông báo", "status": "Nguồn dữ liệu",
            "risk": "Rủi ro / cảnh báo"}.get(kind, "Dữ liệu"))
        if close.button("✕ Đóng", key="v4_drill_close"):
            st.session_state.pop("_v4_drill", None)
            st.rerun()
        if kind == "quotes":
            from erp_v4_drilldown import verified_quote_groups, sanitize_row, po_key
            import pandas as pd
            if "Báo giá" not in pages or fetch_related is None:
                st.warning("Không có quyền xem báo giá hoặc nguồn lịch sử chưa sẵn sàng.")
            else:
                qlog = fetch_related("crm_quotations_log")
                outcomes = fetch_related("crm_quote_outcomes")
                if qlog is None or outcomes is None:
                    st.warning("Chưa đọc đủ lịch sử và kết quả báo giá. Không tự coi là chưa có báo giá.")
                else:
                    quotes = verified_quote_groups(qlog, outcomes)
                    if not quotes:
                        st.info("Không có lịch sử báo giá có đủ mã khách hàng và số báo giá.")
                    size = 12
                    pages_count = max(1, (len(quotes)+size-1)//size)
                    page = min(pages_count, max(1, int(st.session_state.get("_v4_row_page", 1))))
                    st.caption(f"{len(quotes)} báo giá · Trang {page}/{pages_count}. Click để xem từng item.")
                    for i, q in enumerate(quotes[(page-1)*size:page*size],
                                          start=(page-1)*size):
                        with st.container(key=f"v4_quote_{i}"):
                            a, b = st.columns([4, 1], vertical_alignment="center")
                            a.caption(f"**{q['quote_no']}** · {q['customer']} · "
                                      f"{len(q['items'])} item · {len(q['linked_pos'])} PO khách có bằng chứng")
                            if b.button("Chi tiết ↗", key=f"v4_quote_select_{i}"):
                                st.session_state["_v4_quote_selected"] = (
                                    q["customer"].casefold(), q["quote_no"].casefold())
                                st.rerun()
                        if st.session_state.get("_v4_quote_selected") == (
                                q["customer"].casefold(), q["quote_no"].casefold()):
                            st.markdown(f"**{q['customer']} · {q['quote_no']}**")
                            safe = []
                            for row in q["items"]:
                                row = sanitize_row(row)
                                if not see_price:
                                    row = {k:v for k,v in row.items() if not any(
                                        token in k.casefold() for token in
                                        ("unit_price","total_price","selling_price","amount","revenue"))}
                                if not see_cost:
                                    row = {k:v for k,v in row.items() if not any(
                                        token in k.casefold() for token in
                                        ("buying","cost","supplier_price","price_rmb",
                                         "commission","profit","config_data","ap_price"))}
                                safe.append(row)
                            st.dataframe(pd.DataFrame(safe), width="stretch", hide_index=True)
                            if not q["linked_pos"]:
                                st.caption("Báo giá chưa có PO khách được ghi nhận là trúng trong nguồn kết quả.")
                            else:
                                for j, po in enumerate(q["linked_pos"]):
                                    verified = customer_orders is not None and any(
                                        po_key(r.get("customer"),r.get("po_number")) ==
                                        po_key(q["customer"],po) for r in customer_orders)
                                    if st.button(f"🔗 PO khách {po} ↗",key=f"v4_quote_po_{i}_{j}",
                                                 disabled=not verified or "Kho hàng" not in pages):
                                        _dossier(st,q["customer"],po)
                                    if not verified:
                                        st.caption(f"PO {po} có trong kết quả báo giá nhưng chưa đối chiếu được PO khách đã lưu.")
                    if pages_count > 1:
                        prev, nxt = st.columns(2)
                        if prev.button("← Trang trước",key="v4_quote_prev",disabled=page<=1):
                            st.session_state["_v4_row_page"]=page-1;st.rerun()
                        if nxt.button("Trang sau →",key="v4_quote_next",disabled=page>=pages_count):
                            st.session_state["_v4_row_page"]=page+1;st.rerun()
                    if st.button("Mở phân hệ Báo giá →", key="v4_quote_owner"):
                        _go(st,"Báo giá",pages)
        elif kind == "sales":
            if not see_price or customer_orders is None:
                st.warning("Không có quyền hoặc nguồn dữ liệu doanh số chưa sẵn sàng.")
            else:
                records = display_rows("db_customer_orders", customer_orders, year=now.year,
                                       month=month, customer=customer)
                _render_record_list(st, title=f"Doanh số T{month}/{now.year}" + (f" · {customer}" if customer else ""),
                                    records=records, table="db_customer_orders", pages=pages)
        elif kind == "profit":
            if not (see_price and see_cost) or history is None:
                st.warning("Chưa thể xác minh lợi nhuận hoặc vai trò không có quyền xem.")
            else:
                records = [x for x in display_rows("crm_shared_history", history, year=now.year, month=month,
                                                   customer=customer)
                           if x.get("profit_vnd") is not None and x.get("total_price_vnd") is not None
                           and _num(x.get("total_price_vnd")) > 0]
                st.caption("Chỉ các dòng có doanh số và chi phí cùng nguồn; không suy diễn lãi cho Kho.")
                _render_record_list(st, title=f"Lãi sau phí T{month}/{now.year}",
                                    records=records, table="crm_shared_history", pages=pages)
        elif kind == "ar":
            if not see_price or payments is None:
                st.warning("Không có quyền xem AR hoặc bảng thanh toán không khả dụng.")
            else:
                records = [r for r in display_rows("crm_payments", payments, customer=customer)
                           if str(r.get("payment_status") or "").strip() != "Đã nhận thanh toán"]
                _render_record_list(st, title="Các khoản chưa xác nhận thanh toán",
                                    records=records, table="crm_payments", pages=pages)
        elif kind == "ap":
            if not can_pay_supplier or supplier_payments is None:
                st.warning("Không có quyền xem AP hoặc nguồn lịch trả NCC chưa sẵn sàng.")
            else:
                records = [r for r in display_rows("crm_supplier_payments", supplier_payments, customer=customer)
                           if str(r.get("status") or "").strip() != "Đã trả"]
                _render_record_list(st, title="Lịch trả NCC chưa hoàn thành · dự tính",
                                    records=records, table="crm_supplier_payments", pages=pages)
        elif kind == "gap":
            st.warning("Cash Gap 30 ngày chưa có mô hình dòng tiền/giá trị tài khoản đã xác minh, không hiển thị số giả.")
            st.caption("Cần số dư tiền, các khoản AR dự thu theo hạn, lịch AP dự chi và vốn mua trước.")
            cc1, cc2 = st.columns(2)
            if cc1.button("Xem nguồn AR", key="v4_gap_ar", disabled=not see_price):
                _drill(st, "ar")
            if cc2.button("Xem nguồn AP", key="v4_gap_ap", disabled=not can_pay_supplier):
                _drill(st, "ap")
        elif kind == "tracking":
            if "Tracking" not in pages or tracking_rows is None:
                st.warning("Không có quyền xem hoặc chưa đọc được dữ liệu Tracking.")
            else:
                group = str(request.get("group") or "")
                by = tracking_groups(tracking_rows, now)
                records = by.get(group, []) if group else sum(by.values(), [])
                _render_record_list(st, title="Trạng thái " + (group or "tất cả"),
                                    records=records, table="crm_tracking", pages=pages)
        elif kind in ("workflow", "risk"):
            group_names = set(request.get("groups") or [])
            actions = action_queue(alerts or {}, pages)
            subset = [a for a in actions if not group_names or a.get("_group") in group_names]
            if not subset:
                st.info("Không có cảnh báo tương ứng trong dữ liệu được phân quyền. Không đồng nghĩa đã hoàn thành toàn bộ PO.")
            page_size = 12
            total_pages = max(1, (len(subset) + page_size - 1)//page_size)
            page_number = min(total_pages, max(1, int(st.session_state.get("_v4_row_page",1))))
            st.caption(f"Trang {page_number}/{total_pages} · {len(subset)} cảnh báo nguồn")
            for i, item in enumerate(subset[(page_number-1)*page_size:page_number*page_size],
                                     start=(page_number-1)*page_size):
                with st.container(key=f"v4_workflow_alert_{i}"):
                    a, b = st.columns([4, 1], vertical_alignment="center")
                    a.caption(f"{item.get('Công việc')} · **{item.get('PO') or 'Không rõ PO'}** · "
                              f"{item.get('Đối tác') or 'Không rõ đối tác'} · {item.get('Hạn / tình trạng') or 'Chưa rõ hạn'}")
                    if b.button("Hồ sơ ↗", key=f"v4_workflow_alert_btn_{i}", width="stretch"):
                        _open_detail(st, item, actions)
            if total_pages > 1:
                prev, nxt = st.columns(2)
                if prev.button("← Trang trước",key="v4_flow_prev",disabled=page_number<=1):
                    st.session_state["_v4_row_page"]=page_number-1;st.rerun()
                if nxt.button("Trang sau →",key="v4_flow_next",disabled=page_number>=total_pages):
                    st.session_state["_v4_row_page"]=page_number+1;st.rerun()
            page = str(request.get("page") or "")
            if page in pages and st.button(f"Đến nơi xử lý: {page} →", key="v4_workflow_owner"):
                _go(st, page, pages)
        elif kind == "status":
            st.caption("Dữ liệu hiển thị theo quyền; lỗi kết nối không được hiểu là không có hồ sơ.")
        elif kind == "activity":
            st.caption("Thông báo của phiên làm việc; không phải lịch sử audit đầy đủ.")
        else:
            st.info("Chưa có bộ dữ liệu xác minh cho phân tích này.")


def render_v4_home(st, *, user, pages, alerts, customer_orders=None,
                   history=None, payments=None, supplier_payments=None,
                   targets=None, notices=(), drive_error="", data_errors=(),
                   my_customers=(), see_price=False, see_cost=False,
                   can_pay_supplier=False, today=None, tracking_rows=None,
                   fetch_related=None):
    """Role-aware V4 visuals and drilldown; business writes live only in owner tabs."""
    import pandas as pd
    from erp_v4_drilldown import customer_revenue, tracking_groups, identity_for_row
    pages = tuple(pages)
    now = today or date.today()
    actions = action_queue(alerts or {}, pages)
    groups = task_groups(actions)
    errors = set(data_errors or ())
    full_name = _str((user or {}).get("full_name") or (user or {}).get("username") or "đồng nghiệp")
    short = escape(full_name.split()[-1])
    month = now.month
    valid_sales = customer_orders is not None and "db_customer_orders" not in errors
    valid_hist = history is not None and "crm_shared_history" not in errors
    valid_pay = payments is not None and "crm_payments" not in errors
    monthly, unknown = monthly_totals(customer_orders or (), "order_date", "total_price", now.year)
    prof, margin, covered = profit_kpi(history or (), now.year, month)
    ar_rows = [r for r in (payments or ()) if _str(r.get("payment_status")) != "Đã nhận thanh toán"]
    ar = sum(_num(r.get("amount")) for r in ar_rows) if valid_pay else None
    ap_rows = [r for r in (supplier_payments or ()) if _str(r.get("status")) != "Đã trả"]
    ap = sum(_num(r.get("amount_vnd_est")) for r in ap_rows) if supplier_payments is not None else None
    with st.container(key="v4_command_home"):
        st.markdown(f'<div class="v4-welcome"><div><span class="v4-eyebrow">APL CRM / SMART COMMAND CENTER</span>'
                    f'<h1>Xin chào, {short} ☀️</h1>'
                    f'<span class="v4-muted">Cơ hội mới mỗi ngày · Điều hành kinh doanh và xử lý vấn đề ngay tại đây</span></div>'
                    f'<span class="v4-date">{now:%d/%m/%Y}</span></div>', unsafe_allow_html=True)
        # Unified search without fake UI: exact customer + PO composite key is
        # mandatory before a dossier can be opened. Never show unauthorized rows.
        if "Kho hàng" in pages and see_price:
            query = st.text_input(
                "Tìm toàn hệ thống",
                key="v4_home_global_search",
                placeholder="🔎  Tìm mã PO, khách hàng, mã hàng liên quan…",
                label_visibility="collapsed",
                help="Tìm trong PO khách có quyền xem; click kết quả để mở hồ sơ liên động."
            ).strip()
            if query:
                if not valid_sales:
                    st.warning("Chưa đọc được dữ liệu PO; không thể xác minh kết quả tìm kiếm.")
                else:
                    q = query.casefold()
                    found, seen = [], set()
                    from erp_v4_drilldown import identity_for_row
                    for row in customer_orders:
                        who, po = identity_for_row("db_customer_orders", row)
                        if not who or not po:
                            continue
                        if q not in who.casefold() and q not in po.casefold() and not any(
                            q in _str(row.get(field)).casefold()
                            for field in ("item_code", "item_name", "part_number")
                        ):
                            continue
                        key = (who.casefold(), po.casefold())
                        if key not in seen:
                            seen.add(key)
                            found.append((who, po))
                        if len(found) >= 20:
                            break
                    with st.container(key="v4_search_results"):
                        st.caption(f"{len(found)} hồ sơ khớp đầu tiên (tối đa 20) · chọn để mở PO")
                        if not found:
                            st.info("Không tìm thấy PO phù hợp trong nguồn dữ liệu đã xác minh.")
                        for i, (who, po) in enumerate(found):
                            c1, c2 = st.columns([5, 1], vertical_alignment="center")
                            c1.caption(f"**{escape(po)}** · {escape(who)}")
                            if c2.button("Mở ↗", key=f"v4_search_po_{i}", width="stretch"):
                                _dossier(st, who, po)
        if errors:
            st.error("Chưa đọc đủ dữ liệu: " + ", ".join(sorted(errors)) +
                     ". Không coi nguồn trống vì lỗi là đã hoàn thành.")
        if drive_error:
            st.warning("Google Drive chưa xác thực. Không thể xác nhận hồ sơ chứng từ đầy đủ.")
        kpis = [
            ("💠", "Doanh số PO T"+str(month), _fmt(monthly[month]) if see_price and valid_sales else "🔒" if not see_price else "—",
             "PO khách đã lưu · VND", "teal", "sales"),
            ("◈", "Lãi sau phí T"+str(month), _fmt(prof) if see_price and see_cost and valid_hist else "🔒" if not (see_price and see_cost) else "—",
             f"{covered} dòng đủ dữ liệu", "violet", "profit"),
            ("↗", "Biên lợi nhuận", f"{margin:.1f}%" if margin is not None and see_price and see_cost and valid_hist else "🔒" if not (see_price and see_cost) else "—",
             "Trên các dòng đủ chi phí", "green", "profit"),
            ("▤", "Phải thu chưa xác nhận", _fmt(ar) if see_price and valid_pay else "🔒" if not see_price else "—",
             "Theo bảng thanh toán · VND", "blue", "ar"),
            ("⬡", "Kế hoạch trả NCC", _fmt(ap) if can_pay_supplier and ap is not None else "🔒" if not can_pay_supplier else "—",
             "Dự tính chưa trả · VND", "purple", "ap"),
            ("▣", "Tiền mặt", "—", "Chưa có số dư tiền được đối chiếu", "aqua", "gap"),
            
        ]
        with st.container(key="v4_kpi_row"):
            cols = st.columns(len(kpis), gap="small")
            for i, ((ico, label, value, note, tone, kind), col) in enumerate(zip(kpis, cols)):
                with col:
                    with st.container(key=f"v4_kpi_card_{i}"):
                        if st.button(f"{ico}  {label}\n\n**{value}**\n\n{note}  ↗",
                                     key=f"v4_kpi_go_{i}", width="stretch",
                                     help="Xem danh sách bản ghi nguồn, sau đó mở hồ sơ PO liên động"):
                            _drill(st, kind, month=month)
                        # Sparkline is genuine historical data where available, never decorative data.
                        trend = []
                        if kind == "sales" and see_price and valid_sales:
                            trend = [monthly[m] for m in range(max(1, month-5), month+1)]
                        elif kind == "profit" and see_price and see_cost and valid_hist:
                            trend = [profit_kpi(history or [], now.year, m)[0] for m in range(max(1, month-5), month+1)]
                            trend = [v for v in trend if v is not None]
                        if len(trend) > 1:
                            st.markdown(_sparkline(trend), unsafe_allow_html=True)
        if unknown and see_price and valid_sales:
            st.caption(f"⚠️ {unknown} dòng PO chưa có ngày hợp lệ, không cộng vào tháng hiện tại.")

        # An opened source list / PO dossier must appear immediately below the KPIs,
        # rather than at the bottom of the dashboard where it can look like a dead click.
        if st.session_state.get("_v4_drill"):
            _render_drilldown(st,pages,customer_orders,history,payments,supplier_payments,
                              tracking_rows,alerts,now,see_price,see_cost,can_pay_supplier,
                              fetch_related=fetch_related)
        if st.session_state.get("_v4_dossier"):
            _render_dossier(st,pages,fetch_related,see_cost=see_cost,see_price=see_price)

        # FIRST ROW: visible urgent issues and executable PO workflow; real data only.
        left, right = st.columns([1.15, 1], gap="small")
        with left:
            with st.container(key="v4_priority"):
                h1, h2 = st.columns([4, 1], vertical_alignment="center")
                h1.markdown(f"### 🚨 ISSUE & VIỆC GẤP CẦN XỬ LÝ ({len(actions)})")
                if h2.button("Tất cả →", key="v4_priority_all"):
                    st.session_state["_v4_full_alerts"] = True
                    st.rerun()
                labels = (("Quá hạn / khẩn","red"), ("Hôm nay","gold"), ("Sắp đến hạn","blue"))
                columns = st.columns(3, gap="small")
                for i, ((label, tone), c) in enumerate(zip(labels, columns)):
                    with c:
                        with st.container(key=f"v4_kanban_{tone}"):
                            st.markdown(f"<div class='v4-kanban-title'>{escape(label)} "
                                        f"<b>{len(groups[label])}</b></div>", unsafe_allow_html=True)
                            for j, a in enumerate(groups[label][:2]):
                                who = _str(a.get("Đối tác")) or "Chưa rõ đối tác"
                                po = _str(a.get("PO")) or "Chưa rõ PO"
                                due = _str(a.get("Hạn / tình trạng")) or "Chưa xác minh hạn"
                                if st.button(f"{po}\n\n{a.get('Công việc')}\n\n{who} · {due} ↗",
                                             key=f"v4_kb_{i}_{j}", width="stretch"):
                                    _open_detail(st, a, actions)
                            if not groups[label]:
                                st.caption("Chưa có cảnh báo trong nhóm")
                            if len(groups[label]) > 2:
                                if st.button(f"+{len(groups[label])-2} việc →", key=f"v4_kb_more_{i}"):
                                    _drill(st, "workflow", groups=[g for g in (
                                        {"Quá hạn / khẩn": ("overdue","follow_overdue","late_ncc","pay_overdue","not_ordered","supplier_pay_overdue"),
                                         "Hôm nay": ("follow_today",),
                                         "Sắp đến hạn": ("follow_soon","due_soon","pay_soon","supplier_pay_soon","order_soon")})[label]])
                missing = len(groups["Cần hoàn thiện"])
                if missing:
                    if st.button(f"📄 Cần hoàn thiện hồ sơ / thông tin · {missing} việc →", key="v4_missing_details"):
                        _drill(st, "workflow", groups=[x.get("_group") for x in groups["Cần hoàn thiện"]])
        with right:
            with st.container(key="v4_workflow"):
                st.markdown("### 🔗 Luồng xử lý PO · Các bước có dữ liệu thật")
                st.caption("Click bước để xem PO/cảnh báo liên quan; không tự suy diễn tiến độ toàn hệ thống.")
                steps = [
                    ("📝 Báo giá","Báo giá", []),
                    ("🛒 PO khách","Quản lý PO", []),
                    ("📦 Đặt NCC","Tracking",["not_ordered","order_soon","late_ncc"]),
                    ("🚚 Đang về","Tracking",["late_ncc","due_soon"]),
                    ("🛃 Hải quan","Tracking",[]),
                    ("✓ Giao hàng","Tracking",["overdue","follow_overdue","follow_today","ready"]),
                    ("🧾 Hóa đơn","Hóa đơn & Chứng từ",["need_invoice","doc_review"]),
                    ("💳 Công nợ","Hóa đơn & Chứng từ",[]),
                ]
                active = [(label, page, kinds) for label,page,kinds in steps if page in pages]
                if active:
                    row = st.columns(len(active), gap="small")
                    for i, (label,page,kinds) in enumerate(active):
                        count = sum(len((alerts or {}).get(g, [])) for g in kinds) if kinds else None
                        with row[i]:
                            with st.container(key=f"v4_flow_step_{i}"):
                                text = label + (f"\n{count} cảnh báo" if count is not None else "\nXem nghiệp vụ")
                                if st.button(text+" ↗", key=f"v4_flow_go_{i}", width="stretch"):
                                    if label.startswith("🛃"):
                                        st.session_state["_workflow_focus"] = {"kind":"customs","po":"","customer":""}
                                        st.session_state["_pending_nav"] = "Tracking"
                                        st.rerun()
                                    elif label.startswith("💳"):
                                        _drill(st,"ar")
                                    elif kinds:
                                        _drill(st,"workflow",groups=kinds,page=page)
                                    elif page == "Quản lý PO":
                                        _drill(st,"sales",month=month)
                                    elif page == "Báo giá":
                                        _drill(st,"quotes")
                                    else:
                                        _go(st,page,pages)
                if valid_sales:
                    st.caption(f"PO có khách + mã PO trong nguồn bán: {unique_customer_pos(customer_orders)}. "
                               "Số cảnh báo không đồng nghĩa số PO hoàn thành.")
                if tracking_rows is not None and "Tracking" in pages:
                    from erp_v4_drilldown import tracking_groups
                    _v4_flow_track = tracking_groups(tracking_rows, now)
                    _all = sum(len(x) for x in _v4_flow_track.values())
                    _delivered = len(_v4_flow_track["Đã giao"])
                    if _all:
                        _pct = 100 * _delivered / _all
                        st.markdown(
                            f'<div class="v4-workflow-progress" role="img" aria-label="Đã giao {_delivered} trên {_all} PO">'
                            f'<span style="width:{_pct:.2f}%"></span></div>',
                            unsafe_allow_html=True)
                        st.caption(f"Đã giao theo Tracking: {_delivered}/{_all} PO ({_pct:.0f}%). "
                                   "Không phải tỷ lệ hoàn thành toàn bộ quy trình.")

        # Inline selected alert carries source identity and owner action.
        picked = st.session_state.get("_v4_selected_action")
        selected_action = next((a for a in actions if identity(a) == picked), None)
        if selected_action:
            with st.container(key="v4_selected_alert"):
                h, x = st.columns([5,1])
                h.markdown(f"### 🔍 {escape(_str(selected_action.get('Công việc')))} · {escape(_str(selected_action.get('PO')))}")
                if x.button("✕",key="v4_selected_alert_close"):
                    st.session_state.pop("_v4_selected_action",None);st.rerun()
                st.caption(f"Đối tác: {selected_action.get('Đối tác') or 'Chưa xác minh'} · "
                           f"Hạn: {selected_action.get('Hạn / tình trạng') or 'Chưa xác minh'}")
                st.write(f"**Bước cần xử lý:** {selected_action.get('Hành động tiếp')}")
                st.caption(f"Nguồn: {selected_action.get('_group')} · Bản ghi: "
                           f"{selected_action.get('_target_kind') or 'chưa ánh xạ'} / {selected_action.get('_target_id') or 'chưa xác minh'}")
                a1, a2 = st.columns(2)
                if a1.button("➡️ Mở đúng nơi xử lý",key="v4_selected_owner"):
                    _go(st,selected_action["Trang xử lý"],pages,selected_action)
                customer = _str(selected_action.get("Đối tác"))
                po = _str(selected_action.get("PO"))
                is_customer_po = bool(customer_orders and any(
                    _str(r.get("customer")).casefold() == customer.casefold() and
                    _str(r.get("po_number")).casefold() == po.casefold()
                    for r in customer_orders))
                if a2.button("🔗 Hồ sơ PO liên động",key="v4_selected_dossier",
                             disabled=not is_customer_po or "Kho hàng" not in pages):
                    _dossier(st, customer, po)
                if not is_customer_po:
                    st.caption("Chưa xác minh được mã PO khách thuộc đối tác này; không tự ghép hồ sơ NCC với khách.")

        # Reference hierarchy: large sales chart, order status, customer share.
        # Premium reference: dominant sales chart, order status, then customers.
        forecast_col, track_col, revenue_col = st.columns([1.58, 1.0, 1.04], gap="small")
        with track_col:
            with st.container(key="v4_tracking"):
                st.markdown("### 📦 Trạng thái đơn hàng")
                if "Tracking" in pages and tracking_rows is not None:
                    from erp_v4_drilldown import tracking_groups
                    by = tracking_groups(tracking_rows, now)
                    n = sum(len(v) for v in by.values())
                    sizes = [len(by[k]) * 100 / n if n else 0 for k in ("Đã giao","Đang giao","Chờ giao","Quá hạn")]
                    s1 = sizes[0]; s2=s1+sizes[1]; s3=s2+sizes[2]
                    # CSS gradient uses theme tokens; only numerical angles come from actual data.
                    st.markdown(f'<div class="v4-donut" style="--p1:{s1:.2f}%;--p2:{s2:.2f}%;--p3:{s3:.2f}%">'
                                f'<div><strong>{n}</strong><span>PO KH</span></div></div>',unsafe_allow_html=True)
                    for i, (name,rs) in enumerate(by.items()):
                        if st.button(f"{name}: {len(rs)} PO ↗",key=f"v4_track_group_{i}",width="stretch"):
                            _drill(st,"tracking",group=name)
                else:
                    st.caption("Nguồn Tracking không khả dụng hoặc không có quyền.")
        with revenue_col:
            with st.container(key="v4_customer_share"):
                st.markdown("### 🏆 Khách hàng theo doanh số")
                if see_price and valid_sales:
                    top = customer_revenue(customer_orders,now.year,month)[:5]
                    if top:
                        for i,(customer,amount) in enumerate(top):
                            if st.button(f"▰ {customer} · {_fmt(amount)} ↗",
                                         key=f"v4_customer_{i}",width="stretch"):
                                _drill(st,"sales",customer=customer,month=month)
                    else:
                        st.caption("Chưa có PO bán hợp lệ trong tháng.")
                else:
                    st.caption("Chưa có quyền hoặc dữ liệu doanh số.")
        with forecast_col:
            with st.container(key="v4_fin_trend"):
                st.markdown("### 📈 Doanh số theo tháng · Actual / Target")
                if see_price and valid_sales:
                    actual=monthly
                    target=actual_target(targets or [],now.year)
                    months=list(range(1,month+1))
                    chart=pd.DataFrame({"Tháng":[f"T{m}" for m in months],
                                        "Actual":[actual[m] for m in months]}).set_index("Tháng")
                    if target:
                        chart["Target"]=[target.get(m,float("nan")) for m in months]
                    st.line_chart(chart,height=112,color=[_approved_color("electric"),_approved_color("gold")]
                                  if "Target" in chart else [_approved_color("electric")])
                    with st.popover("↗ Mở PO theo tháng", use_container_width=True):
                        chosen=st.selectbox("Kỳ",months,index=len(months)-1,
                                            format_func=lambda m:f"T{m}/{now.year}",key="v4_chart_month")
                        if st.button(f"Mở PO T{chosen} →",key="v4_chart_source",width="stretch"):
                            _drill(st,"sales",month=chosen)
                    st.caption("Target là kế hoạch; Forecast chưa có nguồn xác thực.")
                else:
                    st.caption("Chưa có quyền hoặc số liệu.")

        # One-screen desktop home: critical information visible, secondary details optional.
        lower_left, lower_right = st.columns([1.45, 1], gap="small")
        with lower_left:
            with st.container(key="v4_recent_orders"):
                head, more = st.columns([4, 1], vertical_alignment="center")
                head.markdown("### 📋 Đơn hàng gần đây · hồ sơ liên động")
                if more.button("PO tháng này ↗", key="v4_recent_orders_all",
                               disabled=not (valid_sales and see_price)):
                    _drill(st, "sales", month=month)
                if valid_sales and see_price:
                    from erp_v4_drilldown import identity_for_row
                    po_latest = {}
                    for row in customer_orders:
                        who, po = identity_for_row("db_customer_orders", row)
                        if not who or not po:
                            continue
                        d = _day(row.get("order_date"))
                        key = (who.casefold(), po.casefold())
                        rank = (d.toordinal() if d else -1, po.casefold())
                        if key not in po_latest or rank > po_latest[key][0]:
                            po_latest[key] = (rank, who, po)
                    recent = sorted(po_latest.values(), key=lambda rec: rec[0], reverse=True)[:3]
                    if recent:
                        for index, (_, who, po) in enumerate(recent):
                            with st.container(key=f"v4_recent_po_row_{index}"):
                                info, open_col = st.columns([5, 1], vertical_alignment="center")
                                info.markdown(f"**{escape(po)}** · {escape(who)}")
                                if open_col.button("Hồ sơ ↗", key=f"v4_recent_po_open_{index}",
                                                   width="stretch"):
                                    _dossier(st, who, po)
                    else:
                        st.caption("Chưa có PO với đủ mã khách hàng và mã PO để liên kết an toàn.")
                else:
                    st.caption("Không có quyền xem hoặc nguồn đơn hàng chưa xác minh được.")
    
    
        with lower_right:
            with st.container(key="v4_shortcuts"):
                st.markdown("### ⚡ Thao tác nhanh")
                quick=[("📝 Tạo báo giá","Báo giá"),("🛒 Mở hồ sơ PO","Quản lý PO"),
                       ("📦 Kho hàng","Kho hàng"),("🚚 Giao hàng","Tracking"),
                       ("🧾 Chứng từ","Hóa đơn & Chứng từ"),("📊 Báo cáo","Dashboard")]
                permitted_quick = [(label,page) for label,page in quick if page in pages]
                for start in range(0,len(permitted_quick),3):
                    row = st.columns(3,gap="small")
                    for j,((label,page),col) in enumerate(zip(permitted_quick[start:start+3],row)):
                        i=start+j
                        with col:
                            with st.container(key=f"v4_quick_tile_{i}"):
                                if st.button(label+" ↗",key=f"v4_quick_{i}",width="stretch"):
                                    _go(st,page,pages)



        with st.expander("▾ Thông báo, rủi ro chi tiết và trạng thái hệ thống", expanded=False):
            activity_col, risk_col, sys_col = st.columns([1, 1, .9], gap="small")
            with sys_col:
                with st.container(key="v4_status"):
                    st.markdown("### 🛡️ Nguồn dữ liệu / kết nối")
                    if st.button("🗃 Supabase · "+"Chưa đủ nguồn" if errors else "🗃 Supabase · Đọc dữ liệu",key="v4_src_db",width="stretch"):
                        _drill(st,"status")
                    if st.button("☁️ Drive · "+"Lỗi xác thực" if drive_error else "☁️ Drive · Chưa thấy lỗi",key="v4_src_drive",width="stretch"):
                        _drill(st,"status")
                    st.caption("Cảnh báo lỗi nguồn không được diễn giải là hồ sơ đầy đủ.")
            with activity_col:
                with st.container(key="v4_recent"):
                    st.markdown("### 🕘 Thông báo mới")
                    for i,m in enumerate(list(notices or ())[:4]):
                        txt=_str(m.get("text") if isinstance(m,dict) else m)
                        if st.button(f"• {txt[:130]} ↗",key=f"v4_notice_{i}",width="stretch"):
                            gr=_str(m.get("_key") if isinstance(m,dict) else "")
                            if gr.startswith("al:"):
                                _drill(st,"risk",groups=[gr.removeprefix("al:")])
                            else:
                                _drill(st,"activity")
                    if not notices:
                        st.caption("Chưa có thông báo phiên làm việc; không phải audit đầy đủ.")
    
            with risk_col:
                with st.container(key="v4_risk"):
                    st.markdown("### 🚨 Cảnh báo & rủi ro")
                    risks = [
                        ("PO giao quá hạn", ("overdue","follow_overdue")),
                        ("Công nợ cần thu", ("pay_overdue","pay_soon")),
                        ("Thiếu chứng từ", ("doc_review","need_invoice")),
                        ("Đặt NCC / thanh toán", ("not_ordered","supplier_pay_overdue")),
                    ]
                    for i,(label,kinds) in enumerate(risks):
                        count=sum(len((alerts or {}).get(g,[])) for g in kinds)
                        if st.button(f"⚠ {label} · {count} →",key=f"v4_risk_{i}",width="stretch"):
                            _drill(st,"risk",groups=kinds,page="Tracking" if i==0 else "Hóa đơn & Chứng từ")
                    if st.button("Cash Gap: chưa xác minh →",key="v4_risk_gap",width="stretch"):
                        _drill(st,"gap")
    
    
        with st.expander("👤 Việc của tôi hôm nay · xem nhiệm vụ được phân quyền", expanded=False):
            with st.container(key="v4_my_today"):
                st.markdown("### 👤 Việc của tôi hôm nay")
                mine = {_str(x).casefold() for x in (my_customers or ())}
                if _str((user or {}).get("role")) == "Sales":
                    # Unavailable assignments must not mean *all* customers belong to Sales.
                    my_actions = [a for a in actions if _str(a.get("Đối tác")).casefold() in mine] if mine else []
                else:
                    my_actions = actions
                for i, a in enumerate(my_actions[:5]):
                    if st.button(f"☑ {a.get('PO') or 'Chưa rõ PO'} · {a.get('Công việc')} ↗",
                                 key=f"v4_my_task_{i}",width="stretch"):
                        _open_detail(st,a,actions)
                if not my_actions:
                    st.caption("Chưa có cảnh báo xác minh thuộc phạm vi này.")
                if _str((user or {}).get("role")) == "Sales" and not mine:
                    st.caption("Không có danh sách phân công được xác minh; không tự nhận việc của khách hàng khác.")

    return actions
