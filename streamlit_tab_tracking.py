from hashlib import sha256
from erp_hint import hint as ihint  # 23/11: chữ giải thích → nút ⓘ
from crm_action_hub import hub_back, route_focus, set_view, show_hub
from crm_tab_fragment import crm_tab_fragment, rerun_local

@crm_tab_fragment
def render(
    BILL_INBOX,
    BILL_OPEN,
    CURRENT_USER,
    CUSTOMS_TABLE,
    ORDER_CONFIRM_HOURS,
    ORDER_SOON_HOURS,
    ORDER_WAIT,
    ROW_PICK,
    TRACK_TRANSIT_STATUSES,
    _bump,
    _erp_section_fold,
    _esc,
    _role_pages,
    awb_find,
    bill_apply,
    bill_candidates,
    bill_inbox_rows,
    bill_inbox_sync,
    can,
    customs_key,
    customs_name_of,
    customs_names,
    datetime,
    db_insert,
    db_update,
    deadline_badge,
    doc_link_po,
    doc_po_summary,
    docs_by_po,
    drive_img_url,
    fetch_all_rows,
    file_text,
    fold_row,
    follow_mark_delivered,
    invoice_rows_needed,
    is_ncc_of,
    is_paid_row,
    kh_line_due,
    ncc_children,
    ncc_links,
    norm_key,
    one_job,
    order_left_txt,
    order_pending,
    parse_date,
    pd,
    pick_view,
    pn_find,
    pn_parse,
    po_delete_btn,
    po_follow_rows,
    po_follow_groups,
    po_key,
    po_pick_one,
    po_register_key,
    po_row_text,
    po_stage_style,
    po_state_vi,
    qc_confirm,
    render_bbgh,
    render_customs_decl,
    render_po_follow,
    render_po_follow_sync,
    render_qc,
    render_shipments,
    safe_str,
    search_box,
    sec,
    sel_row,
    shipment_order_managed,
    st,
    stock_issue_guard,
    supabase,
    table_has_col,
    supplier_order_action,
    supplier_po_file,
    tg_esc,
    tg_event,
    time,
    to_float,
    track_status_vi,
    trk_line_due,
    upload_proof,
    urgent_box,
    urgent_release,
    vn_now,
    workflow_focus_selection,
):
    state = st.session_state
    state.setdefault("tracking_view_mode", "hub")
    focus = state.get("_workflow_focus") or one_job()
    target = {"follow": "countdown", "bbgh": "countdown", "tracking": "active",
              "customs": "customs", "qc": "customs"}.get(focus.get("kind"))
    route_focus(st, "tracking_view_mode", focus, target)
    number = state.get("_po_tracking_number")
    if number and state.get("_tracking_lookup_seen") != number:
        state._tracking_lookup_seen = number
        state.tracking_view_mode = "active"
    if not number:
        state.pop("_tracking_lookup_seen", None)
    mode = state.tracking_view_mode
    left, right = st.columns([3, 1])
    if mode != "hub":
        hub_back(st, "tracking_back_to_hub", set_view, (st, "tracking_view_mode", "hub"), where=left)
    with right:
        render_po_follow_sync()
    if mode == "hub":
        rows, error = po_follow_rows()
        if error:
            badge = ""
        else:
            pending = [group for group in po_follow_groups(rows) if group["pending"]]
            overdue = sum(group["level"] == "overdue" for group in pending)
            badge = f" · `{len(pending)} PO cần giao · {overdue} quá hạn`"
        show_hub(st, "tracking_view_mode", [
            ("countdown", "Đếm ngược giao hàng" + badge, True),
            ("active", "Theo dõi (Active)", False),
            ("customs", "Kiện hàng & HQ", False),
        ])
        return

    if mode == "active" and number:
        _pc = st.session_state["_po_tracking_customer"]
        _pn = st.session_state["_po_tracking_number"]
        st.info(f"Đang tra cứu PO {_pn} · {_pc}. Các bảng Tracking bên dưới vẫn có bộ lọc riêng.")
        _related = [r for r in fetch_all_rows("crm_tracking") if r.get("order_type") == "KH" and po_register_key(r.get("partner"), r.get("po_no")) == po_register_key(_pc, _pn)]
        _related_suppliers = {(safe_str(r.get("supplier")), safe_str(r.get("po_number"))) for r in fetch_all_rows("db_supplier_orders") if po_register_key(r.get("customer"), r.get("customer_po")) == po_register_key(_pc, _pn)}
        _related += [r for r in fetch_all_rows("crm_tracking") if r.get("order_type") == "NCC" and (safe_str(r.get("partner")), safe_str(r.get("po_no"))) in _related_suppliers]
        if _related: st.dataframe(po_stage_style(pd.DataFrame(_related), ("po_no",), legend="trk"), hide_index=True, width="stretch")
        else: st.caption("PO này chưa có bản Tracking.")
        if st.button("Đóng tra cứu PO", key="po_tracking_close"):
            st.session_state.pop("_po_tracking_number", None); st.session_state.pop("_po_tracking_customer", None); rerun_local(st)
    with st.container():   # tiêu đề 1 hàng riêng (docs/QUY_TAC_BO_CUC.md)
        sec("TRACKING · GIAO HÀNG", "Theo dõi đơn hàng", page=True,
            help="Đang theo dõi: cập nhật trạng thái giao, ETA, ảnh bằng chứng (bắt buộc khi Delivered). Thanh toán & xuất HĐ: trang Hóa đơn & Chứng từ "
                 "(hạn TT tự tính theo payment term). Đơn KH đã giao + đã thu tiền, đơn NCC đã về + có ảnh → tự rời Tracking; xem lại ở Quản lý PO › ✅ Hoàn tất.")
    _focus = st.session_state.get("_workflow_focus") or {}
    if mode == "customs":
        _customs_focus = _focus.get("kind") == "customs"
        _hq = "Invoice(HQ)" in _role_pages
        _fr = fold_row("tracking_ship")
        _o_ship = _erp_section_fold("📦 Kiện hàng & nhận hàng", "tracking_shipments", box=_fr,
                                    expanded=_customs_focus or bool(st.session_state.get("ship_selected")))
        _o_ecus = _hq and _erp_section_fold("📑 Tờ khai hải quan (ECUS)", "tracking_ecus", expanded=_customs_focus, box=_fr, short="📑 Tờ khai HQ")
        _o_val = _hq and _erp_section_fold("🧮 Giá khai hải quan · chọn PO → % → 2 mức lãi → Lưu → Excel", "tracking_customs_valuation", box=_fr, short="🧮 Giá khai HQ")
        _o_hs = _hq and _erp_section_fold("🔎 Gợi ý mã HS & thuế NK · lịch sử đã khai → ✨ AI → Lưu theo mã hàng", "tracking_hs_suggest", box=_fr, short="🔎 Mã HS & thuế NK")
        _o_qc = _erp_section_fold("🧪 Kiểm tra chất lượng (QC)", "tracking_qc", expanded=_focus.get("kind") == "qc", box=_fr, short="🧪 QC")
        if not (_o_ship or _o_ecus or _o_val or _o_hs or _o_qc):
            ihint(st, "Bắt đầu bằng: bấm 1 mục ở hàng trên ▸ Kiện hàng để nhận hàng theo kiện, Tờ khai HQ để gắn ECUS với PO.")
        if _o_ship: render_shipments()
        if _o_ecus: render_customs_decl()
        if _o_val:
            sec("TRACKING · HẢI QUAN", "🧮 Giá khai hải quan", help="Chọn PO → % → 2 mức lãi → Lưu → Excel")
            try:
                from erp_customs_valuation import render as render_customs_valuation
                render_customs_valuation(st, fetch_all_rows, db_insert, db_update, st.session_state.get("auth_user"), show_profit=can("see_cost") and can("see_price"), customs_name=customs_name_of,
                                         hs_of=lambda c, n: customs_name_of(c, n, "hs_code"))
            except Exception as _val_err:
                st.error("Không mở được bảng giá Hải quan: " + str(_val_err)[:200])
        if _o_hs:
            sec("TRACKING · HẢI QUAN", "🔎 Gợi ý mã HS & thuế NK", help="Lịch sử đã khai → ✨ AI → Lưu theo mã hàng")
            try:
                import erp_hs_suggest as HS
                HS.render(st, fetch_all_rows("db_supplier_orders"), fetch_all_rows, customs_names, customs_key,
                          lambda rec: (supabase.table(CUSTOMS_TABLE).upsert(rec, on_conflict="item_key").execute(), _bump(CUSTOMS_TABLE)),
                          CURRENT_USER.get("username", "unknown"))
            except Exception as _hs_err:
                st.error("Không mở được Gợi ý mã HS: " + str(_hs_err)[:200])
        if _o_qc: render_qc()
        return
    if mode == "countdown":
        _fr0 = fold_row("tracking_follow")
        _o_fol = _erp_section_fold("⏱️ Danh sách PO đến hạn / đếm ngược", "tracking_follow", expanded=True, box=_fr0, short="⏱️ PO đến hạn")
        _o_bb = _erp_section_fold("🚚 Tạo biên bản giao (in cho khách ký)", "tracking_bbgh", expanded=_focus.get("kind") == "bbgh", box=_fr0, short="🚚 Biên bản giao")
        if _o_fol: render_po_follow()
        if _o_bb: render_bbgh()
        return

    def sv_fetch_data(table_name):
        try: return pd.DataFrame(fetch_all_rows(table_name))
        except Exception: return pd.DataFrame()

    def sv_clean_po(val):
        return str(val).strip().upper()

    def has_link(v):
        s = safe_str(v); return len(s) > 10 and s.lower().startswith("http")

    df_track = sv_fetch_data("crm_tracking")
    if not df_track.empty and {"po_no", "partner", "order_type", "eta"} <= set(df_track.columns):   # hạn PO khách = dòng chưa giao sớm nhất
        df_track = pd.DataFrame(trk_line_due(df_track.to_dict("records")), index=df_track.index)
    df_pay = sv_fetch_data("crm_payments")
    _docs_po = docs_by_po()
    for c in ["po_no", "partner", "status", "order_type", "eta", "last_update", "proof_image"]:
        if not df_track.empty and c not in df_track.columns: df_track[c] = ""
    for c in ["po_no", "partner", "payment_status", "payment_date", "invoice_no", "eta_payment"]:
        if not df_pay.empty and c not in df_pay.columns: df_pay[c] = ""

    # A. Thanh toán: đã xong (đã nhận tiền + có ngày) / chưa xong
    df_pay_active, df_pay_hist, paid_set = pd.DataFrame(), pd.DataFrame(), set()
    if not df_pay.empty:
        mask_done = df_pay.apply(lambda r: is_paid_row(r.to_dict()), axis=1)
        df_pay_hist = df_pay[mask_done].copy()
        df_pay_active = df_pay[~mask_done].copy()
        paid_set = {sv_clean_po(p) for p in df_pay_hist["po_no"] if safe_str(p)}
        df_pay_active.insert(0, "Hạn TT", df_pay_active["eta_payment"].apply(
            lambda e: deadline_badge(e) if safe_str(e) else "🧾 Chờ xuất hóa đơn"))

    # B. Tracking: Active / History
    active_rows, history_rows, active_idx, history_idx = [], [], [], []
    if not df_track.empty:
        for idx, row in zip(df_track.index, df_track.to_dict("records")):     # dict thay vì iterrows + gán Series (chậm ~5s/500 dòng)
            po_raw = sv_clean_po(row.get("po_no", "")); otype = safe_str(row.get("order_type")); status = safe_str(row.get("status"))
            is_paid = po_raw in paid_set
            # NCC: hàng về + có ảnh  |  KH: đã giao + đã nhận thanh toán (kết thúc 1 lưu trình)
            to_history = (otype == "NCC" and status in ("Arrived", "Delivered") and has_link(row.get("proof_image"))) or \
                         (otype == "KH" and status == "Delivered" and is_paid)
            row["TRANG_THAI_TIEN"] = ("✅ ĐÃ TRẢ" if is_paid else "❌ CHƯA") if otype == "KH" else "—"
            done = (otype == "NCC" and status in ("Arrived", "Delivered")) or (otype == "KH" and status == "Delivered")
            row["HẠN GIAO"] = deadline_badge(row.get("eta"), done)
            if otype == "NCC" and (_oh := order_pending([row])) and _oh[0][1] >= ORDER_CONFIRM_HOURS - ORDER_SOON_HOURS:   # chưa đặt NCC: hạn đặt 24h gấp hơn ETA
                _h = _oh[0][1]
                row["HẠN GIAO"] = f"🔴 Chưa đặt hàng {int(_h)} giờ" if _h >= ORDER_CONFIRM_HOURS else f"🟠 Còn {order_left_txt(_h)} để đặt hàng"
            (history_rows if to_history else active_rows).append(row); (history_idx if to_history else active_idx).append(idx)
    df_track_active = pd.DataFrame(active_rows, index=active_idx)
    if (_ojt := one_job()).get("kind") in ("tracking", "qc") and not df_track_active.empty:   # chế độ 1 việc: chỉ PO đang xử lý
        _m = df_track_active["po_no"].apply(po_key) == po_key(_ojt["po"])
        if _m.any(): df_track_active = df_track_active[_m]

    # ==========================================================================
    def _trk_receive(pn):
        """Nhận hàng 1 PO NCC: SL nhận từng dòng (nhận thiếu / nhiều đợt) + xác nhận đã về kho đủ (user 26/10; 16/11 gọi từ form PO đã tick)."""
        trk_r = next((r for r in df_track.to_dict("records") if sv_clean_po(r.get("po_no")) == pn), None) if not df_track.empty else None
        items = [r for r in fetch_all_rows("db_supplier_orders") if safe_str(r.get("po_number")).upper() == pn]
        if not items and not trk_r:
            st.caption(f"PO NCC {pn} chưa có dòng hàng trong hệ thống.")
        else:
            i0 = items[0] if items else {}
            st.caption(f"📦 Nhận hàng · PO NCC **{pn}** · NCC **{i0.get('supplier') or (trk_r or {}).get('partner')}** · PO khách **{i0.get('customer_po', '')}** · "
                       f"Khách **{i0.get('customer', '')}** · Trạng thái **{(trk_r or {}).get('status', '')}**"
                       + (f" · Bill **{(trk_r or {}).get('awb')}** ({(trk_r or {}).get('carrier', '')})" if safe_str((trk_r or {}).get("awb")) else ""))
            _open = trk_r and safe_str(trk_r.get("status")) not in ("Arrived", "Delivered")
            ed = None
            if items:   # SL nhận từng dòng (nhận thiếu / nhiều đợt) -> bảng matching biết còn thiếu bao nhiêu
                _d = pd.DataFrame(items).reindex(columns=["id", "item_code", "item_name", "specs", "qty", "qty_received"])
                _d["qty_received"] = _d["qty_received"].apply(lambda v: to_float(v) if safe_str(v) else None)
                ed = st.data_editor(_d, hide_index=True, width="stretch", disabled=["id", "item_code", "item_name", "specs", "qty"], key=f"rcv_ed_{pn}",
                                    column_config={"id": None, "qty": "SL đặt", "qty_received": st.column_config.NumberColumn("SL đã nhận (tổng)", min_value=0)},
                                    height=min(400, 35 * (len(_d) + 1) + 3))
            _rb = st.container(horizontal=True, gap="small")   # 2 nút nhận hàng cùng 1 hàng
            if items and _rb.button("💾 Lưu SL nhận (nhận thiếu / nhiều đợt)", key="btn_rcv_qty"):
                for r in ed.to_dict("records"):
                    db_update("db_supplier_orders", {"qty_received": to_float(r.get("qty_received"))}, "id", r["id"])
                full = all(to_float(r.get("qty_received")) >= to_float(r.get("qty")) for r in ed.to_dict("records"))
                if trk_r:
                    db_update("crm_tracking", {"status": "Arrived" if full else "Shipping", "bill_note": "" if full else "Nhận thiếu – chờ đợt sau",
                                               "last_update": datetime.now().strftime("%d/%m/%Y")}, "po_no", trk_r["po_no"])
                tg_event(f"rcv:{pn}:{int(time.time())}", f"📦 Nhận hàng PO NCC <b>{tg_esc(pn)}</b>: " + ("ĐỦ" if full else "<b>THIẾU</b> – chờ đợt sau"), "po")
                st.session_state.update(_qc_open=safe_str(i0.get("customer_po")), _erp_section_tracking_qc=True)
                st.toast("Đã lưu SL nhận → kiểm QC ở khung 🧪 QC." + ("" if full else " Còn thiếu → xem bảng Matching ở trang PO."), icon="✅"); time.sleep(0.3); rerun_local(st)
            if _open and _rb.button("📦 Xác nhận hàng ĐÃ VỀ KHO (đủ hết)", key="btn_rcv_pn", type="primary"):
                for r in items: db_update("db_supplier_orders", {"qty_received": to_float(r.get("qty"))}, "id", r["id"])
                db_update("crm_tracking", {"status": "Arrived", "last_update": datetime.now().strftime("%d/%m/%Y")}, "po_no", trk_r["po_no"])
                tg_event(f"trk:{pn}", f"📦 Hàng về PO NCC <b>{tg_esc(pn)}</b> · {tg_esc(i0.get('supplier'))} → PO khách <b>{tg_esc(i0.get('customer_po'))}</b>", "po")
                st.session_state.update(_qc_open=safe_str(i0.get("customer_po")), _erp_section_tracking_qc=True)   # bước tiếp: QC đúng hàng vừa về
                st.toast("Đã ghi hàng về kho → kiểm QC ở khung 🧪 QC (đã mở sẵn đúng PO). Về đủ các PO NCC của PO khách -> app tự báo 'cần giao'.", icon="✅"); time.sleep(0.3); rerun_local(st)

    def _trk_index(pos):
        """Chữ để tìm của từng PO đang theo dõi: dòng Tracking + dòng hàng PO NCC/PO khách (part no, name, specs, mã đơn, bill…). Chỉ đọc cache."""
        pos, out = {safe_str(p) for p in pos}, {}
        for _r in df_track_active.to_dict("records"):
            out.setdefault(safe_str(_r.get("po_no")), []).append(po_row_text(_r))
        for _t, _ks in (("db_supplier_orders", ("po_number", "customer_po")), ("crm_purchases", ("po_no",)), ("db_customer_orders", ("po_number",))):
            for _r in fetch_all_rows(_t):
                for _k in _ks:
                    if safe_str(_r.get(_k)) in pos: out.setdefault(safe_str(_r.get(_k)), []).append(po_row_text(_r))
        return {k: " ".join(v) for k, v in out.items()}

    with st.container():
        _fr1 = fold_row("tracking_active")
        with _fr1: _trk_q = search_box("trk_q", "PO khách / PO NCC / part no / name / specs / mã đơn / bill")   # 16/11 anh Alex: chỉ dùng 🔍 chung góc trên phải, không ô tìm riêng; chip 🔍 chữ ✕ cùng hàng nút
        _o_tbl = _erp_section_fold(("Ẩn" if st.session_state.get("_erp_section_tracking_table", True) else "Hiện") + f" bảng PO · {len(df_track_active)}", "tracking_table", expanded=True, box=_fr1)
        _o_bill = _erp_section_fold("🚚 Bill / vận đơn NCC (AWB)", "tracking_bill", box=_fr1, short="🚚 Bill / AWB")
        if not df_track_active.empty:
            po_list = list(df_track_active['po_no'].unique())
            # Apply row-click selection before reading the selected PO.
            _grid_po = st.session_state.pop("_tracking_pending_grid_po", None)
            if _grid_po == "":                     # bỏ chọn dòng ở bảng -> không giữ PO cũ
                for _k in ("sel_po_act", "sel_po_act__query", "_tracking_focus_context"): st.session_state.pop(_k, None)
            elif _grid_po is not None and _grid_po in po_list:
                st.session_state["sel_po_act"] = _grid_po
                st.session_state.pop("_tracking_focus_context", None)
            workflow_focus_selection("tracking", po_list, "sel_po_act")
            sel_po = st.session_state.get("sel_po_act") if st.session_state.get("sel_po_act") in po_list else None
            _trk_view = df_track_active
            if _trk_q:   # tìm theo PO khách, PO NCC, part no, name, specs, mã đơn, bill… (gõ số in trên kiện cũng ra: pn_parse)
                _ix, _qs = _trk_index(po_list), [_trk_q] + ([pn_parse(_trk_q)] if pn_parse(_trk_q) else [])
                _hit = lambda q, t: all(norm_key(w) in t for w in q.split() if norm_key(w))   # không dấu, không phân biệt hoa/thường, bỏ - / . khoảng trắng
                _keep = {p for p in po_list if p == sel_po or any(_hit(q, norm_key(safe_str(p) + " " + _ix.get(safe_str(p), ""))) for q in _qs)}
                _trk_view = df_track_active[df_track_active["po_no"].isin(_keep)]
                if _trk_view.empty:
                    st.warning(f"Không có PO đang theo dõi khớp “{_trk_q}”. PO đã xong xem ở Quản lý PO › ✅ Hoàn tất.")
            if sel_po is None and not _trk_view.empty:
                ihint(st, "Bước tiếp: tick 1 dòng PO ▸ mở form cập nhật trạng thái / nhận hàng ngay dưới bảng.")
            def _trk_unpick():
                st.session_state["_tracking_pending_grid_po"] = ""   # cơ chế bỏ chọn sẵn có: lần vẽ sau xoá PO đang chọn
            if _o_tbl and not _trk_view.empty:
                show = _trk_view.drop(columns=[c for c in ["id", "created_at"] if c in df_track_active.columns])
                front = [c for c in ["HẠN GIAO", "po_no", "order_type", "partner", "status", "eta", "TRANG_THAI_TIEN"] if c in show.columns]
                show = show[front + [c for c in show.columns if c not in front]]
                if "proof_image" in show.columns: show["proof_image"] = show["proof_image"].apply(drive_img_url)
                if "status" in show.columns:
                    _kids = ncc_children(fetch_all_rows("crm_tracking"), ncc_links(fetch_all_rows("db_supplier_orders")))
                    show["status"] = [po_state_vi(n, t, v, _kids) for n, v, t in zip(show["po_no"], show["status"], show.get("order_type", [""] * len(show)))]
                if st.session_state.get("sel_po_act"):   # 22/11 anh Alex: đang cập nhật 1 PO -> ẩn nút ẩn/hiện bảng + Bill (vẫn vẽ -> giữ key/state)
                    st.markdown("<style>.st-key-erp_section_btn_tracking_table,.st-key-erp_section_btn_tracking_bill{display:none!important}</style>", unsafe_allow_html=True)
                with _fr1: show, _, _trk_one = pick_view(show, [safe_str(v) for v in show["po_no"]], safe_str(st.session_state.get("sel_po_act")) or None, _trk_unpick, "tracking", back=True)
                # 22/11 Master-Detail: đang mở PO -> ẩn bảng (_grid=None)
                _tracking_table_height = min(640, max(110, 35 * (len(show) + 1) + 3))   # 16/11: full khung như các bảng khác
                _trk_key = "tracking_active_select_grid" + ("_one" if _trk_one else "")
                def _tracking_grid_changed():
                    if _trk_one: _trk_unpick(); return   # bấm lại dòng đang chọn = bỏ tick -> hiện lại cả bảng
                    if sel_row(st.session_state.get(_trk_key, {})) is None:
                        st.session_state["_tracking_pending_grid_po"] = ""
                _grid = None if _trk_one else st.dataframe(po_stage_style(show, ("po_no",)), column_config={"proof_image": st.column_config.ImageColumn("Proof"),
                                                  "proof_folder": st.column_config.LinkColumn("Thư mục ảnh")},
                             width="stretch", hide_index=True, height=_tracking_table_height,
                             on_select=_tracking_grid_changed, selection_mode=ROW_PICK, key=_trk_key)
                _picked_rows = [] if (_trk_one or (_selr := sel_row(_grid)) is None) else [_selr]
                if _picked_rows:
                    _picked_idx = _picked_rows[0]
                    if isinstance(_picked_idx, int) and 0 <= _picked_idx < len(show):
                        _picked_po = safe_str(show.iloc[_picked_idx].get("po_no"))
                        if _picked_po and _picked_po != safe_str(st.session_state.get("sel_po_act")):
                            _matches = df_track_active[df_track_active["po_no"] == _picked_po]
                            if len({safe_str(v).casefold() for v in _matches.get("partner", [])}) > 1:
                                st.error("⛔ PO có nhiều đối tác, không tự chọn. Hãy đối chiếu khách hàng.")
                            else:
                                st.session_state["_tracking_pending_grid_po"] = _picked_po
                                rerun_local(st)
            if sel_po is not None:
              with st.container(border=True, key="trk_form"):
                _alert_ctx = st.session_state.get("_tracking_focus_context") or {}
                if _alert_ctx.get("po") and po_key(_alert_ctx["po"]) == po_key(sel_po):
                    st.info("🎯 CẢNH BÁO: **" + safe_str(_alert_ctx.get("po")) +
                            "** · " + safe_str(_alert_ctx.get("customer")) +
                            ". **Cần làm:** " + safe_str(_alert_ctx.get("next")) +
                            ". Kiểm tra Trạng thái, ETA và bằng chứng bên dưới; chỉ bấm **💾 LƯU TRẠNG THÁI** sau khi đã xác minh.")
                st.markdown(f'<span class="crm-eyebrow">CẬP NHẬT · {_esc(sel_po)}</span>', unsafe_allow_html=True)
                if not _o_tbl and st.button("✖ Bỏ chọn", key="trk_unpick_hidden", help="Bảng đang ẩn: bỏ PO đang chọn"):
                    _trk_unpick(); rerun_local(st)
                curr = df_track_active[df_track_active['po_no'] == sel_po].iloc[0]
                otype = safe_str(curr.get("order_type"))
                st.caption(f"Loại **{otype}** · Hạn giao **{curr.get('HẠN GIAO')}** · Tiền {curr.get('TRANG_THAI_TIEN')}")

                # Gợi ý theo workflow
                if otype == "KH":
                    _lk = ncc_links(fetch_all_rows("db_supplier_orders"))
                    kids = df_track[(df_track["order_type"] == "NCC") & df_track["po_no"].apply(lambda n: is_ncc_of(sel_po, n, _lk))]
                    if not kids.empty:
                        n_arr = int(kids["status"].isin(["Arrived", "Delivered"]).sum())
                        st.caption(f"📦 Hàng NCC đã về: {n_arr}/{len(kids)} PO NCC")
                        if n_arr == len(kids) and curr.get("status") != "Delivered":
                            st.warning("📦 Hàng đã về đủ → chụp ảnh sản phẩm/tem nhãn rồi GIAO HÀNG cho khách!")
                    if curr.get('TRANG_THAI_TIEN') == "❌ CHƯA" and curr.get("status") == "Delivered":
                        st.caption("👉 Đã giao – đơn chỉ kết thúc khi nhận được thanh toán (Hóa đơn & Chứng từ › Thanh toán).")

                # PO NCC: "Chờ đặt hàng" (Waiting cũ gộp vào) · PO khách: "Chờ hàng về" – mỗi loại chỉ 1 trạng thái chờ
                ops = ([ORDER_WAIT, "Ordered", "Shipping", *TRACK_TRANSIT_STATUSES, "Arrived", "Delivered"]
                       if otype == "NCC" else ["Waiting", *TRACK_TRANSIT_STATUSES, "Delivered"])
                st_now = safe_str(curr.get("status")) or "Ordered"
                if otype != "NCC" and st_now not in ops: st_now = "Waiting"
                if otype == "NCC" and st_now == "Waiting": st_now = ORDER_WAIT
                # 22/11 khung tiến độ dọc (anh Alex chọn): chỉ hiển thị trạng thái + ngày đang lưu, không đổi trạng thái
                import erp_ui_kit as UIK
                _ti = ops.index(st_now) if st_now in ops else 0
                _tdate = {"Shipping": f"ETA {safe_str(curr.get('eta'))}" if safe_str(curr.get("eta")) else "",
                          "Arrived": safe_str(curr.get("received_on")), "Delivered": safe_str(curr.get("delivered_on"))}
                UIK.timeline(st, f"Tiến độ {'PO NCC' if otype == 'NCC' else 'PO khách'}",
                             [("Chờ hàng về / giao" if otype == "KH" and o == "Waiting" else track_status_vi(o, otype),
                               _tdate.get(o, "") if i <= _ti else "",
                               "done" if i < _ti or (i == _ti and o == "Delivered") else "doing" if i == _ti else "todo") for i, o in enumerate(ops)], horizontal=True)
                if otype == "NCC" and st_now == ORDER_WAIT:     # xuất PO NCC xong phải xác nhận đã đặt hàng (≤ 24h)
                    _h = next((h for r_, h in order_pending([curr]) ), 0.0)
                    (st.error if _h >= ORDER_CONFIRM_HOURS else st.warning)(
                        f"⏳ PO này CHƯA xác nhận đã đặt hàng với NCC ({int(_h)} giờ"
                        + (f", còn {order_left_txt(_h)}" if _h < ORDER_CONFIRM_HOURS else ", QUÁ HẠN") + ").")
                    supplier_order_action(sel_po, f"btn_ordered_{sel_po}")
                if otype == "NCC" and st_now != ORDER_WAIT:   # 16/11: ô "Nhận hàng: gõ số PO NCC" gộp vào đây – tick PO NCC là thấy dòng hàng để nhận
                    pn = sv_clean_po(sel_po)
                    if shipment_order_managed(pn):
                        st.info("PO này đã chia kiện: nhận từng item ở tab 🚛 KIỆN HÀNG & HQ › 📦 Kiện hàng để giữ đúng số lượng.")
                    else:
                        _trk_receive(pn)
                _fc1, _fc2, _fc3 = st.columns(3)
                new_st = _fc1.selectbox("Trạng thái", ops, index=ops.index(st_now) if st_now in ops else 0, key=f"sel_st_act_{sel_po}",
                                      format_func=lambda v: f"Chưa giao · {po_state_vi(sel_po, 'KH', 'Waiting')}"
                                      if otype == "KH" and v == "Waiting" else track_status_vi(v, otype))
                _line_due = otype == "KH" and (po_key(sel_po), norm_key(curr.get("partner"))) in kh_line_due(po_follow_rows()[0])
                new_eta = _fc2.date_input("ETA (hạn giao)", value=parse_date(curr.get("eta")) or datetime.now().date(), format="DD/MM/YYYY", key=f"eta_act_{sel_po}",
                                        disabled=_line_due, help="PO khách: hạn = dòng hàng chưa giao sớm nhất – sửa hạn từng dòng ở ⏱️ Đếm ngược" if _line_due else None)
                actual_day=_fc3.date_input("Ngày nhận / giao thực tế",value=parse_date(curr.get("received_on") if otype=="NCC" else curr.get("delivered_on")) or vn_now().date(),max_value=vn_now().date(),format="DD/MM/YYYY",key=f"actual_act_{sel_po}")
                # Bằng chứng giao hàng: file BẤT KỲ (ảnh, biên bản PDF / Word, phiếu xuất kho…) – user 24/10
                up_imgs = st.file_uploader("📎 Bằng chứng giao hàng (ảnh, biên bản PDF / Word, phiếu xuất kho… file bất kỳ)",
                                           accept_multiple_files=True, key=f"up_img_act_{sel_po}")
                if has_link(curr.get("proof_image")): st.image(drive_img_url(curr.get("proof_image")), caption="Ảnh đã lưu", width=150)
                if has_link(curr.get("proof_folder")): st.link_button("📂 Bằng chứng đã lưu", curr.get("proof_folder"))
                if otype == "KH": st.caption(f"📎 Chứng từ PO (trang Hóa đơn & Chứng từ): {doc_po_summary(_docs_po.get(po_key(sel_po), []))}")

                _qc_ok = qc_confirm([sel_po], f"trk_qc_override_{sel_po}") if otype == "KH" and new_st == "Delivered" and st_now != "Delivered" else True
                _urg = urgent_box([sel_po], f"trk_urgent_{sel_po}") if otype == "KH" and new_st == "Delivered" and st_now != "Delivered" else False
                _stk_block = stock_issue_guard([sel_po]) if otype == "KH" and new_st == "Delivered" and st_now != "Delivered" else False   # T10
                _trk_ambiguous = len({safe_str(r.get("partner")).strip().casefold() for r in df_track.to_dict("records")
                                      if po_key(r.get("po_no")) == po_key(sel_po)}) > 1
                if _trk_ambiguous:
                    st.error("⛔ Trùng số PO giữa nhiều đối tác. Dừng cập nhật và đối chiếu PO trước khi lưu.")
                if st.button("💾 LƯU TRẠNG THÁI", key="btn_sv_act", disabled=not _qc_ok or _trk_ambiguous or _stk_block or curr.get("id") is None):
                    has_proof = bool(up_imgs) or has_link(curr.get("proof_image")) or has_link(curr.get("proof_folder"))
                    if otype=="NCC" and new_st in ("Arrived","Delivered") and shipment_order_managed(sel_po):
                        st.error("PO đã chia kiện: cập nhật nhận item trong Tracking › Kiện hàng hoặc Giao nhận › Invoice HQ, không chốt toàn PO tại đây.")
                    elif otype == "KH" and new_st == "Delivered" and table_has_col("crm_delivery_batches", "id"):
                        st.error("Dùng Tạo đợt giao hàng trong Đếm ngược giao hàng để xác nhận giao thực tế.")
                    elif otype == "KH" and new_st == "Delivered" and not has_proof:
                        st.error("📎 Bắt buộc đính kèm bằng chứng giao hàng (ảnh / biên bản / file bất kỳ) trước khi chuyển sang 'Delivered'.")
                    else:
                        load = {"status": new_st, "last_update": datetime.now().strftime("%d/%m/%Y"), "eta": new_eta.strftime("%d/%m/%Y")}
                        if otype=="NCC" and new_st=="Arrived":load["received_on"]=actual_day.isoformat()
                        if otype=="KH" and new_st=="Delivered":load["delivered_on"]=actual_day.isoformat()
                        if otype == "NCC" and st_now == ORDER_WAIT and new_st != ORDER_WAIT and not supplier_po_file(sel_po):
                            st.error("⛔ Chưa có file PO NCC → không thể chuyển sang đã đặt/đang về. Tạo & gửi PO NCC ở khung phía trên."); st.stop()
                        if otype == "NCC" and st_now == ORDER_WAIT and new_st != ORDER_WAIT:   # đổi qua ô chọn cũng ghi ai đặt, lúc nào
                            load.update(ordered_at=vn_now().strftime("%Y-%m-%d %H:%M"), ordered_by=CURRENT_USER["username"])
                        folder_link = ""
                        if up_imgs:
                            folder_link, img_link, names = upload_proof(sel_po, up_imgs)
                            if img_link: load["proof_image"] = img_link
                            if names: load["proof_files"] = ", ".join(names)
                        if folder_link: load["proof_folder"] = folder_link
                        if up_imgs and not folder_link:
                            # ảnh chỉ lưu trên Google Drive (DB chỉ giữ link) -> Drive lỗi thì KHÔNG đổi trạng thái, tránh "Delivered" mà mất ảnh
                            st.error("☁️ Chưa lưu được ảnh lên Google Drive – trạng thái CHƯA đổi. Kiểm tra kết nối Drive rồi thử lại."); st.stop()
                        if up_imgs and otype == "KH":                       # bằng chứng giao khách -> kho chứng từ
                            _ok, _err = doc_link_po([sel_po], up_imgs, "Biên bản giao hàng", curr.get("partner", ""))
                            if _err: st.warning(f"⚠️ {_err}. Vào Hóa đơn & Chứng từ thêm tay.")
                        db_update("crm_tracking", load, "id", curr["id"])
                        if otype == "NCC" and new_st in ("Arrived", "Delivered"): urgent_release()     # hàng NK về -> mở HĐ bù PO giao gấp
                        _old_eta = parse_date(curr.get("eta"))
                        if new_st != st_now or (_old_eta and _old_eta != new_eta):        # Telegram: chỉ khi trạng thái / hạn THẬT SỰ đổi
                            _ic = {"Arrived": "📦 Hàng về", "Delivered": "✅ Đã giao", "Shipping": "🚚 Đang vận chuyển", "Waiting": "⏸ Chờ"}.get(new_st, "🔄")
                            tg_event(f"trk:{sel_po}", f"{_ic} PO <b>{tg_esc(sel_po)}</b> · {tg_esc(curr.get('partner'))}"
                                     + (f": {tg_esc(track_status_vi(st_now, otype))} → <b>{tg_esc(track_status_vi(new_st, otype))}</b>" if new_st != st_now else "")
                                     + (f" · hạn mới {new_eta:%d/%m}" if _old_eta and _old_eta != new_eta else ""), "po")

                        # KH Delivered -> tự tạo phiếu theo dõi xuất hóa đơn / thanh toán
                        if new_st == "Delivered" and otype == "KH":
                            _amt = sum(to_float(o.get("total_price")) for o in fetch_all_rows("db_customer_orders") if po_key(o.get("po_number")) == po_key(sel_po))
                            _ni = invoice_rows_needed([(sel_po, curr.get("partner", ""), actual_day.strftime("%d/%m/%Y"), _amt)],
                                                      df_pay.to_dict("records") if not df_pay.empty else [], _urg)
                            if _ni: db_insert("crm_payments", _ni)
                            follow_mark_delivered(sel_po, actual_day, load.get("proof_folder", ""), load.get("proof_files", ""))
                        st.toast("Đã lưu!", icon="✅")
                        time.sleep(0.5)
                        rerun_local(st)

                if can("danger"):   # PO tạo nhầm: xoá cả PO + dữ liệu liên quan (không xoá riêng dòng Tracking)
                    po_delete_btn(safe_str(curr.get("partner")), sel_po, safe_str(curr.get("partner")) if otype == "NCC" else "", key="trk")
        else:
            st.success("🎉 Tất cả đơn hàng đã hoàn tất (Đã qua Lịch Sử).")

        if _o_bill:
            # Structured preview does not trigger automatic email assignment.
            from tracking_bill_import import (
                extract_pair, office_confirmation_key, save_office_pair, unique_supplier_record,
            )
            structured = st.file_uploader("Nhập vận đơn từ Excel/Word (.xlsx, .docx)",
                                          type=["xlsx", "docx"], key="bill_structured_up")
            _nb = 0 if structured is not None else bill_inbox_sync()
            if _nb: st.success(f"📧 Tự gán {_nb} bill từ email DHL."); df_track = sv_fetch_data("crm_tracking")
            tracking_rows = df_track.to_dict("records") if not df_track.empty else []
            _ncc = [r for r in tracking_rows if safe_str(r.get("order_type")) == "NCC"]
            _open = [safe_str(r["po_no"]) for r in _ncc if safe_str(r.get("status")) in BILL_OPEN]
            if structured is not None:
                raw = structured.getvalue()
                try:
                    pair = extract_pair(raw, structured.name, pn_parse)
                    matched = unique_supplier_record(tracking_rows, pair[0])
                    st.info(f"PO NCC {pair[0]} → AWB {pair[1]} · ID {matched['id']}")
                    carrier = st.selectbox("Hãng vận chuyển của tệp Excel/Word",
                        ["DHL", "FedEx", "UPS", "SF Express", "TNT", "Khác"],
                        key="bill_structured_car_" + sha256(raw).hexdigest())
                    key = "btn_bill_structured_save_" + office_confirmation_key(
                        raw, structured.name, matched, carrier)
                    if st.button("Gán vận đơn", key=key, type="primary"):
                        now = vn_now()
                        save_office_pair(supabase, matched, pair, carrier,
                            now.strftime("%Y-%m-%d %H:%M"), now.strftime("%d/%m/%Y"),
                            BILL_OPEN, TRACK_TRANSIT_STATUSES)
                        st.toast(f"Đã gán {pair[1]} → {pair[0]}", icon="✅")
                        rerun_local(st)
                except ValueError as exc:
                    st.warning(str(exc))
                except Exception:
                    st.error("Chưa xác minh được vận đơn. Tải lại Tracking và kiểm tra trước khi thử lại.")
            up_bill = st.file_uploader("Chụp / tải bill hoặc invoice (ảnh, PDF) → tự đọc số PO + AWB", type=["pdf", "png", "jpg", "jpeg"], key="bill_up")
            _legacy_digest = sha256(up_bill.getvalue()).hexdigest() if up_bill is not None else None
            if st.session_state.get("_bill_f") != _legacy_digest:
                st.session_state["_bill_f"] = _legacy_digest
                st.session_state.pop("bill_po", None)
                st.session_state.pop("bill_awb", None)
            if up_bill is not None and st.session_state.get("_bill_read") != _legacy_digest:
                _t = file_text(up_bill.getvalue(), up_bill.name); st.session_state["_bill_read"] = _legacy_digest
                _p = bill_candidates(pn_find(_t), "", _ncc)
                if _p: st.session_state["bill_po"] = _p[0]
                if awb_find(_t): st.session_state["bill_awb"] = awb_find(_t)
                if not _t: st.warning("Không đọc được chữ trong file – nhập tay bên dưới.")
            if up_bill is None:
                st.session_state.pop("_bill_read", None)
            b1, b2, b3 = st.columns([2, 2, 1])
            b_po = b1.text_input("Số PO NCC", key="bill_po", placeholder="P26-K7M3X-Q")
            b_awb = b2.text_input("Số bill / AWB", key="bill_awb")
            b_car = b3.selectbox("Hãng", ["DHL", "FedEx", "UPS", "SF Express", "TNT", "Khác"], key="bill_car")
            if st.button("💾 Gán bill vào PO NCC", key="btn_bill_save"):
                _pn = pn_parse(b_po) or sv_clean_po(b_po)
                if not safe_str(b_awb): st.error("Thiếu số bill / AWB.")
                elif not bill_apply(_pn, b_awb, b_car, "Nhập tay"): st.error(f"❌ Không có PO NCC {_pn} trong Tracking.")
                else: st.toast(f"Đã gán bill {safe_str(b_awb).upper()} → {_pn} (Đang vận chuyển).", icon="✅"); time.sleep(0.3); rerun_local(st)
            _pend = [r for r in bill_inbox_rows() if safe_str(r.get("status")) == "pending"]
            if _pend:
                st.markdown(f"**📧 Bill từ email chưa khớp PO: {len(_pend)}** – chọn PO NCC rồi bấm Gán")
                for r in _pend:
                    _c = [c for c in safe_str(r.get("note")).split(", ") if c]
                    q1, q2 = st.columns([3, 2])
                    q1.caption(f"AWB **{r.get('awb') or '?'}** · {safe_str(r.get('sender'))[:40]} · {safe_str(r.get('received_at'))[:16]}")
                    with q2:
                        _sel = po_pick_one("Tìm PO NCC của bill", _c + [p for p in _open if p not in _c],
                            key=f"bill_pick_{r['id']}")
                    if _sel and safe_str(r.get("awb")) and st.button("Gán", key=f"btn_bill_pick_{r['id']}"):
                        bill_apply(_sel, r["awb"], safe_str(r.get("carrier")) or "DHL", "Email DHL: hàng đã về VN, chờ thông quan", "email")
                        db_update(BILL_INBOX, {"status": "matched", "po_no": _sel, "files": ""}, "id", r["id"]); rerun_local(st)
