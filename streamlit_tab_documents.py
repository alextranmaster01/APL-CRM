from erp_hint import hint as ihint  # 23/11: chữ giải thích → nút ⓘ
from crm_action_hub import route_focus, set_view, show_hub, data_hub, data_detail_head
from crm_tab_fragment import crm_tab_fragment, rerun_local

@crm_tab_fragment
def render(
    DOC_MOVE_COLS,
    DOC_ROOT,
    DOC_TABLE,
    DOC_TYPES,
    ENTITIES,
    _app_memo,
    _drive_err,
    _recovery_generation,
    audit,
    can,
    db_update,
    doc_filter,
    doc_folder,
    doc_get,
    doc_link_po,
    doc_move,
    doc_purge,
    doc_save,
    doc_trash,
    doc_zip,
    docs_by_po,
    drive_health,
    fetch_all_rows,
    grid_row,
    is_true,
    load_data,
    note,
    parse_date,
    pd,
    po_doc_missing,
    po_key,
    po_stage_style,
    pw_button,
    read_table_cached,
    recovery_locked_doc_ids,
    render_fx_fund,
    render_payments,
    render_supplier_payments,
    safe_str,
    search_box,
    sec,
    st,
    to_float,
    toolbar,
    urgent_waiting,
    vn_now,
):
    _focus_fin = st.session_state.get("_workflow_focus") or {}
    state = st.session_state
    state.setdefault("docs_view_mode", "hub")
    supplier_access = can("pay_supplier")
    focus_target = ("supplier_pay" if _focus_fin.get("kind") == "supplier_payment" and supplier_access else
                    "by_po" if _focus_fin.get("group") == "doc_review" else
                    "payment_invoice" if _focus_fin.get("kind") == "payment" else None)
    route_focus(st, "docs_view_mode", _focus_fin, focus_target)
    if state.docs_view_mode == "supplier_pay" and not supplier_access:
        state.docs_view_mode = "hub"
    mode = state.docs_view_mode

    try:
        _docs = read_table_cached(DOC_TABLE); _docs_ok = True
    except Exception as e:
        _docs, _docs_ok = [], False
        st.warning(f"Chưa có bảng `{DOC_TABLE}` – chạy **CRM_DOCUMENTS.sql** (hoặc SUPABASE_MIGRATION.sql) trong Supabase SQL Editor rồi tải lại trang. "
                   f"Chi tiết: {str(e)[:150]}")
    _live = [r for r in _docs if not is_true(r.get("deleted"))]
    _pays = fetch_all_rows("crm_payments")
    _inv_by_po = {po_key(p.get("po_no")): p for p in _pays if safe_str(p.get("po_no"))}
    _by_po = docs_by_po(_docs)
    _po_chk = []                       # PO đã giao (có phiếu thanh toán): đủ biên bản giao hàng + file hoá đơn chưa?
    for p in _pays:
        k = po_key(p.get("po_no")); ds = _by_po.get(k, [])
        bb, hd, miss = po_doc_missing(p, ds); inv_no = safe_str(p.get("invoice_no")).strip()
        _po_chk.append({"PO": safe_str(p.get("po_no")), "Khách": safe_str(p.get("partner")), "Ngày giao": safe_str(p.get("delivered_date")),
                        "Thanh toán": "⚡ Giao gấp – chờ hàng NK" if urgent_waiting(p) else safe_str(p.get("payment_status")), "Số HĐ": inv_no, "🚚 BB giao": bb, "🧾 File HĐ": hd,
                        "Chứng từ khác": len(ds) - bb - hd, "Còn thiếu": ", ".join(miss) or "✅ Đủ"})
    _n_miss = sum(r["Còn thiếu"] != "✅ Đủ" for r in _po_chk)
    if mode == "hub":
        cards = [
            ("by_po", f"Theo PO · `{_n_miss} thiếu`", True),
            ("payment_invoice", "Thanh toán & xuất HĐ", False),
            ("documents", f"Chứng từ · `{len(_live)}`", False),
        ]
        if supplier_access:
            cards.append(("supplier_pay", "Trả NCC", False))
        def quick_search(target, query):
            state["doc_q"] = query
            state["_ondemand_doc_find"] = True
            set_view(st, "docs_view_mode", "documents")
        data_hub(st, "docs_view_mode", "Hóa đơn & Chứng từ", cards,
                 search=({"Chứng từ":"documents"},quick_search),count=f"{len(_live)} chứng từ · {_n_miss} PO còn thiếu",
                 shortcuts=(("documents","Thêm chứng từ"),("payment_invoice","Thanh toán & xuất HĐ")))
        return
    data_detail_head(st, "docs_view_mode", {"by_po":"Chứng từ theo PO","payment_invoice":"Thanh toán & xuất HĐ","documents":"Chứng từ","supplier_pay":"Trả NCC"}.get(mode,"Hóa đơn & Chứng từ"), "docs_back_to_hub")
    sec("HOÁ ĐƠN · CHỨNG TỪ", "Hóa đơn & chứng từ",
        f"File gốc ở Google Drive › {DOC_ROOT}/Pháp nhân/Năm/Khách/PO (riêng tư, không ghi đè). Xoá = vào 🗑 Thùng rác, khôi phục được.",
        help="Hoá đơn GTGT, biên bản nghiệm thu, biên bản giao hàng, hợp đồng… Mỗi file có mã SHA-256 để chặn tải trùng và kiểm bản sao lưu.", page=True)
    if _drive_err:
        st.error("Không thể xác thực Google Drive. **KHÔNG** đánh dấu chứng từ đã lưu; việc tải lên/tải xuống đang bị chặn.")
        with st.expander("Cách khắc phục Google Drive TEST", expanded=False):
            st.write("Streamlit Cloud → apl-crm-test → Settings → Secrets → mục [google_oauth].")
            st.write("Đối chiếu `client_id` + `client_secret` cùng OAuth Web Client đã dùng cấp `refresh_token` từ OAuth Playground. Tài khoản Gmail phải là tài khoản TEST được cấp quyền.")
            st.caption(f"Thông tin chẩn đoán: {_drive_err}")
            if st.button("Kiểm tra lại kết nối Google Drive", key="docs_drive_recheck"):
                drive_health.clear(); rerun_local(st)
    if st.session_state.get("_doc_msg"): st.success(st.session_state.pop("_doc_msg"))
    try:
        # chỉ để HIỂN THỊ thùng rác: chứng từ bị khoá chỉ đổi khi xoá/khôi phục (= đổi phiên bản dữ liệu) -> nhớ theo phiên bản.
        # Thao tác khôi phục/xoá hẳn vẫn kiểm lại thật qua protect_recovery_documents().
        _lk = _app_memo("recovery_locked_docs")
        if _lk.get("gen") != _recovery_generation: _lk.update(gen=_recovery_generation, ids=recovery_locked_doc_ids())
        _recovery_locked_docs=set(_lk["ids"])
    except Exception:
        st.error("Không xác minh được bảo vệ bản chụp chứng từ. Chưa mở chức năng khôi phục/xoá hẳn.")
        st.stop()
    _bin = [r for r in _docs if is_true(r.get("deleted")) and not is_true(r.get("purged")) and str(r.get("id")) not in _recovery_locked_docs]
    if _recovery_locked_docs:
        note("Chứng từ thuộc bản chụp xoá PO/Reset được giữ riêng. Dùng Khôi phục từ backup để khôi phục toàn bộ; không khôi phục hay xoá hẳn riêng lẻ.")
    _docs_kept = [r for r in _docs if not is_true(r.get("purged"))]
    if mode == "payment_invoice":
        render_payments()
        return
    if mode == "supplier_pay":
        render_supplier_payments()
        if st.toggle("💱 Quỹ ngoại tệ (tỷ giá xuất quỹ bình quân)", key="fx_show"):
            render_fx_fund()
        return
    if mode == "by_po":
        note("Luồng PO: hàng về → GIAO (file bằng chứng tự lưu thành 🚚 Biên bản giao hàng) → XUẤT HOÁ ĐƠN ở Hóa đơn & Chứng từ › Thanh toán "
                   "(bắt buộc file HĐ, tự lưu 🧾) → thu tiền. Bảng dưới kiểm từng PO đã đủ chứng từ chưa; thiếu thì thêm ở 📁 Chứng từ › 📤 Thêm.")
        if not _po_chk: st.caption("Chưa có PO nào giao xong.")
        else:
            def _doc_fill(_fr, fkey):
                """XỬ LÝ TẠI CHỖ: nộp ngay file còn thiếu cho đúng PO, không phải sang tab Thêm điền lại (dùng cho thanh việc + tick PO 15/11)."""
                _need = [n for n, lbl in (("Biên bản giao hàng", "biên bản giao hàng"), ("Hóa đơn GTGT", "file hoá đơn")) if lbl in _fr["Còn thiếu"]]
                if not (_need and _docs_ok): return
                with st.form(fkey, clear_on_submit=True):
                    f1, f2 = st.columns([1, 2])
                    _ft = f1.selectbox("Bổ sung", _need, key=fkey + "_type")
                    _ff = f2.file_uploader("File đã ký / hoá đơn (PDF, ảnh, XML)", accept_multiple_files=True, key=fkey + "_files")
                    if st.form_submit_button("💾 Lưu vào hồ sơ PO này", type="primary"):
                        _inv = safe_str(_fr.get("Số HĐ")) if _ft == "Hóa đơn GTGT" else ""
                        if not _ff: st.error("Chưa chọn file. Chưa lưu gì.")
                        else:
                            _ok, _err = doc_link_po([_fr["PO"]], _ff, _ft, _fr["Khách"], _inv)
                            if _ok: st.session_state["_doc_msg"] = f"Đã lưu {_ft} cho PO {_fr['PO']}."; rerun_local(st)
                            st.error(_err)
            if st.session_state.get("doc_po_tbl__pick") is not None:   # 22/11 anh Alex: đang bổ sung chứng từ 1 PO -> ẩn bộ lọc (vẫn vẽ -> giữ key/state)
                st.markdown("<style>.st-key-doc_po_miss{display:none!important}</style>", unsafe_allow_html=True)
            _only = st.toggle(f"Chỉ PO còn thiếu ({_n_miss})", value=False, key="doc_po_miss", help="16/11: mặc định hiện ĐỦ mọi PO; bật để chỉ xem PO còn thiếu chứng từ")
            # Giữ PO đang xử lý (render_payments đã pop _workflow_focus ở tab Thanh toán) cho tới khi bấm "Xem toàn bộ"
            if _focus_fin.get("po") and (_focus_fin.get("group") == "doc_review" or _focus_fin.get("kind") == "payment"):
                st.session_state["_doc_po_focus"] = dict(_focus_fin)
            elif not st.session_state.get("_focus_bar"):      # đã đóng thanh việc / rời trang → bỏ lọc
                st.session_state.pop("_doc_po_focus", None)
            _doc_focus = st.session_state.get("_doc_po_focus") or {}
            _focus_po = po_key(_doc_focus.get("po"))
            if _focus_po:
                _focused_doc_rows = [r for r in _po_chk if po_key(r.get("PO")) == _focus_po]
                if _focused_doc_rows and all(r["Còn thiếu"] == "✅ Đủ" for r in _focused_doc_rows):
                    st.success(f"✅ PO **{_doc_focus.get('po')}** đã đủ chứng từ (biên bản giao + file hoá đơn). Bấm ✅ Xong ở thanh trên để sang việc kế.")
                elif _focused_doc_rows:
                    st.warning(f"PO **{_doc_focus.get('po')}** đang cần kiểm tra chứng từ: " +
                               "; ".join(str(r["Còn thiếu"]) for r in _focused_doc_rows if r["Còn thiếu"] != "✅ Đủ"))
                    _fr = _focused_doc_rows[0]
                    _doc_fill(_fr, "f_doc_focus_add")
                else:
                    st.warning("Chưa có phiếu thanh toán/biên bản giao liên kết để kiểm tra PO này; đừng đánh dấu đã đủ.")
                if st.button("← Xem toàn bộ PO cần chứng từ", key="doc_focus_clear"):
                    st.session_state.pop("_workflow_focus", None); st.session_state.pop("_doc_po_focus", None)
                    rerun_local(st)
            _po_display = ([r for r in _po_chk if po_key(r.get("PO")) == _focus_po] if _focus_po else    # đang xử lý 1 PO: luôn hiện PO đó, kể cả đã đủ
                           [r for r in _po_chk if not _only or r["Còn thiếu"] != "✅ Đủ"])
            if _po_display:
                # 15/11: PO còn thiếu lên đầu; tick 1 PO -> tự mở mục "Chứng từ còn thiếu" của đúng PO đó (bỏ tick ẩn)
                _po_display = sorted(_po_display, key=lambda r: r["Còn thiếu"] == "✅ Đủ")
                _po_display = [{"PO": r["PO"], "Còn thiếu": r["Còn thiếu"], **{k: v for k, v in r.items() if k not in ("PO", "Còn thiếu")}} for r in _po_display]
                from erp_expenses import _picked
                _pi = _picked(st, pd, pd.DataFrame(_po_display), "doc_po_tbl", [], "Tick 1 PO để bổ sung chứng từ còn thiếu ngay tại đây.",
                              style=lambda v: po_stage_style(v, ("PO",)), back=True)   # 22/11 Master-Detail · 16/11: màu dòng theo công đoạn như Quản lý PO
                if _pi is not None and not _focus_po:
                    _fr = _po_display[_pi]
                    with st.expander(f"📎 Chứng từ còn thiếu · PO {_fr['PO']}", expanded=True):
                        if _fr["Còn thiếu"] == "✅ Đủ": st.success("PO này đã đủ biên bản giao + file hoá đơn.")
                        elif not _docs_ok: st.warning("Chưa lưu được chứng từ (Google Drive / bảng chứng từ chưa sẵn sàng).")
                        else: st.caption(f"Còn thiếu: {_fr['Còn thiếu']}"); _doc_fill(_fr, "f_doc_pick_add")
            else:
                st.info("Không có chứng từ liên kết phù hợp bộ lọc. Mở Chứng từ → Thêm để bổ sung file thực tế.")

        return

    _po_opts = [""] + sorted({safe_str(p.get("po_no")).strip() for p in _pays} | {safe_str(o.get("po_number")).strip() for o in fetch_all_rows("db_customer_orders")} - {""})
    _custs = load_data("crm_customers")
    _cust_opts = [""] + (sorted(_custs["short_name"].dropna().astype(str).unique().tolist()) if not _custs.empty and "short_name" in _custs.columns else [])
    # Each section is gated, rather than executing every native tab on each rerun.
    _doc_sections = ["📤 Thêm", "🔎 Tra cứu & tải về", f"🗑 Thùng rác ({len(_bin)}) & sao lưu"]
    if state.pop("_ondemand_doc_find", False):
        state["ondemand_doc_section"] = 1
    _doc_section = st.radio("Chức năng chứng từ", range(3), key="ondemand_doc_section",
                            format_func=lambda i: _doc_sections[i], horizontal=True, label_visibility="collapsed")
    if _doc_section == 0:
        with st.form("f_doc_add", clear_on_submit=True):
            a1, a2, a3 = grid_row(n=3)
            n_type = a1.selectbox("Loại chứng từ *", list(DOC_TYPES))
            n_no = a2.text_input("Số chứng từ / số hoá đơn", help="Hoá đơn: bỏ trống -> lấy số HĐ đã nhập ở Hóa đơn & Chứng từ › Thanh toán của PO")
            n_date = a3.date_input("Ngày chứng từ *", value=vn_now().date(), format="DD/MM/YYYY")
            b1, b2, b3 = grid_row(n=3)
            n_ent = b1.selectbox("Pháp nhân *", [""] + ENTITIES)
            n_cus = b2.selectbox("Khách hàng *", _cust_opts, accept_new_options=True, help="Bỏ trống -> lấy khách của PO")
            n_po = b3.selectbox("PO", _po_opts, accept_new_options=True)
            c1, c2 = grid_row(1, 2, n=3)
            n_amt = c1.number_input("Số tiền (VND)", min_value=0.0, step=1000.0, format="%.0f")
            n_note = c2.text_input("Ghi chú")
            n_files = st.file_uploader("File (PDF, ảnh, Word, Excel, XML hoá đơn điện tử…) *", accept_multiple_files=True, key="doc_up")
            if st.form_submit_button("💾 Lưu chứng từ", type="primary", disabled=not _docs_ok):
                _p = _inv_by_po.get(po_key(n_po), {})
                cus = safe_str(n_cus) or safe_str(_p.get("partner"))
                no = n_no.strip() or (safe_str(_p.get("invoice_no")) if n_type == "Hóa đơn GTGT" else "")
                miss = [x for x, v in (("file", n_files), ("pháp nhân", n_ent), ("khách hàng", cus)) if not v]
                if n_type == "Hóa đơn GTGT" and not no: miss.append("số hoá đơn")
                if miss: st.error("Thiếu: " + ", ".join(miss) + ". Chưa lưu gì.")
                else:
                    meta = {"doc_type": n_type, "doc_no": no, "doc_date": n_date.strftime("%d/%m/%Y"), "entity": n_ent, "customer": cus,
                            "po_no": safe_str(n_po).strip(), "amount": float(n_amt or 0), "note": n_note.strip()}
                    saved, dups, errs = doc_save(n_files, meta, _docs)
                    if dups: st.warning("Đã có sẵn, không lưu lại: " + "; ".join(f"**{n}** = {w}" for n, w in dups))
                    if errs: st.error(f"Không tải lên Drive được: {', '.join(errs)} – chưa lưu các file này, thử lại.")
                    if saved:
                        st.session_state["_doc_msg"] = f"Đã lưu {len(saved)} file vào {'/'.join(doc_folder(n_ent, cus, n_po, meta['doc_date']))}."
                        if not dups and not errs: rerun_local(st)
                        st.success(st.session_state.pop("_doc_msg"))

    if _doc_section == 1:
        with toolbar():
            f_q = search_box("doc_q", "Số HĐ, PO, khách, ghi chú…", width=260)
            f_t = st.multiselect("Loại", list(DOC_TYPES), key="doc_f_type", placeholder="Mọi loại", label_visibility="collapsed", width=260)
            f_e = st.selectbox("Pháp nhân", [""] + ENTITIES, key="doc_f_ent", format_func=lambda x: x or "Mọi pháp nhân", label_visibility="collapsed", width=160)
            _years = sorted({str(d.year) for d in (parse_date(r.get("doc_date")) for r in _live) if d}, reverse=True)
            f_y = st.selectbox("Năm", [""] + _years, key="doc_f_year", format_func=lambda x: x or "Năm: Tất cả", label_visibility="collapsed", width=130)
        _view = doc_filter(_live, f_q, f_t, f_e, f_y)
        if not _view: st.caption("Chưa có chứng từ nào khớp." if _live else "Chưa có chứng từ. Thêm ở 📁 Chứng từ › 📤 Thêm.")
        else:
            _ec = ["doc_type", "doc_no", "doc_date", "entity", "customer", "po_no", "amount", "note"]
            df_d = pd.DataFrame([{"id": r["id"], "pick": False, **{c: r.get(c) for c in _ec},
                                  "file_name": r.get("file_name"), "size_kb": r.get("size_kb"), "uploaded_by": r.get("uploaded_by"), "uploaded_at": r.get("uploaded_at")}
                                 for r in _view])
            for c in _ec:
                if c != "amount": df_d[c] = df_d[c].apply(safe_str)
            df_d["amount"] = df_d["amount"].apply(to_float)
            _ver = st.session_state.get("doc_ed_ver", 0)
            ed_d = st.data_editor(df_d, hide_index=True, width="stretch", key=f"ed_docs_{_ver}",
                                  disabled=["id", "file_name", "size_kb", "uploaded_by", "uploaded_at"], column_order=["pick"] + [c for c in df_d.columns if c not in ("id", "pick")],
                                  column_config={"pick": st.column_config.CheckboxColumn("☑", width="small", help="Tick để tải về / cho vào thùng rác"),
                                                 "doc_type": st.column_config.SelectboxColumn("Loại", options=list(DOC_TYPES), required=True),
                                                 "doc_no": "Số CT", "doc_date": st.column_config.TextColumn("Ngày (dd/mm/yyyy)"),
                                                 "entity": st.column_config.SelectboxColumn("Pháp nhân", options=ENTITIES, required=True), "customer": "Khách", "po_no": "PO",
                                                 "amount": st.column_config.NumberColumn("Số tiền", format="localized"), "note": st.column_config.TextColumn("Ghi chú", width="medium"),
                                                 "file_name": st.column_config.TextColumn("File", width="medium"), "size_kb": st.column_config.NumberColumn("KB"),
                                                 "uploaded_by": "Người tải", "uploaded_at": "Lúc tải"})
            _recs = ed_d.to_dict("records"); _old = {r["id"]: r for r in _view}
            _pick = [_old[r["id"]] for r in _recs if is_true(r.get("pick"))]
            with st.container(horizontal=True, vertical_alignment="center", gap="small"):
                if st.button("💾 Lưu sửa thông tin", key="btn_doc_save"):
                    n_ch, bad = 0, []
                    for r in _recs:
                        o = _old[r["id"]]
                        pay = {c: (to_float(r[c]) if c == "amount" else safe_str(r[c]).strip()) for c in _ec
                               if (to_float(r[c]) != to_float(o.get(c)) if c == "amount" else safe_str(r[c]).strip() != safe_str(o.get(c)))}
                        if not pay: continue
                        if "doc_date" in pay and not parse_date(pay["doc_date"]): bad.append(safe_str(o.get("file_name"))); continue
                        if any(c in pay for c in DOC_MOVE_COLS):
                            nf = doc_move({**o, **pay})
                            if nf: pay["folder_id"] = nf
                        db_update(DOC_TABLE, pay, "id", r["id"]); n_ch += 1
                    if n_ch: audit("sửa chứng từ", DOC_TABLE, f"{n_ch} dòng")
                    if bad: st.error(f"Ngày không đúng dạng dd/mm/yyyy, chưa lưu: {', '.join(bad)}")
                    else:
                        st.session_state["_doc_msg"] = f"Đã lưu {n_ch} chứng từ." if n_ch else "Không có thay đổi."
                        st.session_state["doc_ed_ver"] = _ver + 1; rerun_local(st)
                if _pick:
                    if st.button(f"⬇️ Chuẩn bị tải {len(_pick)} file", key="btn_doc_dl"):
                        if len(_pick) == 1:
                            _b, _src = doc_get(_pick[0])
                            st.session_state["_doc_dl"] = (_b, _pick[0].get("file_name")) if _b is not None else None
                            if _src == "SAI MÃ": st.warning("File không khớp mã SHA-256 lúc tải lên (đã bị sửa?) – kiểm tra kỹ.")
                        else:
                            z, nbad = doc_zip(_pick)
                            st.session_state["_doc_dl"] = (z, f"CHUNG_TU_{vn_now():%Y%m%d_%H%M}.zip")
                            if nbad: st.warning(f"{nbad} file thiếu / sai mã – xem cột Kiểm tra trong DANH_MUC.xlsx")
                        if not st.session_state["_doc_dl"]: st.error("Không tải được file từ Drive.")
                    if pw_button(f"🗑 Cho {len(_pick)} chứng từ vào thùng rác", "btn_doc_trash"):
                        doc_trash(_pick); st.session_state["_doc_msg"] = f"Đã cho {len(_pick)} chứng từ vào 🗑 Thùng rác (khôi phục được)."
                        st.session_state["doc_ed_ver"] = _ver + 1; rerun_local(st)
                if st.session_state.get("_doc_dl"):
                    _b, _n = st.session_state["_doc_dl"]
                    st.download_button(f"💾 Tải về: {_n}", _b, file_name=_n, key="btn_doc_dl_get", type="primary")

    if _doc_section == 2:
        note("Chứng từ ở đây vẫn còn nguyên file trên Drive, khôi phục được. Xoá hẳn: chỉ Giám đốc, BẮT BUỘC tải ZIP sao lưu trước; "
                   "bản trên Mega không bị xoá.")
        if _bin:
            df_b = pd.DataFrame([{"id": r["id"], "pick": False, "doc_type": r.get("doc_type"), "doc_no": r.get("doc_no"), "customer": r.get("customer"),
                                  "po_no": r.get("po_no"), "file_name": r.get("file_name"), "deleted_by": r.get("deleted_by"), "deleted_at": r.get("deleted_at")} for r in _bin])
            ed_b = st.data_editor(df_b, hide_index=True, width="stretch", key=f"ed_docbin_{st.session_state.get('doc_ed_ver', 0)}",
                                  disabled=[c for c in df_b.columns if c != "pick"], column_order=[c for c in df_b.columns if c != "id"],
                                  column_config={"pick": st.column_config.CheckboxColumn("☑", width="small"), "doc_type": "Loại", "doc_no": "Số CT", "customer": "Khách",
                                                 "po_no": "PO", "file_name": "File", "deleted_by": "Người xoá", "deleted_at": "Lúc xoá"})
            _rb = [r for r in _bin if r["id"] in {x["id"] for x in ed_b.to_dict("records") if is_true(x.get("pick"))}]
            if st.button(f"♻️ Khôi phục {len(_rb)} chứng từ", key="btn_doc_restore", disabled=not _rb):
                doc_trash(_rb, restore=True); st.session_state["_doc_msg"] = f"Đã khôi phục {len(_rb)} chứng từ."
                st.session_state["doc_ed_ver"] = st.session_state.get("doc_ed_ver", 0) + 1; rerun_local(st)
            if _rb and can("danger"):
                with st.expander(f"🔥 Xoá hẳn {len(_rb)} chứng từ (phải sao lưu trước)"):
                    _ids = sorted(r["id"] for r in _rb)
                    if st.button(f"📦 Bước 1: Tạo ZIP sao lưu {len(_rb)} file", key="btn_doc_purge_zip"):
                        z, nbad = doc_zip(_rb)
                        st.session_state["_doc_purge"] = (z, f"TRUOC_KHI_XOA_{vn_now():%Y%m%d_%H%M}.zip", _ids, nbad)
                    _pz = st.session_state.get("_doc_purge")
                    if _pz and _pz[2] == _ids:
                        if _pz[3]: st.warning(f"{_pz[3]} file thiếu / sai mã trên Drive – xem DANH_MUC.xlsx trong ZIP.")
                        st.download_button(f"💾 Bước 2: Tải {_pz[1]} về máy", _pz[0], file_name=_pz[1], key="btn_doc_purge_get", type="primary")
                        _got = st.checkbox("Tôi đã tải và cất file ZIP này", key="doc_purge_ok")
                        if _got and pw_button(f"🔥 Bước 3: Xoá hẳn {len(_rb)} chứng từ", "btn_doc_purge"):
                            doc_purge(_rb, _pz[1]); st.session_state.pop("_doc_purge", None)
                            st.session_state["_doc_msg"] = f"Đã xoá hẳn {len(_rb)} chứng từ (sao lưu: {_pz[1]}; Drive giữ trong thùng rác 30 ngày, Mega vẫn còn)."
                            st.session_state["doc_ed_ver"] = st.session_state.get("doc_ed_ver", 0) + 1; rerun_local(st)
                    else: ihint(st, "Bấm Bước 1 để tạo bản sao lưu đúng các chứng từ đang tick.")

    if _doc_section == 2:
        _kb = sum(to_float(r.get("size_kb")) for r in _docs_kept)
        st.markdown(f"**{len(_live)}** chứng từ đang dùng · **{len(_bin)}** trong thùng rác · tổng **{_kb / 1024:,.1f} MB**")
        note(f"Sao lưu: ① file gốc Google Drive › {DOC_ROOT} (thùng rác 30 ngày + lịch sử phiên bản) · ② Mega: máy văn phòng chạy DONG_BO_MEGA.bat "
                   "mỗi ngày – chép 1 chiều Drive → Mega, KHÔNG xoá bên nào · ③ danh mục ở bảng crm_documents (DB chặn xoá; có trong SAO_LUU_HANG_NGAY.bat) "
                   "· ④ ZIP dưới đây – có DANH_MUC.xlsx kiểm từng file bằng SHA-256.")
        _by = st.selectbox("Năm chứng từ", ["Tất cả"] + sorted({str(d.year) for d in (parse_date(r.get("doc_date")) for r in _docs_kept) if d}, reverse=True), key="doc_bak_year")
        _bak_bin = st.checkbox("Gồm cả chứng từ trong thùng rác", value=True, key="doc_bak_bin")
        if st.button("📦 Tạo bản sao lưu ZIP", key="btn_doc_bak", disabled=not _docs_kept):
            _src = doc_filter(_docs_kept if _bak_bin else _live, year="" if _by == "Tất cả" else _by)
            with st.spinner(f"Đang tải {len(_src)} file từ Drive…"):
                z, nbad = doc_zip(_src)
            st.session_state["_doc_bak"] = (z, f"SAO_LUU_CHUNG_TU_{_by}_{vn_now():%Y%m%d_%H%M}.zip", len(_src), nbad)
            audit("sao lưu chứng từ", DOC_TABLE, f"{len(_src)} file, lỗi {nbad}")
        if st.session_state.get("_doc_bak"):
            z, n, cnt, nbad = st.session_state["_doc_bak"]
            (st.error if nbad else st.success)(f"{cnt} file · {len(z) / 1048576:,.1f} MB · " + (f"⚠️ {nbad} file thiếu / sai mã (xem DANH_MUC.xlsx)" if nbad else "tất cả khớp SHA-256 ✅"))
            st.download_button(f"💾 Tải {n}", z, file_name=n, key="btn_doc_bak_get", type="primary")
