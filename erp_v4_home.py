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
    from erp_expenses import money_short   # đọc ngay tỉ/triệu/nghìn, cùng 1 hàm mọi tab
    return money_short(v)


def _po_filter(st, customer="Tất cả", year=None, month=None):
    """Nút mở Quản lý PO phải mang theo khách/tháng đang bấm, không mở danh sách chung."""
    ss = st.session_state
    ss["po_search_kw"] = ""
    ss["po_f_cust"] = customer or "Tất cả"
    ss["po_f_year"] = str(year) if year else "Tất cả"
    ss["po_f_mon"] = f"{int(month):02d}" if month else "Tất cả"


def _go(st, page, pages, action=None):
    if page not in pages:
        st.toast(f"Vai trò của bạn không mở được trang {page}.", icon="🔒")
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
    """Route a verified alert directly to its owning operational page."""
    page = _str(action.get("Trang xử lý"))
    if page:
        _go(st, page, (page,), action)
    else:
        st.warning("Chưa xác minh được phân hệ xử lý cho cảnh báo này.")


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


def _open_all(st):
    """06/11: đang ở Trung tâm công việc -> 'Tất cả / +N việc' mở danh sách chi tiết ngay (bản cũ chuyển sang chính trang này = bấm không thấy gì)."""
    st.session_state["_v4_open_all"] = True
    st.rerun()


def _dossier(st, customer, po, pages=None):
    """Navigate by the verified pair (customer, PO), never by PO alone."""
    if not customer or not po:
        st.warning("Thiếu khách hàng hoặc mã PO; không được mở sai hồ sơ.")
        return
    if pages is not None and "Kho hàng" not in pages:   # vai trò không có Kho hàng → mở hồ sơ PO dạng hộp thoại tại chỗ
        st.session_state["_po_open"] = po; st.rerun()
    st.session_state["_pending_unified_po"] = (customer, po)
    st.session_state.pop("_v4_dossier", None)
    st.session_state.pop("_v4_drill", None)
    _go(st, "Kho hàng", ("Kho hàng",))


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
                        _dossier(st, who, po, pages)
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
                   fetch_related=None, entry_hub=None):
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
    # THEME-R1: home is an overview, never a record-detail surface.
    incoming_alert = _str(st.session_state.pop("_erp_alert_open_group", ""))
    st.session_state["_v4_full_alerts"] = False
    for key in ("_v4_selected_action", "_v4_drill", "_v4_dossier"):
        st.session_state.pop(key, None)
    if incoming_alert:
        # A bell alert is a GROUP, not an arbitrary first PO. Preserve the group
        # and let the task center show its exact rows and next action.
        st.session_state["_erp_alert_open_group"] = incoming_alert
        if "Trung tâm công việc" in pages:
            # 06/11 sửa treo: home CHỈ chạy ở Trung tâm công việc -> đã đúng trang; mở luôn danh sách chi tiết.
            # (Bản cũ đặt _pending_nav = trang hiện tại rồi st.rerun() -> lặp vô hạn, bấm thông báo bị treo.)
            st.session_state["_v4_full_alerts"] = True
        else:
            st.warning("Không có quyền mở Trung tâm công việc; không thể liên kết cảnh báo này.")
    if entry_hub is not None:
        import t2_ui as T2
        st.html(V4_T2_CSS)
        if T2.hub(st, "ttcv") is None and not incoming_alert:
            _v4_entry(st, T2, now, actions, groups, monthly, month, prof, margin, ar, ap, see_price, see_cost, can_pay_supplier,
                      valid_sales, valid_hist, valid_pay, tracking_rows, pages, errors, drive_error, entry_hub)
            return actions
    with st.container(key="v4_command_home"):
        if entry_hub is not None:
            T2.bar(st, "ttcv", "Trung tâm công việc", f"Tổng quan điều hành · {now:%d/%m/%Y}", back="ttcv",
                   help="Một nơi theo dõi việc cần làm: chọn mức ưu tiên rồi mở đúng tab xử lý.")
        else:
            st.markdown(f'<div class="v4-overview-heading"><strong>TỔNG QUAN ĐIỀU HÀNH</strong>'
                        f'<span>APL CRM · {now:%d/%m/%Y}</span></div>', unsafe_allow_html=True)
        # 14/11 anh Alex: bỏ hàng 5 nút (Tìm nhanh/Thông báo/Việc của tôi/Nguồn/Lối tắt) - trùng ô tìm, chuông, menu trái.
        # Lỗi nguồn chỉ hiện khi CÓ lỗi, kèm nút xử lý.
        if errors:
            st.warning("⚠ Không đọc đủ dữ liệu: " + ", ".join(sorted(errors)) + " · số liệu có thể thiếu")
        if drive_error:
            # 14/11 anh Alex: 1 chạm - bấm chính dòng cảnh báo là mở cách sửa tại chỗ (bỏ nút "Xử lý" chỉ chuyển tab).
            with st.container(key="v4_drive_warn"), st.expander("⚠ Google Drive chưa xác thực, chưa kết luận đủ chứng từ · bấm xem cách sửa"):
                st.caption("Nguyên nhân: " + _str(drive_error)[:180])
                st.write("**Cách sửa:** Streamlit → Settings → Secrets → kiểm Google OAuth Client ID, Client Secret, Refresh Token "
                         "cùng 1 ứng dụng OAuth. Cấp lại refresh token bằng đúng Gmail, lưu Secrets rồi bấm Kiểm tra lại.")
                if st.button("↻ Kiểm tra lại kết nối Drive", key="v4_drive_recheck"):
                    st.cache_data.clear()
                    st.rerun()
        can_profit = see_price and see_cost
        kpis = [
            ("💠", "Doanh số PO T"+str(month), _fmt(monthly[month]) if see_price and valid_sales else "🔒" if not see_price else "—",
             "PO khách đã lưu · VND", "teal", "sales"),
            ("◈", "Lãi sau phí T"+str(month), _fmt(prof) if can_profit and valid_hist else "🔒" if not can_profit else "—",
             (f"Biên {margin:.1f}%" if margin is not None and can_profit and valid_hist else "Biên —") + f" · {covered} dòng đủ phí",
             "violet", "profit"),
            ("▤", "Phải thu chưa xác nhận", _fmt(ar) if see_price and valid_pay else "🔒" if not see_price else "—",
             "Theo bảng thanh toán · VND", "blue", "ar"),
            ("⬡", "Kế hoạch trả NCC", _fmt(ap) if can_pay_supplier and ap is not None else "🔒" if not can_pay_supplier else "—",
             "Dự tính chưa trả · VND", "purple", "ap"),
        ]
        with st.container(key="v4_kpi_row"):
            cols = st.columns(len(kpis), gap="small")
            for i, ((ico, label, value, note, tone, kind), col) in enumerate(zip(kpis, cols)):
                with col:
                    with st.container(key=f"v4_kpi_card_{i}"):
                        if st.button(f"{ico}  {label}\n\n**{value}**\n\n{note}  ↗",
                                     key=f"v4_kpi_go_{i}", width="stretch",
                                     disabled=kind == "gap" or not ({"sales": "Quản lý PO", "profit": "Dashboard", "ar": "Hóa đơn & Chứng từ", "ap": "Hóa đơn & Chứng từ"}.get(kind) in pages),
                                     help="Mở phân hệ xử lý, không mở chi tiết trên trang chủ"):
                            owner = {"sales": "Quản lý PO", "profit": "Dashboard", "ar": "Hóa đơn & Chứng từ", "ap": "Hóa đơn & Chứng từ"}.get(kind)
                            if owner in pages:
                                _go(st, owner, pages)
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

        # R1: no inline dossier, alert details, or source records.

        # R2 COMMAND CENTER: urgent actions first; business health second.
        # Every click leaves the overview and opens its owning workflow.
        priority_col, tracking_col = st.columns([1.72, 1], gap="small")
        with priority_col:
            with st.container(key="v4_priority"):
                h1, h2 = st.columns([4, 1], vertical_alignment="center")
                h1.markdown(f"### 🚨 Công việc ưu tiên ({len(actions)})")
                if h2.button("Tất cả →", key="v4_priority_all"):
                    _open_all(st) if "Trung tâm công việc" in pages else _open_detail(st, actions[0], actions) if actions else None
                # 14/11 anh Alex: việc ưu tiên gom theo mức, mỗi mức 1 dòng ▸ thu gọn (bấm mới hiện việc) - đỡ tốn chỗ, đỡ loạn mắt.
                any_job = False
                with st.container(key="v4_urgent_list"):
                    for gi, (ico, g, name) in enumerate((("🔴", "Quá hạn / khẩn", "Quá hạn / khẩn"), ("🟡", "Hôm nay", "Hôm nay"),
                                                         ("🔵", "Sắp đến hạn", "Sắp đến hạn"), ("📄", "Cần hoàn thiện", "Cần hoàn thiện hồ sơ"))):
                        rows = groups[g]
                        if not rows:
                            continue
                        any_job = True
                        with st.expander(f"{ico} {name} · {len(rows)}", expanded=False):
                            for j, a in enumerate(rows[:5]):
                                who = _str(a.get("Đối tác")) or "Chưa rõ đối tác"
                                po = _str(a.get("PO")) or "Chưa rõ PO"
                                due = _str(a.get("Hạn / tình trạng")) or "Chưa xác minh hạn"
                                if st.button(f"**{po}** · {a.get('Công việc')} · {who} · {due} ↗",
                                             key=f"v4_kb_{gi}_{j}", width="stretch"):
                                    _open_detail(st, a, actions)
                            if len(rows) > 5 and st.button(f"+{len(rows)-5} việc khác →", key=f"v4_kb_more_{gi}"):
                                _open_all(st) if "Trung tâm công việc" in pages else _open_detail(st, rows[5], actions)
                    if not any_job:
                        st.success("✅ Không có việc tồn.")
        with tracking_col:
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
                    # 14/11 1 chạm: mỗi nhóm thu gọn ▸, mở ra là PO cụ thể; bấm PO -> Tracking đúng PO đó (không mở tab chung chung).
                    for i, (name,rs) in enumerate(by.items()):
                        if not rs:
                            continue
                        with st.expander(f"{name}: {len(rs)} PO"):
                            for j, row in enumerate(rs[:8]):
                                who, po = identity_for_row("crm_tracking", row)
                                if st.button(f"{po} · {who} ↗", key=f"v4_track_group_{i}_{j}", width="stretch"):
                                    _go(st, "Tracking", pages, {"PO": po, "Đối tác": who, "_target_kind": "tracking"})
                            if len(rs) > 8 and st.button(f"+{len(rs)-8} PO khác →", key=f"v4_track_group_{i}"):
                                _go(st, "Tracking", pages)
                else:
                    st.caption("Nguồn Tracking không khả dụng hoặc không có quyền.")

        # Business pulse stays on the homepage without expanding operational records.
        analytics_col, customer_col = st.columns([1.72, 1], gap="small")
        with analytics_col:
            with st.container(key="v4_fin_trend"):
                st.markdown("### 📈 Doanh số theo tháng")
                if see_price and valid_sales:
                    actual=monthly
                    target=actual_target(targets or [],now.year)
                    months=list(range(1,month+1))
                    chart=pd.DataFrame({"Tháng":[f"T{m:02d}" for m in months],   # T01..: tránh xếp T1,T10,T11,T2
                                        "Actual":[actual[m] for m in months]}).set_index("Tháng")
                    if target:
                        chart["Target"]=[target.get(m,float("nan")) for m in months]
                    st.line_chart(chart,height=112,color=[_approved_color("electric"),_approved_color("gold")]
                                  if "Target" in chart else [_approved_color("electric")])
                    with st.popover("↗ Mở PO theo tháng", use_container_width=True):
                        chosen=st.selectbox("Kỳ",months,index=len(months)-1,
                                            format_func=lambda m:f"T{m}/{now.year}",key="v4_chart_month")
                        if st.button(f"Mở PO T{chosen} →",key="v4_chart_source",width="stretch"):
                            _po_filter(st, year=now.year, month=chosen); _go(st, "Quản lý PO", pages)
                else:
                    st.caption("Chưa có quyền hoặc số liệu.")
        with customer_col:
            with st.container(key="v4_customer_share"):
                st.markdown("### 🏆 Khách hàng theo doanh số")
                if see_price and valid_sales:
                    top = customer_revenue(customer_orders,now.year,month)[:5]
                    if top:
                        for i,(customer,amount) in enumerate(top):
                            if st.button(f"▰ {customer} · {_fmt(amount)} ↗",
                                         key=f"v4_customer_{i}",width="stretch"):
                                _po_filter(st, customer, now.year, month); _go(st, "Quản lý PO", pages)
                    else:
                        st.caption("Chưa có PO bán hợp lệ trong tháng.")
                else:
                    st.caption("Chưa có quyền hoặc dữ liệu doanh số.")

        # Detailed job controls and recent dossiers live in the compact toolbar.
        # Notifications, personal jobs, and source diagnostics use the toolbar.

    return actions


def _v4_entry(st, T2, now, actions, groups, monthly, month, prof, margin, ar, ap, see_price, see_cost, can_pay_supplier,
              valid_sales, valid_hist, valid_pay, tracking_rows, pages, errors, drive_error, entry_hub=None):
    """Màn lối vào Trung tâm công việc (05/12 T2): 4 ô có số; bấm ô -> tổng quan (ô Việc ưu tiên -> danh sách chi tiết)."""
    late = len(groups.get("Quá hạn / khẩn") or [])
    today_n = len(groups.get("Hôm nay") or [])
    track_n, track_late = "—", ""
    if "Tracking" in pages and tracking_rows is not None:
        from erp_v4_drilldown import tracking_groups
        by = tracking_groups(tracking_rows, now)
        track_n = sum(len(v) for v in by.values())
        track_late = f"{len(by.get('Quá hạn') or [])} PO quá hạn · {len(by.get('Chờ giao') or [])} chờ giao"
    sales = _fmt(monthly[month]) if see_price and valid_sales else "🔒" if not see_price else "—"
    profit = (f"Lãi sau phí {_fmt(prof)}" + (f" · biên {margin:.1f}%" if margin is not None else "")) if see_price and see_cost and valid_hist else "PO khách đã lưu"
    ar_txt = _fmt(ar) if see_price and valid_pay else "🔒" if not see_price else "—"
    ap_txt = f"Trả NCC dự tính {_fmt(ap)}" if can_pay_supplier and ap is not None else "Phải thu chưa xác nhận"
    tiles = [("all", "🚨", "Công việc ưu tiên", len(actions), f"{late} quá hạn · {today_n} hôm nay", "bad"),
             ("track", "📦", "Trạng thái đơn hàng", track_n, track_late or "PO khách theo trạng thái giao", "warn"),
             ("sales", "📈", f"Doanh số T{month}", sales, profit, "info"),
             ("money", "💰", "Phải thu / phải trả", ar_txt, ap_txt, "good")]
    if entry_hub is not None:
        def open_tile(tile):
            T2.go(st, "ttcv", "overview")
            if tile == "all":
                _open_all(st)

        status = " · Drive chưa xác thực" if drive_error else ""
        if errors:
            status += " · Thiếu dữ liệu"
        entry_hub("ttcv_entry", "ĐIỀU HÀNH", "Trung tâm công việc",
                  sub=f"{late + today_n} việc cần xử lý hôm nay{status}",
                  tiles=[dict(id=tid, icon=icon, label=name, count=count, hint=hint, on_click=open_tile, args=(tid,))
                         for tid, icon, name, count, hint, tone in tiles])
        return

    T2.bar(st, "ttcv_home", "Trung tâm công việc", f"Lối vào · {now:%d/%m/%Y}")
    warn = (" · <span style='color:#FFB547'>⚠ Drive chưa xác thực</span>" if drive_error else "") + \
           (" · <span style='color:#FFB547'>⚠ thiếu dữ liệu</span>" if errors else "")
    picked = T2.entry(st, "ttcv", f"Tổng quan điều hành · <b>{late + today_n} việc</b> cần xử lý hôm nay{warn}", tiles)
    if picked:
        T2.go(st, "ttcv", "overview")
        if picked == "all":
            _open_all(st)
        st.rerun()


# 05/12 T2: tổng quan cân 2 cột + kéo kín tới thanh dưới (CSS riêng, scope .st-key-v4_*)
V4_T2_CSS = """<style id="apl-t2-v4">
.st-key-v4_command_home > div{gap:8px!important}
.st-key-v4_command_home [data-testid=stHorizontalBlock]{align-items:stretch!important;gap:8px!important}
.st-key-v4_command_home [data-testid=stColumn] > div,.st-key-v4_command_home [data-testid=stColumn] > div > div{height:100%}
.st-key-v4_priority,.st-key-v4_tracking,.st-key-v4_fin_trend,.st-key-v4_customer_share{height:100%;box-sizing:border-box}
.st-key-v4_tracking .v4-donut{margin:8px auto!important;transform:scale(1.15)}
.st-key-v4_fin_trend,.st-key-v4_customer_share{flex:0 0 auto!important;height:calc(100vh - 466px)!important;min-height:180px!important}
.st-key-v4_priority,.st-key-v4_tracking{min-height:200px!important}
.st-key-v4_kpi_row button{justify-content:flex-start!important;text-align:left!important}
.st-key-v4_kpi_row button > div{justify-content:flex-start!important;width:100%}
.st-key-v4_kpi_row button [data-testid=stMarkdownContainer],.st-key-v4_kpi_row button p{text-align:left!important}
.st-key-v4_command_home h3{font-size:14px!important;font-weight:600!important;margin:0 0 4px!important;padding:0!important}
</style>"""
