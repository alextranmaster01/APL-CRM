from crm_action_hub import set_view, show_hub, data_hub, data_detail_head
from crm_tab_fragment import crm_tab_fragment, rerun_local

@crm_tab_fragment
def render(
    entry_hub,
    ADMIN_PASS,
    CURRENT_USER,
    ENTITIES,
    IMPORT_DATA_HEAD,
    PARTNER_CODE_RE,
    PARTNER_FORM_KH,
    PARTNER_FORM_NCC,
    PARTNER_LABEL,
    SKU_PREFIX,
    action_bar,
    audit,
    autonumber_edited,
    build_alias_index,
    can,
    cleared,
    collections,
    customer_province,
    datetime,
    db_insert,
    db_insert_each,
    db_update,
    del_ok,
    del_pass,
    derive_short_name,
    entity_quote_records,
    fetch_all_rows,
    fetch_google_sheet_xlsx,
    fill_entity_quote,
    find_item_dups,
    find_partner_dups,
    fmt_num,
    grid_row,
    io,
    is_true,
    load_data,
    load_sales_assignments,
    match_customer_name,
    next_sku,
    norm_key,
    note,
    paged_df,
    panel_cb,
    paste_pick,
    paste_pick_note,
    pay_term_error,
    pd,
    pick_col,
    plan_partner_codes,
    plan_quote_save,
    po_customer_identity,
    price_history_records,
    target_price_records,
    re,
    read_code_file,
    read_entity_quote_file,
    read_import_data,
    read_misa_partner_list,
    read_misa_stock,
    read_partner_file,
    read_price_history,
    render_misa_reconcile,
    render_sales_assign,
    render_stock_count,
    reset_box,
    safe_fname,
    safe_str,
    sales_of,
    sales_periods,
    sales_user_names,
    scan_item_dups,
    scan_partner_dups,
    search_box,
    sec,
    sel_slot,
    selection_bar,
    set_ticks,
    st,
    stock_anomalies,
    stock_reconcile,
    subtabs,
    supabase,
    ticks_all,
    time,
    to_float,
    upload_to_drive_simple,
    used_codes,
    vat_opt,
    verify_password,
    xlsx_bytes,
    _master_lock=None,      # 04/12 chống ghi đè đồng thời
    changed_fields=None,
    _read_table=None,
):
    # Reset TOÀN BỘ Master data (khách, NCC, mã hàng + bí danh, giá cũ import, tồn kho MISA, template, import data) – không đụng
    # báo giá / PO / tracking và sổ mã kín. Mỗi tab còn có nút Reset riêng.
    # 17/11: Reset toàn bộ Master data nằm trong nút 🗑 Reset data dùng chung (cuối menu trái), chọn tab 'Master data'.
    # 22/11 anh Alex: gộp IMPORT MISA / TEMPLATE / IMPORT DATA vào 1 tab "IMPORT" (tab con) – nội dung + key bên trong giữ nguyên.
    from erp_web_grid_embed import render as render_web_grid   # LOCAL SERVER: Web Grid (FastAPI :8000); "Bản cũ" = tab Streamlit gốc
    if render_web_grid(st, "master", "master"):
        return
    mode = st.session_state.setdefault("master_view_mode", "hub")
    from t6_ui import t6_head, t6_box
    _md_set = lambda m: panel_cb("master_view_mode", m)
    _rows_kh, _rows_ncc, _rows_sku = fetch_all_rows("crm_customers"), fetch_all_rows("crm_suppliers"), fetch_all_rows("crm_items")
    _nocode_kh = sum(1 for r in _rows_kh if not safe_str(r.get("cust_code")))
    _nocode_ncc = sum(1 for r in _rows_ncc if not safe_str(r.get("supp_code")))
    _nosync = sum(1 for r in _rows_sku if safe_str(r.get("source")) == "CRM" and safe_str(r.get("misa_synced")) != "Y")
    if mode == "hub":
        entry_hub("md", "MASTER DATA", "Danh mục gốc",
                  new=dict(label="Xem khách hàng", hint=f"{len(_rows_kh)} khách", create=False, on_click=_md_set("customers")),
                  tiles=[
                      dict(id="supp", icon="🏭", label="Nhà cung cấp", hint="Danh mục NCC", count=len(_rows_ncc), on_click=_md_set("suppliers")),
                      dict(id="sku", icon="🏷", label="Mã hàng (SKU)", hint="Danh mục mã hàng", count=len(_rows_sku),
                           warn=f"{_nosync} chưa lên MISA" if _nosync else None, on_click=_md_set("skus")),
                      dict(id="imp", icon="📥", label="Nhập dữ liệu", hint="Tồn kho MISA, biểu mẫu, mã HS", on_click=_md_set("import")),
                      dict(id="old", icon="🕘", label="Giá cũ", hint="Giá đã báo trước khi dùng ERP", on_click=_md_set("old_prices")),
                      dict(id="tgt", icon="🎯", label="Giá target", hint="Giá mục tiêu theo khách", on_click=_md_set("targets")),
                  ])
        return
    # Thanh mỏng duy nhất: ← · nhãn/tên · mục (tab con) · tìm  |  phụ → ⋯ → Lưu → ⬇ Excel
    _MD_TABS = {"customers": "Khách hàng", "suppliers": "Nhà cung cấp", "skus": "Mã hàng", "old_prices": "Giá cũ", "targets": "Giá target", "import": "Import"}
    _md_l, _md_r = action_bar("md_head")
    _md_title, _md_sub, _md_warn = {
        "customers": ("Khách hàng", f"{len(_rows_kh)}", f"{_nocode_kh} chưa mã kín" if _nocode_kh else ""),
        "suppliers": ("Nhà cung cấp", f"{len(_rows_ncc)}", f"{_nocode_ncc} chưa mã kín" if _nocode_ncc else ""),
        "skus": ("Mã hàng (SKU)", f"{len(_rows_sku)}", f"{_nosync} chưa lên MISA" if _nosync else ""),
    }.get(mode, ({"old_prices": "Giá cũ", "targets": "Giá target", "import": "Import dữ liệu"}.get(mode, "Master data"), "", ""))
    t6_head(st, _md_l, "md", "MASTER DATA", _md_title, _md_sub, _md_warn, on_back=_md_set("hub"))
    st.session_state["_md_tab"] = _MD_TABS.get(mode, "Khách hàng")
    _md_l.radio("Mục master data", list(_MD_TABS.values()), key="_md_tab", horizontal=True, label_visibility="collapsed",
                on_change=lambda: st.session_state.update(master_view_mode={v: k for k, v in _MD_TABS.items()}[st.session_state["_md_tab"]]))
    _md_slots = lambda: tuple(_md_r.container(width="content", horizontal=True, gap="small") for _ in range(4))
    _sku_ui = {}
    PARTNER_COLS = ["no", "short_name", "eng_name", "vn_name", "address_1", "address_2", "contact_person", "director",
                    "phone", "fax", "tax_code", "destination", "payment_term"]

    def render_code_file(table, key, kind, rows, code_col):
        """Cấp mã kín hàng loạt từ file Excel (Mục CRM | Tên công ty | Mã kín) + tải bảng mã hiện tại."""
        who = "khách" if kind == "KH" else "NCC"
        if True:   # (nằm trong panel '⋯ Công cụ › Cấp mã kín từ Excel'; nút tải bảng mã ở menu ⋯)
            note("File gồm cột **Mục CRM** (tên viết tắt; nhiều tên cách dấu phẩy → chung mã + đuôi -1, -2), **Tên công ty**, **Mã kín** "
                       f"(đủ {'CHE482' if kind == 'KH' else 'SKM305'}, hoặc chỉ `{'CHE' if kind == 'KH' else 'SKM'}###` để app tự cấp 3 số).")
            f = st.file_uploader("File mã kín (.xlsx)", type=["xlsx"], key=f"codefile_{key}")
            if not f: return
            c1, c2 = st.columns(2)
            ow = c1.checkbox("Đổi cả mục đang có mã khác", key=f"code_ow_{key}")
            cr = c2.checkbox(f"Tạo mới {who} chưa có trong CRM", value=True, key=f"code_new_{key}")
            data = f.getvalue()
            sig = (hash(data), ow, cr, len(rows))
            if st.session_state.get(f"_codeplan_{key}", (None,))[0] != sig:   # giữ nguyên số đã bốc giữa các lần rerun
                reg = fetch_all_rows("crm_code_registry")
                owners = {safe_str(r.get("code")).upper(): safe_str(r.get("owner")) for r in reg if safe_str(r.get("kind")) == kind}
                owners.update({safe_str(r.get(code_col)).upper(): safe_str(r.get("short_name")) for r in rows if safe_str(r.get(code_col))})
                try: fr = read_code_file(data)
                except Exception as e: st.error(f"Không đọc được file: {e}"); return
                st.session_state[f"_codeplan_{key}"] = (sig, plan_partner_codes(fr, rows, kind, used_codes(kind), owners, ow, cr))
            plan, errors, notes = st.session_state[f"_codeplan_{key}"][1]
            for n in notes: st.info(n)
            if errors:
                st.error("❌ File có lỗi – sửa rồi upload lại (chưa ghi gì):\n\n" + "\n".join(f"- {e}" for e in errors)); return
            todo = [p for p in plan if p["action"] == "cấp mã" or p["action"].startswith(("đổi", "tạo"))]
            st.dataframe(pd.DataFrame(plan).drop(columns=["id"]).rename(columns={"short_name": "Mục CRM", "company": "Tên công ty", "old": "Mã cũ",
                                                                                 "new": "Mã kín", "action": "Việc"}), hide_index=True, width="stretch")
            st.write(f"Sẽ ghi **{len(todo)}** mục (giữ nguyên {sum(p['action'] == 'giữ nguyên' for p in plan)}, "
                     f"bỏ qua {sum(p['action'].startswith('bỏ qua') for p in plan)}).")
            if todo and st.button(f"✅ ÁP DỤNG MÃ ({len(todo)} mục)", key=f"apply_codes_{key}"):
                with _master_lock():   # 04/12: sổ mã đọc thẳng DB trong khóa (cùng khóa với cấp mã / thêm mới)
                    reg_have = {safe_str(r.get("code")).upper() for r in _read_table("crm_code_registry") if safe_str(r.get("kind")) == kind}
                    new_reg = [{"code": p["new"], "kind": kind, "owner": p["short_name"]} for p in todo if p["new"] not in reg_have]
                    for k in range(0, len(new_reg), 200): db_insert("crm_code_registry", new_reg[k:k + 200])
                    creates = [{"short_name": p["short_name"], "eng_name": p["company"], "vn_name": p["company"], code_col: p["new"]} for p in todo if p["id"] is None]
                    if creates: db_insert(table, creates)
                    for p in todo:
                        if p["id"] is not None: db_update(table, {code_col: p["new"]}, "id", p["id"])
                st.session_state[f"_msg_{key}"] = (f"✅ Đã áp dụng mã kín cho {len(todo)} mục (tạo mới {len(creates)}). "
                                                   "Từ giờ chứng từ gửi NCC dùng mã này thay tên thật.")
                st.session_state.pop(f"_codeplan_{key}", None)
                st.session_state[f"ver_{key}"] = st.session_state.get(f"ver_{key}", 0) + 1
                rerun_local(st)

    def render_partner_master(table, title, key, kind="KH"):
        who = "khách hàng" if kind == "KH" else "nhà cung cấp"
        code_col = "cust_code" if kind == "KH" else "supp_code"
        extra = [code_col, "misa_code"] + (["is_epe", "province"] if kind == "KH" else [])
        rows = fetch_all_rows(table)
        df = pd.DataFrame(rows)
        if df.empty: df = pd.DataFrame(columns=["id"] + PARTNER_COLS + extra)
        data_cols = [c for c in df.columns if c not in ("id", "created_at")]
        for c in PARTNER_COLS + extra:
            if c not in data_cols: data_cols.append(c); df[c] = ""
        form = PARTNER_FORM_KH if kind == "KH" else PARTNER_FORM_NCC        # thứ tự cột = FORM MỚI, cột khác (địa chỉ 2, nơi giao…) sau
        for f, _ in form:
            if f not in data_cols: data_cols.append(f); df[f] = ""
        data_cols = [f for f, _ in form if f in data_cols] + [c for c in data_cols if c not in dict(form)]
        df = df.sort_values("id") if "id" in df.columns and df["id"].notna().all() and len(df) else df
        df_edit = df[["id"] + data_cols].copy()
        for c in data_cols: df_edit[c] = df_edit[c].apply(safe_str)
        if "is_epe" in df_edit.columns: df_edit["is_epe"] = df_edit["is_epe"].apply(lambda v: v.upper() in ("Y", "YES", "TRUE", "1", "X"))
        # Tỉnh/thành trống -> tự điền từ địa chỉ công ty (giống cách Dashboard tính; đổi địa chỉ là tỉnh tự đổi theo).
        # Không ghi DB lúc mở trang (150 dòng × 0,5 s); chỉ tỉnh người dùng SỬA TAY mới được lưu.
        if kind == "KH":
            blank = df_edit["province"] == ""
            if blank.any(): df_edit.loc[blank, "province"] = df_edit[blank].apply(lambda r: customer_province(r.to_dict()), axis=1)
        n_nocode = int((df_edit[code_col] == "").sum())
        if st.session_state.get(f"_msg_{key}"): st.toast(st.session_state.pop(f"_msg_{key}"), icon="✅")

        # 05/12 T6: tiêu đề + đếm nằm trên thanh mỏng chung (t6_head); help cũ giữ ở dòng chú thích dưới bảng
        def _add_partner(rec, code):
            with _master_lock():   # 04/12: kiểm trùng tên / mã trên dữ liệu đọc thẳng DB trong khóa rồi mới ghi (10 người bấm Thêm cùng lúc -> 1 dòng)
                if rec["short_name"].upper() in {safe_str(r.get("short_name")).upper() for r in _read_table(table)}:
                    st.error(f"'{rec['short_name']}' vừa được người khác thêm."); return
                if code and code.upper() in {safe_str(r.get("code")).upper() for r in _read_table("crm_code_registry") if safe_str(r.get("kind")) == kind}:
                    st.error(f"Mã {code} vừa được người khác dùng."); return
                db_insert(table, [rec])
                if code: db_insert("crm_code_registry", [{"code": code, "kind": kind, "owner": rec["short_name"]}])
            st.session_state[f"_msg_{key}"] = f"Đã thêm {rec['short_name']}" + (f" (mã kín {code})" if code else "")
            st.session_state[f"ver_{key}"] = st.session_state.get(f"ver_{key}", 0) + 1; rerun_local(st)

        _ra, _rm, _rs, _rx = _md_slots()
        with _ra:
            with _md_l: q = search_box(f"q_{key}", f"Tìm {who}…")
            with st.popover("＋ Thêm", help=f"Thêm {who} mới"):
                with st.form(f"f_add_{key}", clear_on_submit=True):
                    a_short = st.text_input("Tên viết tắt *"); a_eng = st.text_input("Tên công ty (tiếng Anh)"); a_vn = st.text_input("Tên công ty (tiếng Việt)")
                    a_tax = st.text_input("Mã số thuế"); a_addr = st.text_input("Địa chỉ")
                    a_code = st.text_input("Mã kín khách hàng" if kind == "KH" else "Mã kín nhà cung cấp")
                    if st.form_submit_button("Thêm", type="primary"):
                        if not a_short.strip(): st.error("Cần tên viết tắt.")
                        elif a_short.strip().upper() in {safe_str(r.get("short_name")).upper() for r in rows}: st.error(f"'{a_short}' đã có.")
                        else:
                            code = a_code.strip()
                            if code and code.upper() in used_codes(kind): st.error(f"Mã {code} đã được dùng.")
                            else:
                                rec = {"short_name": a_short.strip(), "eng_name": a_eng.strip(), "vn_name": a_vn.strip(), "tax_code": a_tax.strip(),
                                       "address_1": a_addr.strip(), code_col: code}
                                dups = find_partner_dups(rec, rows)      # T07: chặn trùng MST/tên, tên gần giống -> chờ xác nhận
                                if any(lv == "block" for lv, _, _ in dups):
                                    st.error("⛔ Không thêm – có thể trùng: " + "; ".join(f"**{safe_str(r.get('short_name'))}** ({why})" for lv, why, r in dups if lv == "block"))
                                elif dups: st.session_state[f"_dup_{key}"] = {"rec": rec, "code": code, "dups": [(why, safe_str(r.get("short_name"))) for _, why, r in dups]}
                                else: _add_partner(rec, code)
            if st.session_state.get(f"_dup_{key}"):
                pend = st.session_state[f"_dup_{key}"]
                st.warning(f"⚠️ {pend['rec']['short_name']} gần giống: " + "; ".join(f"**{n}** ({why})" for why, n in pend["dups"][:5]))
                c_ok, c_no = st.columns(2)
                if c_ok.button("Vẫn là bên KHÁC, thêm", key=f"dup_ok_{key}"): st.session_state.pop(f"_dup_{key}"); audit("dup_override", table, f"{pend['rec']['short_name']} ~ " + ", ".join(n for _, n in pend["dups"][:5])); _add_partner(pend["rec"], pend["code"])
                if c_no.button("Huỷ", key=f"dup_no_{key}"): st.session_state.pop(f"_dup_{key}"); rerun_local(st)
            with _rm.popover("⋯", help="Nhập / xuất hàng loạt · mã kín · rà trùng"):
                st.button("🔐 Cấp mã kín từ file Excel", key=f"tool_codes_{key}", width="stretch", on_click=panel_cb(f"_panel_{key}", "codes"))
                st.button(f"📥 Import danh sách {who} từ Excel", key=f"tool_imp_{key}", width="stretch", on_click=panel_cb(f"_panel_{key}", "import"))
                st.button(f"🔎 Rà trùng {who}", key=f"tool_dups_{key}", width="stretch", on_click=panel_cb(f"_panel_{key}", "dups"),
                          help="Liệt kê nhóm nghi trùng (cùng MST / tên lõi) – chỉ xem, không tự gộp")
                if kind == "KH":
                    st.button("👤 Gán Sales phụ trách", key=f"tool_sales_{key}", width="stretch", on_click=panel_cb(f"_panel_{key}", "sales"),
                              help="Gán / đổi Sales phụ trách nhiều khách cùng lúc – lưu lịch sử từ ngày nào đến ngày nào")
                have = sorted([r for r in rows if safe_str(r.get(code_col))], key=lambda r: safe_str(r.get(code_col)))
                if have:
                    _codes_df = pd.DataFrame([{"Mục CRM": safe_str(r.get("short_name")), "Tên công ty": safe_str(r.get("eng_name")) or safe_str(r.get("vn_name")),
                                   "Mã kín": safe_str(r.get(code_col))} for r in have])
                    st.download_button(f"⬇️ Tải bảng mã kín ({len(have)})", lambda d=_codes_df: xlsx_bytes({"Sheet1": d}), f"MA_KIN_{'KHACH_HANG' if kind == 'KH' else 'NCC'}.xlsx",
                                       key=f"dl_codes_{key}", help="Chỉ dùng NỘI BỘ – không gửi file này cho NCC", width="stretch")
                _xl = df_edit.drop(columns=["id"]).copy()        # xuất đúng FORM (tiêu đề như mẫu) -> sửa xong import lại được
                if "is_epe" in _xl.columns: _xl["is_epe"] = _xl["is_epe"].apply(lambda v: "Y" if is_true(v) else "")
                _rx.download_button("⬇ Excel", lambda d=_xl.rename(columns=dict(form)): xlsx_bytes({"Sheet1": d}), f"DANH_SACH_{key.upper()}.xlsx", key=f"dl_list_{key}")
                if can("danger"):
                    st.button(f"⚠️ Reset – xóa toàn bộ {who}…", key=f"tool_reset_{key}", width="stretch", on_click=panel_cb(f"_panel_{key}", "reset"),
                              help="Xóa sạch danh sách để import lại từ đầu (cần mật khẩu)")

        # --- Panel công cụ (chỉ hiện khi chọn trong menu ⋯) ---
        panel = st.session_state.get(f"_panel_{key}")
        if panel:
            with st.container(key=f"card_panel_{key}"):
                p1, p2 = st.columns([6, 1], vertical_alignment="center")
                p1.markdown(f'<span class="crm-eyebrow">{ {"codes": "CẤP MÃ KÍN TỪ FILE EXCEL", "reset": f"RESET – XÓA TOÀN BỘ {who.upper()}", "sales": "GÁN SALES PHỤ TRÁCH KHÁCH", "dups": f"RÀ TRÙNG {who.upper()}"}.get(panel, "IMPORT DANH SÁCH TỪ EXCEL")}</span>',
                            unsafe_allow_html=True)
                p2.button("✕ Đóng", key=f"close_panel_{key}", on_click=panel_cb(f"_panel_{key}"))
                if panel == "codes": render_code_file(table, key, kind, rows, code_col)
                elif panel == "dups":
                    g = scan_partner_dups(rows)
                    if g: st.dataframe(pd.DataFrame([{"Nghi trùng theo": k, "Số mục": len(v), "Các mục": ", ".join(v)} for k, v in g]), hide_index=True, width="stretch")
                    else: st.success("Không thấy nhóm nghi trùng.")
                elif panel == "sales" and kind == "KH": render_sales_assign(rows)
                elif panel == "reset" and can("danger"):
                    st.warning(f"Xóa TOÀN BỘ {len(rows):,} {who} để import lại từ đầu. Không hoàn tác được – tải bản sao lưu trước. "
                               "Mã kín đã cấp vẫn giữ trong sổ đăng ký (không cấp trùng cho mục khác).")
                    bk = io.BytesIO(); pd.DataFrame(rows).drop(columns=[c for c in ("id", "created_at") if rows and c in rows[0]]).to_excel(bk, index=False)
                    st.download_button("⬇️ Tải sao lưu trước khi xóa", bk.getvalue(), f"SAO_LUU_{key.upper()}_{datetime.now():%Y%m%d_%H%M}.xlsx",
                                       key=f"dl_bk_{key}")
                    rc1, rc2 = st.columns([2, 1], vertical_alignment="bottom")
                    pw = rc1.text_input("Nhập mật khẩu của bạn để xác nhận", type="password", key=f"pw_reset_{key}")
                    if rc2.button(f"Xóa toàn bộ {who}", key=f"btn_reset_{key}", type="primary"):
                        if verify_password(pw):
                            supabase.table(table).delete().neq("id", 0).execute()
                            audit("reset danh sách", table, f"xóa {len(rows)} dòng")
                            st.session_state.pop(f"_panel_{key}", None)
                            st.session_state[f"_msg_{key}"] = f"Đã xóa toàn bộ {len(rows)} {who} – import lại ở ⋯ Công cụ › Import."
                            st.session_state[f"ver_{key}"] = st.session_state.get(f"ver_{key}", 0) + 1; rerun_local(st)
                        else: st.error("Sai mật khẩu – chưa xóa.")
                else: render_partner_import(table, title, key)

        if q:
            _w = [norm_key(x) for x in q.split() if norm_key(x)]   # 28/11: không dấu, bỏ - . khoảng trắng ("cong ty" = "Công ty", "aptc" = "AP-TC")
            df_edit = df_edit[df_edit[data_cols].astype(str).agg(" ".join, axis=1).map(norm_key).map(lambda t: all(x in t for x in _w))]
        df_edit.insert(0, "Chọn", ticks_all(f"ver_{key}"))
        if kind == "KH":                     # Sales đang phụ trách (chỉ xem – đổi ở ⋯ Công cụ › 👤 Gán Sales, có lưu lịch sử)
            _per = sales_periods(load_sales_assignments()[0]); _nm = sales_user_names()
            df_edit.insert(3 if len(df_edit.columns) > 3 else len(df_edit.columns), "_sales",
                           [_nm.get(sales_of(_per, s, datetime.now().date()), sales_of(_per, s, datetime.now().date())) for s in df_edit["short_name"]])
        _slot_m = sel_slot(key)
        # 04/12 chống mất bản sửa dở: đang có ô sửa chưa lưu -> giữ nguyên bảng lúc bắt đầu sửa. Trước: người khác lưu (hoặc tiến trình
        # khác làm mới cache) -> dữ liệu bảng đổi -> Streamlit coi là ô sửa MỚI, bỏ âm thầm các ô đang sửa (bấm Lưu: "sửa 0").
        _k_ed = f"ed_{key}_{st.session_state.get(f'ver_{key}', 0)}"
        _pend, _pin = st.session_state.get(_k_ed) or {}, st.session_state.get(f"_pin_{key}")
        if _pin and _pin[0] == (_k_ed, q) and any(_pend.get(x) for x in ("edited_rows", "added_rows", "deleted_rows")):
            df_edit = _pin[1]
        else: st.session_state[f"_pin_{key}"] = ((_k_ed, q), df_edit)
        ed = st.data_editor(df_edit, num_rows="fixed", width="stretch", hide_index=True, key=_k_ed,
                            height=min(560, max(260, 38 + 35 * (len(df_edit) + 1))),
                            column_config={"id": None, "Chọn": st.column_config.CheckboxColumn("☐", width="small", help="Tick để sao chép / xóa"),
                                           "_sales": st.column_config.TextColumn("👤 Sales phụ trách", disabled=True,
                                                                                 help="Đổi ở ⋯ Công cụ › 👤 Gán Sales phụ trách (lưu lịch sử từng giai đoạn)"),
                                           "short_name": st.column_config.TextColumn("Tên viết tắt *", width="medium"),
                                           code_col: st.column_config.TextColumn("Mã kín khách hàng" if kind == "KH" else "Mã kín nhà cung cấp"),
                                           "misa_code": st.column_config.TextColumn("Mã MISA", help="Mã đối tượng bên kế toán (thường = MST)"),
                                           "is_epe": st.column_config.CheckboxColumn("Chế xuất", help="Doanh nghiệp chế xuất (VAT 0%): VAT đầu vào tính chi phí"),
                                           "province": st.column_config.TextColumn("Tỉnh/thành", help="Tự lấy từ địa chỉ công ty; sửa tay nếu sai"),
                                           "no": st.column_config.TextColumn("No", width="small", help="Kéo / chép số xuống như Excel: số trùng hoặc ô trống tự đánh tiếp khi Lưu"),
                                           "eng_name": st.column_config.TextColumn("Tên tiếng Anh", width="large"), "vn_name": st.column_config.TextColumn("Tên tiếng Việt", width="large"),
                                           "address_1": st.column_config.TextColumn("Địa chỉ", width="large"), "address_2": st.column_config.TextColumn("Địa chỉ 2"),
                                           "contact_person": st.column_config.TextColumn("Người liên hệ", width="medium"), "director": st.column_config.TextColumn("Giám đốc"),
                                           "phone": st.column_config.TextColumn("Điện thoại"), "tax_code": st.column_config.TextColumn("MST"),
                                           "payment_term": st.column_config.TextColumn("Thanh toán"), "destination": st.column_config.TextColumn("Nơi giao")})
        sel = [r for r in ed.to_dict("records") if is_true(r.get("Chọn"))]

        def _copy():
            recs = []
            for r in sel:
                rec = {c: safe_str(r.get(c)) for c in data_cols if c != "is_epe"}
                rec.update({"short_name": f"{rec['short_name']} (copy)", code_col: "", "misa_code": ""})
                if "is_epe" in data_cols: rec["is_epe"] = "Y" if is_true(r.get("is_epe")) else ""
                recs.append(rec)
            db_insert(table, recs)
            st.session_state[f"_msg_{key}"] = f"Đã sao chép {len(recs)} {who} (thêm '(copy)' – sửa tên viết tắt rồi Lưu)."
            st.session_state[f"ver_{key}"] = st.session_state.get(f"ver_{key}", 0) + 1; rerun_local(st)

        def _delete():
            ids = [r["id"] for r in sel if r.get("id") is not None and pd.notna(r.get("id"))]
            if ids: supabase.table(table).delete().in_("id", ids).execute()
            st.session_state[f"_msg_{key}"] = f"Đã xóa {len(ids)} {who}: {', '.join(safe_str(r.get('short_name')) for r in sel)[:200]}"
            st.session_state[f"ver_{key}"] = st.session_state.get(f"ver_{key}", 0) + 1; rerun_local(st)

        selection_bar(len(sel), f"sel_{key}", on_delete=_delete if can("danger") or CURRENT_USER["role"] in ("Sales", "Kế toán") else None,
                      on_copy=_copy, what=who, slot=_slot_m,
                      total=len(df_edit), on_clear=set_ticks(f"ver_{key}", f"ed_{key}_{st.session_state.get(f'ver_{key}', 0)}", "Chọn"))
        _bad_t = [f"{safe_str(r.get('short_name'))}: {pay_term_error(r.get('payment_term'))}" for r in ed.to_dict("records")
                  if "payment_term" in ed.columns and pay_term_error(r.get("payment_term"))]
        if _bad_t: st.error("⛔ Điều khoản thanh toán quá 100% – sửa trước khi lưu (app không lập lịch trả cho các dòng này):\n\n" + "\n".join(f"- {x}" for x in _bad_t[:20]))
        _ok_m = del_ok(f"m_{key}", cleared(f"ed_{key}_{st.session_state.get(f'ver_{key}', 0)}", df_edit), "ô đang có dữ liệu (xoá trắng)")
        _n_dirty = sum(1 for v in ((st.session_state.get(_k_ed) or {}).get("edited_rows") or {}).values() if set(v) - {"Chọn"})
        if _rs.button("💾 Lưu" + (f"  `{_n_dirty}`" if _n_dirty else ""), key=f"save_{key}", type="primary", disabled=not _n_dirty,
                      help="Lưu các ô đã sửa trên bảng" if _n_dirty else "Chưa có ô nào sửa") and del_pass(_ok_m):
            before = {r["id"]: r for r in df_edit.drop(columns=["Chọn"]).to_dict("records") if pd.notna(r.get("id"))}
            n_up, n_ins = 0, 0
            # Kiểm tra mã mới cho cả bảng trước khi ghi.
            taken = used_codes(kind); errors, new_codes, recs_all = [], [], []
            ed = ed.copy()
            if "no" in ed.columns:      # đánh số kiểu Excel (chỉ khi bảng không lọc – lọc thì số ẩn ở dòng khác vẫn có thể trùng)
                if not q and len(ed) == len(df_edit):
                    ed["no"] = autonumber_edited(df_edit["no"].tolist(), ed["no"].tolist(), skip=[not safe_str(x) for x in ed["short_name"]])
            for r in ed.to_dict("records"):
                rec = {c: safe_str(r.get(c)) for c in data_cols if c != "is_epe"}
                if "is_epe" in data_cols: rec["is_epe"] = "Y" if is_true(r.get("is_epe")) else ""
                if not rec.get("short_name"): continue
                old_code = safe_str(before.get(r.get("id"), {}).get(code_col))
                code = rec[code_col]
                if code and code.upper() != old_code.upper():
                    if code.upper() in taken:
                        errors.append(f"{rec['short_name']}: mã {code} đã được dùng")
                    else:
                        taken.add(code.upper())
                        new_codes.append((code, rec["short_name"]))
                if "payment_term" in rec and rec["payment_term"] != safe_str(before.get(r.get("id"), {}).get("payment_term")) \
                        and pay_term_error(rec["payment_term"]):
                    errors.append(f"{rec['short_name']}: {pay_term_error(rec['payment_term'])}")
                recs_all.append((r, rec))
            if errors:
                st.error("❌ Chưa lưu – sửa các lỗi sau:\n\n" + "\n".join(f"- {e}" for e in errors))
                st.stop()
            try:
              with _master_lock():   # 04/12: kiểm mã kín trên sổ đọc thẳng DB trong khóa (2 người cùng cấp 1 mã không lọt)
                if new_codes:
                    _fresh = {safe_str(x.get("code")).upper() for x in _read_table("crm_code_registry") if safe_str(x.get("kind")) == kind} | \
                             {safe_str(x.get(code_col)).upper() for x in _read_table(table) if x.get("id") not in before}
                    _clash = [f"{w}: mã {cd} vừa được người khác dùng" for cd, w in new_codes if cd.upper() in _fresh]
                    if _clash: raise ValueError("Chưa lưu – " + "; ".join(_clash))
                    db_insert("crm_code_registry", [{"code": cd, "kind": kind, "owner": w} for cd, w in new_codes])
                for r, rec in recs_all:
                    rid = r.get("id")
                    if rid is not None and pd.notna(rid) and rid in before:
                        old = dict(before[rid])
                        if "is_epe" in old: old["is_epe"] = "Y" if is_true(old["is_epe"]) else ""
                        if any(rec[c] != safe_str(old.get(c)) for c in data_cols):
                            db_update(table, changed_fields(rec, old, data_cols), "id", rid); n_up += 1   # 04/12: chỉ cột đã sửa
                    else:
                        db_insert(table, [rec]); n_ins += 1
                st.session_state[f"_msg_{key}"] = f"Đã lưu: sửa {n_up}, thêm {n_ins} dòng." + \
                    (f" Cấp mã mới: {', '.join(f'{w} → {cd}' for cd, w in new_codes)}" if new_codes else "")
                st.session_state[f"ver_{key}"] = st.session_state.get(f"ver_{key}", 0) + 1
                rerun_local(st)
            except Exception as e: st.error(f"Lỗi lưu: {e}")

    def partner_import_plan(recs, old_rows, kind, code_col, reg):
        """Kế hoạch import (chưa ghi gì): khớp tên viết tắt theo norm_key ('AP-FUJI' = 'ap fuji'); ô TRỐNG trong file giữ dữ liệu cũ.
        Trả (thêm mới, [(id, payload, tên)], lỗi, mã kín mới)."""
        seen = {}
        for r in recs: seen[norm_key(r["short_name"])] = r                 # trùng tên trong file: giữ dòng cuối
        existing = {}
        for r in old_rows: existing.setdefault(norm_key(r.get("short_name")), r)
        owners = {safe_str(r.get(code_col)).upper(): norm_key(r.get("short_name")) for r in old_rows if safe_str(r.get(code_col))}
        regk = {c: norm_key(o) for c, o in reg.items()}
        errs, new_codes, in_file, adds, ups = [], [], {}, [], []
        for r in seen.values():
            rec = {k: v for k, v in r.items() if not k.startswith("_")}
            me, c, old = norm_key(rec["short_name"]), rec.get(code_col, ""), existing.get(norm_key(rec["short_name"]))
            if c:
                if owners.get(c, me) != me or regk.get(c, me) != me or in_file.get(c, me) != me:
                    errs.append(f"Dòng {r['_row']} {rec['short_name']}: mã '{c}' đã dùng cho {owners.get(c) or reg.get(c) or in_file.get(c)}")
                else:
                    in_file[c] = me
                    if c not in reg: new_codes.append((c, rec["short_name"]))
            if rec.get("payment_term") and rec["payment_term"] != safe_str((old or {}).get("payment_term")) and pay_term_error(rec["payment_term"]):
                errs.append(f"Dòng {r['_row']} {rec['short_name']}: {pay_term_error(rec['payment_term'])}")
            if old is None: adds.append(rec); continue
            pay = {k: v for k, v in rec.items() if k != "short_name" and safe_str(v) != "" and safe_str(v) != safe_str(old.get(k))}
            if pay: ups.append((old.get("id"), pay, safe_str(old.get("short_name"))))
        return adds, ups, errs, new_codes

    def render_partner_import(table, title, key):
        kind = "KH" if table == "crm_customers" else "NCC"
        form = PARTNER_FORM_KH if kind == "KH" else PARTNER_FORM_NCC
        code_col = "cust_code" if kind == "KH" else "supp_code"
        note("Ghép cột THEO TÊN (Anh/Việt/Trung, đổi thứ tự không sao). Trùng tên viết tắt = cập nhật (ô trống giữ dữ liệu cũ), chưa có = thêm mới. "
             "Không có cột tên viết tắt thì app tự gợi ý từ tên công ty. Xem trước rồi mới ghi.")
        up = st.file_uploader(f"Upload Excel {title}", type=["xlsx", "xlsm"], key=f"up_{key}_master")
        if not up: return
        try: recs, info = read_partner_file(up.getvalue(), kind)
        except ValueError as e: st.error(f"❌ {e}"); return
        except Exception as e: st.error(f"Không đọc được file: {e}"); return
        replace_all = st.checkbox("Xóa TOÀN BỘ dữ liệu cũ trước khi import", key=f"repl_{key}") if can("danger") else False
        old_rows = [] if replace_all else fetch_all_rows(table)
        reg = {safe_str(r.get("code")).upper(): safe_str(r.get("owner")) for r in fetch_all_rows("crm_code_registry") if safe_str(r.get("kind")) == kind}
        adds, ups, errs, new_codes = partner_import_plan(recs, old_rows, kind, code_col, reg)
        lab = PARTNER_LABEL
        st.caption(f"Sheet **{info['sheet']}**, tiêu đề dòng {info['header_row']}. Ghép cột: "
                   + " · ".join(f"'{info['headers'][j]}' → {lab.get(f, f)}" for f, j in sorted(info["map"].items(), key=lambda x: x[1])))
        miss = [lab.get(f, h) for f, h in form if f not in info["map"]]
        auto = sum(1 for r in recs if r.get("_auto_short"))
        st.markdown(f"Sẽ **thêm mới {len(adds)}**, **cập nhật {len(ups)}**"
                    + (f", bỏ qua {len(info['skipped'])} dòng ({'; '.join(f'dòng {n}: {w}' for n, w in info['skipped'][:5])})" if info["skipped"] else "")
                    + (f". {auto} tên viết tắt lấy từ cột tên NCC / tên công ty (sửa lại trên bảng nếu cần)" if auto else "")
                    + (f". File không có cột: {', '.join(miss)} (giữ nguyên dữ liệu cũ)" if miss else "") + ".")
        prev = pd.DataFrame([{lab.get(k, k): v for k, v in r.items() if not k.startswith("_")} for r in recs[:10]])
        if len(prev): st.dataframe(prev, hide_index=True, width="stretch")
        if errs: st.error("❌ Chưa import – sửa các lỗi sau:\n\n" + "\n".join(f"- {e}" for e in errs[:30])); return
        if not adds and not ups and not replace_all: st.info("File không có gì mới so với danh sách hiện tại."); return
        pw = st.text_input("Mật khẩu của bạn (xác nhận xóa toàn bộ)", type="password", key=f"pw_{key}") if replace_all else ""
        if st.button(f"🚀 Import ({len(adds)} mới, {len(ups)} cập nhật)", key=f"imp_{key}", type="primary"):
            if replace_all and not verify_password(pw): st.error("Sai mật khẩu – không xóa dữ liệu cũ."); return
            try:
                old_ids = [r.get("id") for r in fetch_all_rows(table)] if replace_all else []
                bad = db_insert_each(table, adds) if adds else []          # ghi mới TRƯỚC, xong mới xoá cũ -> lỗi giữa chừng không mất dữ liệu
                if bad: st.error(f"❌ {len(bad)} dòng không ghi được: " + "; ".join(f"{safe_str(r.get('short_name'))}: {e}" for r, e in bad[:5])); return
                for k in range(0, len(old_ids), 200): supabase.table(table).delete().in_("id", old_ids[k:k + 200]).execute()
                if replace_all: audit("reset danh sách", table, f"xóa {len(old_ids)} dòng, import {len(adds)} dòng từ file")
                for i, pay, _ in ups: db_update(table, pay, "id", i)
                if new_codes: db_insert("crm_code_registry", [{"code": c, "kind": kind, "owner": w} for c, w in new_codes])
                st.session_state[f"_msg_{key}"] = f"Import xong: thêm mới {len(adds)}, cập nhật {len(ups)}."
                st.session_state[f"ver_{key}"] = st.session_state.get(f"ver_{key}", 0) + 1
                st.session_state.pop(f"_panel_{key}", None)
                rerun_local(st)
            except Exception as e: st.error(f"Lỗi Import: {e}")

    # ------------------------------------------------------------------ MÃ HÀNG (SKU)
    def render_item_master():
        import difflib
        if st.session_state.get("_msg_sku"): st.success(st.session_state.pop("_msg_sku"))
        items = fetch_all_rows("crm_items")
        df = pd.DataFrame(items)
        cols = ["sku", "item_name", "specs", "unit", "item_type", "vat_pct", "source", "misa_synced"]
        if df.empty: df = pd.DataFrame(columns=["id"] + cols)
        for c in cols:
            if c not in df.columns: df[c] = ""
        not_synced = df[(df["source"].apply(safe_str) == "CRM") & (df["misa_synced"].apply(safe_str) != "Y")]
        # 05/12 T6: 3 ô số cũ -> số đếm trên thanh (t6_head); tạo mới / bí danh / gắn MISA / rà trùng mở ở khung bên phải
        _skp = _sku_ui.get("panel")
        _cm, _cs = st.columns([2.6, 1.2], gap="small") if _skp else (st.container(), None)
        def _skbox(pid, title):
            if _skp == pid and _cs is not None:
                c = _cs.container(key="t6side_sku", border=True)
                h1, h2 = c.columns([6, 1], vertical_alignment="center")
                h1.markdown(f"**{title}**"); h2.button("✕", key=f"md_sku_close_{pid}", help="Đóng", on_click=panel_cb("_md_sku_panel"))
                return c
            return st.container(key=f"t6hide_sku_{pid}")

        with _cm:
            q = search_box("q_sku", "Mã / tên / specs")   # 15/11: gõ ở 🔍 chung
            view = df[["id"] + cols].copy()
            for c in ["sku", "item_name", "specs", "unit", "item_type", "source"]: view[c] = view[c].apply(safe_str)
            view["vat_pct"] = view["vat_pct"].apply(lambda v: float(vat_opt(v)) if safe_str(v) != "" else None)
            view["misa_synced"] = view["misa_synced"].apply(lambda v: safe_str(v).upper() == "Y")
            if q:
                kw = norm_key(q); view = view[view.apply(lambda r: kw in norm_key(f"{r['sku']} {r['item_name']} {r['specs']}"), axis=1)]
            ed = st.data_editor(view.head(500), hide_index=True, width="stretch", key=f"ed_sku_{st.session_state.get('ver_sku', 0)}",
                                column_config={"id": None, "sku": st.column_config.TextColumn("Mã (MISA)", disabled=True),
                                               "item_type": st.column_config.SelectboxColumn("Loại", options=list(SKU_PREFIX)),
                                               "vat_pct": st.column_config.SelectboxColumn("VAT %", options=[0.0, 8.0, 10.0]),
                                               "source": st.column_config.TextColumn("Nguồn", disabled=True),
                                               "misa_synced": st.column_config.CheckboxColumn("Đã có trong MISA")})
            if len(view) > 500: st.caption(f"Đang hiện 500/{len(view)} dòng – gõ ô tìm kiếm để lọc.")
            _ok_sku = del_ok("sku", cleared(f"ed_sku_{st.session_state.get('ver_sku', 0)}", view.head(500)), "ô đang có dữ liệu (xoá trắng)")
            _n_sku = sum(1 for v in ((st.session_state.get(f"ed_sku_{st.session_state.get('ver_sku', 0)}") or {}).get("edited_rows") or {}).values() if v)
            if _sku_ui["save"].button("💾 Lưu" + (f"  `{_n_sku}`" if _n_sku else ""), key="btn_save_sku", type="primary", disabled=not _n_sku,
                                      help="Lưu danh mục mã hàng") and del_pass(_ok_sku):
                orig = view.set_index("id"); n = 0
                for r in ed.to_dict("records"):
                    if r["id"] not in orig.index: continue
                    o = orig.loc[r["id"]]
                    pay = {c: safe_str(r[c]) for c in ["item_name", "specs", "unit", "item_type"] if safe_str(r[c]) != safe_str(o[c])}
                    if safe_str(r["vat_pct"]) != safe_str(o["vat_pct"]): pay["vat_pct"] = to_float(r["vat_pct"])
                    if is_true(r["misa_synced"]) != is_true(o["misa_synced"]): pay["misa_synced"] = "Y" if is_true(r["misa_synced"]) else ""
                    if pay: db_update("crm_items", pay, "id", r["id"]); n += 1
                st.session_state["_msg_sku"] = f"✅ Đã lưu {n} mã hàng."; st.session_state["ver_sku"] = st.session_state.get("ver_sku", 0) + 1; rerun_local(st)

        with _skbox("new", "Tạo mã hàng mới (khi hàng chưa có trong MISA)"):
            f1, f2, f3, f4 = grid_row(1, 3, 3, 1, n=8)
            n_type = f1.selectbox("Loại", list(SKU_PREFIX), key="new_sku_type")
            n_name = f2.text_input("Tên hàng chuẩn *", key="new_sku_name")
            n_specs = f3.text_input("Specs / Model", key="new_sku_specs")
            n_unit = f4.text_input("ĐVT", value="Cái", key="new_sku_unit")
            g1, g2 = grid_row(1, 3, n=8)
            n_vat = g1.selectbox("VAT %", ["8", "10", "0"], key="new_sku_vat")
            code_preview = next_sku(SKU_PREFIX[n_type], [i.get("sku") for i in items] + [r.get("code") for r in fetch_all_rows("crm_code_registry") if r.get("kind") == "SKU"])
            g2.info(f"Mã sẽ cấp: **{code_preview}**")
            # Chống tạo trùng: tìm hàng đã có gần giống
            similar = []
            if n_name.strip():
                target = norm_key(n_name + n_specs)
                for it in items:
                    if ORG.conflict(ORG.label(n_name, n_specs), ORG.label(it.get("item_name"), it.get("specs"))): continue   # Original và Copy là 2 mã
                    s = difflib.SequenceMatcher(None, target, norm_key(safe_str(it.get("item_name")) + safe_str(it.get("specs")))).ratio()
                    if s >= 0.8: similar.append((s, it))
                similar.sort(key=lambda x: -x[0])
            force = False
            if similar:
                st.warning("⚠️ Đã có mã gần giống – kiểm tra trước để tránh 1 hàng 2 mã:\n\n" +
                           "\n".join(f"- **{safe_str(it.get('sku'))}** – {safe_str(it.get('item_name'))} {safe_str(it.get('specs'))} (giống {s:.0%})" for s, it in similar[:5]))
                force = st.checkbox("Vẫn là hàng KHÁC, tạo mã mới", key="new_sku_force")
            if st.button("✅ Tạo mã hàng", key="btn_new_sku"):
                if not n_name.strip(): st.error("Nhập tên hàng!")
                elif similar and not force: st.error("Có mã gần giống – tick 'Vẫn là hàng KHÁC' nếu chắc chắn.")
                else:
                    with _master_lock():   # 04/12: cấp mã tiếp theo trên dữ liệu đọc thẳng DB trong khóa -> 2 người tạo cùng lúc không trùng mã
                        code_preview = next_sku(SKU_PREFIX[n_type], [i.get("sku") for i in _read_table("crm_items")]
                                                + [r.get("code") for r in _read_table("crm_code_registry") if r.get("kind") == "SKU"])
                        db_insert("crm_items", [{"sku": code_preview, "item_name": n_name.strip(), "specs": n_specs.strip(), "unit": n_unit.strip(),
                                                 "item_type": n_type, "vat_pct": to_float(n_vat), "source": "CRM", "misa_synced": ""}])
                        db_insert("crm_code_registry", [{"code": code_preview, "kind": "SKU", "owner": n_name.strip()}])
                    st.session_state["_msg_sku"] = f"✅ Đã tạo mã {code_preview}. Nhớ xuất file 'Mã mới cho MISA' gửi kế toán."
                    rerun_local(st)

        with _skbox("dups", "Rà trùng mã hàng (chỉ xem, không tự gộp)"):
            g = scan_item_dups(items)
            if g: st.dataframe(pd.DataFrame([{"Nghi trùng theo": k, "Số mã": len(v), "Các mã": ", ".join(v)} for k, v in g]), hide_index=True, width="stretch")
            else: st.success("Không thấy mã nghi trùng.")

        with _skbox("alias", "Mã bí danh: mã khách (HEV, IMV…) / mã NCC"):
            opts = {f"{safe_str(i.get('sku'))} – {safe_str(i.get('item_name'))[:60]}": safe_str(i.get("sku")) for i in items}
            if not opts: st.caption("Chưa có mã hàng – import tồn kho MISA hoặc tạo mã mới trước.")
            else:
                pick = st.selectbox("Chọn mã hàng", list(opts), key="alias_pick")
                sku = opts[pick]
                als = [a for a in fetch_all_rows("crm_item_aliases") if safe_str(a.get("sku")).upper() == sku.upper()]
                partners = sorted({safe_str(r.get("short_name")) for r in fetch_all_rows("crm_customers")} |
                                  {safe_str(r.get("short_name")) for r in fetch_all_rows("crm_suppliers")} - {""})
                adf = pd.DataFrame([{"partner_type": a.get("partner_type", "KH"), "partner": safe_str(a.get("partner")), "code_type": safe_str(a.get("code_type")),
                                     "alias_code": safe_str(a.get("alias_code"))} for a in als] or [], columns=["partner_type", "partner", "code_type", "alias_code"])
                note("Vd: KH | HANSOL | HEV CODE | 02006-NOZZL-002  ·  KH | IMV | IMV CODE | 1039116000  ·  NCC | KAMI | Part No | KM-BELT-15")
                aed = st.data_editor(adf, num_rows="dynamic", hide_index=True, width="stretch", key=f"ed_alias_{sku}_{st.session_state.get('ver_alias', 0)}",
                                     column_config={"partner_type": pick_col("Loại", ["KH", "NCC"]),
                                                    "partner": pick_col("Khách / NCC", partners),
                                                    "code_type": st.column_config.TextColumn("Tên loại mã (vd HEV CODE)"),
                                                    "alias_code": st.column_config.TextColumn("Mã")})
                aed, _unk = paste_pick(aed, {"partner_type": ["KH", "NCC"], "partner": partners})   # dán cả cột từ Excel → tự khớp tên
                paste_pick_note(_unk, {"partner_type": "Loại", "partner": "Khách / NCC"}, strict=("partner_type",), opts={"partner_type": ["KH", "NCC"]})
                _ok_al = del_ok("alias", len(als) - sum(1 for r in aed.to_dict("records") if safe_str(r.get("alias_code"))), "mã bí danh")
                if st.button("💾 Lưu mã bí danh", key="btn_save_alias") and del_pass(_ok_al):
                    clash = []
                    other = {(safe_str(a.get("partner")).lower(), norm_key(a.get("alias_code"))): safe_str(a.get("sku"))
                             for a in fetch_all_rows("crm_item_aliases") if safe_str(a.get("sku")).upper() != sku.upper()}
                    rows_new = [r for r in aed.to_dict("records") if safe_str(r.get("alias_code"))]
                    for r in rows_new:
                        k = (safe_str(r.get("partner")).lower(), norm_key(r.get("alias_code")))
                        if k in other: clash.append(f"{r.get('partner')} – {r.get('alias_code')} đang thuộc mã {other[k]}")
                        clash += [f"{r.get('alias_code')} {why}" for lv, why, _ in find_item_dups(r.get("alias_code"), "", "", [i for i in items if safe_str(i.get("sku")).upper() != sku.upper()])
                                  if lv == "block"]     # T07: mã bí danh trùng mã chuẩn của hàng khác
                    if clash: st.error("❌ Mã bí danh bị trùng với mã hàng khác:\n\n" + "\n".join(f"- {x}" for x in clash))
                    else:
                        if als: supabase.table("crm_item_aliases").delete().in_("id", [a["id"] for a in als]).execute()
                        db_insert("crm_item_aliases", [{"sku": sku, "partner_type": safe_str(r.get("partner_type")) or "KH", "partner": safe_str(r.get("partner")),
                                                        "code_type": safe_str(r.get("code_type")), "alias_code": safe_str(r.get("alias_code")),
                                                        "alias_name": ""} for r in rows_new])
                        st.session_state["_msg_sku"] = (f"✅ Đã lưu {len(rows_new)} mã bí danh cho {sku}." if rows_new else f"✅ Đã xoá hết mã bí danh của {sku}.")
                        st.session_state["ver_alias"] = st.session_state.get("ver_alias", 0) + 1; rerun_local(st)

        with _skbox("link", "Gắn mã MISA cho bảng giá mua (Kho)"):
            buys = [b for b in fetch_all_rows("crm_purchases") if not safe_str(b.get("sku"))]
            st.caption(f"{len(buys)} dòng giá mua chưa có mã chuẩn. App gợi ý mã MISA giống nhất theo tên + specs; tick để xác nhận.")
            # Chỉ tính gợi ý khi bấm (so từng dòng với cả danh mục rất nặng -> trước đây làm trang Master Data chậm ~10 giây)
            if buys and items and st.button("🔍 Tạo gợi ý", key="btn_make_sugg"):
                st.session_state["_sugg_on"] = True
            if buys and items and st.session_state.get("_sugg_on"):
                keys_i = [(norm_key(safe_str(i.get("item_name")) + safe_str(i.get("specs"))), norm_key(i.get("item_name")), i) for i in items]
                sug = []
                for b in buys[:300]:
                    t1 = norm_key(safe_str(b.get("item_name")) + safe_str(b.get("specs"))); t2 = norm_key(b.get("item_name") or b.get("item_code"))
                    best, bs = None, 0.0
                    for k1, k2, it in keys_i:
                        if ORG.conflict(ORG.label(b.get("item_name"), b.get("specs")), ORG.label(it.get("item_name"), it.get("specs"))): continue
                        s = max(difflib.SequenceMatcher(None, t1, k1).ratio(), difflib.SequenceMatcher(None, t2, k2).ratio())
                        if s > bs: best, bs = it, s
                    sug.append({"id": b["id"], "OK": bs >= 0.92, "Giá mua: mã/tên": f"{safe_str(b.get('item_code'))} | {safe_str(b.get('item_name'))}"[:80],
                                "Specs": safe_str(b.get("specs"))[:50], "Gợi ý SKU": safe_str(best.get("sku")) if best and bs >= 0.6 else "",
                                "Tên MISA": safe_str(best.get("item_name"))[:60] if best and bs >= 0.6 else "", "Giống": f"{bs:.0%}"})
                sdf = pd.DataFrame(sug)
                sed = st.data_editor(sdf, hide_index=True, width="stretch", key=f"ed_sugg_{st.session_state.get('ver_sugg', 0)}",
                                     column_config={"id": None, "OK": st.column_config.CheckboxColumn("Xác nhận"),
                                                    "Gợi ý SKU": st.column_config.TextColumn("SKU (sửa được)")},
                                     disabled=["Giá mua: mã/tên", "Specs", "Tên MISA", "Giống"])
                if st.button("💾 Gắn mã cho các dòng đã xác nhận", key="btn_link_sku"):
                    valid = {safe_str(i.get("sku")).upper() for i in items}
                    ok = [r for r in sed.to_dict("records") if is_true(r["OK"]) and safe_str(r["Gợi ý SKU"]).upper() in valid]
                    for r in ok: db_update("crm_purchases", {"sku": safe_str(r["Gợi ý SKU"]).upper()}, "id", r["id"])
                    st.session_state["_msg_sku"] = f"✅ Đã gắn mã chuẩn cho {len(ok)} dòng giá mua."; st.session_state["_sugg_on"] = False
                    st.session_state["ver_sugg"] = st.session_state.get("ver_sugg", 0) + 1; rerun_local(st)

        if len(not_synced):
            _misa_df = pd.DataFrame({"Mã hàng": not_synced["sku"], "Tên hàng": not_synced["item_name"], "Quy cách": not_synced["specs"],
                          "ĐVT": not_synced["unit"], "Tính chất": not_synced["item_type"], "Thuế suất GTGT (%)": not_synced["vat_pct"]})
            _sku_ui["xl"].download_button(f"⬇ Excel mã mới cho MISA ({len(not_synced)})", lambda d=_misa_df: xlsx_bytes({"Sheet1": d}), "MA_HANG_MOI_CHO_MISA.xlsx",
                               help="Kế toán đối chiếu cột với mẫu import 'Vật tư hàng hóa' của MISA AMIS rồi import. Xong thì tick 'Đã có trong MISA'.")

    # ------------------------------------------------------------------ GIÁ CŨ (Google Sheet / Excel)
    def render_price_history_import(target=False):
        # 01/12 anh Alex: GIÁ TARGET dùng chung luồng nhập này (bảng riêng crm_target_prices, lô TGT-, không ghép khách = giá chung mọi khách)
        kp, table, pre, word = ("tg", "crm_target_prices", "TGT-", "giá target") if target else ("ph", "crm_quotations_log", "IMP-", "giá cũ")
        if target:
            sec("MASTER DATA · GIÁ TARGET", "Giá mục tiêu khách đưa (USD)", help="Đơn vị USD. Upload (Google Sheet / Excel) hoặc nhập tay giá target. Làm báo giá: RFQ nhiều item tự khớp giá target vào cột 'Giá target'. Nhập lại nhiều lần không bị trùng.")
        else:
            sec("MASTER DATA · GIÁ CŨ", "Lịch sử giá đã báo", help="Nhập giá đã báo cũ (Google Sheet / Excel) để khi làm báo giá app tự hiện giá cũ + ngày báo và hỏi có dùng lại không. Nhập lại nhiều lần không bị trùng.")
        if st.session_state.get(f"_msg_{kp}"): st.success(st.session_state.pop(f"_msg_{kp}"))
        logs = fetch_all_rows(table)
        n_imp = sum(1 for r in logs if safe_str(r.get("history_id")).startswith(pre))
        if target: note(f"Đang có **{len(logs):,} dòng giá target**. Upload file bên dưới hoặc nhập tay ở bảng cuối trang. Cột Khách để trống = giá chung mọi khách.")
        else: note(f"Nhập giá đã báo cũ (lưu trên Google Sheet / Excel) để khi làm báo giá app tự hiện **giá cũ + ngày báo** và hỏi có dùng lại không. "
                   f"Đang có {n_imp:,} dòng giá cũ đã nhập. Nhập lại / đồng bộ lại nhiều lần **không bị trùng**.")
        src = subtabs("Nguồn dữ liệu", ["🌐 Google Sheet (link)", "📄 File Excel"], f"{kp}_src")
        if src.startswith("🌐"):
            g1, g2 = st.columns([4, 1])
            url = g1.text_input("Link Google Sheet", value="" if target else safe_str(st.secrets.get("price_history_sheet", "")), key=f"{kp}_url",
                                placeholder="https://docs.google.com/spreadsheets/d/...", label_visibility="collapsed")
            if g2.button("⬇️ Đọc Sheet", key=f"{kp}_fetch", width="stretch"):
                with st.spinner("Đang tải Google Sheet..."): data, err = fetch_google_sheet_xlsx(url)
                if err: st.error(err)
                else: st.session_state[f"_{kp}_data"] = (data, "Google Sheet")
        else:
            f = st.file_uploader(f"File Excel {word}", type=["xlsx", "xlsm"], key=f"{kp}_file", label_visibility="collapsed")
            if f: st.session_state[f"_{kp}_data"] = (f.getvalue(), f.name)
        if f"_{kp}_data" not in st.session_state: return
        data, fname = st.session_state[f"_{kp}_data"]
        try: sheets = read_price_history(data)
        except Exception as e: st.error(f"Không đọc được file: {e}"); return
        ok = [s for s in sheets if s["rows"]]
        bad = [s for s in sheets if not s["rows"]]
        if bad:
            with st.expander(f"⚠️ {len(bad)} sheet không nhận ra cột giá / mã hàng (bỏ qua)"):
                for s in bad: st.write(f"**{s['sheet']}** – tiêu đề: {', '.join(h for h in s['headers'] if h)[:300] or '(trống)'}")
                note("Cần có cột giá (vd 'Giá bán', 'Unit price', 'Đơn giá') và cột 'Mã hàng'/'Item code' hoặc 'Tên hàng'/'Description'.")
        if not ok: st.warning("Không sheet nào có dữ liệu giá."); return
        sel = st.multiselect("Sheet cần nhập", [s["sheet"] for s in ok], default=[s["sheet"] for s in ok], key=f"{kp}_sheets")
        use = [s for s in ok if s["sheet"] in sel]
        fld = {"customer": "Khách", "date": "Ngày", "quote_no": "Số BG", "code": "Mã", "name": "Tên", "specs": "Quy cách", "qty": "SL", "unit_price": "Giá"}
        st.dataframe(pd.DataFrame([{"Sheet": s["sheet"], "Số dòng giá": len(s["rows"]),
                                    "Cột nhận ra": ", ".join(f"{fld[k]}='{s['headers'][i]}'" for k, i in s["map"].items() if k in fld and i < len(s["headers"])),
                                    "Khách lấy từ": "cột Khách" if "customer" in s["map"] else "TÊN SHEET"} for s in use]), hide_index=True, width="stretch")
        # Ghép tên khách trong file -> khách trong CRM (tự đoán, sửa được)
        customers = fetch_all_rows("crm_customers")
        raw_names = sorted({r["customer"] or s["sheet"] for s in use for r in s["rows"]})
        SKIP = "— giá chung (mọi khách) —" if target else "— bỏ qua —"
        shorts = sorted({safe_str(c.get("short_name")) for c in customers if safe_str(c.get("short_name"))})
        df_map = pd.DataFrame([{"Tên khách trong file": n, "Khách trong CRM": match_customer_name(n, customers) or SKIP} for n in raw_names])
        st.markdown(f"**Ghép khách hàng** ({sum(df_map['Khách trong CRM'] != SKIP)}/{len(df_map)} tự nhận ra – sửa ô nào sai/thiếu):")
        ed_map = st.data_editor(df_map, hide_index=True, width="stretch", disabled=["Tên khách trong file"], key=f"{kp}_map_{hash(data) % 10**8}",
                                column_config={"Khách trong CRM": st.column_config.SelectboxColumn(options=[SKIP] + shorts)})
        cust_map = {r["Tên khách trong file"]: ("" if r["Khách trong CRM"] in (SKIP, None) else r["Khách trong CRM"]) for r in ed_map.to_dict("records")}
        recs, n_dup, n_nocust = (target_price_records if target else price_history_records)(use, cust_map, logs, f"{pre}{datetime.now().strftime('%y%m%d%H%M%S')}")
        st.write(f"Sẽ nhập **{len(recs):,}** dòng {word}" + (f" · bỏ {n_dup:,} dòng đã có" if n_dup else "") + (f" · bỏ {n_nocust:,} dòng chưa ghép khách" if n_nocust else ""))
        if recs:
            with st.expander("Xem trước 50 dòng đầu"):
                st.dataframe(pd.DataFrame(recs[:50])[["customer", "date", "quote_no", "item_code", "item_name", "specs", "qty", "unit_price"]], hide_index=True, width="stretch")
            if st.button(f"✅ NHẬP {len(recs):,} DÒNG {word.upper()}", key=f"{kp}_import", type="primary"):
                if target: recs = [dict(r, created_by=CURRENT_USER.get("username", "")) for r in recs]
                for k in range(0, len(recs), 500): db_insert(table, recs[k:k + 500])
                st.session_state[f"_msg_{kp}"] = f"✅ Đã nhập {len(recs):,} dòng {word} từ {fname} cho {len({r['customer'] for r in recs})} khách."
                st.session_state.pop(f"_{kp}_data", None); rerun_local(st)

    # ------------------------------------------------------------------ GIÁ TARGET: xem / tìm / nhập tay / sửa / xoá / xuất Excel (01/12)
    def render_target_table():
        TG = {"customer": "Khách", "item_code": "Mã hàng", "item_name": "Tên hàng", "specs": "Quy cách", "qty": "SL", "unit_price": "Giá target (USD)", "date": "Ngày", "quote_no": "Nguồn"}
        rows = sorted(fetch_all_rows("crm_target_prices"), key=lambda r: (safe_str(r.get("date")), to_float(r.get("id"))), reverse=True)
        q = search_box("md_tgt_q", "Tìm mã / tên / khách…")
        if q: rows = [r for r in rows if norm_key(q) in norm_key(" ".join(safe_str(r.get(k)) for k in TG))]
        shown = rows[:500]
        st.caption(f"Nhập tay: gõ thêm dòng cuối bảng (Khách (giá chung) = mọi khách) → 💾 Lưu. {len(rows):,} dòng" + (" · hiện 500 dòng mới nhất, gõ 🔍 để tìm" if len(rows) > 500 else ""))
        ALL = "(giá chung)"
        df = pd.DataFrame([{"id": r.get("id"), **{v: r.get(k) for k, v in TG.items()}, "Khách": safe_str(r.get("customer")) or ALL} for r in shown], columns=["id", *TG.values()])
        df["SL"] = pd.to_numeric(df["SL"], errors="coerce"); df["Giá target (USD)"] = pd.to_numeric(df["Giá target (USD)"], errors="coerce")
        shorts = sorted({safe_str(c.get("short_name")) for c in fetch_all_rows("crm_customers") if safe_str(c.get("short_name"))})
        ver = st.session_state.get("ver_tgt", 0)
        ed = st.data_editor(df, hide_index=True, width="stretch", num_rows="dynamic", key=f"ed_tgt_{ver}", column_order=list(TG.values()),
                            column_config={"Khách": st.column_config.SelectboxColumn(options=[ALL] + shorts, default=ALL),
                                           "SL": st.column_config.NumberColumn(min_value=0, format="localized"),
                                           "Giá target (USD)": st.column_config.NumberColumn(min_value=0, step=0.01, format="dollar"),
                                           "Nguồn": st.column_config.TextColumn(disabled=True)})
        keep = {int(x) for x in ed["id"].dropna()}
        gone = [int(x) for x in df["id"].dropna() if int(x) not in keep]
        bar = st.container(horizontal=True, vertical_alignment="bottom", gap="small")
        ok = del_ok("tgt", len(gone), "dòng giá target")
        if bar.button("💾 Lưu", key="tgt_save", type="primary") and del_pass(ok):
            old = {int(r["id"]): r for r in df.to_dict("records") if pd.notna(r["id"])}
            def rec(r):
                qty = to_float(r.get("SL")) or 1.0
                d = {k: (safe_str(r.get(v)) if k not in ("qty", "unit_price") else to_float(r.get(v))) for k, v in TG.items() if k != "quote_no"}
                return dict(d, qty=qty, total_price_vnd=round(qty * d["unit_price"], 2), customer="" if d["customer"] == ALL else d["customer"])   # cột tên cũ, giá trị USD
            new, n_upd, bad = [], 0, 0
            for r in ed.to_dict("records"):
                if not (safe_str(r.get("Mã hàng")) or safe_str(r.get("Tên hàng"))) or to_float(r.get("Giá target (USD)")) <= 0:
                    bad += pd.isna(r.get("id")) and any(safe_str(r.get(v)) for v in TG.values()); continue
                if pd.isna(r.get("id")):
                    new.append(dict(rec(r), history_id="TGT-TAY", quote_no="NHẬP TAY", date=safe_str(r.get("Ngày")) or datetime.now().strftime("%Y-%m-%d"),
                                    created_by=CURRENT_USER.get("username", "")))
                elif any(safe_str(r.get(v)) != safe_str(old[int(r["id"])].get(v)) for v in TG.values()):
                    db_update("crm_target_prices", rec(r), "id", int(r["id"])); n_upd += 1
            if new: db_insert("crm_target_prices", new)
            for k in range(0, len(gone), 200): supabase.table("crm_target_prices").delete().in_("id", gone[k:k + 200]).execute()
            st.session_state["ver_tgt"] = ver + 1
            st.session_state["_msg_tg"] = f"✅ Giá target: thêm {len(new)}, sửa {n_upd}, xoá {len(gone)} dòng" + (f" · bỏ {bad} dòng thiếu mã/tên hoặc giá" if bad else "") + "."
            rerun_local(st)
        if rows:
            bar.download_button("⬇ Xuất Excel", lambda: xlsx_bytes({"GIA_TARGET": pd.DataFrame([{v: r.get(k) for k, v in TG.items()} for r in rows])}),
                                "GIA_TARGET.xlsx", key="tgt_xlsx")

    # ------------------------------------------------------------------ BÁO GIÁ PHÁP NHÂN (file đã làm) -> LỊCH SỬ + FORM (user 25/10)
    def render_entity_quote_import():
        sec("MASTER DATA · BÁO GIÁ PHÁP NHÂN", "Import file báo giá theo pháp nhân",
            help="Upload file báo giá đã làm (form APL / CSG / OLP / NEXGA): app đọc số BG, ngày, khách, bảng hàng -> lưu vào Lịch sử báo giá gắn pháp nhân. "
                 "Tùy chọn lưu luôn file làm form QUOTE-<PN> để xuất báo giá sau này (thay form đang có cần mật khẩu Admin).")
        if st.session_state.get("_msg_eq"): st.success(st.session_state.pop("_msg_eq"))
        files = st.file_uploader("File báo giá pháp nhân (.xlsx)", type=["xlsx", "xlsm"], accept_multiple_files=True, key=f"eq_up_{st.session_state.get('ver_eq', 0)}")
        if not files: return
        customers = fetch_all_rows("crm_customers")
        shorts = sorted({safe_str(c.get("short_name")) for c in customers if safe_str(c.get("short_name"))})
        logs = fetch_all_rows("crm_quotations_log")
        tmpl_names = {safe_str(t.get("template_name")).strip().upper() for t in fetch_all_rows("crm_templates")}
        plan, forms = [], []
        for fi, f in enumerate(files):
            try: qs = read_entity_quote_file(f.getvalue(), f.name)
            except Exception as e: st.error(f"❌ {f.name}: không đọc được file ({e})"); continue
            if not qs: st.warning(f"⚠️ {f.name}: không tìm thấy bảng hàng (cần cột Item / Description, Q'ty, Unit price)."); continue
            for qi, q in enumerate(qs):
                k = f"eq_{fi}_{qi}_{hash(f.name) % 10**6}"
                with st.container(border=True):
                    st.markdown(f"**{f.name}**" + (f" · sheet {q['sheet']}" if len(qs) > 1 else "") + f" – {len(q['lines'])} dòng hàng")
                    c1, c2, c3, c4 = st.columns([1, 2, 2, 1])
                    ent = c1.selectbox("Pháp nhân *", [""] + ENTITIES, index=([""] + ENTITIES).index(q["entity"]), key=f"{k}_ent")
                    guess = match_customer_name(q["customer"], customers)
                    cust = c2.selectbox("Khách *", [""] + shorts, index=([""] + shorts).index(guess) if guess in shorts else 0, key=f"{k}_cust",
                                        help=f"Trong file: {q['customer'] or '(không thấy)'}")
                    qn = q["quote_no"] or re.sub(r"\.xls[xm]?$", "", f.name, flags=re.I)
                    qn = c3.text_input("Số báo giá", value=qn if not ent or qn.upper().startswith(ent + "-") else f"{ent}-{qn}", key=f"{k}_no")
                    c4.text_input("Ngày", value=q["date"], key=f"{k}_date", disabled=True)
                    st.dataframe(pd.DataFrame(q["lines"])[["code", "name", "specs", "qty", "unit_price"]].rename(columns={
                        "code": "Mã", "name": "Tên hàng", "specs": "Specs", "qty": "SL", "unit_price": "Đơn giá"}), hide_index=True, width="stretch")
                    if qi == 0 and ent and st.checkbox(f"Lưu file này làm form QUOTE-{ent} (xuất báo giá {ent} theo form này)", key=f"{k}_tmpl"):
                        forms.append((f, ent))
                    plan.append((q, ent, cust, qn.strip()))
        if not plan: return
        miss = [p for p in plan if not (p[1] and p[2] and p[3])]
        overwrite = [e for _, e in forms if f"QUOTE-{e}" in tmpl_names]
        pw = st.text_input("Mật khẩu Admin (thay form " + ", ".join(f"QUOTE-{e}" for e in overwrite) + " đang có)", type="password", key="eq_pw") if overwrite else ""
        if st.button(f"✅ LƯU {len(plan)} BÁO GIÁ VÀO LỊCH SỬ" + (f" + {len(forms)} FORM" if forms else ""), type="primary", key="eq_save"):
            if miss: st.error("Chọn đủ Pháp nhân, Khách và Số báo giá cho mọi file."); return
            missing_internal = []
            for _q, _ent, _cust, _qn in plan:
                try: po_customer_identity(_cust, customers)
                except ValueError: missing_internal.append(_cust)
            if missing_internal:
                st.error("Khách chưa có mã nội bộ hoặc trùng tên: " + ", ".join(sorted(set(missing_internal))) + ". Sửa Master Data trước khi lưu.")
                return
            if overwrite and pw != ADMIN_PASS: st.error("Sai mật khẩu Admin – không thay form đang có."); return
            done, same, me = [], [], CURRENT_USER.get("username", "")
            for i, (q, ent, cust, qn) in enumerate(plan):
                recs = entity_quote_records(q, ent, cust, qn, f"QIMP-{datetime.now().strftime('%y%m%d%H%M%S')}-{i}", me,
                                             internal_code=po_customer_identity(cust, customers))
                save_no, prev = plan_quote_save(qn, cust, recs, logs)
                if save_no is None: same.append(qn); continue
                for r in recs: r["quote_no"] = save_no
                db_insert("crm_quotations_log", recs); logs += recs; done.append(f"{save_no} ({ent}, {cust}, {len(recs)} dòng)")
            msg_f = []
            for f, ent in forms:
                try: fill_entity_quote(f.getvalue(), ent, {"quote_no": "TEST"}, [{"name": "Test", "qty": 1, "price": 1}])
                except ValueError as e: st.error(f"❌ Form {f.name}: {e}"); continue
                lnk, fid = upload_to_drive_simple(io.BytesIO(f.getvalue()), "CRM_TEMPLATES", f"TMP_QUOTE-{ent}.xlsx")
                if fid:
                    db_insert("crm_templates", [{"template_name": f"QUOTE-{ent}", "file_id": fid, "last_updated": datetime.now().strftime("%d/%m/%Y")}])
                    msg_f.append(f"QUOTE-{ent}")
                else: st.error(f"❌ Upload form QUOTE-{ent} lên Google Drive thất bại.")
            st.session_state["_msg_eq"] = ("✅ Đã lưu lịch sử: " + "; ".join(done) if done else "Không có báo giá mới.") + \
                (f" · Bỏ qua (đã có, giống hệt): {', '.join(same)}" if same else "") + (f" · Đã lưu form: {', '.join(msg_f)}" if msg_f else "")
            st.session_state["ver_eq"] = st.session_state.get("ver_eq", 0) + 1; rerun_local(st)

    # ------------------------------------------------------------------ IMPORT MISA
    def render_misa_import():
        sec("MASTER DATA · MISA AMIS", "Đồng bộ với MISA AMIS", help="Xuất file từ MISA AMIS rồi upload vào đây. CRM nối khách/NCC theo mã số thuế, hàng hóa theo mã hàng MISA. Không xóa dữ liệu CRM.")
        if st.session_state.get("_msg_misa"): st.success(st.session_state.pop("_msg_misa"))
        c1, c2, c3 = st.columns(3)
        f_kh = c1.file_uploader("Danh sách khách hàng (MISA)", type=["xlsx"], key="misa_kh")
        f_ncc = c2.file_uploader("Danh sách nhà cung cấp (MISA)", type=["xlsx"], key="misa_ncc")
        f_tk = c3.file_uploader("Tổng hợp tồn kho (MISA)", type=["xlsx"], key="misa_tk")

        def sync_partners(fobj, table, label):
            dfm = read_misa_partner_list(fobj.getvalue())
            if dfm.empty: st.error(f"Không đọc được file {label} (cần cột 'Mã khách hàng'/'Mã nhà cung cấp')."); return
            crm = fetch_all_rows(table)
            # 1 MST có thể ứng với NHIỀU mục trong CRM (vd Dreamtech: DRT PBA SMT, DRT FTR 1... = các bộ phận cùng 1 công ty)
            # -> nối TẤT CẢ với cùng 1 mã MISA (kế toán xuất hóa đơn cho cả công ty)
            by_mst, by_misa = {}, {}
            for r in crm:
                d = re.sub(r"\D", "", safe_str(r.get("tax_code")))
                if d: by_mst.setdefault(d, []).append(r)
                if safe_str(r.get("misa_code")): by_misa.setdefault(safe_str(r.get("misa_code")).upper(), []).append(r)
            same_mst = {k: [safe_str(x.get("short_name")) for x in v] for k, v in by_mst.items() if len(v) > 1}
            shorts = {safe_str(r.get("short_name")).upper() for r in crm}
            n_link, n_new, new_recs = 0, 0, []
            for m in dfm.to_dict("records"):
                mst = re.sub(r"\D", "", m["tax_code"]) or (re.sub(r"\D", "", m["misa_code"]) if re.fullmatch(r"[\d-]+", m["misa_code"]) else "")
                hits = {h["id"]: h for h in (by_misa.get(m["misa_code"].upper(), []) + (by_mst.get(mst, []) if mst else []))}
                if hits:
                    for hit in hits.values():
                        pay = {"misa_code": m["misa_code"]}
                        if not safe_str(hit.get("tax_code")) and m["tax_code"]: pay["tax_code"] = m["tax_code"]
                        if not safe_str(hit.get("address_1")) and m["address"]: pay["address_1"] = m["address"]
                        if safe_str(hit.get("misa_code")) != m["misa_code"] or len(pay) > 1:
                            db_update(table, pay, "id", hit["id"])
                    n_link += 1
                else:
                    short = derive_short_name(m["name"]); base = short; k = 2
                    while short.upper() in shorts: short = f"{base} {k}"; k += 1
                    shorts.add(short.upper())
                    new_recs.append({"short_name": short, "eng_name": m["name"], "vn_name": m["name"], "address_1": m["address"],
                                     "tax_code": m["tax_code"] or mst, "misa_code": m["misa_code"]}); n_new += 1
            for k in range(0, len(new_recs), 100): db_insert(table, new_recs[k:k + 100])
            linked = {safe_str(x).upper() for x in dfm["misa_code"]}
            crm_only = [safe_str(r.get("short_name")) for r in fetch_all_rows(table) if safe_str(r.get("misa_code")).upper() not in linked]
            dup_names = [k for k, v in collections.Counter(safe_str(r.get("short_name")).upper() for r in fetch_all_rows(table)).items() if v > 1 and k]
            st.session_state["_msg_misa"] = (f"✅ {label}: nối được {n_link}, thêm mới {n_new} (tên viết tắt tự gợi ý – nên kiểm tra & đặt mã kín). "
                                             f"{len(crm_only)} đối tượng trong CRM chưa có trong MISA" + (f": {', '.join(crm_only[:15])}…" if crm_only else ".")
                                             + (f" ℹ️ Nhiều mục CRM chung 1 MST (đã nối cùng mã MISA): " + "; ".join(", ".join(v) for v in same_mst.values()) + "." if same_mst else "")
                                             + (f" ⚠️ Tên viết tắt bị TRÙNG trong CRM – nên gộp/xóa bớt: {', '.join(dup_names)}." if dup_names else ""))
            rerun_local(st)

        if f_kh and c1.button("🔄 Đồng bộ khách hàng", key="btn_misa_kh"): sync_partners(f_kh, "crm_customers", "Khách hàng")
        if f_ncc and c2.button("🔄 Đồng bộ nhà cung cấp", key="btn_misa_ncc"): sync_partners(f_ncc, "crm_suppliers", "Nhà cung cấp")

        if f_tk:
            as_of, dft = read_misa_stock(f_tk.getvalue())
            if dft.empty: st.error("Không đọc được file Tổng hợp tồn kho (cần cột 'Mã hàng').")
            else:
                st.write(f"**Tồn kho MISA đến ngày {as_of or '?'}**: {dft.sku.nunique()} mã, giá trị **{fmt_num(dft.value.sum())} đ**")
                an = stock_anomalies(dft)
                bad_val = sum(v.value.abs().sum() for k, v in an.items() if k != "Cùng tên nhưng khác mã" and k != "1 mã nằm ở nhiều kho")
                if any(len(v) for v in an.values()):
                    st.warning(f"⚠️ Sổ kho MISA có lỗi cần kế toán xử lý trước khi chốt số dư đầu kỳ (giá trị liên quan ~{fmt_num(bad_val)} đ):")
                    for k, v in an.items():
                        if len(v):
                            with st.expander(f"{k}: {v.sku.nunique()} mã" + (f" – {fmt_num(v.value.sum())} đ" if v.value.sum() else "")):
                                st.dataframe(v, hide_index=True, width="stretch")
                    out = io.BytesIO()
                    with pd.ExcelWriter(out) as xw:
                        for k, v in an.items():
                            if len(v): v.to_excel(xw, sheet_name=re.sub(r"[^\w ]", "", norm_key(k))[:30] or "loi", index=False)
                    st.download_button("⬇️ Xuất Excel lỗi sổ kho (gửi kế toán)", out.getvalue(), f"LOI_SO_KHO_MISA_{safe_fname(as_of)}.xlsx")
                rec, miss, nosku = stock_reconcile(dft, fetch_all_rows("db_customer_orders"), fetch_all_rows("db_supplier_orders"),
                                                   fetch_all_rows("crm_tracking"), build_alias_index())
                short = rec[rec["Thiếu"] > 0]
                st.write(f"**Đối chiếu CRM ↔ MISA**: {len(rec)} mã đang có PO mở · thiếu hàng **{len(short)}** mã · CRM đã nhận nhưng MISA chưa có mã **{len(miss)}** dòng"
                         + (f" · {nosku} dòng PO khách chưa gắn mã (không đối chiếu được)" if nosku else ""))
                if len(short): st.error("⚠️ Thiếu hàng (cần giao > tồn MISA + đang về) – cần đặt thêm NCC:"); st.dataframe(short, hide_index=True, width="stretch")
                if len(miss): st.warning("⚠️ Hàng đã nhận trong CRM nhưng MISA chưa có mã – kế toán cần lập phiếu nhập kho:"); st.dataframe(miss, hide_index=True, width="stretch")
                if len(rec):
                    with st.expander(f"Toàn bộ {len(rec)} mã có PO mở"): st.dataframe(rec, hide_index=True, width="stretch")
                if st.button("🔄 Nhập danh mục hàng + số tồn MISA vào CRM", key="btn_misa_tk"):
                    have = {safe_str(i.get("sku")).upper(): i for i in fetch_all_rows("crm_items")}
                    typ = lambda w: next((t for t in SKU_PREFIX if norm_key(t) in norm_key(w)), "Hàng hóa")
                    new_items, n_upd = [], 0
                    for r in dft.drop_duplicates("sku").to_dict("records"):
                        if r["sku"] in have:
                            it = have[r["sku"]]
                            pay = {k: v for k, v in [("item_name", r["item_name"]), ("unit", r["unit"])] if v and safe_str(it.get(k)) != v}
                            if safe_str(it.get("misa_synced")) != "Y": pay["misa_synced"] = "Y"
                            if pay: db_update("crm_items", pay, "id", it["id"]); n_upd += 1   # chỉ ghi mã có thay đổi (mỗi lệnh ~0,5s)
                        else:
                            new_items.append({"sku": r["sku"], "item_name": r["item_name"], "unit": r["unit"], "item_type": typ(r["warehouse"]),
                                              "source": "MISA", "misa_synced": "Y"})
                    for k in range(0, len(new_items), 200): db_insert("crm_items", new_items[k:k + 200])
                    old_snap = [s["id"] for s in fetch_all_rows("crm_misa_stock") if safe_str(s.get("as_of")) == as_of]
                    for k in range(0, len(old_snap), 200): supabase.table("crm_misa_stock").delete().in_("id", old_snap[k:k + 200]).execute()
                    snap = [dict(r, as_of=as_of) for r in dft.to_dict("records")]
                    for k in range(0, len(snap), 200): db_insert("crm_misa_stock", snap[k:k + 200])
                    st.session_state["_msg_misa"] = f"✅ Tồn kho MISA {as_of}: thêm {len(new_items)} mã hàng mới, cập nhật {n_upd} mã, lưu {len(snap)} dòng tồn để đối soát."
                    rerun_local(st)

    if mode == "customers":
        render_partner_master("crm_customers", "1. QUẢN LÝ KHÁCH HÀNG", "cust", "KH")
    elif mode == "suppliers":
        render_partner_master("crm_suppliers", "2. QUẢN LÝ NHÀ CUNG CẤP", "supp", "NCC")
    elif mode == "skus":
        _ra, _rm, _rs, _rx = _md_slots()
        _skp = st.session_state.get("_md_sku_panel")
        _ra.button("＋ Mã hàng mới", key="md_sku_new", on_click=panel_cb("_md_sku_panel", None if _skp == "new" else "new"))
        with _rm.popover("⋯", help="Liên kết mã, rà trùng"):
            st.button("🔗 Mã bí danh (HEV, IMV, mã NCC)…", key="md_sku_p_alias", width="stretch", on_click=panel_cb("_md_sku_panel", "alias"))
            st.button("🔗 Gắn mã MISA cho giá mua kho…", key="md_sku_p_link", width="stretch", on_click=panel_cb("_md_sku_panel", "link"))
            st.button("🔎 Rà trùng mã hàng", key="md_sku_p_dups", width="stretch", on_click=panel_cb("_md_sku_panel", "dups"))
        _sku_ui.update(save=_rs, xl=_rx, panel=_skp)
        with _rm:
            reset_box("md_sku", "danh mục mã hàng (SKU) + mã bí danh", [("crm_items", None), ("crm_item_aliases", None)])
        render_item_master()
    elif mode == "old_prices":
        if can("see_price"):
            with _md_r:
                reset_box("md_gia", "giá cũ đã import (giữ nguyên báo giá làm trong app)", [("crm_quotations_log", lambda r: safe_str(r.get("history_id")).startswith("IMP-"))])
            render_price_history_import()
            st.divider(); render_entity_quote_import()
        else: st.info("🔒 Tab này chứa giá bán đã báo – vai trò của bạn không được xem.")
    elif mode == "targets":
        if can("see_price"):
            with _md_r:
                reset_box("md_tgt", "toàn bộ giá target", [("crm_target_prices", None)])
            render_price_history_import(target=True)
            st.divider(); render_target_table()
        else: st.info("🔒 Tab này chứa giá target – vai trò của bạn không được xem.")
    if mode != "import":
        return
    _imp_opts = ["Tồn kho MISA", "Template báo giá", "Import data (HS)"]   # 05/12 T6: 3 tab con -> nút chọn trên thanh
    _imp = _md_r.segmented_control("Mục import", _imp_opts, key="md_imp_tab", default=_imp_opts[0], label_visibility="collapsed") or _imp_opts[0]
    tmisa, tt, ti = (t6_box(st, f"md_imp{i}", _imp == o) for i, o in enumerate(_imp_opts))
    with tmisa:
        with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small"):
            reset_box("md_misa", "số tồn kho MISA đã import", [("crm_misa_stock", None)])
        render_misa_import()
        with st.expander("🔁 Đối chiếu CRM ↔ MISA · 3 sổ: bán hàng · công nợ phải thu · mua hàng", expanded=False): render_misa_reconcile()   # 22/11 thu gọn (Progressive Disclosure); PR #162 (chỉ có trên main) – đưa vào staging 08/11 trước khi lên main
        st.divider(); render_stock_count()      # T10 tồn âm + kiểm kê

    # --- TEMPLATE ---
    with tt:
        with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small"):
            reset_box("md_tmpl", "danh sách template (file trên Drive giữ nguyên)", [("crm_templates", None)])
        sec("MASTER DATA · TEMPLATE", "Template báo giá", help="Form báo giá của từng PHÁP NHÂN: đặt tên QUOTE-APL, QUOTE-CSG, QUOTE-OLP, QUOTE-NEXGA "
            "(upload lại cùng tên = thay form). App điền theo NHÃN ô (Quote No., Date, Company Name…) và TÊN CỘT bảng hàng – thêm/bớt/đổi chỗ cột "
            "(vd thêm cột Remark) là tự nhận, không cần sửa phần mềm. Con dấu + chữ ký có sẵn trong form được giữ và tự dời xuống dưới bảng hàng.")
        note("Pháp nhân: " + " · ".join(f"QUOTE-{e}" for e in ENTITIES) + "  ·  Chưa chọn pháp nhân: dùng template tên chứa AAA-QUOTATION hoặc form mặc định.")
        if st.session_state.get("_msg_tmpl"): st.success(st.session_state.pop("_msg_tmpl"))
        with st.form("master_template_upload", border=False, enter_to_submit=False):
            up_t = st.file_uploader("File Template (.xlsx)", type=["xlsx"], key="up_tmpl")
            t_name = st.text_input("Tên Template (Báo giá dùng tên chứa: AAA-QUOTATION)", value="AAA-QUOTATION", key="tmpl_name")
            save_template = st.form_submit_button("Lưu Template", key="btn_save_tmpl")
        if save_template:
            if not up_t: st.error("Chưa chọn file template!")
            elif not t_name.strip(): st.error("Chưa nhập tên template!")
            elif t_name.strip().upper().startswith("QUOTE-") and t_name.strip().upper()[6:] not in ENTITIES:
                st.error(f"Tên form pháp nhân phải là một trong: {', '.join('QUOTE-' + e for e in ENTITIES)}")
            else:
                if t_name.strip().upper().startswith("QUOTE-"):          # thử điền 1 dòng -> form sai (không thấy dòng tiêu đề) thì báo ngay
                    try: fill_entity_quote(up_t.getvalue(), t_name.strip().upper()[6:], {"quote_no": "TEST"}, [{"name": "Test", "qty": 1, "price": 1}])
                    except ValueError as e: st.error(f"❌ {e}"); t_name = ""
                    else: t_name = t_name.strip().upper()
                lnk, fid = upload_to_drive_simple(io.BytesIO(up_t.getvalue()), "CRM_TEMPLATES", f"TMP_{t_name.strip()}.xlsx") if t_name.strip() else ("", "")
                if not t_name.strip(): pass
                elif fid:
                    db_insert("crm_templates", [{"template_name": t_name.strip(), "file_id": fid, "last_updated": datetime.now().strftime("%d/%m/%Y")}])
                    st.session_state["_msg_tmpl"] = f"✅ Đã lưu template '{t_name.strip()}' thành công (File ID: {fid})."
                    rerun_local(st)
                else: st.error("❌ Upload template lên Google Drive thất bại – kiểm tra kết nối Drive/quyền thư mục.")

        df_t = pd.DataFrame(fetch_all_rows("crm_templates"))
        if df_t.empty:
            st.caption("Chưa có template nào – nút Xuất báo giá đang dùng form mặc định.")
        else:
            show_t = df_t.drop(columns=[c for c in ["created_at"] if c in df_t.columns]).copy()
            show_t.insert(0, "Chọn", False)
            ed_t = st.data_editor(show_t, hide_index=True, width="stretch", disabled=[c for c in show_t.columns if c != "Chọn"],
                                  column_config={"id": None}, key=f"ed_tmpl_{st.session_state.get('ver_tmpl', 0)}")
            c_d1, c_d2, c_d3 = st.columns([2, 1, 1])
            pw_t = c_d1.text_input("Mật khẩu Admin", type="password", key="pw_tmpl")
            if c_d2.button("🗑️ Xóa dòng đã chọn", key="btn_del_tmpl"):
                ids = [r["id"] for r in ed_t.to_dict("records") if r.get("Chọn") and r.get("id") is not None]
                if pw_t != ADMIN_PASS: st.error("Sai mật khẩu!")
                elif not ids: st.warning("Chưa chọn dòng nào.")
                else:
                    supabase.table("crm_templates").delete().in_("id", ids).execute()
                    st.session_state["_msg_tmpl"] = f"✅ Đã xóa {len(ids)} template."; st.session_state["ver_tmpl"] = st.session_state.get("ver_tmpl", 0) + 1
                    rerun_local(st)
            if c_d3.button("⚠️ Reset tất cả", key="btn_reset_tmpl"):
                if pw_t != ADMIN_PASS: st.error("Sai mật khẩu!")
                else:
                    supabase.table("crm_templates").delete().neq("id", 0).execute()
                    st.session_state["_msg_tmpl"] = "✅ Đã xóa toàn bộ template."; rerun_local(st)
    # --- IMPORT DATA (UPDATED) ---
    with ti:
      if not can("see_cost"): st.info("🔒 Tab này chứa giá mua (giá vốn) – vai trò của bạn không được xem.")
      else:
            with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small"):
                reset_box("md_imp", "dữ liệu IMPORT DATA", [("crm_import_data", None)])
            sec("MASTER DATA · IMPORT DATA", "Dữ liệu import (forwarder / HS code)")
        
            # Load data
            try:
                df_i = load_data("crm_import_data", order_by="id")
            
                if not df_i.empty:
                    # 1. Bỏ cột created_at (Requirement)
                    if "created_at" in df_i.columns:
                        df_i = df_i.drop(columns=["created_at"])
                
                    # 2. Format Price USD (Requirement: $ và 2 số thập phân)
                    if "import_price_usd" in df_i.columns:
                        def fmt_price(x):
                            try:
                                # Xóa ký tự lạ, chuyển sang float rồi format
                                clean_val = str(x).replace('$', '').replace(',', '').strip()
                                if clean_val == "": return ""
                                val = float(clean_val)
                                return f"${val:,.2f}"
                            except:
                                return x
                        df_i["import_price_usd"] = df_i["import_price_usd"].apply(fmt_price)

                    # 3. Search Box (Requirement)
                    col_search, col_dummy = st.columns([1, 2])
                    with col_search:
                        search_term = search_box("search_import_master", "Tên, HS Code, Part Number")   # 15/11: gõ ở 🔍 chung
                
                    if search_term:
                        # Lọc dữ liệu trên các cột quan trọng
                        _w = [norm_key(x) for x in search_term.split() if norm_key(x)]   # 28/11: không dấu, không lỗi khi gõ ( ) [ ] +
                        _cols = [c for c in ("name_in_forwarder", "name_in_supplier", "name_in_customer", "hscode") if c in df_i.columns]
                        df_i = df_i[df_i[_cols].astype(str).agg(" ".join, axis=1).map(norm_key).map(lambda t: all(x in t for x in _w))]

                # 4. Hiển thị bảng (Requirement: Tăng chiều cao > 20 dòng)
                paged_df(df_i, "import_master", width="stretch", hide_index=True, height=800)   # PA1/P5: 1.500+ dòng -> 200 dòng/trang
            except Exception as e:
                st.info(f"Chưa có dữ liệu hoặc đang tải... ({e})")

            st.write("---")
            st.write("📥 **Import Dữ Liệu IMPORT DATA (Ghi đè toàn bộ)**")
            note("Yêu cầu file có 10 cột theo đúng thứ tự: No, Name Forwarder, Name Supplier, Name Customer, Qty, UoM, Price, Tax, HSCode, Info")
            up_i = st.file_uploader("Upload Excel IMPORT DATA", type=["xlsx"], key="up_import_data_master")

            _ok_imp = del_ok("import_data", len(fetch_all_rows("crm_import_data")) if up_i else 0, "dòng IMPORT DATA cũ (thay bằng file mới)")
            if up_i and st.button("🚀 CẬP NHẬT IMPORT DATA") and del_pass(_ok_imp):
                try:
                    # 16/11: ghép THEO TÊN CỘT (trước: lấy 10 cột đầu theo thứ tự -> lệch cột là loạn dữ liệu); ghi mới xong mới xoá cũ
                    data, miss = read_import_data(up_i.getvalue())
                    if miss: st.error("❌ Không nhận ra cột: " + ", ".join(miss) + ". Tiêu đề cần có: " + ", ".join(h for _, h, _ in IMPORT_DATA_HEAD))
                    elif not data: st.warning("File rỗng!")
                    else:
                        old_ids = [r.get("id") for r in fetch_all_rows("crm_import_data")]
                        bad = db_insert_each("crm_import_data", data)
                        if bad: st.error(f"❌ {len(bad)} dòng không ghi được (chưa xoá dữ liệu cũ): " + "; ".join(e for _, e in bad[:3]))
                        else:
                            for k in range(0, len(old_ids), 200): supabase.table("crm_import_data").delete().in_("id", old_ids[k:k + 200]).execute()
                            st.toast(f"Đã import thành công {len(data)} dòng dữ liệu!", icon="✅")
                            time.sleep(1)
                            rerun_local(st)
                except Exception as e:
                    st.error(f"Lỗi Import: {e}")
