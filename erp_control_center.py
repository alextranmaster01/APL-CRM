"""APL ERP: a task-first landing screen without adding new database structures.

All data is read-only; operational edits remain inside their existing authorized modules.
The legacy navy/electric-blue/glass design remains controlled by streamlit_app.py.
"""
from __future__ import annotations

from erp_workflow import action_queue, cross_customer_conflicts, WORKFLOW_STEPS

# Short task labels, no need to understand ERP terminology to find the next click.
QUICK_ACTIONS = (
    ("Báo giá", "📝 Tạo / sửa báo giá", "Gửi giá cho khách"),
    ("Quản lý PO", "📋 Nhận PO khách", "Tạo PO NCC và xác nhận"),
    ("Tracking", "🚚 Theo dõi & giao hàng", "Đặt NCC, hàng về, chốt giao"),
    ("Hóa đơn & Chứng từ", "🧾 Hóa đơn & thanh toán", "Chứng từ, công nợ, trả NCC"),
    ("Kho hàng", "📦 Tra kho", "Tồn kho và mã hàng"),
)
GROUPS = (
    ("Tất cả", None),
    ("Đặt hàng NCC", {"not_ordered", "order_soon", "late_ncc", "supplier_plan_review"}),
    ("Giao hàng", {"overdue", "due_soon", "ready", "follow_overdue", "follow_today", "follow_soon", "delivery_due_unknown"}),
    ("Chứng từ & Tiền", {"need_invoice", "pay_overdue", "pay_soon", "doc_review", "customer_due_unknown", "customer_paid_unverified", "supplier_pay_overdue", "supplier_pay_soon", "supplier_due_unknown", "supplier_paid_unverified"}),
    ("Nhập khẩu", {"customs_review"}),
)


def _navigate(st, page, entry=None):
    """Jump to the owning workflow; offer a one-shot PO focus instead of duplicate update form."""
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
    # main_nav widget has already been created. Header consumes this on next run.
    st.session_state["_pending_nav"] = page
    st.rerun()


def render_control_center(st, user, pages, alerts, customer_po_rows, data_errors=()):
    pages = tuple(pages)
    with st.container(key="erp_center"):
        st.markdown("### Hôm nay cần làm gì?")
        st.caption("Chọn việc khẩn cấp bên dưới. App đưa đến nghiệp vụ chính; không cần biết tên bảng dữ liệu.")
        if data_errors:
            st.error("⚠️ Không đọc đủ dữ liệu từ Supabase: " + ", ".join(sorted(set(data_errors)))
                     + ". Danh sách bên dưới có thể chưa đầy đủ. Không nhập lại dữ liệu khi chưa kiểm tra kết nối.")

        actions = action_queue(alerts, pages)
        critical = sum(r["Mức"] == "Nghiêm trọng" for r in actions)
        important = sum(r["Mức"] == "Cao" for r in actions)
        c1, c2, c3 = st.columns(3, gap="small")
        c1.metric("🔴 Cần xử lý ngay", critical)
        c2.metric("🟠 Cần ưu tiên", important)
        c3.metric("📋 Tổng việc đang mở", len(actions))

        st.markdown("#### Việc ưu tiên")
        if "Tracking" not in pages:
            st.info("Vai trò hiện tại không có quyền xem danh sách Tracking.")
        elif not actions:
            if not data_errors:
                st.success("Không có cảnh báo trong những nhóm đang theo dõi. Có thể tạo báo giá hoặc kiểm tra PO mới.")
        else:
            categories = [name for name, _ in GROUPS]
            chosen_group = st.segmented_control("Nhóm công việc", categories, default="Tất cả",
                                                key="erp_work_type", label_visibility="collapsed")
            search = st.text_input("Tìm nhanh", placeholder="🔎 Số PO, khách, NCC hoặc nội dung công việc",
                                   key="erp_find_task")
            subset = next((keys for name, keys in GROUPS if name == chosen_group), None)
            visible = [r for r in actions if (subset is None or r["_group"] in subset) and
                       (not search.strip() or search.casefold() in
                        " ".join(str(r.get(k) or "") for k in ("PO", "Đối tác", "Công việc")).casefold())]
            st.caption(f"Hiển thị {min(len(visible), 5)} công việc đầu tiên trong {len(visible)} kết quả. Việc nghiêm trọng luôn lên trước.")
            if not visible:
                st.info("Không có việc nào khớp bộ lọc này.")
            for idx, r in enumerate(visible[:5]):
                with st.container(border=True):
                    tone = "🔴" if r["Mức"] == "Nghiêm trọng" else "🟠" if r["Mức"] == "Cao" else "🔵"
                    st.markdown(f"**{tone} {r['Công việc']}** · **PO / kiện {r['PO'] or 'chưa có mã'}**")
                    st.caption(" · ".join(s for s in (r["Đối tác"], r["Hạn / tình trạng"]) if s))
                    st.write(f"**Cần làm:** {r['Hành động tiếp']}.")
                    if st.button(f"Mở {r['Trang xử lý']} →", type="primary", key=f"erp_fix_{idx}", width="stretch"):
                        _navigate(st, r["Trang xử lý"], r)
            if len(visible) > 5:
                with st.expander(f"Xem {len(visible)-5} công việc khác", expanded=False):
                    options = list(range(5, len(visible)))
                    picked = st.selectbox("Chọn PO / việc cần xử lý", options,
                           format_func=lambda i: f"{visible[i]['PO']} · {visible[i]['Công việc']} · {visible[i]['Đối tác']}",
                           key="erp_more_pick")
                    if st.button("Mở công việc đã chọn", type="primary", key="erp_more_open"):
                        r = visible[picked]
                        _navigate(st, r["Trang xử lý"], r)

        st.markdown("#### Thao tác thường dùng")
        available = [(p, title, desc) for p, title, desc in QUICK_ACTIONS if p in pages]
        if available:
            # No wide data grid: simple touch-friendly actions on mobile.
            for offset in range(0, len(available), 3):
                cols = st.columns(min(3, len(available)-offset), gap="small")
                for col, (page, title, desc) in zip(cols, available[offset:offset+3]):
                    with col:
                        if st.button(title, key=f"erp_quick_{page}", width="stretch"):
                            _navigate(st, page)
                        st.caption(desc)

        if "Quản lý PO" in pages:
            conflicts = cross_customer_conflicts(customer_po_rows)
            with st.expander(f"Kiểm tra trùng số PO giữa khách hàng ({len(conflicts)})", expanded=bool(conflicts)):
                if conflicts:
                    st.warning("Trùng số PO ở **hai khách khác nhau**. Kiểm tra trước khi xác nhận hoặc xuất hóa đơn.")
                    for item in conflicts[:20]:
                        st.write(f"**{item['Số PO']}** · {item['Khách hàng khác nhau']}")
                    if len(conflicts) > 20:
                        st.caption(f"Còn {len(conflicts)-20} số PO khác; mở Quản lý PO để tra cứu.")
                    if st.button("Tra cứu PO bị trùng", key="erp_duplicates_go"):
                        _navigate(st, "Quản lý PO")
                elif data_errors:
                    st.warning("Chưa thể xác minh PO trùng do dữ liệu đọc chưa đầy đủ.")
                else:
                    st.caption("Không phát hiện số PO trùng giữa nhiều khách trong dữ liệu đã đọc.")

        with st.expander("Checklist 5 phút · Trước khi xác nhận hoàn thành", expanded=False):
            st.markdown("**1. Có PO khách:** đúng khách, đúng mã PO, đúng số lượng và lưu file PO gốc.")
            st.markdown("**2. Đặt NCC:** có PO NCC, xác nhận nhà cung cấp đã nhận đơn, ghi ETA và lịch trả NCC.")
            st.markdown("**3. Nhập khẩu (nếu có):** invoice thương mại, packing list, bill/AWB, đơn vị khai báo, tờ khai ECUS và tình trạng thông quan. Khi chưa đủ, giữ trạng thái 'chưa xác minh'.")
            st.markdown("**4. Giao khách:** kiểm số lượng/QC, lịch giao và biên bản giao có bằng chứng; sau đó kiểm hóa đơn.")
            st.markdown("**5. Tiền & đóng PO:** đối chiếu tiền khách trả, các đợt trả NCC, ngày trả, UNC/sao kê và chứng từ còn thiếu.")
            st.caption("Danh sách này là hướng dẫn thao tác, không thay đổi điều kiện chốt PO hay công thức tài chính hiện có.")

        with st.expander("Hướng dẫn người mới · Mở đúng chỗ để làm", expanded=False):
            st.caption("Chỉ làm một bước đang có việc; đừng cố hoàn tất cả 13 bước trong một lần.")
            st.caption("Hướng dẫn nhanh. Không phải 13 màn hình bắt buộc: một nghiệp vụ có thể thực hiện nhiều bước liền nhau.")
            for code, label, page, instruction in WORKFLOW_STEPS:
                if page not in pages:
                    continue
                left, right = st.columns([4, 1], vertical_alignment="center")
                left.markdown(f"**{code}. {label}**  ")
                left.caption(instruction)
                if right.button("Mở", key=f"erp_step_{code}", width="stretch"):
                    _navigate(st, page)
