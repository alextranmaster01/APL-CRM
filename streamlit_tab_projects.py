from erp_hint import hint
from crm_action_hub import set_view, show_hub
from crm_tab_fragment import crm_tab_fragment, rerun_local
from crm_action_hub import hub_back  # noqa: F401  (giữ import cũ cho tab khác/test)

T7_HUB_CSS = """<style>
[class*="st-key-t7hub_"] {max-width: 880px; margin: 24px auto 0;}
[class*="st-key-t7hub_"] .t7-eyb {text-align:center; font:600 10.5px/1.3 "JetBrains Mono",Consolas,monospace; letter-spacing:1px; color:#8FD0FF; text-transform:uppercase;}
[class*="st-key-t7hub_"] .t7-ttl {text-align:center; font-size:20px; font-weight:600; margin:2px 0 8px;}
html body .stApp .block-container [class*="st-key-t7hub_"] button {min-height: 96px !important; height: auto !important; border-radius: 16px !important; font-weight: 650;
    background: var(--crm-glass); border: 1px solid var(--crm-edge); backdrop-filter: blur(18px) saturate(160%);}
html body .stApp .block-container [class*="st-key-t7hub_"] [class*="st-key-t7go_"] button {min-height: 64px !important; padding-inline: 3rem !important; font-size: 15px;
    background: linear-gradient(150deg, #306cec, #2056d6) !important; color: white !important; box-shadow: 0 12px 32px #2056d655;}
[class*="st-key-t7hub_"] code {color: #7ab4ff; background: #3876d22e; border-radius: 8px; padding: 4px 10px;}
</style>"""


def t7_hub(st, key, eyebrow, title, go, cards):
    """Màn vào kiểu tab Báo giá (anh duyệt 05/12): 1 nút chính giữa + thẻ 2 cột; bấm mới hiện nội dung.
    go / cards: (view, nhãn, kwargs cho session_state.update). T0 có entry_hub chung thì thay bằng hàm đó."""
    st.html(T7_HUB_CSS)
    with st.container(key=f"t7hub_{key}", gap="medium"):
        st.markdown(f'<div class="t7-eyb">{eyebrow}</div><div class="t7-ttl">{title}</div>', unsafe_allow_html=True)
        with st.container(horizontal=True, horizontal_alignment="center", key=f"t7go_{key}"):
            st.button(go[1], key=f"{key}_{go[0]}", type="primary", on_click=st.session_state.update, kwargs=go[2])
        for start in range(0, len(cards), 2):
            for col, (view, label, kw) in zip(st.columns(2, gap="medium"), cards[start:start + 2]):
                col.button(label, key=f"{key}_{view}", width="stretch", on_click=st.session_state.update, kwargs=kw)


@crm_tab_fragment
def render(
    entry_hub,
    CURRENT_USER,
    IS_MOBILE,
    PRJ_ITEM_COLS,
    PRJ_STAGES,
    PRJ_TYPES,
    TASK_STATUS,
    UNIT_OPTS,
    _esc,
    _task_pct,
    alt,
    audit,
    can,
    cleared,
    datetime,
    db_insert,
    db_update,
    del_ok,
    del_pass,
    diff_rows,
    drive_img_url,
    fetch_all_rows,
    fmt_num,
    gone,
    grid_row,
    io,
    load_data,
    load_users_cached,
    norm_key,
    open_or_new,
    page_head,
    parse_date,
    paste_pick,
    paste_pick_note,
    pd,
    pick_col,
    prj_is_open,
    prj_items_to_quote,
    prj_log,
    prj_next_code,
    prj_stage,
    prj_upload_files,
    safe_fname,
    safe_str,
    st,
    supabase,
    tg_esc,
    tg_event,
    tg_task_changes,
    to_float,
    upload_to_drive_simple,
    verify_password,
    vn_now,
):
    _prj_all = fetch_all_rows("crm_projects")
    _today = vn_now().date()
    state = st.session_state
    state.setdefault("projects_view_mode", "hub")
    if state.get("_prj_list_next"):
        state.pop("_prj_list_next")
        state.projects_view_mode = "list"
    if state.projects_view_mode == "hub":
        opened = [p for p in _prj_all if prj_is_open(p)]
        overdue = sum(bool(day and day < _today) for day in (parse_date(p.get("next_due")) for p in opened))
        closed = len(_prj_all) - len(opened)
        def open_list(is_closed):
            state.update(projects_view_mode="list", prj_closed=is_closed)

        entry_hub("projects", "DỰ ÁN", "Dự án",
                  new=dict(label="Tạo dự án mới", on_click=set_view, args=(st, "projects_view_mode", "create")),
                  tiles=[
                      dict(id="open", icon="📂", label="Dự án đang mở", hint="Theo dõi tiến độ", count=len(opened),
                           warn=f"{overdue} quá hạn" if overdue else None, on_click=open_list, args=(False,)),
                      dict(id="closed", icon="🗄", label="Dự án đã đóng", hint="Xem hồ sơ hoàn tất",
                           count=closed, on_click=open_list, args=(True,)),
                  ])
        return
    def back_to_hub():
        state.pop("_prj_create_name", None)
        set_view(st, "projects_view_mode", "hub")


    _people = [""] + sorted({safe_str(u.get("full_name")) or safe_str(u.get("username")) for u in (load_users_cached() or [])} - {""})
    _cdb = load_data("crm_customers")
    _cust_opts = [""] + (sorted(_cdb["short_name"].dropna().astype(str).unique().tolist()) if not _cdb.empty and "short_name" in _cdb.columns else [])
    _is_gd = CURRENT_USER["role"] == "Giám đốc"
    _now_s = lambda: vn_now().strftime("%Y-%m-%d %H:%M")
    creating = state.projects_view_mode == "create"
    if not creating:
        _prj_bar, _prj_actions = page_head("DỰ ÁN · TỪ YÊU CẦU ĐẾN NGHIỆM THU", "Dự án", both=True, sub=
            "Giai đoạn · bước tiếp theo (Telegram nhắc khi đến hạn) · nhật ký · hạng mục nháp → báo giá",
            help="Dự án sửa chữa / cải tiến / phần mềm thường chưa đủ data để báo giá: ghi nhật ký + đặt bước tiếp theo có hạn; "
                 "khi đủ data thì Hạng mục nháp › Tạo báo giá. Báo giá / PO tự gắn ngược về dự án.")
    if st.session_state.get("_prj_msg"): st.success(st.session_state.pop("_prj_msg"))

    def _new_prj_form(name0=""):
        with st.form("f_new_prj", clear_on_submit=True, enter_to_submit=False, border=False):
            left, right = page_head("DỰ ÁN", "Tạo dự án mới", key="prj_create", both=True)
            with left:
                st.form_submit_button("←", key="prj_create_back", on_click=back_from_create, help="Về danh sách (Esc)")
            with right:
                submitted = st.form_submit_button("Tạo dự án", type="primary")
            info, files = st.columns(2)
            with info.container(key="prj_create_info"):
                st.markdown("### Thông tin dự án")
                n_name = st.text_input("Tên dự án *", value=name0)
                a1, a2 = grid_row(1, 2, n=3)
                n_code = a1.text_input("Mã dự án", placeholder="để trống = tự tạo PRJ-yymm-NN")
                n_cust = a2.selectbox("Khách hàng", _cust_opts, accept_new_options=True)
                a3, a4, a5 = grid_row(n=3)
                n_type = a3.selectbox("Loại", PRJ_TYPES)
                n_stage = a4.selectbox("Giai đoạn", PRJ_STAGES[:7])
                n_owner = a5.selectbox("Phụ trách", _people, accept_new_options=True)
                a6, a7 = grid_row(2, 1, n=3)
                n_next = a6.text_input("Bước tiếp theo", placeholder="vd: Khảo sát hiện trạng máy")
                n_due = a7.date_input("Hạn", value=None, format="DD/MM/YYYY")
                n_watch = st.checkbox("📌 Cả team theo dõi")
            with files.container(key="prj_create_files"):
                st.markdown("### Tệp đính kèm")
                n_img = st.file_uploader("Ảnh dự án", type=["png", "jpg", "jpeg", "webp"])
                n_docs = st.file_uploader("Tài liệu (bản vẽ, ảnh hiện trạng, yêu cầu KH…)", accept_multiple_files=True)
            if submitted:
                codes = [safe_str(p.get("project_code")).upper() for p in _prj_all]
                code = safe_str(n_code).strip().upper() or prj_next_code(codes, _today)
                if not n_name.strip(): st.error("Chưa nhập tên dự án.")
                elif code in codes: st.error(f"Mã dự án {code} đã có.")
                else:
                    img = ""
                    if n_img:
                        img, _ = upload_to_drive_simple(io.BytesIO(n_img.getvalue()), "CRM_PROJECT_IMAGES", f"PRJ_{safe_fname(code)}_{n_img.name}")
                    folder = prj_upload_files(code, n_docs)
                    rec = {"project_code": code, "project_name": n_name.strip(), "customer_name": safe_str(n_cust), "ptype": n_type,
                           "stage": n_stage, "status": "In Progress", "owner": safe_str(n_owner), "next_action": n_next.strip(),
                           "next_due": n_due.isoformat() if n_due else "", "project_image": img, "project_docs": folder,
                           "start_date": _today.isoformat(), "watch": bool(n_watch), "updated_at": _now_s()}
                    db_insert("crm_projects", [rec])
                    prj_log(code, f"Tạo dự án · {n_type} · {n_stage}" + (f" · bước tiếp theo: {n_next.strip()}" if n_next.strip() else ""), "system", folder)
                    tg_event(f"prj:new:{code}", f"🆕 Dự án mới <b>{tg_esc(n_name.strip())}</b> ({tg_esc(code)}) · {tg_esc(n_type)} · "
                             f"KH {tg_esc(n_cust) or '-'} · PIC {tg_esc(n_owner) or '-'}" + (" · 📌" if n_watch else ""), "project")
                    st.session_state["_prj_msg"] = f"Đã tạo dự án {code}."; st.session_state["prj_pick__pick"] = code; st.session_state["_prj_q_clear"] = True
                    st.session_state.pop("_prj_create_name", None)
                    st.session_state.pop("_prj_detail_tab", None)
                    state.projects_view_mode = "list"
                    st.rerun()

    def _back_to_list():
        st.session_state.pop("prj_pick__pick", None)
        st.session_state.pop("_prj_create_name", None)
        st.session_state.pop("_prj_detail_tab", None)
        st.session_state["prj_pick__v"] = st.session_state.get("prj_pick__v", 0) + 1
        query, closed = st.session_state.get("_prj_list_filters", ("", False))
        st.session_state["prj_q"] = query
        st.session_state["prj_closed"] = closed

    def _open_project(code):
        st.session_state["prj_pick__pick"] = code
        st.session_state.pop("_prj_detail_tab", None)

    selected_code = st.session_state.get("prj_pick__pick")
    P = next((p for p in _prj_all if safe_str(p.get("project_code")) == selected_code), None)
    create_name = st.session_state.get("_prj_create_name")
    if creating:
        def back_from_create():
            _back_to_list()
            state.projects_view_mode = "list"

        st.html(PRJ_CSS)
        st.html("""<style>
        .st-key-crm_bar_prj_create, .st-key-prj_create_form {
            max-width: 1160px; margin-inline: auto;
        }
        .st-key-crm_bar_prj_create { margin-bottom: 8px; }
        .st-key-crm_barl_prj_create .st-key-prj_create_back { order: -1; }
        html body .stApp .st-key-prj_create_form [data-testid="stForm"] {
            padding: 0 !important; background: transparent !important; border: 0 !important;
        }
        .st-key-prj_create_form :is(.st-key-prj_create_info,.st-key-prj_create_files) {
            box-sizing: border-box; padding: 14px 16px; border: 1px solid #354860;
            border-radius: 14px; background: #192234;
        }
        html body .stApp .st-key-prj_create_form h3 {
            margin: -14px -16px 6px !important; padding: 12px 16px !important;
            border-radius: 13px 13px 0 0; border-bottom: 1px solid #354860;
            background: #1F2A40; color: #EFF5FC; font-size: 15px;
        }
        html body .stApp .st-key-prj_create_files [data-testid="stFileUploaderDropzone"] {
            min-height: 82px !important; max-height: none !important;
            background: #142031 !important; border: 1px dashed #6683A0 !important; border-radius: 10px;
        }
        </style>""")
        with st.container(key="prj_create_form"):
            _new_prj_form(create_name or "")
        return

    if P is None:
        st.session_state.pop("prj_pick__pick", None)
        with _prj_bar:
            st.button("←", key="projects_back_to_hub", on_click=back_to_hub, help="Về màn vào Dự án")
            if st.session_state.pop("_prj_q_clear", False):
                st.session_state["prj_q"] = ""
            _q = open_or_new("prj_q", "Tìm mã, tên dự án hoặc khách hàng")
            _show_closed = st.toggle("Hiện dự án đã đóng", key="prj_closed")
        st.session_state["_prj_list_filters"] = (_q, _show_closed)
        q = norm_key(_q)
        name = "" if any(q in (norm_key(p.get("project_code")), norm_key(p.get("project_name")))
                         for p in _prj_all) else _q.strip()
        _view = [p for p in _prj_all if (_show_closed or prj_is_open(p))
                 and (not q or q in norm_key(" ".join(safe_str(p.get(c)) for c in
                      ("project_code", "project_name", "customer_name", "next_action", "owner", "ptype", "quote_refs", "po_refs"))))]
        _view.sort(key=lambda p: (parse_date(p.get("next_due")) or datetime(2100, 1, 1).date(), safe_str(p.get("project_code"))))
        more = _prj_actions.popover("⋯", help="Việc ít dùng · bảng tick có ảnh") if _view else None
        _prj_actions.button("＋ Tạo dự án", key="prj_create_open", type="primary",
                            on_click=st.session_state.update, kwargs={"_prj_create_name": name, "projects_view_mode": "create"})
        opened = [p for p in _view if prj_is_open(p)]
        late = sum(bool(day and day < _today) for day in (parse_date(p.get("next_due")) for p in opened))
        stages = [f"{stage.split('. ', 1)[-1]}: {count}" for stage in PRJ_STAGES[:7]
                  if (count := sum(prj_stage(p) == stage for p in opened))]
        st.caption(" · ".join([f"Đang mở: {len(opened)}", *stages] + ([f"Quá hạn: {late}"] if late else [])))
        if not _view:
            st.caption("Chưa có dự án nào." if not _prj_all else "Không có dự án khớp bộ lọc.")
            return

        def _due_lbl(p):
            day = parse_date(p.get("next_due"))
            if not day:
                return ""
            remaining = (day - _today).days
            if remaining < 0 and prj_is_open(p):
                return f"⛔ Quá {-remaining} ngày"
            return "🔴 Hôm nay" if remaining == 0 else f"{day:%d/%m}"

        with more:
            df_p = pd.DataFrame([{"Ảnh": drive_img_url(p.get("project_image"), 200) or None, "Mã": safe_str(p.get("project_code")),
                                  "Dự án": safe_str(p.get("project_name")), "Khách": safe_str(p.get("customer_name")), "Loại": safe_str(p.get("ptype")),
                                  "Giai đoạn": prj_stage(p), "Bước tiếp theo": safe_str(p.get("next_action")), "Hạn": _due_lbl(p),
                                  "PIC": safe_str(p.get("owner")), "📌": "📌" if p.get("watch") in (True, "true", 1) else ""} for p in _view])
            df_p = df_p[["Mã"] + [c for c in df_p.columns if c != "Mã" and (c != "Ảnh" or not IS_MOBILE)]]
            from erp_expenses import _picked
            _picked(st, pd, df_p, "prj_pick", [], "Tick 1 dự án để mở chi tiết (bỏ tick ẩn hết).",
                         cfg={"Ảnh": st.column_config.ImageColumn("Ảnh", width="small"), "Dự án": st.column_config.TextColumn("Dự án", width="medium"),
                              "Bước tiếp theo": st.column_config.TextColumn("Bước tiếp theo", width="medium")})
        # Notion-style table view: one row per project, name opens the detail, color only on overdue dates.
        st.html(PRJ_CSS)
        cols = [2.2, 1, 1.3, 1.5, 2.2, 1]
        with st.container(key="prj_rows"):
            head = st.columns(cols, vertical_alignment="center", gap="small")
            for cell, label in zip(head, ("Dự án", "Mã", "Khách hàng", "Giai đoạn", "Bước tiếp theo", "Hạn")):
                cell.markdown(f'<div class="prj-th">{label}</div>', unsafe_allow_html=True)
            for project in _view:
                code = safe_str(project.get("project_code"))
                due = _due_lbl(project)
                tone = "bad" if due.startswith("⛔") else ("warn" if due.startswith("🔴") else "")
                name, *cells = st.columns(cols, vertical_alignment="center", gap="small")
                name.button(safe_str(project.get("project_name")) or code, key=f"prj_open_{code}", type="tertiary",
                            on_click=_open_project, args=(code,))
                for cell, text, cls in zip(cells, (code, safe_str(project.get("customer_name")),
                                                   prj_stage(project).split(". ", 1)[-1], safe_str(project.get("next_action")),
                                                   due.lstrip("⛔🔴 ")), ("", "", "", "", tone)):
                    cell.markdown(f'<div class="prj-td {cls}">{_esc(text)}</div>', unsafe_allow_html=True)
        return

    if P is not None:
        from erp_expenses import _esc_hook

        _prj_bar.button("←", key="prj_pick__esc", on_click=_back_to_list, help="Về danh sách (Esc)")
        st.html(PRJ_CSS)
        _esc_hook(st)
        sel = safe_str(P.get("project_code"))
        _folder = safe_str(P.get("project_docs"))
        _prj_bar.markdown(f"<div class='prj-title'>{_esc(safe_str(P.get('project_name')))}"
                          f"<span>{_esc(sel)} · {_esc(prj_stage(P))}</span></div>", unsafe_allow_html=True)
        labels = ["📋 Tổng quan", "📝 Nhật ký", "🧩 Hạng mục nháp", "⏳ Thực hiện"] + (["💸 Chi phí"] if _is_gd else [])
        with st.container(key="subtab_prj_detail", width="content"):   # tab con ngay dưới thanh (để thanh không xuống hàng)
            active = st.radio("Nội dung dự án", labels, horizontal=True, key="_prj_detail_tab", label_visibility="collapsed")

        # ---------- TỔNG QUAN ----------
        if active == labels[0]:
            if _is_gd and P.get("budget_vnd") not in (None, ""):
                st.caption(f"Ngân sách: {fmt_num(to_float(P['budget_vnd']))} VND")
            has_side = (safe_str(P.get("project_image")).startswith("http") or _folder.startswith("http")
                        or safe_str(P.get("quote_refs")) or safe_str(P.get("po_refs")))
            l, r = st.columns([1, 3]) if has_side else (st.container(), st.container())
            with l:
                if safe_str(P.get("project_image")).startswith("http"): st.image(drive_img_url(P.get("project_image"), 600), width="stretch")
                if _folder.startswith("http"): st.link_button("📂 Thư mục tài liệu (Drive)", _folder, width="stretch")
                if safe_str(P.get("quote_refs")): st.caption(f"🧾 Báo giá: {safe_str(P.get('quote_refs'))}")
                if safe_str(P.get("po_refs")): st.caption(f"📦 PO: {safe_str(P.get('po_refs'))}")
            with r, st.form(f"f_prj_edit_{sel}"):
                b1, b2 = grid_row(2, 1, n=3)
                e_name = b1.text_input("Tên dự án", safe_str(P.get("project_name")))
                _co = _cust_opts if safe_str(P.get("customer_name")) in _cust_opts else _cust_opts + [safe_str(P.get("customer_name"))]
                e_cust = b2.selectbox("Khách hàng", _co, index=_co.index(safe_str(P.get("customer_name"))), accept_new_options=True)
                b3, b4, b5 = grid_row(n=3)
                _t = safe_str(P.get("ptype"))
                e_type = b3.selectbox("Loại", PRJ_TYPES, index=PRJ_TYPES.index(_t) if _t in PRJ_TYPES else len(PRJ_TYPES) - 1)
                e_stage = b4.selectbox("Giai đoạn", PRJ_STAGES, index=PRJ_STAGES.index(prj_stage(P)))
                _po = _people if safe_str(P.get("owner")) in _people else _people + [safe_str(P.get("owner"))]
                e_owner = b5.selectbox("Phụ trách", _po, index=_po.index(safe_str(P.get("owner"))), accept_new_options=True)
                b6, b7 = grid_row(2, 1, n=3)
                e_next = b6.text_input("Bước tiếp theo", safe_str(P.get("next_action")))
                e_due = b7.date_input("Hạn", value=parse_date(P.get("next_due")), format="DD/MM/YYYY")
                with st.expander("Thêm · kết quả đóng, ảnh, tài liệu, theo dõi chung"
                                 + (" · đang có kết quả" if safe_str(P.get("close_note")) else ""), expanded=False):
                    e_close = st.text_input("Kết quả / lý do đóng (khi Thắng / Thua / Hoãn)", safe_str(P.get("close_note")))
                    e_watch = st.checkbox("📌 Cả team theo dõi", value=P.get("watch") in (True, "true", 1))
                    e_img = st.file_uploader("Đổi ảnh dự án", type=["png", "jpg", "jpeg", "webp"])
                    e_docs = st.file_uploader("Thêm tài liệu", accept_multiple_files=True)
                if st.form_submit_button("💾 Lưu", type="primary"):
                    new = {"project_name": e_name.strip(), "customer_name": safe_str(e_cust), "ptype": e_type, "stage": e_stage,
                           "owner": safe_str(e_owner), "next_action": e_next.strip(), "next_due": e_due.isoformat() if e_due else "",
                           "close_note": e_close.strip(), "watch": bool(e_watch)}
                    old = {k: (prj_stage(P) if k == "stage" else (P.get("watch") in (True, "true", 1) if k == "watch" else safe_str(P.get(k)))) for k in new}
                    pay = {k: v for k, v in new.items() if v != old[k]}
                    if e_img:
                        pay["project_image"], _ = upload_to_drive_simple(io.BytesIO(e_img.getvalue()), "CRM_PROJECT_IMAGES", f"PRJ_{safe_fname(sel)}_{e_img.name}")
                    if e_docs:
                        lk = prj_upload_files(sel, e_docs)
                        if lk: pay["project_docs"] = lk
                    if pay:
                        if "stage" in pay: pay["status"] = {"Đóng – Thắng": "Completed", "Đóng – Thua": "Cancelled", "Đóng – Hoãn": "On Hold"}.get(e_stage, "In Progress")
                        pay["updated_at"] = _now_s()
                        db_update("crm_projects", pay, "project_code", sel)
                        notes = []
                        if "stage" in pay: notes.append(f"Giai đoạn: {old['stage']} → {e_stage}")
                        if "next_action" in pay or "next_due" in pay:
                            notes.append(f"Bước tiếp theo: {e_next.strip() or '(trống)'}" + (f" – hạn {e_due:%d/%m/%Y}" if e_due else ""))
                        if "owner" in pay: notes.append(f"Phụ trách: {safe_str(e_owner)}")
                        if "close_note" in pay and e_close.strip(): notes.append(f"Kết quả: {e_close.strip()}")
                        if e_docs: notes.append(f"Thêm {len(e_docs)} tài liệu")
                        prj_log(sel, " · ".join(notes) or "Cập nhật thông tin dự án", "system", pay.get("project_docs", ""))
                        if notes:
                            tg_event(f"prj:upd:{sel}", f"🛠 <b>{tg_esc(e_name.strip())}</b>: " + tg_esc(" · ".join(notes)), "project")
                        st.session_state["_prj_msg"] = "Đã lưu dự án."
                    rerun_local(st)
            if can("danger"):
                with _prj_actions.popover("⋯", help="Việc ít dùng · xoá dự án"):
                    st.markdown("**🗑 Xoá dự án**")
                    st.warning("Xoá VĨNH VIỄN dự án + nhật ký + hạng mục + task + chi phí. Thường chỉ cần chuyển giai đoạn sang Đóng.")
                    _pw = st.text_input("Mật khẩu của bạn", type="password", key=f"prj_del_pw_{sel}")
                    if st.button("Xoá vĩnh viễn", key=f"btn_prj_del_{sel}", type="primary"):
                        if not verify_password(_pw): st.error("Sai mật khẩu – chưa xoá.")
                        else:
                            for t in ("crm_project_tasks", "crm_project_costs", "crm_project_logs", "crm_project_items", "crm_projects"):
                                try: supabase.table(t).delete().eq("project_code", sel).execute()
                                except Exception: pass
                            audit("xoá dự án", "crm_projects", sel)
                            st.session_state["_prj_msg"] = f"Đã xoá dự án {sel}."; st.session_state.pop("prj_pick__pick", None); rerun_local(st)

        # ---------- NHẬT KÝ ----------
        if active == labels[1]:
            with st.form(f"f_prj_log_{sel}", clear_on_submit=True):
                lg_note = st.text_area("Hôm nay làm gì / khách phản hồi gì?", height=80)
                lg_files = st.file_uploader("Ảnh / file đính kèm (lưu vào thư mục Drive của dự án)", accept_multiple_files=True)
                c1, c2 = st.columns([2, 1])
                lg_next = c1.text_input("Bước tiếp theo (để trống = giữ nguyên)", placeholder=safe_str(P.get("next_action")))
                lg_due = c2.date_input("Hạn bước tiếp theo", value=None, format="DD/MM/YYYY")
                if st.form_submit_button("➕ Ghi nhật ký", type="primary"):
                    if not (lg_note.strip() or lg_files or lg_next.strip()): st.error("Chưa nhập nội dung.")
                    else:
                        lk = prj_upload_files(sel, lg_files, "NHAT_KY") if lg_files else ""
                        prj_log(sel, lg_note.strip() or "(đính kèm file)", "log", lk)
                        pay = {"updated_at": _now_s()}
                        if lg_next.strip(): pay["next_action"] = lg_next.strip()
                        if lg_due: pay["next_due"] = lg_due.isoformat()
                        db_update("crm_projects", pay, "project_code", sel)
                        tg_event(f"prj:log:{sel}:{_now_s()}", f"📝 <b>{tg_esc(P.get('project_name'))}</b>: {tg_esc(lg_note.strip()[:200])}"
                                 + (f" · ➡️ {tg_esc(lg_next.strip())}" if lg_next.strip() else "") + (f" (hạn {lg_due:%d/%m})" if lg_due else ""), "project")
                        st.session_state["_prj_msg"] = "Đã ghi nhật ký."; rerun_local(st)
            _logs = sorted([x for x in fetch_all_rows("crm_project_logs") if safe_str(x.get("project_code")) == sel],
                           key=lambda x: (safe_str(x.get("ts")), x.get("id") or 0), reverse=True)
            if not _logs: st.caption("Chưa có nhật ký.")
            for x in _logs[:200]:
                d = safe_str(x.get("ts"))
                when = f"{d[8:10]}/{d[5:7]} {d[11:16]}" if len(d) >= 16 else d
                body = _esc(safe_str(x.get("note")))
                body = f"<i>{body}</i>" if x.get("kind") == "system" else body
                att = f' · <a href="{_esc(x["files"])}" target="_blank">📎 file</a>' if safe_str(x.get("files")).startswith("http") else ""
                st.markdown(f'<div class="crm-notice"><span class="crm-ndot {"info" if x.get("kind") == "system" else "ok"}"></span>'
                            f'<span><b>{when} · {_esc(safe_str(x.get("username")))}</b> — {body}{att}</span></div>', unsafe_allow_html=True)

        # ---------- HẠNG MỤC NHÁP -> BÁO GIÁ ----------
        if active == labels[2]:
            hint(st, "Hạng mục chưa đủ data để báo giá: ghi dần mô tả, SL ước tính, NCC đã hỏi, giá ước tính. Đủ data → **📤 Tạo báo giá từ dự án**.")
            _items = [x for x in fetch_all_rows("crm_project_items") if safe_str(x.get("project_code")) == sel]
            _cols = ["id"] + PRJ_ITEM_COLS + ["status", "quote_no", "image_link"]
            df_it = pd.DataFrame([{c: x.get(c) for c in _cols} for x in _items], columns=_cols)
            for c in ("item_code", "description", "specs", "unit", "supplier_asked", "note", "quote_no", "image_link"): df_it[c] = df_it[c].apply(safe_str)
            for c in ("qty", "est_price"): df_it[c] = df_it[c].apply(lambda v: to_float(v) if safe_str(v) else None)
            df_it["status"] = df_it["status"].apply(lambda v: "Đã báo giá" if safe_str(v) == "quoted" else "Nháp")
            ed_it = st.data_editor(df_it, num_rows="dynamic", hide_index=True, width="stretch", key=f"ed_prj_items_{sel}",
                                   disabled=["id", "status", "quote_no"], column_order=[c for c in _cols if c != "id"],
                                   column_config={"item_code": st.column_config.TextColumn("Mã / P/N"),
                                                  "description": st.column_config.TextColumn("Mô tả hạng mục", width="large"),
                                                  "specs": "Specs", "qty": st.column_config.NumberColumn("SL ước tính", min_value=0),
                                                  "unit": pick_col("ĐVT", UNIT_OPTS),
                                                  "supplier_asked": st.column_config.TextColumn("NCC đã hỏi"),
                                                  "est_price": st.column_config.NumberColumn("Giá vốn ước tính (VND)", format="localized", min_value=0),
                                                  "note": "Ghi chú", "status": "Trạng thái", "quote_no": "Số BG",
                                                  "image_link": st.column_config.LinkColumn("Ảnh", display_text="🖼")})
            ed_it, _unk = paste_pick(ed_it, {"unit": UNIT_OPTS}); paste_pick_note(_unk, {"unit": "ĐVT"})   # dán cả cột ĐVT từ Excel
            # Nút lên thanh trên (phụ → ⋯ → chính); thứ tự vẽ khác thứ tự hiện nên tạo chỗ trước
            c2, c3, c1 = (_prj_actions.container(width="content") for _ in range(3))
            _ok_it = del_ok(f"it_{sel}", gone(_items, ed_it.to_dict("records")) + cleared(f"ed_prj_items_{sel}", df_it), "dòng / ô dữ liệu")
            if c1.button("💾 Lưu hạng mục", key=f"btn_it_save_{sel}", type="primary") and del_pass(_ok_it):
                ins, upd, dels = diff_rows(_items, ed_it.to_dict("records"), PRJ_ITEM_COLS)
                if ins: db_insert("crm_project_items", [dict(x, project_code=sel, status="draft") for x in ins])
                for rid, pay in upd: db_update("crm_project_items", pay, "id", rid)
                if dels: supabase.table("crm_project_items").delete().in_("id", dels).execute()
                if ins or upd or dels: prj_log(sel, f"Hạng mục nháp: +{len(ins)} · sửa {len(upd)} · xoá {len(dels)}", "system")
                st.session_state["_prj_msg"] = "Đã lưu hạng mục." if (ins or upd or dels) else "Không có thay đổi."; rerun_local(st)
            _to_q = prj_items_to_quote(_items)
            if c2.button(f"📤 Tạo báo giá ({len(_to_q)} dòng)", key=f"btn_it_quote_{sel}", disabled=not _to_q,
                         help="Đưa các hạng mục CHƯA báo giá sang trang Báo giá (khách = khách của dự án). Lưu báo giá xong, dự án tự gắn số BG."):
                st.session_state["_prj_to_quote"] = {"project": sel, "customer": safe_str(P.get("customer_name")), "lines": _to_q}
                if safe_str(P.get("customer_name")) in _cust_opts: st.session_state["_pending_q_cust"] = safe_str(P.get("customer_name"))
                st.session_state["_pending_nav"] = "Báo giá"; st.rerun()
            with c3.popover("⋯", help="Gắn ảnh cho hạng mục"):
                st.markdown("**🖼 Gắn ảnh cho hạng mục**")
                _opts = {x.get("id"): f"{safe_str(x.get('item_code'))} {safe_str(x.get('description'))[:50]}" for x in _items}
                if not _opts: st.caption("Lưu hạng mục trước.")
                else:
                    pid = st.selectbox("Hạng mục", list(_opts), format_func=lambda i: _opts[i], key=f"it_img_sel_{sel}")
                    fimg = st.file_uploader("Ảnh", type=["png", "jpg", "jpeg", "webp"], key=f"it_img_up_{sel}")
                    if fimg and st.button("Lưu ảnh", key=f"btn_it_img_{sel}"):
                        lk, _ = upload_to_drive_simple(io.BytesIO(fimg.getvalue()), "CRM_PROJECT_IMAGES", f"ITEM_{safe_fname(sel)}_{pid}_{fimg.name}")
                        if lk: db_update("crm_project_items", {"image_link": lk}, "id", pid); st.session_state["_prj_msg"] = "Đã gắn ảnh."; rerun_local(st)
                        else: st.error("☁️ Chưa lưu được lên Google Drive.")

        # ---------- THỰC HIỆN: task + Gantt (lưu từng dòng) ----------
        if active == labels[3]:
            _tasks = [x for x in fetch_all_rows("crm_project_tasks") if safe_str(x.get("project_code")) == sel]
            _tc = ["id", "task_name", "assignee", "start_date", "end_date", "progress_pct", "status"]
            df_t = pd.DataFrame([{c: x.get(c) for c in _tc} for x in _tasks], columns=_tc)
            df_t["start_date"] = df_t["start_date"].apply(parse_date); df_t["end_date"] = df_t["end_date"].apply(parse_date)
            df_t["progress_pct"] = df_t["progress_pct"].apply(_task_pct)
            for c in ("task_name", "assignee", "status"): df_t[c] = df_t[c].apply(safe_str)
            g = df_t.dropna(subset=["start_date", "end_date"])
            if not g.empty:
                st.altair_chart(alt.Chart(g.assign(start_date=pd.to_datetime(g["start_date"]), end_date=pd.to_datetime(g["end_date"]))).mark_bar(cornerRadius=4, height=16).encode(
                    x=alt.X("start_date", title=None), x2="end_date", y=alt.Y("task_name", sort=None, title=None),
                    color=alt.Color("status", scale=alt.Scale(domain=TASK_STATUS, range=["#B0B7C3", "#F59E0B", "#3B82F6", "#22C55E"]), legend=None),
                    tooltip=["task_name", "assignee", "progress_pct", "status"]).properties(height=max(120, 28 * len(g))), width="stretch")
            ed_t = st.data_editor(df_t, num_rows="dynamic", hide_index=True, width="stretch", key=f"ed_prj_tasks_{sel}", disabled=["id"],
                                  column_order=[c for c in _tc if c != "id"],
                                  column_config={"task_name": st.column_config.TextColumn("Công việc", width="large"),
                                                 "assignee": st.column_config.SelectboxColumn("Người làm", options=_people),
                                                 "start_date": st.column_config.DateColumn("Bắt đầu", format="DD/MM/YYYY"),
                                                 "end_date": st.column_config.DateColumn("Hạn", format="DD/MM/YYYY"),
                                                 "progress_pct": st.column_config.NumberColumn("Tiến độ %", min_value=0, max_value=100, step=10),
                                                 "status": st.column_config.SelectboxColumn("Trạng thái", options=TASK_STATUS)})
            _ok_t = del_ok(f"task_{sel}", gone(_tasks, ed_t.to_dict("records")) + cleared(f"ed_prj_tasks_{sel}", df_t), "dòng / ô dữ liệu")
            if _prj_actions.button("💾 Lưu công việc", key=f"btn_task_save_{sel}", type="primary") and del_pass(_ok_t):
                recs = [dict(r, start_date=r["start_date"].isoformat() if hasattr(r.get("start_date"), "isoformat") else safe_str(r.get("start_date")),
                             end_date=r["end_date"].isoformat() if hasattr(r.get("end_date"), "isoformat") else safe_str(r.get("end_date")),
                             progress_pct=f"{int(to_float(r.get('progress_pct')))}%", status=safe_str(r.get("status")) or "To-do")
                        for r in ed_t.to_dict("records")]
                ins, upd, dels = diff_rows(_tasks, recs, _tc[1:])
                for _k, _tx in tg_task_changes(safe_str(P.get("project_name")) or sel, _tasks, [r for r in recs if safe_str(r.get("task_name"))]):
                    tg_event(_k, _tx, "project")
                if ins: db_insert("crm_project_tasks", [dict(x, project_code=sel) for x in ins if safe_str(x.get("task_name"))])
                for rid, pay in upd: db_update("crm_project_tasks", pay, "id", rid)
                if dels: supabase.table("crm_project_tasks").delete().in_("id", dels).execute()
                if ins or upd or dels: db_update("crm_projects", {"updated_at": _now_s()}, "project_code", sel)
                st.session_state["_prj_msg"] = "Đã lưu công việc." if (ins or upd or dels) else "Không có thay đổi."; rerun_local(st)

        # ---------- CHI PHÍ (chỉ Giám đốc) ----------
        if _is_gd:
            if active == labels[4]:
                _costs = [x for x in fetch_all_rows("crm_project_costs") if safe_str(x.get("project_code")) == sel]
                _cc = ["id", "cost_type", "amount_vnd", "ref_po", "description"]
                df_c = pd.DataFrame([{c: x.get(c) for c in _cc} for x in _costs], columns=_cc)
                df_c["amount_vnd"] = df_c["amount_vnd"].apply(lambda v: to_float(v) if safe_str(v) else None)
                for c in ("cost_type", "ref_po", "description"): df_c[c] = df_c[c].apply(safe_str)
                bud = to_float(P.get("budget_vnd")); tot = sum(to_float(x.get("amount_vnd")) for x in _costs)
                k1, k2, k3 = st.columns(3)
                k1.metric("Giá trị / ngân sách", fmt_num(bud)); k2.metric("Chi phí thực tế", fmt_num(tot))
                k3.metric("Lãi dự kiến", fmt_num(bud - tot), f"{(bud - tot) / bud * 100:.1f}%" if bud else None)
                n_bud = st.number_input("Giá trị / ngân sách dự án (VND)", min_value=0.0, value=bud, step=1_000_000.0, format="%.0f", key=f"prj_bud_{sel}")
                ed_c = st.data_editor(df_c, num_rows="dynamic", hide_index=True, width="stretch", key=f"ed_prj_costs_{sel}", disabled=["id"],
                                      column_order=_cc[1:], column_config={"cost_type": "Loại chi phí",
                                      "amount_vnd": st.column_config.NumberColumn("Số tiền (VND)", format="localized"), "ref_po": "PO / chứng từ",
                                      "description": st.column_config.TextColumn("Diễn giải", width="large")})
                _ok_c = del_ok(f"cost_{sel}", gone(_costs, ed_c.to_dict("records")) + cleared(f"ed_prj_costs_{sel}", df_c), "dòng / ô dữ liệu")
                if _prj_actions.button("💾 Lưu chi phí", key=f"btn_cost_save_{sel}", type="primary") and del_pass(_ok_c):
                    ins, upd, dels = diff_rows(_costs, ed_c.to_dict("records"), _cc[1:])
                    if ins: db_insert("crm_project_costs", [dict(x, project_code=sel, amount_vnd=to_float(x.get("amount_vnd"))) for x in ins])
                    for rid, pay in upd: db_update("crm_project_costs", pay, "id", rid)
                    if dels: supabase.table("crm_project_costs").delete().in_("id", dels).execute()
                    if n_bud != bud: db_update("crm_projects", {"budget_vnd": n_bud}, "project_code", sel)
                    st.session_state["_prj_msg"] = "Đã lưu chi phí."; rerun_local(st)
                # T11: Ngân sách vs thực tế (PO NCC + chi phí công ty gắn PO khách của dự án)
                from erp_project_budget import budget_vs_actual, pct_text
                try:
                    from erp_expenses import read_rows as _rd_exp
                    _exp_rows = _rd_exp(supabase)
                except Exception: _exp_rows = []
                _bva = budget_vs_actual(P, fetch_all_rows("db_supplier_orders"), _exp_rows)
                if _bva["level"] == "bad": st.error(f"Vượt ngân sách: đã dùng {pct_text(_bva['pct'])}.")
                elif _bva["level"] == "warn": st.warning(f"Sắp hết ngân sách: đã dùng {pct_text(_bva['pct'])}.")
                with st.expander(f"Ngân sách vs thực tế · đã dùng {pct_text(_bva['pct'])} (PO NCC + chi phí công ty theo PO khách)", expanded=False):
                    b1, b2, b3, b4 = st.columns(4)
                    b1.metric("Ngân sách", fmt_num(float(_bva["budget"]))); b2.metric("Thực tế", fmt_num(float(_bva["actual"])))
                    b3.metric("Chênh lệch", fmt_num(float(_bva["diff"]))); b4.metric("% sử dụng", pct_text(_bva["pct"]))
                if _bva["sources"]:
                    with st.popover(f"Nguồn thực tế ({len(_bva['sources'])} dòng)"):
                        st.dataframe(pd.DataFrame([{"Nguồn": a, "Chứng từ": b, "Số tiền (VND)": float(c)} for a, b, c in _bva["sources"]]),
                                     hide_index=True, width="stretch")


PRJ_CSS = """
<style id="apl-projects-notion">
.st-key-prj_rows{max-width:1300px;}
.st-key-prj_rows [data-testid=stVerticalBlock]{gap:0 !important;}
.st-key-prj_rows [data-testid=stElementContainer], .st-key-prj_rows .stMarkdown p, .st-key-prj_rows [data-testid=stMarkdownContainer]{margin:0 !important;}
.st-key-prj_rows [data-testid=stHorizontalBlock]{align-items:center !important;padding:2px 6px;min-height:36px;border-bottom:1px solid rgba(187,231,255,.08);border-radius:4px;}
.st-key-prj_rows [data-testid=stHorizontalBlock]:first-child{border-bottom-color:rgba(187,231,255,.16);min-height:30px;}
.st-key-prj_rows [data-testid=stHorizontalBlock]:not(:first-child):hover{background:rgba(187,231,255,.06);}
.st-key-prj_rows button[kind=tertiary]{min-height:26px !important;padding:0 !important;justify-content:flex-start !important;}
.st-key-prj_rows button[kind=tertiary] p{font-size:14px !important;font-weight:600 !important;color:#F6FAFF !important;text-align:left;}
.st-key-prj_rows button[kind=tertiary]:hover p{text-decoration:underline;}
.prj-title{font-size:26px;font-weight:700;color:#F6FAFF;line-height:1.25;}
.prj-title span{font-size:13px;font-weight:400;color:#8EA3B8;margin-left:10px;}
html body .stApp:has(.prj-title) .block-container [data-testid=stForm]{border:0 !important;background:transparent !important;box-shadow:none !important;padding:8px 0 0 !important;}
.prj-th{font-size:12.5px;color:#8EA3B8;}
.prj-td{font-size:13.5px;color:#B5C4D4;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.prj-td.bad{color:#F7838B}.prj-td.warn{color:#F4C46A}
</style>
"""
