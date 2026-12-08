from crm_tab_fragment import crm_tab_fragment, rerun_local

@crm_tab_fragment
def render_issue(
    DEL_COL,
    _iss_tab,
    audit,
    cleared,
    datetime,
    db_insert,
    db_update,
    del_ok,
    del_pass,
    fetch_all_rows,
    is_true,
    load_data,
    load_users_cached,
    page_head,
    parse_date,
    pd,
    safe_str,
    st,
    supabase,
    tg_esc,
    tg_event,
    timedelta,
    to_float,
    vn_now,
):
    ISSUE_STATUS = ["Open", "In Progress", "Resolved", "Closed"]
    ISSUE_EDIT = ["watch", "description", "customer_name", "assignee", "status", "progress_pct", "resolution_note"]

    def issue_changes(old, new):
        """1 issue trước/sau sửa -> (payload ghi DB, dòng Telegram hoặc ''). Chỉ thay đổi THẬT."""
        pay, ch = {}, []
        for c in ISSUE_EDIT:
            a, b = old.get(c), new.get(c)
            if c == "progress_pct": a, b = int(to_float(a)), int(to_float(b))
            elif c == "watch": a, b = bool(a) if a == a else False, bool(b) if b == b else False
            else: a, b = safe_str(a), safe_str(b)
            if a != b: pay[c] = b
        if not pay: return {}, ""
        if "status" in pay: ch.append(f"{tg_esc(old.get('status'))} → <b>{tg_esc(pay['status'])}</b>")
        if "progress_pct" in pay: ch.append(f"{int(to_float(old.get('progress_pct')))}% → <b>{pay['progress_pct']}%</b>")
        if "assignee" in pay: ch.append(f"giao cho <b>{tg_esc(pay['assignee'])}</b>")
        if "resolution_note" in pay and pay["resolution_note"]: ch.append(f"xử lý: <i>{tg_esc(pay['resolution_note'][:120])}</i>")
        if "watch" in pay: ch.append("📌 team theo dõi" if pay["watch"] else "bỏ theo dõi")
        icon = "✅" if pay.get("status") in ("Resolved", "Closed") else "🔄"
        line = (f"{icon} Issue <b>{tg_esc(safe_str(new.get('description'))[:80])}</b> ({tg_esc(new.get('customer_name')) or '-'}): " + ", ".join(ch)) if ch else ""
        return pay, line

    with st.container():
        # 05/12 T2: thanh mỏng chung với Việc của tôi (← lối vào · chuyển Việc/Issue · lọc trái · ＋ Issue mới / 💾 Lưu phải)
        import t2_ui as T2
        from streamlit_tab_today import _t2_switch
        _iss_left, _iss_bar = T2.bar(st, "issue", "Việc của tôi", "Issue · sự cố / vấn đề", back="today",
                                     help="Ai cũng thêm / cập nhật được. 📌 = cả team cùng theo dõi (có trong tin Telegram tổng hợp mỗi sáng). Sửa thẳng trong bảng rồi bấm Lưu; xoá: tick 🗑 rồi Lưu (hỏi mật khẩu).")
        with _iss_left: _t2_switch(st, "issue")
        _iss = fetch_all_rows("crm_issues")
        _has_watch = not _iss or "watch" in _iss[0]
        _people = [""] + sorted({safe_str(u.get("full_name")) or safe_str(u.get("username")) for u in (load_users_cached() or [])} - {""})
        _custs = load_data("crm_customers")
        _cust_opts = [""] + (sorted(_custs["short_name"].dropna().astype(str).unique().tolist()) if not _custs.empty and "short_name" in _custs.columns else [])
        if st.session_state.get("_iss_msg"): st.success(st.session_state.pop("_iss_msg"))
        _today = vn_now().date()
        _open = [i for i in _iss if safe_str(i.get("status")) not in ("Resolved", "Closed")]
        _stale = [i for i in _open if (parse_date(safe_str(i.get("last_updated"))[:10]) or _today) <= _today - timedelta(days=2)]
        st.session_state["_t2_issue_open"] = len(_open)
        _iss_f = {"open": f"Đang mở · {len(_open)}", "stale": f"≥ 2 ngày chưa cập nhật · {len(_stale)}", "all": f"Cả đã xong · {len(_iss)}"}
        if st.session_state.get("iss_filter") not in _iss_f:
            st.session_state["iss_filter"] = "all" if st.session_state.get("iss_all") else "open"
        with _iss_left:
            _flt = st.segmented_control("Lọc issue", list(_iss_f), format_func=_iss_f.get, key="iss_filter", label_visibility="collapsed") or "open"
        _show_all = _flt == "all"
        with _iss_bar:
            with st.popover("＋ Issue mới"):
                with st.form("f_new_issue", clear_on_submit=True):
                    n_desc = st.text_area("Mô tả vấn đề *")
                    n_cust = st.selectbox("Khách hàng", _cust_opts, accept_new_options=True)
                    n_pic = st.selectbox("Người phụ trách (PIC)", _people, accept_new_options=True)
                    n_watch = st.checkbox("📌 Cả team cùng theo dõi", disabled=not _has_watch,
                                          help=None if _has_watch else "Chạy SUPABASE_MIGRATION.sql để bật cột 📌")
                    if st.form_submit_button("💾 Tạo issue", type="primary"):
                        if not n_desc.strip(): st.error("Chưa nhập mô tả.")
                        else:
                            rec = {"description": n_desc.strip(), "customer_name": safe_str(n_cust), "assignee": safe_str(n_pic), "status": "Open",
                                   "progress_pct": 0, "date_reported": _today.isoformat(), "last_updated": datetime.utcnow().isoformat()}
                            if _has_watch: rec["watch"] = bool(n_watch)
                            db_insert("crm_issues", [rec])
                            tg_event(f"issue:new:{n_desc.strip()[:60]}", f"🆕 Issue mới <b>{tg_esc(n_desc.strip()[:100])}</b> · KH {tg_esc(n_cust) or '-'} · "
                                     f"PIC {tg_esc(n_pic) or 'chưa giao'}" + (" · 📌" if n_watch else ""), "issue")
                            st.session_state["_iss_msg"] = "Đã tạo issue."; rerun_local(st)
        _view = _iss if _show_all else _stale if _flt == "stale" else _open
        if not _view: st.caption("Không có issue khớp bộ lọc. Bấm ＋ Issue mới để thêm.")
        else:
            _cols = ["id"] + [c for c in ISSUE_EDIT if c != "watch" or _has_watch] + ["date_reported", "last_updated"]
            df_iss = pd.DataFrame([{c: r.get(c) for c in _cols} for r in _view])
            df_iss["progress_pct"] = df_iss["progress_pct"].apply(lambda v: int(to_float(v)))
            if _has_watch: df_iss["watch"] = df_iss["watch"].apply(lambda v: bool(v) if v == v and v is not None else False)
            def _vn_ts(v):      # last_updated lưu giờ UTC dạng ISO (…T…) -> hiện giờ VN cho khớp 'Ngày báo'
                v = safe_str(v)
                try: return (datetime.fromisoformat(v[:19]) + timedelta(hours=7)).strftime("%Y-%m-%d %H:%M") if "T" in v else v[:16]
                except ValueError: return v[:16].replace("T", " ")
            df_iss["last_updated"] = df_iss["last_updated"].apply(_vn_ts)
            for c in ("description", "customer_name", "assignee", "resolution_note", "status", "date_reported"):
                df_iss[c] = df_iss[c].apply(safe_str)
            df_iss.insert(0, DEL_COL, False)
            ed_iss = st.data_editor(df_iss, hide_index=True, width="stretch", key="ed_issues", disabled=["id", "date_reported", "last_updated"],
                                    column_order=[DEL_COL] + [c for c in _cols if c != "id"],
                                    column_config={DEL_COL: st.column_config.CheckboxColumn("🗑 Xoá", help="Tick rồi bấm Lưu để xoá issue", width="small"),
                                                   "watch": st.column_config.CheckboxColumn("📌", help="Cả team cùng theo dõi", width="small"),
                                                   "description": st.column_config.TextColumn("Vấn đề", width="large"),
                                                   "customer_name": st.column_config.TextColumn("Khách hàng"),
                                                   "assignee": st.column_config.SelectboxColumn("PIC", options=_people),
                                                   "status": st.column_config.SelectboxColumn("Trạng thái", options=ISSUE_STATUS, required=True),
                                                   "progress_pct": st.column_config.NumberColumn("Tiến độ %", min_value=0, max_value=100, step=10),
                                                   "resolution_note": st.column_config.TextColumn("Cách xử lý / ghi chú", width="medium"),
                                                   "date_reported": st.column_config.TextColumn("Ngày báo"),
                                                   "last_updated": st.column_config.TextColumn("Cập nhật lúc")})
            _ok_iss = del_ok("iss", sum(is_true(r.get(DEL_COL)) for r in ed_iss.to_dict("records")) + cleared("ed_issues", df_iss), "dòng / ô dữ liệu")
            with _iss_bar: _save = st.button("💾 Lưu", key="btn_iss_save", type="primary", help="Lưu các ô đã sửa / xoá dòng đã tick")
            if _save and del_pass(_ok_iss):
                old_by = {r.get("id"): r for r in _view}
                n_ch = 0
                _del = [r for r in ed_iss.to_dict("records") if is_true(r.get(DEL_COL))]
                if _del:
                    supabase.table("crm_issues").delete().in_("id", [r["id"] for r in _del]).execute()
                    audit("xoá issue", "crm_issues", ", ".join(safe_str(r.get("description"))[:40] for r in _del))
                for r in ed_iss.to_dict("records"):
                    if is_true(r.get(DEL_COL)): continue
                    pay, line = issue_changes(old_by.get(r["id"], {}), r)
                    if not pay: continue
                    pay["last_updated"] = datetime.utcnow().isoformat()
                    if pay.get("status") in ("Resolved", "Closed") and not old_by[r["id"]].get("date_resolved"): pay["date_resolved"] = _today.isoformat()
                    db_update("crm_issues", pay, "id", r["id"]); n_ch += 1
                    if line: tg_event(f"issue:{r['id']}", line, "issue")
                st.session_state["_iss_msg"] = (" · ".join(x for x in (f"Đã lưu {n_ch} issue" if n_ch else "", f"đã xoá {len(_del)} issue" if _del else "") if x).capitalize() + "."
                                                if (n_ch or _del) else "Không có thay đổi."); rerun_local(st)
