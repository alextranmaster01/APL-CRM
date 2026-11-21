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
    work_list = st.container()
    if render_quote_approvals():
        return
    with work_list:
        _render_queue(PF, ROW_PICK, WORK_QUEUES, _URG, default_queue, my_work_items, open_work_item,
                      pd, po_flow_data, po_open, po_stage_style, sel_row, st, subtabs)


def _render_queue(PF, ROW_PICK, WORK_QUEUES, _URG, default_queue, my_work_items, open_work_item,
                  pd, po_flow_data, po_open, po_stage_style, sel_row, st, subtabs):
    queues = list(WORK_QUEUES)
    last_queue = st.session_state.get("_today_queue_selection")
    if last_queue not in WORK_QUEUES:
        last_queue = default_queue()
    qn = subtabs("Hàng đợi", queues, "today_queue", index=queues.index(last_queue))
    st.session_state["_today_queue_selection"] = qn
    _fix = PF.fix_list(po_flow_data())
    if _fix:
        with st.expander(f"🟡 Bước cần làm bù · {len(_fix)}", expanded=False):
            for j, (pid, n, why) in enumerate(_fix):
                _c, _p = pid.split("|", 1)
                if st.button(f"{_p} · {_c} — {n}" + (f" ({why})" if why else ""), key=f"mw_fix_{j}"): po_open(_p); st.rerun()
    items = my_work_items(WORK_QUEUES[qn])
    if not items:
        st.success("✅ Không có việc cần xử lý trong hàng đợi này.")
        return
    for lv in ("bad", "warn", "info"):
        rows = [r for r in items if r["lv"] == lv]
        if not rows: continue
        with st.expander(f"{_URG[lv]} · {len(rows)}", expanded=lv != "info"):
            with st.popover("Thao tác khác"):
                st.caption("Chọn một dòng trong bảng để mở việc.")
                ev = st.dataframe(po_stage_style(pd.DataFrame([{k: r[k] for k in ("PO", "Đối tác", "Việc", "Làm")} for r in rows])), hide_index=True, width="stretch",
                                  on_select="rerun", selection_mode=ROW_PICK, key=f"mw_{lv}", height=min(36 * len(rows) + 40, 420))
                selected = sel_row(ev)
                if selected is None:
                    st.session_state.pop(f"_mw_{lv}_last", None)
                elif 0 <= selected < len(rows) and st.session_state.get(f"_mw_{lv}_last") != selected:
                    st.session_state[f"_mw_{lv}_last"] = selected
                    open_work_item(rows[selected])
                    st.rerun()
            with st.container(height=420 if len(rows) > 6 else "content", border=False):
                for index, row in enumerate(rows):
                    info, action = st.columns([4, 1.5], vertical_alignment="center")
                    info.write(f"**{row['PO']}** · {row['Đối tác']}")
                    info.caption(row["Việc"])
                    label = "Xem báo giá" if row["Làm"] == "Gọi hỏi lại" else row["Làm"]
                    if action.button(f"{label} →", key=f"mw_action_{lv}_{index}", width="stretch"):
                        open_work_item(row)
                        st.rerun()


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
    if not pend:
        return
    with st.expander(f"🟡 Báo giá chờ duyệt (lãi < {cfg['min_pct']:g}%) · {len(pend)}", expanded=False):
        for i, q in enumerate(pend[:30]):
            info, action = st.columns([4, 1.5], vertical_alignment="center")
            info.markdown(_quote_summary(q))
            action.button("Xem báo giá →", key=f"today_quote_review_{i}", width="stretch",
                          on_click=st.session_state.update,
                          kwargs={view_key: (q["customer"], q["quote_no"])})
        if len(pend) > 30: st.caption(f"… còn {len(pend) - 30} báo giá cũ hơn.")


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
