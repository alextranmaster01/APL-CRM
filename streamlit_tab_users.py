from erp_hint import hint as ihint  # 23/11: chữ giải thích → nút ⓘ
from crm_tab_fragment import crm_tab_fragment, rerun_local
from crm_action_hub import data_hub, data_detail_head, set_view  # noqa: F401

@crm_tab_fragment
def render(
    entry_hub,
    CURRENT_USER,
    DEL_COL,
    EMAIL_RE,
    QA,
    ROLES,
    ROLE_PAGES,
    _raw_supabase,
    _read_table,
    _shared,
    _tg_load,
    audit,
    audit_flush,
    cached_query,
    can,
    datetime,
    db_insert,
    db_update,
    del_ok,
    del_pass,
    diff_rows,
    email_cfg,
    email_recipients,
    email_send,
    gone,
    hash_pw,
    io,
    is_true,
    load_users,
    norm_key,
    note,
    pd,
    period_lock,
    qa_cfg,
    re,
    read_table_cached,
    safe_str,
    search_box,
    sec,
    set_period_lock,
    st,
    supabase,
    table_has_col,
    tg_cfg,
    tg_digest,
    tg_esc,
    tg_send,
    tg_token_shape,
    timedelta,
    vn_now,
):
    # The parent navigation continues to enforce the existing access rules.
    users = load_users()
    if users is None:
        st.warning("Chưa có bảng tài khoản – chạy **SUPABASE_MIGRATION.sql** trong Supabase SQL Editor rồi tải lại trang.")
        st.stop()
    is_gd = CURRENT_USER["role"] == "Giám đốc"
    grant = ROLES if is_gd else [r for r in ROLES if r != "Giám đốc"]
    cards = [("accounts","Tài khoản",True),("roles","Phân quyền",False),("audit","Nhật ký thao tác",False),("backup","Sao lưu dữ liệu",False),("notify","📣 Thông báo",False)]
    mode = st.session_state.setdefault("ondemand_users_view", "hub")
    if mode == "hub":   # màn vào kiểu tab Báo giá (anh duyệt 05/12): bấm mới hiện nội dung
        entry_hub("users", "QUẢN TRỊ", "Người dùng",
                  new=dict(label="Xem tài khoản", hint=str(len(users)), create=False, on_click=set_view,
                           args=(st, "ondemand_users_view", "accounts")),
                  tiles=[dict(id=view, icon=icon, label=label, hint=hint, on_click=set_view,
                              args=(st, "ondemand_users_view", view))
                         for view, icon, label, hint in (
                             ("roles", "🛡", "Phân quyền", "Vai trò và khoá kỳ"),
                             ("audit", "🧾", "Nhật ký thao tác", "Xem lịch sử thay đổi"),
                             ("backup", "📦", "Sao lưu dữ liệu", "Tải bản sao dữ liệu"),
                             ("notify", "📣", "Thông báo", "Email và Telegram"),
                         )])
        return
    # Thanh mỏng duy nhất (khung T0): ← · nhãn + tên | phụ → ⋯ → chính
    _title = next((label for view, label, _ in cards if view == mode), "Tài khoản & phân quyền").replace("📣 ", "")
    st.html("""<style>.st-key-t7usr_bar{border-bottom:1px solid #1E3352;padding-bottom:8px;min-height:52px}
    .t7-uttl{display:flex;flex-direction:column;line-height:1.15;white-space:nowrap}
    .t7-uttl small{font:600 10.5px/1.3 "JetBrains Mono",Consolas,monospace;letter-spacing:1px;color:#8FD0FF;text-transform:uppercase}
    .t7-uttl b{font-size:16px;font-weight:600}</style>""")
    with st.container(key="t7usr_bar", horizontal=True, vertical_alignment="center", gap="small"):
        _ul = st.container(horizontal=True, vertical_alignment="center", gap="small", width="content")
        _ur = st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small")
    _ul.button("←", key="ondemand_users_close", on_click=set_view, args=(st, "ondemand_users_view", "hub"), help="Về màn vào Người dùng")
    _ul.markdown(f'<div class="t7-uttl"><small>Người dùng · quản trị</small><b>{_title}</b></div>', unsafe_allow_html=True)
    if mode == "notify":
        # ---------- EMAIL cảnh báo quá hạn ----------
        st.markdown('<span class="crm-eyebrow">EMAIL · CẢNH BÁO QUÁ HẠN</span>', unsafe_allow_html=True)
        _ecfg = email_cfg()
        try: _rcp = cached_query("notify_rcp", ("crm_notify_recipients",), lambda: supabase.table("crm_notify_recipients").select("*").execute().data or []); _rcp_ok = True
        except Exception: _rcp, _rcp_ok = [], False
        if not _ecfg:
            with st.expander("⚪ Chưa bật email · cách bật", expanded=False): st.info("Tạo **App Password** cho Gmail gửi (myaccount.google.com › Bảo mật › Xác minh 2 bước › Mật khẩu ứng dụng), "
                    "rồi trên Streamlit Cloud › Settings › Secrets thêm:\n\n```toml\n[email]\nsmtp_user = \"tencongty@gmail.com\"\n"
                    "smtp_password = \"<16 ký tự App Password>\"\n```\nMật khẩu để trong Secrets – KHÔNG ghi vào code.")
        else:
            _to = email_recipients(_rcp, _ecfg["to"])
            _via = "qua **Google Apps Script**" if _ecfg.get("webhook") else f"từ **{_ecfg['user']}** (`{_ecfg['host']}:{_ecfg['port']}`)"
            st.markdown(f"Gửi {_via} tới **{len(_to)}** người · gửi khi có việc **MỚI quá hạn** (đặt hàng NCC, giao hàng, "
                        "thanh toán, dự án, issue) + bản tổng hợp sáng khi đang có việc quá hạn.")
            if _shared().get("mail_err"): st.warning(f"Lần gửi gần nhất bị lỗi: {_shared()['mail_err']}")
            if st.button("📧 Gửi email thử", key="btn_mail_test", disabled=not _to):
                ok = email_send("[CRM] Email thử", f"✅ CRM gửi email OK · {vn_now():%H:%M %d/%m/%Y} · bởi {tg_esc(CURRENT_USER['full_name'])}", _to, _ecfg)
                (st.success if ok else st.error)(f"Đã gửi tới {len(_to)} người." if ok else f"Gửi KHÔNG được: {_shared().get('mail_err', '')}")
        if not _rcp_ok: st.warning("Chưa có bảng `crm_notify_recipients` – chạy SUPABASE_MIGRATION.sql để lưu danh sách email.")
        else:
            ihint(st, "Danh sách nhận email: thêm dòng ở cuối bảng · Nhận = N để tạm ngừng · tick 🗑 Xoá rồi bấm Lưu để xoá:")
            df_r = pd.DataFrame([{"id": r.get("id"), "name": safe_str(r.get("name")), "email": safe_str(r.get("email")),
                                  "active": safe_str(r.get("active")) or "Y"} for r in _rcp], columns=["id", "name", "email", "active"])
            ed_r = st.data_editor(df_r, num_rows="dynamic", hide_index=True, width="stretch", key="ed_recipients", disabled=["id"],
                                  column_order=["name", "email", "active"],
                                  column_config={"name": "Họ tên", "email": st.column_config.TextColumn("Email", width="medium"),
                                                 "active": st.column_config.SelectboxColumn("Nhận", options=["Y", "N"], width="small")})
            _ok_r = del_ok("rcp", gone(_rcp, ed_r.to_dict("records")), "người nhận")
            if st.button("💾 Lưu danh sách email", key="btn_rcp_save") and del_pass(_ok_r):
                recs = [r for r in ed_r.to_dict("records") if safe_str(r.get("name")) or safe_str(r.get("email"))]   # dòng trống: bỏ qua
                bad = [safe_str(r.get("email")) for r in recs if safe_str(r.get("email")) and not EMAIL_RE.match(safe_str(r.get("email")))]
                miss = [safe_str(r.get("name")) for r in recs if not safe_str(r.get("email"))]
                if bad: st.error(f"Email sai định dạng: {', '.join(bad)}")
                elif miss: st.error(f"Thiếu email cho: {', '.join(miss)} – nhập email hoặc tick 🗑 Xoá dòng đó.")
                else:
                    ins, upd, dels = diff_rows(_rcp, recs, ["name", "email", "active"])
                    if ins: db_insert("crm_notify_recipients", [dict(x, email=safe_str(x.get("email")).lower(), active=safe_str(x.get("active")) or "Y") for x in ins])
                    for rid, pay in upd: db_update("crm_notify_recipients", pay, "id", rid)
                    if dels: supabase.table("crm_notify_recipients").delete().in_("id", dels).execute()
                    st.session_state["_msg_users"] = "Đã lưu danh sách email."; rerun_local(st)
        st.divider()
        st.markdown('<span class="crm-eyebrow">TELEGRAM</span>', unsafe_allow_html=True)
        _cfg = tg_cfg(); _sh = _shared()
        if not _cfg:
            with st.expander("⚪ Chưa bật Telegram · cách bật", expanded=False): st.info("Trên Streamlit Cloud › Settings › Secrets thêm:\n\n"
                    "```toml\n[telegram]\nbot_token = \"<token bot từ @BotFather>\"\nchat_id = \"<ID nhóm, dạng -100…>\"\n"
                    "digest_hour = 8        # giờ gửi bản tổng hợp mỗi sáng\nquiet = \"21-7\"         # không gửi từ 21h đến 7h\n```\n"
                    "Thêm bot vào nhóm Telegram của team trước. Token để trong Secrets – KHÔNG ghi vào code.")
        else:
            _t = _sh.get("tg_thread")
            st.markdown(f"Nhóm nhận tin: **…{_cfg[1][-4:]}** · Tổng hợp mỗi sáng lúc **{_cfg[2]}h** · Không gửi **{_cfg[3][0]}h–{_cfg[3][1]}h** · "
                        f"Luồng gửi: **{'đang chạy' if _t and _t.is_alive() else 'chưa chạy'}** · "
                        f"Đang chờ gộp: **{len(_sh.get('tg_q', {}))}** cập nhật")
            st.caption(f"Token trong Secrets: {tg_token_shape(_cfg[0])}")
            if _sh.get("tg_err"): st.warning(f"Lần gửi Telegram gần nhất bị lỗi: {_sh['tg_err']}")
            if _sh.get("tg_db") is False:
                st.warning("Chưa có bảng `crm_notify_log` – chống gửi trùng chỉ nhớ đến khi khởi động lại server. Chạy SUPABASE_MIGRATION.sql.")
            note("Cách gửi: mọi thay đổi (PO mới, đổi trạng thái giao, dự án, issue) được GỘP thành 1 tin sau 2 phút yên (chậm nhất 10 phút). "
                       "Việc quá hạn báo 1 lần lúc mới quá hạn; sáng nào cũng có 1 tin tổng hợp. Mở app bao nhiêu lần cũng không gửi thêm.")
            c1, c2, c3 = st.columns(3)
            if c1.button("📨 Gửi tin thử", key="btn_tg_test", width="stretch"):
                ok = tg_send(f"✅ CRM kết nối Telegram OK · {vn_now():%H:%M %d/%m/%Y} · gửi bởi {tg_esc(CURRENT_USER['full_name'])}", _cfg)
                (st.success if ok else st.error)("Đã gửi – xem nhóm Telegram." if ok else f"Gửi KHÔNG được: {_shared().get('tg_err', '')}")
            _dg = tg_digest(_tg_load(_raw_supabase), vn_now().date())[0]
            if c2.button("☀️ Gửi bản tổng hợp ngay", key="btn_tg_digest", width="stretch"):
                ok = tg_send(_dg, _cfg)
                (st.success if ok else st.error)("Đã gửi bản tổng hợp." if ok else "Gửi KHÔNG được.")
            with c3.popover("👁 Xem trước bản tổng hợp", width="stretch"):
                st.markdown(re.sub(r"</?i>", "_", re.sub(r"</?b>", "**", _dg)).replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&").replace("\n", "  \n"))
    if mode == "accounts":
        if st.session_state.get("_msg_users"): st.success(st.session_state.pop("_msg_users"))
        df_u = pd.DataFrame([{"Tên đăng nhập": u.get("username"), "Họ tên": safe_str(u.get("full_name")), "Vai trò": u.get("role"),
                              "Hoạt động": safe_str(u.get("active")) != "N", "Đăng nhập gần nhất": safe_str(u.get("last_login"))} for u in users],
                            columns=["Tên đăng nhập", "Họ tên", "Vai trò", "Hoạt động", "Đăng nhập gần nhất"])
        df_u.insert(0, DEL_COL, False)
        _u_new, _u_more, _u_save = (_ur.container(width="content") for _ in range(3))   # phụ → ⋯ → chính
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):   # lọc hiển thị (chỉ UI, anh duyệt 05/12)
            _uq = search_box("usr_q", "Tìm tên đăng nhập, họ tên")
            _n_lock = int((~df_u["Hoạt động"]).sum())
            _chips = ["Tất cả", *ROLES, "Đang khoá"]
            _cnt = {"Tất cả": len(df_u), "Đang khoá": _n_lock, **{r: int((df_u["Vai trò"] == r).sum()) for r in ROLES}}
            _uf = st.pills("Lọc vai trò", _chips, default="Tất cả", key="usr_role", label_visibility="collapsed",
                           format_func=lambda c: f"{c} {_cnt.get(c, 0)}") or "Tất cả"
        _mask = pd.Series(True, index=df_u.index)
        if _uq.strip():
            _k = norm_key(_uq)
            _mask &= df_u.apply(lambda r: _k in norm_key(f"{r['Tên đăng nhập']} {r['Họ tên']}"), axis=1)
        if _uf == "Đang khoá": _mask &= ~df_u["Hoạt động"]
        elif _uf != "Tất cả": _mask &= df_u["Vai trò"] == _uf
        _fkey = f"{norm_key(_uq)}|{_uf}" if (_uq.strip() or _uf != "Tất cả") else ""
        df_u = df_u[_mask].reset_index(drop=True)
        ed_u = st.data_editor(df_u, hide_index=True, width="stretch",
                              key=f"ed_users_{st.session_state.get('ver_users', 0)}" + (f"_{abs(hash(_fkey))}" if _fkey else ""),
                              disabled=["Tên đăng nhập", "Đăng nhập gần nhất"],
                              column_config={DEL_COL: st.column_config.CheckboxColumn("🗑 Xoá", width="small",
                                                 help="Xoá hẳn tài khoản (nhật ký cũ vẫn giữ tên). Muốn tạm ngừng thì bỏ tick 'Hoạt động'."),
                                             "Vai trò": st.column_config.SelectboxColumn(options=ROLES, required=True),
                                             "Hoạt động": st.column_config.CheckboxColumn(help="Bỏ tick = khóa tài khoản (không xóa để giữ nhật ký)")})
        _ok_u = del_ok("users", sum(is_true(r.get(DEL_COL)) for r in ed_u.to_dict("records")), "tài khoản")
        if _u_save.button("💾 Lưu", key="btn_save_users", type="primary", help="Lưu thay đổi tài khoản") and del_pass(_ok_u):
            old = {u["username"]: u for u in users}; errs, changes, dels = [], [], []
            for r in ed_u.to_dict("records"):
                o = old.get(r["Tên đăng nhập"])
                if not o: continue
                if is_true(r.get(DEL_COL)):
                    if o["username"] == CURRENT_USER["username"]: errs.append("Không tự xoá tài khoản của chính mình")
                    elif not is_gd and o.get("role") == "Giám đốc": errs.append(f"{o['username']}: chỉ Giám đốc xoá được Giám đốc")
                    else: dels.append(o["username"])
                    continue
                pay = {}
                if safe_str(r["Họ tên"]) != safe_str(o.get("full_name")): pay["full_name"] = safe_str(r["Họ tên"])
                if r["Vai trò"] != o.get("role"):
                    if not is_gd and "Giám đốc" in (r["Vai trò"], o.get("role")): errs.append(f"{o['username']}: chỉ Giám đốc đổi được vai trò Giám đốc")
                    else: pay["role"] = r["Vai trò"]
                act = "Y" if is_true(r["Hoạt động"]) else "N"
                if act != ("N" if safe_str(o.get("active")) == "N" else "Y"):
                    if o["username"] == CURRENT_USER["username"]: errs.append("Không tự khóa tài khoản của chính mình")
                    elif not is_gd and o.get("role") == "Giám đốc": errs.append(f"{o['username']}: chỉ Giám đốc khóa được Giám đốc")
                    else: pay["active"] = act
                if pay: changes.append((o["username"], pay))
            after = {u["username"]: dict(u, **dict(changes).get(u["username"], {})) for u in users if u["username"] not in dels}
            if not any(a.get("role") == "Giám đốc" and safe_str(a.get("active")) != "N" for a in after.values()):
                errs.append("Phải còn ít nhất 1 Giám đốc đang hoạt động")
            if errs: st.error("Chưa lưu:\n\n" + "\n".join(f"- {e}" for e in errs))
            else:
                for un in dels:
                    supabase.table("crm_users").delete().eq("username", un).execute()
                    try: supabase.table("crm_sessions").delete().eq("username", un).execute()
                    except Exception: pass
                    audit("xoá tài khoản", "crm_users", un)
                for un, pay in changes:
                    db_update("crm_users", pay, "username", un)
                    if pay.get("active") == "N":   # khóa -> đăng xuất mọi phiên của người đó
                        try: supabase.table("crm_sessions").delete().eq("username", un).execute()
                        except Exception: pass
                st.session_state["_msg_users"] = f"Đã lưu {len(changes)} tài khoản" + (f", xoá {len(dels)}: {', '.join(dels)}." if dels else ".")
                st.session_state["ver_users"] = st.session_state.get("ver_users", 0) + 1; rerun_local(st)
        # 22/11 Progressive Disclosure: 2 form phụ thu vào nút popover (form/key giữ nguyên)
        c_new, c_rs = _u_new.popover("＋ Thêm tài khoản"), _u_more.popover("⋯", help="Đặt lại mật khẩu")
        with c_rs: st.markdown("**🔑 Đặt lại mật khẩu**")
        with c_new:
            with st.form("f_new_user", clear_on_submit=True):
                _f1, _f2 = st.columns(2); _f3, _f4 = st.columns(2)   # 17/11: 2 cột để tab vừa 1 màn
                un = _f1.text_input("Tên đăng nhập", help="Chữ thường không dấu, số, . _ - (3–30 ký tự)").strip().lower()
                fn = _f2.text_input("Họ tên"); rl = _f3.selectbox("Vai trò", grant, index=grant.index("Sales"))
                p1 = _f4.text_input("Mật khẩu ban đầu (≥ 8 ký tự)", type="password")
                if st.form_submit_button("Tạo tài khoản", type="primary"):
                    if not re.fullmatch(r"[a-z0-9._-]{3,30}", un): st.error("Tên đăng nhập 3–30 ký tự: chữ thường không dấu, số, . _ -")
                    elif any(safe_str(u.get("username")).lower() == un for u in users): st.error(f"'{un}' đã có.")
                    elif len(p1) < 8: st.error("Mật khẩu cần ít nhất 8 ký tự.")
                    else:
                        db_insert("crm_users", [{"username": un, "full_name": fn or un, "role": rl, "pw_hash": hash_pw(p1), "active": "Y"}])
                        st.session_state["_msg_users"] = f"Đã tạo {un} ({rl}). Gửi tên đăng nhập + mật khẩu ban đầu cho người dùng, nhắc đổi mật khẩu."
                        st.session_state["ver_users"] = st.session_state.get("ver_users", 0) + 1; rerun_local(st)
        with c_rs:
            with st.form("f_reset_pw", clear_on_submit=True):
                _r1, _r2 = st.columns(2)
                who = _r1.selectbox("Tài khoản", [u["username"] for u in users if is_gd or u.get("role") != "Giám đốc"])
                p2 = _r2.text_input("Mật khẩu mới (≥ 8 ký tự)", type="password")
                if st.form_submit_button("Đặt lại mật khẩu"):
                    if len(p2) < 8: st.error("Mật khẩu cần ít nhất 8 ký tự.")
                    else:
                        db_update("crm_users", {"pw_hash": hash_pw(p2)}, "username", who)
                        try: supabase.table("crm_sessions").delete().eq("username", who).execute()
                        except Exception: pass
                        st.toast(f"Đã đặt lại mật khẩu cho {who} (các phiên đang mở của {who} bị đăng xuất).", icon="✅")
    if mode == "roles":
        st.dataframe(pd.DataFrame([{"Vai trò": r, "Được vào trang": ", ".join(ROLE_PAGES[r]),
                                    "Thấy giá vốn": "✓" if can("see_cost", r) else "—", "Thấy giá bán / doanh số": "✓" if can("see_price", r) else "—",
                                    "Quản lý người dùng": "✓" if can("manage_users", r) else "—", "Xóa / reset dữ liệu": "✓" if can("danger", r) else "—"}
                                   for r in ROLES]), hide_index=True, width="stretch")
        note("Lãi / biên lãi / GAP suy ra được giá vốn và giá bán → ẩn cùng: Kế toán không thấy lãi, Admin không thấy doanh số, lãi, GAP.")
        # T06 KHÓA KỲ: chỉ Giám đốc đặt / mở. Chặn tạo / sửa / xóa PO khách, PO NCC, HĐ & thu, trả NCC đã trả, chi phí, tờ khai HQ
        _lk = period_lock()
        with _ur.popover(f"🔒 Khoá kỳ: {'đến ' + _lk.strftime('%d/%m/%Y') if _lk else 'đang mở'}"):
            note("Chứng từ có ngày ≤ ngày khóa không tạo / sửa / xóa được: PO khách & PO NCC (ngày PO), hóa đơn (ngày HĐ), "
                       "thu tiền (ngày thu), trả NCC đã trả (ngày trả), chi phí công ty (ngày chi), tờ khai HQ (ngày tờ khai).")
            if can("lock_period"):
                _c1, _c2, _c3 = st.columns([2, 1, 1])
                _nd = _c1.date_input("Khóa đến hết ngày", value=_lk or vn_now().date().replace(day=1) - timedelta(days=1), format="DD/MM/YYYY", key="lock_day")
                if _c2.button("Khóa kỳ", key="btn_lock_period", type="primary"):
                    try: set_period_lock(_nd); st.toast(f"Đã khóa kỳ đến {_nd:%d/%m/%Y}.", icon="✅"); st.rerun()
                    except Exception as e: st.error(f"Chưa khóa được: {str(e)[:200]} (đã chạy sql/20261113_khoa_ky.sql chưa?)")
                if _lk and _c3.button("Mở khóa", key="btn_unlock_period"):
                    try: set_period_lock(None); st.toast("Đã mở khóa kỳ.", icon="✅"); st.rerun()
                    except Exception as e: st.error(f"Chưa mở được: {str(e)[:200]}")
            else: st.caption("Chỉ Giám đốc đặt / mở khóa.")
        if can("approve_quote") and table_has_col(QA.SETTINGS_TABLE, "key") and table_has_col(QA.APPROVAL_TABLE, "sig"):
            with _ur.popover("⋯", help="Duyệt báo giá lãi thấp (MISA M24-01)"):
                st.markdown("**🟡 Duyệt báo giá lãi thấp (MISA M24-01)**")
                _qc = qa_cfg()
                _en = st.toggle("Bật: báo giá lãi dưới ngưỡng phải Giám đốc duyệt trước khi xuất file / chuyển PO", value=_qc["enabled"], key="qa_set_en")
                _mp = st.number_input("Ngưỡng % lãi", value=float(_qc["min_pct"]), step=0.5, key="qa_set_pct")
                _sc = st.radio("Xét theo", ["total", "line"], index=0 if _qc["scope"] == "total" else 1, horizontal=True, key="qa_set_scope",
                               format_func=lambda x: "% lãi tổng báo giá" if x == "total" else "Bất kỳ dòng nào")
                if st.button("💾 Lưu cấu hình duyệt", key="qa_set_save"):
                    _have = {safe_str(r.get("key")) for r in read_table_cached(QA.SETTINGS_TABLE)}
                    for _k, _v in (("quote_approval_enabled", "true" if _en else "false"), ("quote_approval_min_pct", f"{_mp:g}"), ("quote_approval_scope", _sc)):
                        if _k in _have: db_update(QA.SETTINGS_TABLE, {"value": _v}, "key", _k)
                        else: db_insert(QA.SETTINGS_TABLE, [{"key": _k, "value": _v}])
                    audit("Cấu hình duyệt báo giá", QA.SETTINGS_TABLE, f"bật={_en} · ngưỡng={_mp:g}% · xét={_sc}")
                    st.toast("Đã lưu cấu hình duyệt báo giá.", icon="✅"); st.rerun()
    if mode == "audit":
        audit_flush()
        try: logs = cached_query("audit2000", ("crm_audit",), lambda: supabase.table("crm_audit").select("*").order("id", desc=True).limit(2000).execute().data or [])
        except Exception: logs = []
        f1, f2, f3 = st.columns(3)
        fu = f1.selectbox("Người dùng", ["Tất cả"] + sorted({safe_str(l.get("username")) for l in logs}), key="aud_user")
        ft = f2.selectbox("Bảng", ["Tất cả"] + sorted({safe_str(l.get("tbl")) for l in logs if safe_str(l.get("tbl"))}), key="aud_tbl")
        with f3: fq = search_box("aud_q", "Nội dung nhật ký")   # 15/11: gõ ở 🔍 chung
        rows = [l for l in logs if (fu == "Tất cả" or safe_str(l.get("username")) == fu) and (ft == "Tất cả" or safe_str(l.get("tbl")) == ft)
                and (not fq or norm_key(fq) in norm_key(f"{l.get('action')} {l.get('detail')}"))]
        st.dataframe(pd.DataFrame([{"Lúc": l.get("ts"), "Người": l.get("username"), "Vai trò": l.get("role"), "Thao tác": l.get("action"),
                                    "Bảng": l.get("tbl"), "Chi tiết": l.get("detail")} for l in rows[:500]]), hide_index=True, width="stretch", height=420)
        st.caption(f"{len(rows)} dòng (hiện 500 gần nhất). Nhật ký ghi tự động mọi lệnh thêm / sửa / xóa dữ liệu, đăng nhập, đăng xuất.")
    if mode == "backup":
        note("Supabase gói Free KHÔNG tự sao lưu. Nên tải bản sao lưu ít nhất 1 lần/tuần và cất ở nơi an toàn (Drive / ổ cứng ngoài).")
        BK_TABLES = ["crm_customers", "crm_suppliers", "crm_items", "crm_item_aliases", "crm_purchases", "crm_quotations_log", "db_customer_orders",
                     "db_supplier_orders", "crm_shared_history", "crm_tracking", "crm_payments", "crm_code_registry", "crm_sales_targets",
                     "crm_projects", "crm_project_tasks", "crm_project_costs", "crm_issues", "crm_sales_assignments", "crm_misa_stock",
                     "crm_templates", "crm_users", "crm_audit", "crm_project_items", "crm_project_logs", "crm_po_follow", "crm_quote_outcomes",
                     "crm_notify_recipients", "crm_import_data", "crm_repair_jobs", "crm_po_files", "crm_po_archive", "crm_progress_events", "crm_shipments", "crm_shipment_lines", "crm_target_prices"]
        if _ur.button("📦 Tạo file sao lưu", key="btn_backup", type="primary", help="Excel, mỗi bảng 1 sheet"):
            out, n_rows = io.BytesIO(), 0
            with pd.ExcelWriter(out) as xw:
                for t in BK_TABLES:
                    try: rows = _read_table(t)
                    except Exception: continue
                    df_b = pd.DataFrame(rows)
                    if t == "crm_users" and "pw_hash" in df_b.columns: df_b = df_b.drop(columns=["pw_hash"])   # không xuất mật khẩu băm
                    df_b.to_excel(xw, sheet_name=t[:31], index=False); n_rows += len(df_b)
            audit("sao lưu dữ liệu", "", f"{n_rows} dòng")
            st.download_button(f"⬇️ Tải sao lưu ({n_rows:,} dòng)", out.getvalue(), f"CRM_BACKUP_{datetime.now():%Y%m%d_%H%M}.xlsx", key="dl_backup")
