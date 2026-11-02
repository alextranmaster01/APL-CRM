"""APL CRM task-first control center. Vercel-like, touch-friendly and read-only.

One warning -> its matching rows -> an explicit explanation -> one owner action.
There are no duplicate forms here: updates stay in the owning transactional module.
"""
from __future__ import annotations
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


def render_control_center(st, user, pages, alerts, customer_po_rows, data_errors=(), drive_error="", my_customers=()):
    pages = tuple(pages)
    actions = action_queue(alerts, pages)
    by_id = {identity(a): a for a in actions}
    with st.container(key="erp_center"):
        st.title("Việc cần làm")
        st.caption("Bấm vào một cảnh báo để xem đúng danh sách công việc. Chọn PO để biết thiếu gì, cần làm gì và mở đúng chỗ xử lý.")
        if data_errors:
            st.error("Không đọc đủ dữ liệu: " + ", ".join(sorted(set(data_errors))) +
                     ". Số cảnh báo có thể chưa đầy đủ; không được coi dữ liệu thiếu là đã hoàn tất.")
        if drive_error:
            with st.container(border=True):
                st.error("Google Drive chưa xác thực được. Chứng từ chưa thể tải lên / tải xuống; không đánh dấu hồ sơ đã đủ.")
                st.caption("Nguyên nhân: " + str(drive_error)[:180])
                st.write("**Cách xử lý:** Streamlit TEST → Settings → Secrets → kiểm tra Google OAuth Client ID, Client Secret và Refresh Token cùng một ứng dụng OAuth. Cấp lại refresh token bằng đúng Gmail TEST, lưu Secrets rồi kiểm tra lại.")
                if st.button("↻ Kiểm tra lại kết nối Drive", key="erp_drive_recheck"):
                    st.cache_data.clear()
                    st.rerun()

        # A top-row alert is an actual button, not a non-clickable KPI.
        totals = counts(actions)
        cols = st.columns(2, gap="small")
        for i, (label, _) in enumerate(BUCKETS):
            with cols[i % 2]:
                count = totals.get(label, 0)
                symbol = ("🔴", "🟠", "📄", "🔵")[i]
                if st.button(f"{symbol} {label} · {count}", key=f"erp_bucket_{i}",
                             width="stretch", type="primary" if st.session_state.get("_erp_bucket") == label else "secondary"):
                    st.session_state["_erp_bucket"] = label
                    st.session_state.pop("_erp_only_mine", None)
                    st.session_state.pop("_erp_group", None)
                    st.session_state["_erp_page"] = 1
                    st.session_state.pop("_erp_selected", None)
                    st.rerun()
        if st.button(f"📋 Tất cả việc chưa hoàn tất · {len(actions)}", key="erp_bucket_all", width="stretch"):
            st.session_state["_erp_bucket"] = "Tất cả"
            st.session_state.pop("_erp_only_mine", None)
            st.session_state.pop("_erp_group", None)
            st.session_state["_erp_page"] = 1
            st.session_state.pop("_erp_selected", None)
            st.rerun()

        # Notification bell sends the user here with the exact alert group preselected.
        notification_group = st.session_state.pop("_erp_alert_open_group", None)
        if notification_group:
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
        st.markdown("### Danh sách cần xử lý")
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

        keyword = st.text_input("Tìm trong danh sách", placeholder="🔎 Số PO, khách hàng, NCC, mã kiện, tình trạng…",
                                key="erp_find_task")
        visible = filter_actions(actions, category, group, keyword)
        if st.session_state.get("_erp_only_mine"):
            mine = {str(x).strip().casefold() for x in my_customers}
            visible = [a for a in visible if str(a.get("Đối tác") or "").strip().casefold() in mine]
            st.caption(f"Đang xem công việc của {len(mine)} khách hàng mày phụ trách.")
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
        st.caption(f"{len(visible)} công việc · Trang {current_page}/{total_pages}. Không tự cắt danh sách ở 5 dòng.")
        for r in shown:
            key = identity(r)
            parts = explain(r)
            expanded = st.session_state.get("_erp_selected") == key
            with st.container(border=True):
                tag = "🔴" if r["Mức"] == "Nghiêm trọng" else "🟠" if r["Mức"] == "Cao" else "🔵"
                st.markdown(f"**{tag} {parts['title']}** · **{parts['po']}**")
                st.caption(f"{parts['partner']} · {parts['due']}")
                if not expanded:
                    if st.button("Xem chi tiết & cách xử lý", key="erp_details_" + str(abs(hash(key))), width="stretch"):
                        st.session_state["_erp_selected"] = key
                        st.rerun()
                else:
                    st.write(f"**Vấn đề:** {parts['title']}")
                    st.write(f"**Đơn/kiện:** {parts['po']} · {parts['partner']}")
                    st.write(f"**Hạn/tình trạng:** {parts['due']}")
                    st.write(f"**Việc cần làm:** {parts['next']}.")
                    st.caption(f"Nơi xử lý: {parts['owner']}. Thông tin thiếu = chưa xác minh, không được tự đánh dấu hoàn thành.")
                    if st.button(f"➡️ Xử lý ngay tại {parts['owner']}", key="erp_action_" + str(abs(hash(key))), type="primary", width="stretch"):
                        _navigate(st, parts["owner"], r)
                    if parts["po"] != "Chưa xác định số PO / mã kiện" and "Kho hàng" in pages:
                        if st.button("🔗 Xem hồ sơ PO và mọi liên kết", key="erp_hub_" + str(abs(hash(key))), width="stretch"):
                            st.session_state["_pending_hub_search_po"] = parts["po"]
                            _navigate(st, "Kho hàng", r)
                    if st.button("Thu gọn", key="erp_close_" + str(abs(hash(key)))):
                        st.session_state.pop("_erp_selected", None)
                        st.rerun()
        if total_pages > 1:
            c1, c2 = st.columns(2)
            if c1.button("← Trang trước", disabled=current_page <= 1, key="erp_prev", width="stretch"):
                st.session_state["_erp_page"] = current_page-1; st.session_state.pop("_erp_selected",None); st.rerun()
            if c2.button("Trang sau →", disabled=current_page >= total_pages, key="erp_next", width="stretch"):
                st.session_state["_erp_page"] = current_page+1; st.session_state.pop("_erp_selected",None); st.rerun()

        with st.expander("＋ Tạo việc mới / mở chức năng khác", expanded=False):
            for page, label in QUICK_ACTIONS:
                if page in pages and st.button(label, key=f"erp_quick_{page}", width="stretch"):
                    _navigate(st, page)
        if "Quản lý PO" in pages:
            conflicts = cross_customer_conflicts(customer_po_rows)
            with st.expander(f"Kiểm tra số PO trùng khách ({len(conflicts)})", expanded=bool(conflicts)):
                for item in conflicts:
                    st.warning(f"PO {item['Số PO']} có nhiều khách: {item['Khách hàng khác nhau']}")
                if conflicts and st.button("Mở quản lý PO", key="erp_duplicates_go"):
                    _navigate(st, "Quản lý PO")
                if not conflicts and not data_errors:
                    st.caption("Không thấy PO trùng khác khách trong dữ liệu đã đọc.")
        with st.expander("Hướng dẫn người mới · 13 bước từ báo giá đến đóng PO", expanded=False):
            for code, label, page, instruction in WORKFLOW_STEPS:
                if page not in pages: continue
                st.markdown(f"**{code}. {label}** · {instruction}")
                if st.button("Mở " + label, key=f"erp_step_{code}"):
                    _navigate(st, page)
