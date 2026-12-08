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
    approvals = render_quote_approvals()
    if approvals is True:
        return
    _render_queue(PF, ROW_PICK, WORK_QUEUES, _URG, default_queue, my_work_items, open_work_item,
                  pd, po_flow_data, po_open, po_stage_style, sel_row, st, subtabs, approvals or [], vn_now)


def _task_identity(row):
    return (row["PO"], row["Đối tác"], row["Làm"], row["Việc"], repr(row.get("_t")))


def _render_queue(PF, ROW_PICK, WORK_QUEUES, _URG, default_queue, my_work_items, open_work_item,
                  pd, po_flow_data, po_open, po_stage_style, sel_row, st, subtabs, approvals, vn_now):
    """05/12 T2 "Làm ngay" (anh Alex duyệt): lối vào (Làm ngay + 4 ô) -> bấm ô ra màn 3 cột Quá hạn / Hôm nay / Sắp tới.
    Mỗi thẻ 1 nút động từ = đúng thao tác cũ (open_work_item / duyệt báo giá). Logic lấy việc giữ nguyên."""
    import t2_ui as T2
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
    has_issue = bool(st.session_state.get("_t2_has_issue"))
    view = T2.hub(st, "today")
    if view == "issue" and not has_issue:
        view = "work"
    if view is None:
        items = my_work_items(WORK_QUEUES[last_queue])
        cards = _t2_cards(items, approvals[:30], labels)
        _t2_home(st, T2, cards, approvals, has_issue, open_work_item)
        return
    left, right = T2.bar(st, "today", "Việc của tôi", f"{vn_now():%d/%m}", back="today",
                         help="Trên cùng là việc nên làm ngay. Bên dưới 3 cột theo hạn; mỗi thẻ 1 nút = 1 việc. Bấm mã để đưa việc đó lên khung Làm ngay.")
    with left:
        if has_issue:
            _t2_switch(st, "work")
        department = st.popover("Bộ phận · " + last_queue)
        kind_box = st.container(width="content")
    with right:
        tools = st.popover("⋯")
    with department:
        qn = subtabs("Hàng đợi", queues, "today_queue", index=queues.index(last_queue))
    st.session_state["_today_queue_selection"] = qn
    items = my_work_items(WORK_QUEUES[qn])
    grouped = {lv: [row for row in items if row["lv"] == lv] for lv in ("bad", "warn", "info")}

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

    cards = _t2_cards(items, approvals[:30], labels)
    kinds = {}
    for c in cards:
        kinds[c["type"]] = kinds.get(c["type"], 0) + 1
    kind_opts = ["Tất cả", *kinds]
    if st.session_state.get("mw_focus_group") not in kind_opts:
        st.session_state["mw_focus_group"] = "Tất cả"
    with kind_box.popover("Loại · " + st.session_state["mw_focus_group"]):
        kind = st.radio("Loại việc", kind_opts, key="mw_focus_group", label_visibility="collapsed",
                        format_func=lambda k: f"{k} ({len(cards) if k == 'Tất cả' else kinds[k]})")
    shown = [c for c in cards if kind in ("Tất cả", c["type"])]
    _t2_hero(st, T2, shown, open_work_item)
    with st.container(key="t2_lanes"):
        cols = st.columns(3, gap="small")
        for col, lv in zip(cols, ("bad", "warn", "info")):
            lane = [c for c in shown if c["lv"] == lv]
            with col.container(key=f"t2_lane_{lv}"):
                st.markdown(f'<div class="t2lh"><i class="t2dot {lv}"></i><b>{("Quá hạn", "Hôm nay", "Sắp tới")[("bad", "warn", "info").index(lv)]}</b>'
                            f'<span>{len(lane)}</span></div>', unsafe_allow_html=True)
                lim = st.session_state.get(f"_t2_lim_{lv}", 6)
                if not lane:
                    st.markdown('<div class="t2empty">Không có việc.</div>', unsafe_allow_html=True)
                for c in lane[:lim]:
                    _t2_card(st, T2, c, open_work_item)
                if len(lane) > lim:
                    st.button(f"+ {len(lane) - lim} việc nữa", key=f"t2more_{lv}", width="stretch",
                              on_click=st.session_state.update, kwargs={f"_t2_lim_{lv}": lim + 20})


_T2_ICONS = (("báo giá", "📄"), ("qc", "🔍"), ("kiểm", "🔍"), ("hoá đơn", "🧾"), ("hóa đơn", "🧾"), ("trả", "💸"), ("thanh toán", "💸"),
             ("tiền", "💸"), ("cọc", "💸"), ("giao", "🚚"), ("ship", "🚚"), ("hàng", "📦"), ("đặt", "🛒"), ("po", "📑"))


def _t2_icon(text):
    t = str(text).lower()
    return next((ico for k, ico in _T2_ICONS if k in t), "•")


def _t2_cards(items, quote_rows, labels):
    """Gom việc + báo giá chờ duyệt thành thẻ; giữ đúng key nút cũ (mw_action_<lv>_<i>, today_quote_review_<i>)."""
    cards = []
    idx = {"bad": 0, "warn": 0, "info": 0}
    for row in items:
        lv = row["lv"]
        i = idx[lv]
        idx[lv] += 1
        detail = (str(row["Việc"]).split(" · ", 1)[1] if " · " in str(row["Việc"]) else "").lstrip("🔴🟠🟡🟢🔵⚪ ")
        name = _task_type(row["Việc"])
        verb = "Xem báo giá" if row["Làm"] == "Gọi hỏi lại" else row["Làm"]
        cards.append(dict(key=f"mw_action_{lv}_{i}", pick=f"t2pick_{lv}_{i}", lv=lv, code=row["PO"] or name, who=row["Đối tác"],
                          type=name, badge=detail or labels[lv], verb=verb, ident=_task_identity(row), row=row))
    for i, q in enumerate(quote_rows):
        cards.append(dict(key=f"today_quote_review_{i}", pick=f"t2pick_q_{i}", lv="warn", code=q["quote_no"], who=q["customer"],
                          type="Báo giá chờ duyệt", badge=f'lãi {q["pct"]:.2f}%', verb="Duyệt báo giá",
                          ident=("approval", q["customer"], q["quote_no"]), quote=q))
    order = {"bad": 0, "warn": 1, "info": 2}
    return sorted(cards, key=lambda c: order[c["lv"]])


def _t2_do(st, card, open_work_item):
    """Nút động từ = đúng thao tác cũ của màn chi tiết."""
    st.session_state.pop("_today_peek", None)
    if card.get("quote"):
        q = card["quote"]
        st.session_state["_today_quote_review"] = (q["customer"], q["quote_no"])
        st.rerun()
    open_work_item(card["row"])
    st.rerun()


def _t2_hero_card(st, cards):
    skip = st.session_state.get("_t2_skip") or []
    focus = st.session_state.get("_t2_focus")
    c = next((c for c in cards if c["ident"] == focus), None)
    return c or next((c for c in cards if c["ident"] not in skip), None) or (cards[0] if cards else None)


def _t2_hero(st, T2, cards, open_work_item, compact=False):
    c = _t2_hero_card(st, cards)
    if not c:
        return
    with st.container(key="t2_hero", horizontal=True, vertical_alignment="center"):
        st.markdown(f'<div class="t2tag">⚡ LÀM NGAY</div><div class="t2ht"><code>{T2.esc(c["code"])}</code><span>{T2.esc(c["who"])}</span>'
                    f'<span class="t2pill {c["lv"]}">{T2.esc(c["badge"])}</span></div><div class="t2hw">{_t2_icon(c["type"])} {T2.esc(c["type"])}</div>',
                    unsafe_allow_html=True)
        if not compact:
            def _later(ident=c["ident"]):
                st.session_state["_t2_skip"] = (st.session_state.get("_t2_skip") or []) + [ident]
                st.session_state.pop("_t2_focus", None)
            st.button("Để sau", key="t2_hero_skip", on_click=_later, help="Đưa việc này xuống, hiện việc kế tiếp")
        if st.button(f"{c['verb']} →", key="t2_hero_go", type="primary"):
            _t2_do(st, c, open_work_item)


def _t2_card(st, T2, c, open_work_item):
    with st.container(key=f"t2card_{c['lv']}_{c['pick']}"):
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.markdown(f'<span style="font-size:13px">{_t2_icon(c["type"])}</span>', unsafe_allow_html=True, width="content")
            st.button(str(c["code"]), key=c["pick"], type="tertiary", help="Đưa lên khung Làm ngay",
                      on_click=st.session_state.update, kwargs={"_t2_focus": c["ident"]})
            st.markdown(f'<div class="t2w">{T2.esc(c["who"])}</div>', unsafe_allow_html=True)
            st.markdown(f'<span class="t2pill {c["lv"]}">{T2.esc(c["badge"])}</span>', unsafe_allow_html=True, width="content")
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.markdown(f'<div class="t2what">{T2.esc(c["type"])}</div>', unsafe_allow_html=True)
            if st.button(c["verb"], key=c["key"]):
                _t2_do(st, c, open_work_item)


def _t2_switch(st, current):
    """Chuyển Việc của tôi / Issue (thay hàng st.tabs cũ)."""
    import t2_ui as T2
    st.session_state["t2_view_seg"] = current
    def _chg():
        v = st.session_state.get("t2_view_seg")
        if v:
            T2.go(st, "today", v)
    n = st.session_state.get("_t2_issue_open")
    st.segmented_control("Màn", ["work", "issue"], key="t2_view_seg", on_change=_chg, label_visibility="collapsed",
                         format_func=lambda v: "☀️ Việc của tôi" if v == "work" else ("🐞 Issue" + (f" · {n}" if n else "")))
    if T2.hub(st, "today") != current:
        st.rerun()


def _t2_home(st, T2, cards, approvals, has_issue, open_work_item):
    n = {lv: sum(c["lv"] == lv for c in cards) for lv in ("bad", "warn", "info")}
    def _hint(lv):
        types = []
        for c in cards:
            if c["lv"] == lv and c["type"] not in types:
                types.append(c["type"])
        return " · ".join(types[:2]) or "Không có việc"
    tiles = [("work", "⏰", "Quá hạn", n["bad"], _hint("bad"), "bad"),
             ("work", "☀️", "Hôm nay", n["warn"], _hint("warn"), "warn"),
             ("work", "📅", "Sắp tới", n["info"], _hint("info"), "info")]
    if has_issue:
        k = st.session_state.get("_t2_issue_open")
        tiles.append(("issue", "🐞", "Issue", k if k is not None else "Xem", "Sự cố / vấn đề cả team theo dõi", "issue"))
    else:
        tiles.append(("work", "📋", "Tất cả việc", len(cards), "Mở 3 cột theo hạn", "good"))
    # mỗi ô cần id riêng cho key nút: thêm hậu tố, giá trị hub vẫn là work/issue
    tiles = [(f"{tid}" if tid == "issue" else f"work_{lv}", ico, name, num, hint, tone) for (tid, ico, name, num, hint, tone), lv in
             zip(tiles, ("bad", "warn", "info", "all"))]
    T2.bar(st, "today_home", "Việc của tôi", "Lối vào")
    urgent = n["bad"] + n["warn"]
    picked = T2.entry(st, "today", f"Hôm nay có <b>{urgent} việc</b> cần làm · {len(cards)} việc trong hàng đợi.", tiles,
                      before=lambda: _t2_hero(st, T2, cards, open_work_item, compact=True))
    if picked:
        T2.go(st, "today", "issue" if picked == "issue" else "work")
        st.rerun()


def _focus_row(st, key, po, partner, name, detail, tone, peek):
    with st.container(key=f"mw_focus_row_{key}", gap="small"):
        left, right, action = st.columns([5, 2.5, 1], gap="small", vertical_alignment="center")
        left.markdown(f'<div class="mw-focus-po">{_esc(po or name)}</div><div class="mw-focus-sub">{_esc(partner)} · {_esc(name)}</div>', unsafe_allow_html=True)
        right.markdown(f'<div class="mw-focus-badge {tone}">{_esc(detail)}</div>', unsafe_allow_html=True)
        action.button("Mở", key=key, type="tertiary", on_click=st.session_state.update, kwargs={"_today_peek": peek}, width="stretch")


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
/* Focus layout: existing palette and solid theme surface. */
.st-key-mw_focus_header,.st-key-mw_focus_list,.st-key-mw_detail{background:var(--crm-glass-solid)!important;padding:10px!important;}
.st-key-mw_focus_header .mw-title{font-size:22px;color:inherit;}
.st-key-mw_filter_tiles{border:0;}
.st-key-mw_filter_tiles [role=radiogroup]{display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px!important;}
.st-key-mw_filter_tiles [role=radiogroup] label{display:flex;justify-content:center;border:1px solid var(--crm-edge)!important;border-radius:10px;padding:12px 6px!important;margin:0!important;min-height:52px;}
.st-key-mw_filter_tiles [role=radiogroup] label:has(input:checked){outline:2px solid currentColor;outline-offset:-2px;}
.st-key-mw_filter_tiles [role=radiogroup] label p{white-space:normal!important;text-align:center;}
.st-key-mw_filter_tiles [role=radiogroup] label:nth-child(2) p{color:#F7838B!important;}
.st-key-mw_filter_tiles [role=radiogroup] label:nth-child(3) p{color:#F4C46A!important;}
.st-key-mw_filter_tiles [role=radiogroup] label:nth-child(4) p{color:#2F9BFF!important;}
.st-key-mw_group_pills [role=radiogroup]{flex-wrap:nowrap!important;overflow-x:auto!important;gap:6px!important;padding:4px 0;}
.st-key-mw_group_pills [role=radiogroup] label{flex:0 0 auto;white-space:nowrap;border:1px solid var(--crm-edge);border-radius:999px;padding:6px 10px;margin:0;}
.st-key-mw_group_pills [role=radiogroup] label:has(input:checked){outline:1px solid currentColor;outline-offset:-1px;}
[class*="st-key-mw_focus_row_"]{border-bottom:1px solid var(--crm-edge);padding:6px 0;}
[class*="st-key-mw_focus_row_"] [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;align-items:center!important;}
[class*="st-key-mw_focus_row_"] [data-testid="stColumn"]{min-width:0!important;}
.mw-focus-po{font-weight:700;overflow-wrap:anywhere;line-height:1.3;}
.mw-focus-sub{font-size:13px;color:#B5C4D4;overflow-wrap:anywhere;line-height:1.35;}
.mw-focus-badge{text-align:right;font-size:13px;line-height:1.3;overflow-wrap:anywhere;}
.mw-focus-badge.bad{color:#F7838B}.mw-focus-badge.warn{color:#F4C46A}.mw-focus-badge.info{color:#2F9BFF}
[class*="st-key-mw_focus_row_"] button{min-height:40px!important;padding:4px!important;}
[class*="st-key-mw_focus_row_"] button p{white-space:nowrap!important;}
@media(max-width:640px){
 .st-key-mw_filter_tiles [role=radiogroup]{grid-template-columns:repeat(2,minmax(0,1fr));}
 .st-key-mw_focus_header .mw-title{font-size:18px;}
 .st-key-mw_focus_header [data-testid="stHorizontalBlock"]{flex-wrap:wrap!important;}
 [class*="st-key-mw_focus_row_"] [data-testid="stColumn"]:nth-child(1){flex:1 1 52%!important;width:52%!important;}
 [class*="st-key-mw_focus_row_"] [data-testid="stColumn"]:nth-child(2){flex:0 1 30%!important;width:30%!important;}
 [class*="st-key-mw_focus_row_"] [data-testid="stColumn"]:nth-child(3){flex:0 0 48px!important;width:48px!important;}
 [class*="st-key-mw_focus_row_"] button{min-height:44px!important;}
 .mw-focus-sub,.mw-focus-badge{font-size:12px;}
}
</style>
"""


def _render_task_detail(st, open_work_item, labels, work, review):
    st.button("← Quay lại danh sách", key="today_close_peek", on_click=st.session_state.pop, args=("_today_peek", None))
    # Single-task: while one task is open, hide the Việc của tôi / Issue tab strip too (CSS only, state kept).
    st.html("<style>html body .stApp:has(.st-key-mw_detail) [data-testid=stTabs] [role=tablist]{display:none !important;}"
            ".st-key-today_close_peek{margin-top:10px;}.st-key-mw_detail{padding-top:10px;gap:6px !important;}"
            ".st-key-mw_detail h3{font-size:24px !important;margin:0 !important;padding:0 !important;line-height:1.3 !important;}</style>")
    with st.container(key="mw_detail", border=True):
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
