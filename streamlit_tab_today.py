from crm_tab_fragment import crm_tab_fragment, rerun_local

@crm_tab_fragment
def render_my_work(
    PF,
    ROW_PICK,
    WORK_QUEUES,
    _URG,
    default_queue,
    my_work_items,
    open_work_item,
    pd,
    po_flow_data,
    po_open,
    po_stage_style,
    render_quote_approvals,
    sel_row,
    st,
    subtabs,
    vn_now,
):
    st.markdown(f"## Việc của tôi <span style='font-size:14px;opacity:.6'>· {vn_now():%d/%m}</span>", unsafe_allow_html=True)
    approvals = render_quote_approvals()
    if approvals is True:
        return
    _render_queue(PF, ROW_PICK, WORK_QUEUES, _URG, default_queue, my_work_items, open_work_item,
                  pd, po_flow_data, po_open, po_stage_style, sel_row, st, subtabs, approvals or [])


def _task_identity(row):
    return (row["PO"], row["Đối tác"], row["Làm"], row["Việc"], repr(row.get("_t")))


def _render_queue(PF, ROW_PICK, WORK_QUEUES, _URG, default_queue, my_work_items, open_work_item,
                  pd, po_flow_data, po_open, po_stage_style, sel_row, st, subtabs, approvals):
    queues = list(WORK_QUEUES)
    last_queue = st.session_state.get("_today_queue_selection")
    if last_queue not in WORK_QUEUES:
        last_queue = default_queue()
    labels = {"all": "Tất cả", "bad": "Gấp / quá hạn", "warn": "Hôm nay", "info": "Sắp tới"}
    # Master-detail: an opened task replaces the whole list screen.
    selected = st.session_state.get("_today_peek")
    if selected:
        work = next((row for row in my_work_items(WORK_QUEUES[last_queue]) if _task_identity(row) == selected), None)
        review = next((q for q in approvals[:30] if ("approval", q["customer"], q["quote_no"]) == selected), None)
        if work or review:
            _render_task_detail(st, open_work_item, labels, work, review)
            return
        st.session_state.pop("_today_peek", None)
    filters, actions = st.columns([3, 2], gap="small", vertical_alignment="center")
    with actions.container(horizontal=True, horizontal_alignment="right", gap="small"):
        department = st.popover("Bộ phận · " + last_queue)
        tools = st.popover("Thao tác khác")
    with department:
        qn = subtabs("Hàng đợi", queues, "today_queue", index=queues.index(last_queue))
    st.session_state["_today_queue_selection"] = qn
    items = my_work_items(WORK_QUEUES[qn])
    grouped = {lv: [row for row in items if row["lv"] == lv] for lv in ("bad", "warn", "info")}
    counts = {"all": len(items) + len(approvals), **{lv: len(rows) for lv, rows in grouped.items()}}
    current_filter = st.session_state.get("_today_filter", "all")
    filters.radio("Lọc công việc", tuple(labels), index=tuple(labels).index(current_filter),
             format_func=lambda key: f"{labels[key]} · {counts[key]}", horizontal=True,
             key="today_filter", label_visibility="collapsed",
             on_change=lambda: st.session_state.update(_today_filter=st.session_state["today_filter"]))
    current_filter = st.session_state.get("_today_filter", "all")

    with tools:
        for j, (pid, n, why) in enumerate(PF.fix_list(po_flow_data())):
            _c, _p = pid.split("|", 1)
            if st.button(f"{_p} · {_c} — {n}" + (f" ({why})" if why else ""), key=f"mw_fix_{j}"):
                po_open(_p)
                st.rerun()
        for lv, rows in grouped.items():
            if not rows:
                continue
            st.caption(_URG[lv])
            ev = st.dataframe(po_stage_style(pd.DataFrame([{k: r[k] for k in ("PO", "Đối tác", "Việc", "Làm")} for r in rows])),
                              hide_index=True, width="stretch", on_select="rerun", selection_mode=ROW_PICK,
                              key=f"mw_{lv}", height=min(36 * len(rows) + 40, 420))
            selected = sel_row(ev)
            if selected is None:
                st.session_state.pop(f"_mw_{lv}_last", None)
            elif 0 <= selected < len(rows) and st.session_state.get(f"_mw_{lv}_last") != selected:
                st.session_state[f"_mw_{lv}_last"] = selected
                st.session_state["_today_peek"] = _task_identity(rows[selected])
                rerun_local(st)

    entries = [(lv, i, row) for lv, rows in grouped.items() if current_filter in ("all", lv)
               for i, row in enumerate(rows)]
    quote_rows = approvals[:30] if current_filter == "all" else []
    if not entries and not quote_rows:
        st.caption("Không có việc khớp bộ lọc.")
        return

    with st.container():
        cols = st.columns([2.1, 1.3, 1])
        for col, label in zip(cols, ("Việc cần làm", "Hồ sơ / Đối tác", "Mức ưu tiên")):
            col.caption(label)
        for lv, i, row in entries:
            name, record, priority = st.columns([2.1, 1.3, 1], vertical_alignment="center")
            name.button(row["Việc"], key=f"mw_action_{lv}_{i}", width="stretch",
                        on_click=st.session_state.update, kwargs={"_today_peek": _task_identity(row)})
            record.text(f"{row['PO']} · {row['Đối tác']}")
            priority.caption(labels[lv])
        for i, q in enumerate(quote_rows):
            name, record, priority = st.columns([2.1, 1.3, 1], vertical_alignment="center")
            name.button("Báo giá chờ duyệt", key=f"today_quote_review_{i}", width="stretch",
                        on_click=st.session_state.update, kwargs={"_today_peek": ("approval", q["customer"], q["quote_no"])})
            record.text(f"{q['quote_no']} · {q['customer']}")
            priority.caption("Chờ duyệt")
        if len(approvals) > len(quote_rows) and current_filter == "all":
            st.caption(f"… còn {len(approvals) - len(quote_rows)} báo giá cũ hơn.")



def _render_task_detail(st, open_work_item, labels, work, review):
    st.button("← Quay lại danh sách", key="today_close_peek", on_click=st.session_state.pop, args=("_today_peek", None))
    with st.container(border=True):
        if work:
            st.subheader(work["Việc"])
            st.text(f"{work['PO']} · {work['Đối tác']}")
            st.caption(labels[work["lv"]])
            action = "Xem báo giá" if work["Làm"] == "Gọi hỏi lại" else work["Làm"]
            if st.button(f"{action} →", key="today_open_work", type="primary"):
                st.session_state.pop("_today_peek", None)
                open_work_item(work)
                st.rerun()
        else:
            st.subheader("Báo giá chờ duyệt")
            st.markdown(_quote_summary(review))
            st.button("Mở duyệt báo giá →", key="today_open_review", type="primary",
                      on_click=st.session_state.update,
                      kwargs={"_today_quote_review": (review["customer"], review["quote_no"])})


def render_quote_approvals(
    QA,
    can,
    qa_approvals,
    qa_cfg,
    qa_decide,
    read_table_cached,
    st,
):
    """Việc hôm nay của Giám đốc: báo giá Chờ duyệt -> Duyệt / Từ chối (bắt buộc lý do)."""
    cfg = qa_cfg()
    view_key = "_today_quote_review"
    if not (cfg["enabled"] and can("approve_quote")):
        st.session_state.pop(view_key, None)
        return
    pend = QA.pending_quotes(read_table_cached("crm_quotations_log"), cfg, qa_approvals())
    target = st.session_state.get(view_key)
    if target:
        for i, q in enumerate(pend):
            if (q["customer"], q["quote_no"]) == target:
                st.button("← Quay lại danh sách", key="today_quote_review_back",
                          on_click=st.session_state.pop, args=(view_key, None))
                st.subheader("Duyệt báo giá")
                _render_quote_decision(st, qa_decide, i, q, view_key)
                return True
        st.session_state.pop(view_key, None)
    return pend


def _quote_summary(q):
    return (f"**{q['quote_no']}** · {q['customer']} · {q['date']} · {q['created_by']} · "
            f"tổng {q['total']:,.0f} đ · lãi **{q['pct']:.2f}%**")


def _render_quote_decision(st, qa_decide, i, q, view_key):
    st.markdown(_quote_summary(q))
    approve, decline = st.columns(2)
    if approve.button("✅ Duyệt", key=f"qa_ok_{i}_{q['quote_no']}"):
        qa_decide(q["customer"], q["quote_no"], q["rows"], True)
        st.session_state.pop(view_key, None)
        st.toast(f"Đã duyệt {q['quote_no']}")
        st.rerun()
    with decline.popover("❌ Từ chối"):
        why = st.text_input("Lý do (bắt buộc)", key=f"qa_why_{i}_{q['quote_no']}")
        if st.button("Xác nhận từ chối", key=f"qa_no_{i}_{q['quote_no']}", disabled=not why.strip()):
            qa_decide(q["customer"], q["quote_no"], q["rows"], False, why)
            st.session_state.pop(view_key, None)
            st.toast(f"Đã từ chối {q['quote_no']}")
            st.rerun()
