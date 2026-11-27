"""APL CRM task-first control center. Vercel-like, touch-friendly and read-only.

One warning -> its matching rows -> an explicit explanation -> one owner action.
There are no duplicate forms here: updates stay in the owning transactional module.
"""
from __future__ import annotations
from erp_hint import hint as ihint  # 23/11: chữ giải thích → nút ⓘ
from erp_workflow import action_queue, cross_customer_conflicts, WORKFLOW_STEPS, ALERT_TYPES
from erp_alert_ui import BUCKETS, PAGE_SIZE, identity, counts, bucket_for, filter_actions, page_actions, explain

QUICK_ACTIONS = (
    ("Báo giá", "📝 Báo giá"),
    ("Quản lý PO", "📋 PO khách / PO NCC"),
    ("Tracking", "🚚 Theo dõi giao hàng"),
    ("Hóa đơn & Chứng từ", "🧾 Hóa đơn / thanh toán"),
    ("Kho hàng", "📦 Kho hàng"),
)


def _navigate(st, page, entry=None):
    """Open the owner with a one-shot PO focus; do not auto-complete or change a PO."""
    st.session_state.pop("_progress_target", None)
    st.session_state.pop("_progress_group", None)
    if entry:
        st.session_state["_workflow_focus"] = {
            "po": str(entry.get("PO") or "").strip(),
            "customer": str(entry.get("Đối tác") or "").strip(),
            "kind": str(entry.get("_target_kind") or ""),
            "group": str(entry.get("_group") or ""),
            "next": str(entry.get("Hành động tiếp") or ""),
        }
    else:
        st.session_state.pop("_workflow_focus", None)
    st.session_state["_pending_nav"] = page
    st.rerun()


def render_control_center(st, user, pages, alerts, customer_po_rows, data_errors=(), drive_error="", my_customers=(), search=None, po_steps=None):
    pages = tuple(pages)
    actions = action_queue(alerts, pages)
    by_id = {identity(a): a for a in actions}
    _focus = st.session_state.get("_erp_selected") if st.session_state.get("_erp_selected") in by_id else None
    with st.container(key="erp_center"):
        # 22/11 anh Alex: đang làm 1 việc thì ẩn hết mục khác (vẫn vẽ để giữ key/state)
        if _focus: st.markdown('<style>.st-key-erp_center_top,.st-key-v4_close_full_alerts{display:none!important}</style>', unsafe_allow_html=True)
        with st.container(key="erp_center_top"):
            st.title("Trung tâm công việc · Việc cần làm")
            ihint(st, "Một nơi theo dõi việc cần làm: lọc mức ưu tiên → xem đúng hồ sơ → đến tab xử lý. Màn hình chỉ đọc, không thay đổi dữ liệu.")
            # Quick access is visible without scrolling, and uses only authorized pages.
            _shortcuts = [(page, label) for page, label in QUICK_ACTIONS if page in pages]
            if _shortcuts:
                with st.container(key="erp_center_shortcuts", horizontal=True, gap="small"):
                    for page, label in _shortcuts:
                        if st.button(label, key=f"erp_quick_{page}", type="secondary"):
                            _navigate(st, page)
            if data_errors:
                st.error("Không đọc đủ dữ liệu: " + ", ".join(sorted(set(data_errors))) +
                         ". Số cảnh báo có thể chưa đầy đủ; không được coi dữ liệu thiếu là đã hoàn tất.")
            if drive_error:
                st.error("☁️ Google Drive chưa xác thực. Không thể tải chứng từ lên/xuống; chưa được coi hồ sơ đã đủ.")
                with st.expander("Xem nguyên nhân và hướng dẫn kết nối Drive", expanded=False):
                    st.caption("Nguyên nhân: " + str(drive_error)[:180])
                    st.write("**Cách xử lý:** Streamlit TEST → Settings → Secrets → kiểm tra Google OAuth Client ID, Client Secret và Refresh Token cùng một ứng dụng OAuth. Cấp lại refresh token bằng đúng Gmail TEST, lưu Secrets rồi kiểm tra lại.")
                    if st.button("↻ Kiểm tra lại kết nối Drive", key="erp_drive_recheck"):
                        st.cache_data.clear()
                        st.rerun()

            # Compact priority strip. Keep legacy widget keys for saved navigation / tests.
            totals = counts(actions)
            cols = st.columns([1.15, 1, 1, 1, 1], gap="small")
            with cols[0]:
                if st.button(f"📋 Tất cả · {len(actions)}", key="erp_bucket_all", width="stretch",
                             type="primary" if st.session_state.get("_erp_bucket", "Tất cả") == "Tất cả" else "secondary"):
                    st.session_state["_erp_bucket"] = "Tất cả"
                    st.session_state.pop("_erp_only_mine", None)
                    st.session_state.pop("_erp_group", None)
                    st.session_state["_erp_page"] = 1
                    st.session_state.pop("_erp_selected", None)
                    st.rerun()
            for i, (label, _) in enumerate(BUCKETS):
                with cols[i + 1]:
                    symbol = ("🔴", "🟠", "📄", "🔵")[i]
                    if st.button(f"{symbol} {label} · {totals.get(label, 0)}", key=f"erp_bucket_{i}",
                                 width="stretch", type="primary" if st.session_state.get("_erp_bucket") == label else "secondary"):
                        st.session_state["_erp_bucket"] = label
                        st.session_state.pop("_erp_only_mine", None)
                        st.session_state.pop("_erp_group", None)
                        st.session_state["_erp_page"] = 1
                        st.session_state.pop("_erp_selected", None)
                        st.rerun()

            # Notification bell sends the user here with the exact alert group preselected.
            notification_group = st.session_state.pop("_erp_alert_open_group", None)
            if notification_group:
                # New bell navigation must not inherit a stale PO keyword / selection.
                st.session_state.pop("erp_find_task", None)
                st.session_state["_erp_only_mine"] = (notification_group == "mine")
                st.session_state["_erp_group"] = notification_group if notification_group in ALERT_TYPES else ""
                st.session_state["_erp_bucket"] = bucket_for(notification_group) if notification_group in ALERT_TYPES else "Tất cả"
                st.session_state["_erp_page"] = 1
                st.session_state.pop("_erp_selected", None)

            category = st.session_state.get("_erp_bucket", "Tất cả")
            group = st.session_state.get("_erp_group", "")
            if category not in ("Tất cả",) + tuple(label for label, _ in BUCKETS):
                category = "Tất cả"
            if group and not any(a["_group"] == group for a in actions):
                st.session_state.pop("_erp_group", None)
                group = ""
            st.markdown("### Công việc ưu tiên")
            ihint(st, "Chọn mức ưu tiên hoặc tìm PO, khách hàng, NCC; nhấn Xem để kiểm tra và mở nơi xử lý.")
            if group:
                title = ALERT_TYPES.get(group, (group,))[0]
                st.info(f"Đang xem: **{title}** · {sum(a['_group'] == group for a in actions)} công việc")
                if st.button("← Xem tất cả cảnh báo trong nhóm", key="erp_clear_group"):
                    st.session_state.pop("_erp_group", None)
                    st.session_state["_erp_page"] = 1
                    st.session_state.pop("_erp_selected", None)
                    st.rerun()
            else:
                st.caption(f"Nhóm: **{category}**. Chọn một dòng bên dưới để xem chi tiết trước khi xử lý.")

            # 15/11: app truyền search = ô 🔍 chung (search_box); chạy riêng module thì vẫn có ô nhập cũ
            keyword = search("erp_find_task", "Số PO, khách hàng, NCC, mã kiện…") if search else st.text_input(
                "Tìm trong danh sách", placeholder="🔎 Số PO, khách hàng, NCC, mã kiện, tình trạng…", key="erp_find_task")
            visible = filter_actions(actions, category, group, keyword)
            if st.session_state.get("_erp_only_mine"):
                mine = {str(x).strip().casefold() for x in my_customers}
                visible = [a for a in visible if str(a.get("Đối tác") or "").strip().casefold() in mine]
                st.caption(f"Đang lọc công việc của {len(mine)} khách hàng được phân công.")
                if st.button("← Xem tất cả khách hàng", key="erp_clear_mine"):
                    st.session_state.pop("_erp_only_mine", None)
                    st.rerun()
            if not visible:
                if data_errors:
                    st.warning("Chưa đủ dữ liệu để xác minh danh sách.")
                elif not actions:
                    st.success("Chưa phát hiện việc cần xử lý trong dữ liệu đã kiểm tra.")
                else:
                    st.info("Không có việc khớp bộ lọc này. Chọn 'Tất cả' hoặc xóa từ khóa tìm kiếm.")

            shown, current_page, total_pages = page_actions(visible, st.session_state.get("_erp_page", 1))
            st.caption(f"Hiển thị {len(shown)}/{len(visible)} việc · Trang {current_page}/{total_pages} · Bấm Xem để kiểm tra trước khi cập nhật.")
            # Four clear columns instead of five cramped ones; priority belongs to its issue.
            headers = st.columns([2.9, 2.0, 1.7, 0.75], gap="small")
            for col, label in zip(headers, ("Vấn đề & mức độ", "PO / đối tác", "Hạn / tình trạng", "")):
                col.caption(label)
        for r in ([by_id[_focus]] if _focus else shown):   # 22/11: đang xem 1 việc -> chỉ còn việc đó, ẩn danh sách
            key = identity(r)
            parts = explain(r)
            a, b, c, d = st.columns([2.9, 2.0, 1.7, 0.75], gap="small", vertical_alignment="center")
            priority = "🔴 Khẩn" if r["Mức"] == "Nghiêm trọng" else "🟠 Cao" if r["Mức"] == "Cao" else "🔵 Theo dõi"
            a.markdown(f"**{priority} · {parts['title']}**")
            b.markdown(f"**{parts['po']}**")
            b.caption(parts["partner"])
            c.caption(parts["due"])
            if d.button("Xem", key="erp_details_" + str(abs(hash(key))), width="stretch",
                        type="primary" if st.session_state.get("_erp_selected") == key else "secondary"):
                st.session_state["_erp_selected"] = key
                st.rerun()

            # Expand a single detail panel directly beneath the selected row.
            if st.session_state.get("_erp_selected") == key:
                with st.container(border=True):
                    st.markdown(f"#### {parts['title']} · {parts['po']}")
                    st.caption(f"{parts['partner']} · {parts['due']} · Mức: {parts['priority']}")
                    st.write(f"**Cần làm:** {parts['next']}.")
                    st.caption(f"Nơi xử lý: {parts['owner']}. Thiếu bằng chứng không đồng nghĩa đã hoàn tất.")
                    _steps = po_steps(parts["po"]) if po_steps else None   # 22/11: bấm 1 việc -> hiện luôn tiến độ 8 bước của PO đó (chỉ đọc)
                    if _steps:
                        import erp_ui_kit as UIK
                        UIK.timeline(st, f"Tiến độ PO {parts['po']}", _steps, horizontal=True)
                    c_action, c_hub, c_close = st.columns([1.8, 1.8, 0.7], gap="small")
                    if c_action.button(f"➡️ Xử lý tại {parts['owner']}",
                                       key="erp_action_" + str(abs(hash(key))), type="primary", width="stretch"):
                        _navigate(st, parts["owner"], r)
                    if parts["po"] != "Chưa xác định số PO / mã kiện" and "Kho hàng" in pages:
                        if c_hub.button("🔗 Xem hồ sơ PO liên quan",
                                        key="erp_hub_" + str(abs(hash(key))), width="stretch"):
                            st.session_state["_pending_hub_search_po"] = parts["po"]
                            _navigate(st, "Kho hàng", r)
                    if c_close.button("← Danh sách việc (Esc)", key="erp_close_" + str(abs(hash(key)))):
                        st.session_state.pop("_erp_selected", None)
                        st.rerun()

        # 22/11 anh Alex: đang làm 1 việc thì ẩn hết mục khác (vẫn vẽ để giữ key/state)
        if _focus: st.markdown('<style>.st-key-erp_center_bottom,.st-key-erp_center_guide{display:none!important}</style>', unsafe_allow_html=True)
        with st.container(key="erp_center_bottom"):
            if total_pages > 1:
                c1, c2 = st.columns(2)
                if c1.button("← Trang trước", disabled=current_page <= 1, key="erp_prev", width="stretch"):
                    st.session_state["_erp_page"] = current_page-1; st.session_state.pop("_erp_selected",None); st.rerun()
                if c2.button("Trang sau →", disabled=current_page >= total_pages, key="erp_next", width="stretch"):
                    st.session_state["_erp_page"] = current_page+1; st.session_state.pop("_erp_selected",None); st.rerun()

            if "Quản lý PO" in pages:
                conflicts = cross_customer_conflicts(customer_po_rows)
                with st.expander(f"Kiểm tra số PO trùng khách ({len(conflicts)})", expanded=bool(conflicts)):
                    for item in conflicts:
                        st.warning(f"PO {item['Số PO']} có nhiều khách: {item['Khách hàng khác nhau']}")
                    if conflicts and st.button("Mở quản lý PO", key="erp_duplicates_go"):
                        _navigate(st, "Quản lý PO")
                    if not conflicts and not data_errors:
                        st.caption("Không thấy PO trùng khác khách trong dữ liệu đã đọc.")
        with st.container(key="erp_center_guide"), st.expander("Hướng dẫn người mới · 13 bước từ báo giá đến đóng PO", expanded=False):
            for code, label, page, instruction in WORKFLOW_STEPS:
                if page not in pages: continue
                st.markdown(f"**{code}. {label}** · {instruction}")
                if st.button("Mở " + label, key=f"erp_step_{code}"):
                    _navigate(st, page)
