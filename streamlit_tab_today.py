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
    st.html(MW_CSS)
    st.markdown(f'<div class="mw-title">Việc của tôi <span>{vn_now():%d/%m}</span></div>', unsafe_allow_html=True)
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
    filters, actions = st.columns([4, 1.4], gap="small", vertical_alignment="bottom")
    with actions.container(horizontal=True, horizontal_alignment="right", gap="small"):
        department = st.popover("Bộ phận · " + last_queue, type="tertiary")
        tools = st.popover("⋯", type="tertiary")
    with department:
        qn = subtabs("Hàng đợi", queues, "today_queue", index=queues.index(last_queue))
    st.session_state["_today_queue_selection"] = qn
    items = my_work_items(WORK_QUEUES[qn])
    grouped = {lv: [row for row in items if row["lv"] == lv] for lv in ("bad", "warn", "info")}
    counts = {"all": len(items) + len(approvals), **{lv: len(rows) for lv, rows in grouped.items()}}
    current_filter = st.session_state.get("_today_filter", "all")
    with filters.container(key="mw_filter_tiles"):
        st.radio("Lọc công việc", tuple(labels), index=tuple(labels).index(current_filter),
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
        st.markdown('<div class="mw-empty">Không có việc khớp bộ lọc.</div>', unsafe_allow_html=True)
        return

    # Group by task type ("Giao khách quá hạn", "Trả NCC"...), most urgent groups first.
    groups = {}
    for lv, i, row in entries:
        groups.setdefault(_task_type(row["Việc"]), []).append((lv, i, row))
    rank = {"bad": 0, "warn": 1, "info": 2}
    ordered = sorted(groups.items(), key=lambda item: (min(rank[lv] for lv, _, _ in item[1]), -len(item[1])))
    cards = [(name, rows) for name, rows in ordered]
    if quote_rows:
        cards.insert(0, ("Báo giá chờ duyệt", None))
    # Notion-style list: one column, plain group headers, aligned rows, no boxes.
    for name, rows in cards:
        with st.container(key=f"mw_group_{_slug(name)}", width=1100):
            if rows is None:
                _render_quote_group(st, quote_rows, approvals)
            else:
                _render_task_group(st, labels, name, rows)


def _task_type(text):
    import re
    head = str(text).split(" · ", 1)[0]
    return re.sub(r"\s*\(.*?\)", "", head).strip() or "Việc khác"


def _slug(name):
    import re, unicodedata
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", plain.lower()).strip("_") or "x"


GROUP_SIZE = 3
TONE = {"bad": "bad", "warn": "warn", "info": "info"}


COLS = [1.6, 1.9, 1.5, 0.5]


def _group_head(st, name, count, tone):
    st.markdown(f'<div class="mw-group-h"><i class="mw-dot {tone}"></i><b>{_esc(name)}</b><span>{count}</span></div>',
                unsafe_allow_html=True)


def _row(st, key, cells, tone, peek):
    po, partner, status, action = st.columns(COLS, vertical_alignment="center", gap="small")
    po.markdown(f'<div class="mw-cell mw-po">{_esc(cells[0])}</div>', unsafe_allow_html=True)
    partner.markdown(f'<div class="mw-cell mw-partner">{_esc(cells[1])}</div>', unsafe_allow_html=True)
    status.markdown(f'<div class="mw-cell mw-detail {tone}">{_esc(cells[2])}</div>', unsafe_allow_html=True)
    action.button("Mở", key=key, type="tertiary", on_click=st.session_state.update, kwargs={"_today_peek": peek})


def _render_task_group(st, labels, name, rows):
    _group_head(st, name, len(rows), TONE[rows[0][0]])
    more_key = f"_mw_more_{_slug(name)}"
    shown = rows if st.session_state.get(more_key) else rows[:GROUP_SIZE]
    for lv, i, row in shown:
        detail = (str(row["Việc"]).split(" · ", 1)[1] if " · " in str(row["Việc"]) else "").lstrip("🔴🟠🟡🟢🔵⚪ ")
        _row(st, f"mw_action_{lv}_{i}", (row["PO"], row["Đối tác"], detail), TONE[lv], _task_identity(row))
    if len(rows) > GROUP_SIZE:
        expanded = bool(st.session_state.get(more_key))
        st.button("Thu gọn" if expanded else f"Hiện thêm {len(rows) - GROUP_SIZE} việc", key=f"mw_more_{_slug(name)}",
                  type="tertiary", on_click=st.session_state.update, kwargs={more_key: not expanded})


def _render_quote_group(st, quote_rows, approvals):
    _group_head(st, "Báo giá chờ duyệt", len(approvals), "warn")
    for i, q in enumerate(quote_rows[:GROUP_SIZE] if not st.session_state.get("_mw_more_quotes") else quote_rows):
        _row(st, f"today_quote_review_{i}", (q["quote_no"], q["customer"], f'lãi {q["pct"]:.2f}%'), "",
             ("approval", q["customer"], q["quote_no"]))
    if len(quote_rows) > GROUP_SIZE:
        expanded = bool(st.session_state.get("_mw_more_quotes"))
        st.button("Thu gọn" if expanded else f"Hiện thêm {len(quote_rows) - GROUP_SIZE} báo giá", key="mw_more_quotes",
                  type="tertiary", on_click=st.session_state.update, kwargs={"_mw_more_quotes": not expanded})
    if len(approvals) > len(quote_rows):
        st.caption(f"… còn {len(approvals) - len(quote_rows)} báo giá cũ hơn.")


def _esc(value):
    import html
    return html.escape(str(value), quote=True)


MW_CSS = """
<style id="apl-my-work-v3">
/* Notion-style: one column, text tabs, hairlines instead of boxes, actions on hover. */
[class*="st-key-mw_group_"] [data-testid=stElementContainer], [class*="st-key-mw_group_"] .stMarkdown p, [class*="st-key-mw_group_"] [data-testid=stMarkdownContainer]{margin:0 !important;}
[class*="st-key-mw_group_"] [data-testid=stColumn] [data-testid=stVerticalBlock]{min-height:0 !important;}
.mw-title{font-size:30px;font-weight:700;color:#F6FAFF;line-height:1.2;}
.mw-title span{font-size:15px;font-weight:400;color:#8EA3B8;margin-left:8px;}
.st-key-mw_filter_tiles{border-bottom:1px solid rgba(187,231,255,.14);}
.st-key-mw_filter_tiles [role=radiogroup]{gap:22px !important;flex-wrap:wrap;}
.st-key-mw_filter_tiles [role=radiogroup] label{padding:6px 0 8px !important;margin:0 0 -1px !important;border-bottom:2px solid transparent;background:none !important;}
.st-key-mw_filter_tiles [role=radiogroup] label > div:first-child{display:none !important;}
.st-key-mw_filter_tiles [role=radiogroup] label p{font-size:14px !important;color:#8EA3B8 !important;white-space:nowrap;}
.st-key-mw_filter_tiles [role=radiogroup] label:hover p{color:#C3D2E2 !important;}
.st-key-mw_filter_tiles [role=radiogroup] label:has(input:checked){border-bottom-color:#F6FAFF;}
.st-key-mw_filter_tiles [role=radiogroup] label:has(input:checked) p{color:#F6FAFF !important;font-weight:600;}
.mw-group-h{display:flex;align-items:center;gap:8px;margin:14px 0 2px;font-size:14px;color:#EAF2FB;}
.mw-group-h span{color:#8EA3B8;font-size:13px;}
.mw-dot{width:7px;height:7px;border-radius:50%;flex:0 0 7px;background:#8EA3B8;}
.mw-dot.bad{background:#F45D67}.mw-dot.warn{background:#F4C46A}.mw-dot.info{background:#2F9BFF}
.mw-cell{font-size:13.5px;color:#EAF2FB;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.mw-po{font-weight:500;}
.mw-partner{color:#B5C4D4;}
.mw-detail{font-size:13px;color:#B5C4D4;}
.mw-detail.bad{color:#F7838B}.mw-detail.warn{color:#F4C46A}
[class*="st-key-mw_group_"] [data-testid=stVerticalBlock]{gap:0 !important;}
[class*="st-key-mw_group_"] [data-testid=stHorizontalBlock]{align-items:center !important;padding:1px 6px;min-height:34px;border-bottom:1px solid rgba(187,231,255,.08);border-radius:4px;}
[class*="st-key-mw_group_"] [data-testid=stHorizontalBlock]:hover{background:rgba(187,231,255,.06);}
[class*="st-key-mw_group_"] [data-testid=stHorizontalBlock] [data-testid=stColumn]:last-child{display:flex;justify-content:flex-end;}
[class*="st-key-mw_group_"] button[kind=tertiary]{min-height:24px !important;padding:0 6px !important;margin:0 !important;}
[class*="st-key-mw_group_"] button[kind=tertiary] p{font-size:13px !important;color:#8EA3B8 !important;}
@media (hover:hover){[class*="st-key-mw_group_"] [data-testid=stHorizontalBlock] [data-testid=stColumn]:last-child button{opacity:0;}
 [class*="st-key-mw_group_"] [data-testid=stHorizontalBlock]:hover [data-testid=stColumn]:last-child button{opacity:1;}}
[class*="st-key-mw_more_"] p, .st-key-mw_more_quotes p{color:#8EA3B8 !important;font-size:13px !important;}
.mw-empty{color:#C3D2E2;padding:12px 0;}
</style>
"""


def _render_task_detail(st, open_work_item, labels, work, review):
    st.button("← Quay lại danh sách", key="today_close_peek", on_click=st.session_state.pop, args=("_today_peek", None))
    # Single-task: while one task is open, hide the Việc của tôi / Issue tab strip too (CSS only, state kept).
    st.html("<style>html body .stApp:has(.st-key-mw_detail) [data-testid=stTabs] [role=tablist]{display:none !important;}"
            ".st-key-today_close_peek{margin-top:10px;}.st-key-mw_detail{padding-top:10px;gap:6px !important;}"
            ".st-key-mw_detail h3{font-size:24px !important;margin:0 !important;padding:0 !important;line-height:1.3 !important;}</style>")
    with st.container(key="mw_detail"):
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
