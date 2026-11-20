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
    render_quote_approvals()
    qn = subtabs("Hàng đợi", list(WORK_QUEUES), "today_queue", index=list(WORK_QUEUES).index(default_queue()))
    _fix = PF.fix_list(po_flow_data())
    if _fix:
        with st.expander(f"🟡 Bước cần làm bù · {len(_fix)}", expanded=False):
            for j, (pid, n, why) in enumerate(_fix):
                _c, _p = pid.split("|", 1)
                if st.button(f"{_p} · {_c} — {n}" + (f" ({why})" if why else ""), key=f"mw_fix_{j}"): po_open(_p); st.rerun()
    items = my_work_items(WORK_QUEUES[qn])
    if not items: st.success("✅ Không có việc cần xử lý. Gõ ô tìm phía trên để mở bất kỳ PO nào."); return
    for lv in ("bad", "warn", "info"):
        rows = [r for r in items if r["lv"] == lv]
        if not rows: continue
        with st.expander(f"{_URG[lv]} · {len(rows)}", expanded=lv != "info"):
            ev = st.dataframe(po_stage_style(pd.DataFrame([{k: r[k] for k in ("PO", "Đối tác", "Việc", "Làm")} for r in rows])), hide_index=True, width="stretch",
                              on_select="rerun", selection_mode=ROW_PICK, key=f"mw_{lv}", height=min(36 * len(rows) + 40, 420))
            sel = [] if (_selr := sel_row(ev)) is None else [_selr]
            if sel and st.session_state.get(f"_mw_{lv}_last") != sel[0]:
                st.session_state[f"_mw_{lv}_last"] = sel[0]; r = rows[sel[0]]
                open_work_item(r)
                st.rerun()
            elif not sel: st.session_state.pop(f"_mw_{lv}_last", None)
    st.caption("Bấm 1 dòng: việc giao / đặt NCC / thu tiền mở ngay form cập nhật; việc khác mở hồ sơ PO.")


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
    if not (cfg["enabled"] and can("approve_quote")): return
    pend = QA.pending_quotes(read_table_cached("crm_quotations_log"), cfg, qa_approvals())
    if not pend: return
    with st.expander(f"🟡 Báo giá chờ duyệt (lãi < {cfg['min_pct']:g}%) · {len(pend)}", expanded=False):
        for i, q in enumerate(pend[:30]):
            c1, c2, c3 = st.columns([5, 1, 2], vertical_alignment="center")
            c1.markdown(f"**{q['quote_no']}** · {q['customer']} · {q['date']} · {q['created_by']} · "
                        f"tổng {q['total']:,.0f} đ · lãi **{q['pct']:.2f}%**")
            if c2.button("✅ Duyệt", key=f"qa_ok_{i}_{q['quote_no']}"):
                qa_decide(q["customer"], q["quote_no"], q["rows"], True); st.toast(f"Đã duyệt {q['quote_no']}"); st.rerun()
            with c3.popover("❌ Từ chối"):
                why = st.text_input("Lý do (bắt buộc)", key=f"qa_why_{i}_{q['quote_no']}")
                if st.button("Xác nhận từ chối", key=f"qa_no_{i}_{q['quote_no']}", disabled=not why.strip()):
                    qa_decide(q["customer"], q["quote_no"], q["rows"], False, why); st.toast(f"Đã từ chối {q['quote_no']}"); st.rerun()
        if len(pend) > 30: st.caption(f"… còn {len(pend) - 30} báo giá cũ hơn.")
