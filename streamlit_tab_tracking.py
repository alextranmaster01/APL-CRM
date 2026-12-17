from hashlib import sha256
from erp_hint import hint as ihint  # 23/11: chữ giải thích → nút ⓘ
from crm_action_hub import route_focus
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
    action_grid,
    awb_find,
    bill_apply,
    bill_candidates,
    bill_inbox_rows,
    bill_inbox_sync,
    cached_po_groups,
    can,
    clear_action_grid,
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
    entry_hub,
    fetch_all_rows,
    file_text,
    fold_row,
    follow_mark_delivered,
    hub_go,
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
    page_head,
    parse_date,
    pd,
    pick_view,
    pn_find,
    pn_parse,
    po_delete_btn,
    po_follow_rows,
    po_follow_groups,
    po_item_table,
    po_ncc_matching,
    po_key,
    po_pick_one,
    po_register_key,
    po_row_text,
    po_stage_style,
    po_state_vi,
    qc_confirm,
    render_bbgh,
    render_customs_decl,
    render_delivery_batch_preview,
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
    from erp_web_grid_embed import render as render_web_grid   # LOCAL SERVER: Web Grid (FastAPI :8000); "Bản cũ" = tab Streamlit gốc
    if render_web_grid(st, 'tracking', 'tracking'):
        return
    state = st.session_state
    state.setdefault("tracking_view_mode", "hub")
    focus = state.get("_workflow_focus") or one_job()
    target = {"follow": "countdown", "bbgh": "countdown", "tracking": "active",
              "customs": "customs", "qc": "customs"}.get(focus.get("kind"))
    route_focus(st, "tracking_view_mode", focus, target)
    number = state.get("_po_tracking_number")
    customer = state.get("_po_tracking_customer")
    lookup = po_register_key(customer, number)

    def clear_lookup_selection():
        clear_action_grid("_tracking_lookup_pick", "tracking_lookup_grid")

    def close_lookup():
        for key in ("_po_tracking_number", "_po_tracking_customer", "_tracking_lookup_seen"):
            state.pop(key, None)
        clear_lookup_selection()

    if number and state.get("_tracking_lookup_seen") != lookup:
        clear_lookup_selection()
        state._tracking_lookup_seen = lookup
        state.tracking_view_mode = "active"
    previous = state.tracking_view_mode
    if previous != state.get("_tracking_view_seen", "hub"):
        hub_go("tracking", None if previous == "hub" else previous)

    def open_delivery_note():
        state["_erp_section_tracking_bbgh"] = True
        hub_go("tracking", "countdown")

    def open_delivery_workspace(customer):
        state["_erp_section_tracking_follow"] = True
        state["_erp_section_tracking_bbgh"] = False
        state["batch_preview_customer"] = safe_str(customer).strip()
        hub_go("tracking", "countdown")

    def open_recent(customer, po):
        state["_po_tracking_customer"] = customer
        state["_po_tracking_number"] = po
        state.pop("sel_po_act", None)
        hub_go("tracking", "active")

    def show_items(row):
        number = safe_str(row.get("po_no"))
        order_type = safe_str(row.get("order_type"))
        identity = po_register_key(row.get("partner"), number)
        if order_type == "KH":
            group = next((group for group in cached_po_groups() if group["key"] == identity), None)
            items = group["rows"] if group else []
        elif order_type == "NCC":
            items = [
                item for item in fetch_all_rows("db_supplier_orders")
                if po_register_key(item.get("supplier"), item.get("po_number")) == identity
            ]
        else:
            items = []
        st.markdown(f"**Item · {len(items)}**")
        if items:
            st.dataframe(po_item_table(items, number, supplier=order_type == "NCC"), hide_index=True, width="stretch")
        else:
            st.caption("PO chưa có item.")

    def show_receipt_matching(row, tracking):
        identity = po_register_key(row.get("partner"), row.get("po_no"))
        supplier_view = row.get("order_type") == "NCC"
        linked = {}
        for item in fetch_all_rows("db_supplier_orders"):
            customer_po = po_register_key(item.get("customer"), item.get("customer_po"))
            supplier_po = po_register_key(item.get("supplier"), item.get("po_number"))
            if not all(customer_po) or not all(supplier_po):
                continue
            if (supplier_po if supplier_view else customer_po) == identity:
                linked.setdefault(customer_po, []).append(item)

        st.markdown("**Đối chiếu PO khách – PO NCC**")
        if not linked:
            st.caption("Chưa có liên kết giữa PO khách và PO NCC.")
            return

        tables = []
        for items in linked.values():
            supplier_pos = {po_register_key(item.get("supplier"), item.get("po_number")) for item in items}
            matching_tracking = [
                record for record in tracking
                if record.get("order_type") == "NCC"
                and po_register_key(record.get("partner"), record.get("po_no")) in supplier_pos
            ]
            tables.append(po_ncc_matching({items[0]["customer_po"]}, items, matching_tracking))
        matching = pd.concat(tables, ignore_index=True)
        matching["Trạng thái"] = [track_status_vi(status, "NCC") if status else "" for status in matching["Trạng thái"]]
        st.dataframe(matching, hide_index=True, width="stretch")

    tiles = [
        dict(id="countdown", icon="⏱", label="Đếm ngược giao hàng", hint="PO đến hạn và biên bản giao"),
        dict(id="active", icon="🚚", label="Theo dõi PO", hint="Trạng thái khách hàng và nhà cung cấp"),
        dict(id="customs", icon="📦", label="Kiện hàng & HQ", hint="Kiện hàng, QC và Hải quan"),
        dict(id="recent", icon="🕒", label="Gần đây", hint="Các PO khách hàng mới nhất"),
    ]
    recent = []
    if not state.get("hub_tracking"):
        rows, error = po_follow_rows()
        if not error:
            pending = [group for group in po_follow_groups(rows) if group["pending"]]
            overdue = sum(group["level"] == "overdue" for group in pending)
            tiles[0].update(count=len(pending), warn=f"{overdue} quá hạn" if overdue else None)
    if state.get("hub_tracking") in (None, "recent"):
        tracking = fetch_all_rows("crm_tracking")
        tiles[1]["count"] = len(tracking)
        records = sorted(tracking, key=lambda row: safe_str(row.get("id")).zfill(20), reverse=True)
        recent = [
            dict(label=safe_str(row["po_no"]), sub=safe_str(row.get("partner")),
                 status=track_status_vi(row.get("status"), "KH"), value=safe_str(row.get("eta")),
                 on_click=open_recent, args=(row.get("partner"), row["po_no"]))
            for row in records if row.get("order_type") == "KH" and row.get("po_no")
        ][:5]
        tiles[3]["count"] = len(recent)
    mode = entry_hub("tracking", "TRACKING", "Theo dõi đơn hàng", tiles=tiles,
                     new=dict(label="Tạo biên bản giao", on_click=open_delivery_note))
    state.tracking_view_mode = state["_tracking_view_seen"] = mode or "hub"
    if number and mode != "active":
        close_lookup()
    if mode is None:
        return
    label = next(tile["label"] for tile in tiles if tile["id"] == mode)
    options, actions = page_head("TRACKING", label, back="tracking", key="tracking_workspace",
                                 both=True, help="Cập nhật trạng thái giao, ngày dự kiến và bằng chứng giao hàng.")
    if mode == "recent":
        actions.button("Xem tất cả PO", on_click=hub_go, args=("tracking", "active"))
        if not recent:
            st.caption("Chưa có PO gần đây.")
            return
        st.markdown("""
        <style>
        .st-key-tracking_recent_table,.st-key-tracking_recent_detail {
            background:#152740;border:1px solid #284466;border-radius:8px;padding:12px;
        }
        .st-key-tracking_recent_table {background:#162033;}
        </style>
        """, unsafe_allow_html=True)
        selected = next((record for record in recent if record["args"] == state.get("_tracking_recent_pick")), None)
        table = st
        if selected:
            left, right = st.columns([3, 2], gap="small")
            table = left
            with right.container(key="tracking_recent_detail"):
                st.markdown("**Chi tiết PO**")
                st.text(selected["label"])
                st.caption(f"Khách hàng · {selected['sub'] or '—'}")
                st.caption(f"Trạng thái · {selected['status'] or '—'}")
                st.caption(f"Ngày dự kiến · {selected['value'] or '—'}")
                st.button("Mở theo dõi PO", on_click=selected["on_click"], args=selected["args"], type="primary")

            def clear_recent():
                state.pop("_tracking_recent_pick", None)
                state["_tracking_recent_grid_version"] = state.get("_tracking_recent_grid_version", 0) + 1

            options.button("← Danh sách gần đây", on_click=clear_recent)

        frame = pd.DataFrame([
            {"Số PO": record["label"], "Khách hàng": record["sub"],
             "Trạng thái": record["status"], "Ngày dự kiến": record["value"]}
            for record in ([selected] if selected else recent)
        ])
        with table.container(key="tracking_recent_table"):
            if selected:
                st.dataframe(frame, hide_index=True, row_height=36, height="auto")
            else:
                grid_key = f"tracking_recent_grid_{state.get('_tracking_recent_grid_version', 0)}"

                def select_recent():
                    index = sel_row(state.get(grid_key, {}))
                    if index is not None and 0 <= index < len(recent):
                        state["_tracking_recent_pick"] = recent[index]["args"]

                st.dataframe(frame, hide_index=True, row_height=36, key=grid_key,
                             selection_mode=ROW_PICK, on_select=select_recent)
        return
    if mode == "active" and number:
        actions.button("Đóng tra cứu PO", key="po_tracking_close", on_click=close_lookup)
        st.info(f"Đang tra cứu PO {number} · {safe_str(customer)}")
        tracking = fetch_all_rows("crm_tracking")
        linked = {
            po_register_key(row.get("supplier"), row.get("po_number"))
            for row in fetch_all_rows("db_supplier_orders")
            if po_register_key(row.get("customer"), row.get("customer_po")) == lookup
            and row.get("supplier") and row.get("po_number")
        }
        related = [
            row for row in tracking
            if po_register_key(row.get("partner"), row.get("po_no")) == lookup
            or (row.get("order_type") == "NCC" and po_register_key(row.get("partner"), row.get("po_no")) in linked)
        ]
        if related:
            ids = [
                (row.get("id"), row.get("order_type"), po_register_key(row.get("partner"), row.get("po_no")))
                for row in related
            ]
            columns = {
                "po_no": "Số PO", "partner": "Đối tác", "order_type": "Loại PO",
                "status": "Trạng thái", "eta": "Ngày dự kiến", "last_update": "Cập nhật lần cuối",
            }
            frame = pd.DataFrame(related).reindex(columns=list(columns))
            frame["status"] = [track_status_vi(row.get("status"), row.get("order_type")) for row in related]
            selected = state.get("_tracking_lookup_pick")
            if selected in ids:
                index = ids.index(selected)
                options.button("← Kết quả tra cứu", key="tracking_lookup_back", on_click=clear_lookup_selection)
                left, right = st.columns([2, 3], gap="small")
                left.dataframe(frame.iloc[[index]], column_config=columns, hide_index=True, width="stretch")
                with right:
                    show_receipt_matching(related[index], tracking)
                    show_items(related[index])
            else:
                action_grid(frame, ids, "_tracking_lookup_pick", "tracking_lookup_grid", column_config=columns)
        else:
            st.caption("PO này chưa có bản Tracking.")
        return

    if mode != "active" or not state.get("_tracking_pending_grid_po", state.get("sel_po_act")):
        with actions:
            render_po_follow_sync()
    _focus = st.session_state.get("_workflow_focus") or {}
    if mode == "customs":
        _customs_focus = _focus.get("kind") == "customs"
        _hq = "Invoice(HQ)" in _role_pages
        # Offline-style single selection, while preserving existing Tracking handlers and permissions.
        _views = ["📦 Kiện hàng"] + (["📑 Tờ khai HQ", "🧮 Giá khai HQ", "🔎 Mã HS & thuế"] if _hq else []) + ["🧪 QC"]
        _want = "🧪 QC" if _focus.get("kind") == "qc" else ("📑 Tờ khai HQ" if _customs_focus and _hq else None)
        if not _want:
            st.session_state.pop("_trk_hq_focus_seen", None)
        elif st.session_state.get("_trk_hq_focus_seen") is not _focus:
            st.session_state["_trk_hq_focus_seen"] = _focus
            st.session_state["trk_hq_view"] = _want
        if st.session_state.get("trk_hq_view") not in _views:
            st.session_state["trk_hq_view"] = _views[0]
        _v = options.segmented_control("Mục", _views, key="trk_hq_view", label_visibility="collapsed") or _views[0]
        _o_ship, _o_ecus, _o_val, _o_hs, _o_qc = (
            _v == c for c in ("📦 Kiện hàng", "📑 Tờ khai HQ", "🧮 Giá khai HQ", "🔎 Mã HS & thuế", "🧪 QC")
        )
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
        st.markdown("""
        <style>
        .st-key-crm_bar_tracking_workspace {
            background:#162033;border:1px solid #284466;border-radius:10px;padding:4px 8px;
        }
        .st-key-pf_viewbar {margin-bottom:6px;}
        </style>
        """, unsafe_allow_html=True)
        _fr0 = options
        _o_fol = _erp_section_fold("⏱️ Danh sách PO đến hạn / đếm ngược", "tracking_follow", expanded=True, box=_fr0, short="⏱️ PO đến hạn")
        _o_bb = _erp_section_fold("🚚 Tạo biên bản giao (in cho khách ký)", "tracking_bbgh", expanded=_focus.get("kind") == "bbgh", box=_fr0, short="🚚 Biên bản giao")
        if _o_fol: render_po_follow(options, actions)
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

    def _trk_index(pos, terms):
        """Chữ để tìm của từng PO đang theo dõi: dòng Tracking + dòng hàng PO NCC/PO khách (part no, name, specs, mã đơn, bill…). Chỉ đọc cache."""
        pos, out, previews = {safe_str(p) for p in pos}, {}, {}
        for _r in df_track_active.to_dict("records"):
            out.setdefault(safe_str(_r.get("po_no")), []).append(po_row_text(_r))
        for _t, _ks in (("db_supplier_orders", ("po_number", "customer_po")), ("crm_purchases", ("po_no",)), ("db_customer_orders", ("po_number",))):
            for _r in fetch_all_rows(_t):
                search_text = po_row_text(_r)
                code = safe_str(_r.get("item_code") or _r.get("part_number") or _r.get("sku"))
                name = safe_str(_r.get("item_name") or _r.get("description"))
                specs = safe_str(_r.get("specs") or _r.get("model"))
                label = " · ".join(dict.fromkeys(value for value in (code, name, specs) if value))
                item_text = norm_key(" ".join((label, safe_str(_r.get("hev_code")), safe_str(_r.get("imv_code")))))
                matched_item = bool(label) and any(all(token in item_text for token in term) for term in terms)
                for _k in _ks:
                    number = safe_str(_r.get(_k))
                    if number not in pos:
                        continue
                    out.setdefault(number, []).append(search_text)
                    if matched_item:
                        supplier_po = _t == "db_supplier_orders" and _k == "po_number"
                        party = _r.get("supplier") if supplier_po else _r.get("customer")
                        if party:
                            key = ("NCC" if supplier_po else "KH", number, norm_key(safe_str(party)))
                            previews.setdefault(key, set()).add(label)
        return {k: " ".join(v) for k, v in out.items()}, previews

    with st.container(key="trk_workspace_body"):
        st.markdown("""
        <style>
        .st-key-trk_workspace_body {
            background:#0a1626;border:1px solid #284466;border-radius:12px;padding:14px;
        }
        .st-key-trk_selection_list [data-testid=stMarkdown] {
            margin-bottom:8px!important;
        }
        .st-key-trk_workspace_body .trk-record {
            background:#152740;border:1px solid #2b4562;border-radius:8px;
            padding:12px 15px;color:#dbe8f8;
        }
        .st-key-trk_workspace_body .trk-record strong {
            display:block;font-size:22px;font-weight:650;line-height:1.25;color:#f0f6ff;
        }
        .st-key-trk_workspace_body .trk-record span {display:block;font-size:13px;color:#adc2da;}
        .st-key-trk_workspace_body .st-key-trk_form {background:#0a1626;border-color:#2b4562;padding:16px;}
        .st-key-trk_workspace_body .st-key-trk_selection_list {
            background:#162033;border:1px solid #2b4562;border-radius:8px;padding:12px;
        }
        .st-key-trk_workspace_body .st-key-trk_evidence {background:#122439;border:1px solid #2b4562;border-radius:8px;padding:12px;}
        .st-key-trk_workspace_body .trk-record {margin-bottom:8px;border-inline-start:3px solid #2f9bff;}
        .st-key-trk_workspace_body .trk-section-title {
            display:block;font-size:15px;font-weight:650;line-height:22px;padding-block:4px 8px;
        }
        </style>
        """, unsafe_allow_html=True)
        _fr1 = options
        with _fr1: _trk_q = search_box("trk_q", "PO khách / PO NCC / part no / name / specs / mã đơn / bill")
        _o_tbl = _erp_section_fold(("Ẩn" if st.session_state.get("_erp_section_tracking_table", True) else "Hiện") + f" bảng PO · {len(df_track_active)}", "tracking_table", expanded=True, box=_fr1)
        _o_bill = _erp_section_fold("🚚 Bill / vận đơn NCC (AWB)", "tracking_bill", box=_fr1, short="🚚 Bill / AWB")
        for key in ("trk_list_query", "trk_list_customer", "trk_list_stage"):
            if key in st.session_state:
                st.session_state[key] = st.session_state[key]
        sel_po = None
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
            detail = st
            if sel_po is not None and _o_tbl:
                list_column, detail = st.columns([3, 2], gap="small")
                list_side = list_column.container(key="trk_selection_list")
            _trk_view = df_track_active
            def _trk_unpick():
                st.session_state["_tracking_pending_grid_po"] = ""   # cơ chế bỏ chọn sẵn có: lần vẽ sau xoá PO đang chọn
                st.session_state["_tracking_grid_version"] = st.session_state.get("_tracking_grid_version", 0) + 1

            def clear_tracking_search():
                state.update(trk_q="", trk_list_query="", trk_list_customer="", trk_list_stage="Tất cả PO")
                if state.get("_gsearch_page") == state.get("main_nav"):
                    state["gsearch"] = ""
                    state.setdefault("_gsearch_applied", {})["trk_q"] = state.get("_gsearch_revision", 0)
                state["_erp_section_tracking_table"] = True
                state["_erp_section_tracking_bill"] = False
                _trk_unpick()

            if _trk_q or safe_str(state.get("trk_list_query")).strip() or state.get("trk_list_customer"):
                options.button("Xóa tìm kiếm", key="trk_clear_search", on_click=clear_tracking_search,
                               help="Esc · Xóa bộ lọc và trở về bảng PO")
                import streamlit.components.v1 as components
                components.html("""<script>
                const w = window.parent;
                if (!w.__trackingSearchEscape) {
                    w.__trackingSearchEscape = true;
                    w.addEventListener("keydown", function (event) {
                        if (event.key !== "Escape" || event.repeat) return;
                        const d = w.document;
                        const reset = d.querySelector(".st-key-trk_clear_search button");
                        if (!reset || !reset.getClientRects().length || reset.disabled) return;
                        const overlays = [...d.querySelectorAll('[data-testid=stPopoverBody],[role=dialog],[data-baseweb=popover]')]
                            .filter(el => el.getClientRects().length);
                        const ownSearch = overlays.some(el => el.querySelector(".st-key-trk_list_query"));
                        if (overlays.length && !ownSearch) return;
                        if (!ownSearch) {
                            event.preventDefault();
                            event.stopImmediatePropagation();
                        }
                        w.setTimeout(() => reset.click(), 0);
                    }, true);
                }
                </script>""", height=0)
            if _o_tbl and (not _o_bill or sel_po is not None):
                links = ncc_links(fetch_all_rows("db_supplier_orders"))
                _kids = ncc_children(df_track.to_dict("records"), links)
                queue = "Tất cả PO"
                queue_table = list_side if sel_po is not None else st
                filter_signature = ()
                if sel_po is None:
                    controls = st.container(key="trk_list_controls", horizontal=True, vertical_alignment="center", gap="small")
                    stage_controls = controls.container(width="content")
                    customers = [
                        safe_str(row.get("partner")) if row.get("order_type") == "KH"
                        else links.get(safe_str(row.get("po_no")).upper(), ("", ""))[1]
                        for row in df_track_active.to_dict("records")
                    ]
                    customers = pd.Series(customers, index=df_track_active.index).str.strip()
                    with controls.popover("Lọc khách hàng"):
                        customer = st.selectbox(
                            "Khách hàng", ["", *sorted(set(customers) - {""}, key=str.casefold)],
                            key="trk_list_customer", format_func=lambda name: name or "Tất cả khách hàng",
                        )
                    query = _trk_q
                    filter_signature = (customer, query)
                    if customer:
                        _trk_view = _trk_view.loc[customers.eq(customer)]
                    if query:
                        terms = [query]
                        if parsed := pn_parse(query):
                            terms.append(parsed)
                        tokens = [tuple(filter(None, map(norm_key, term.split()))) for term in terms]
                        index, previews = _trk_index(po_list, [term for term in tokens if term])
                        keep = set()
                        for number in _trk_view["po_no"].unique():
                            text = norm_key(f"{number} {index.get(safe_str(number), '')}")
                            if any(all(norm_key(word) in text for word in term.split()) for term in terms):
                                keep.add(number)
                        _trk_view = _trk_view.loc[_trk_view["po_no"].isin(keep)]

                        def item_preview(row):
                            key = (row["order_type"], safe_str(row["po_no"]), norm_key(safe_str(row["partner"])))
                            items = sorted(previews.get(key, ()), key=str.casefold)
                            text = " | ".join(items[:3])
                            return text + (f" · +{len(items) - 3} dòng" if len(items) > 3 else "") if items else "—"

                        _trk_view = _trk_view.assign(trk_item_preview=[
                            item_preview(row) for row in _trk_view.to_dict("records")
                        ])
                    lanes = ["Tất cả PO", "Đặt NCC", "Hàng về", "Giao khách", "Thu tiền"]
                    stages = []
                    for row in _trk_view.to_dict("records"):
                        status = safe_str(row.get("status"))
                        if row.get("order_type") == "NCC":
                            stage = "Đặt NCC" if status in ("", "Waiting", ORDER_WAIT) else "Hàng về"
                        elif status == "Delivered":
                            stage = "Thu tiền"
                        else:
                            state_label = po_state_vi(row["po_no"], "KH", status, _kids)
                            if state_label == "Chờ đặt hàng NCC":
                                stage = "Đặt NCC"
                            elif state_label in ("Hàng đã về kho", "Hàng đã ở văn phòng"):
                                stage = "Giao khách"
                            else:
                                stage = "Hàng về"
                        stages.append(stage)
                    queue = stage_controls.segmented_control(
                        "Công đoạn", lanes, default=lanes[0], key="trk_list_stage", label_visibility="collapsed",
                        format_func=lambda name: f"{name} · {len(stages) if name == lanes[0] else stages.count(name)}",
                    ) or lanes[0]
                    _trk_view = _trk_view.assign(trk_stage=stages)
                    if queue != "Tất cả PO":
                        _trk_view = _trk_view.loc[_trk_view["trk_stage"].eq(queue)]
                    if _trk_view.empty:
                        queue_table.info("Không có PO khớp bộ lọc." if query or customer else "Chưa có PO ở công đoạn này.")
                show = _trk_view.drop(columns=[c for c in ["id", "created_at"] if c in df_track_active.columns])
                front = [c for c in ["po_no", "trk_item_preview", "trk_stage", "partner", "status", "HẠN GIAO", "eta", "order_type", "TRANG_THAI_TIEN"] if c in show.columns]
                show = show[front + [c for c in show.columns if c not in front]]
                if "status" in show.columns:
                    show["status"] = [po_state_vi(n, t, v, _kids) for n, v, t in zip(show["po_no"], show["status"], show.get("order_type", [""] * len(show)))]
                if st.session_state.get("sel_po_act"):   # 22/11 anh Alex: đang cập nhật 1 PO -> ẩn nút ẩn/hiện bảng + Bill (vẫn vẽ -> giữ key/state)
                    st.markdown("<style>.st-key-erp_section_btn_tracking_table,.st-key-erp_section_btn_tracking_bill{display:none!important}</style>", unsafe_allow_html=True)
                if not show.empty:
                    with _fr1:
                        pick_view(show, [safe_str(v) for v in show["po_no"]], sel_po, _trk_unpick, "tracking", back=True)
                if sel_po is not None:
                    show = show.loc[show["po_no"].eq(sel_po)].head(1)
                # 22/11 Master-Detail: đang mở PO -> ẩn bảng (_grid=None)
                _tracking_table_height = min(640, 38 + 38 * len(show))
                version = st.session_state.get("_tracking_grid_version", 0)
                queue_id = "selected" if sel_po is not None else list(lanes).index(queue)
                _trk_key = f"tracking_active_select_grid_{queue_id}_{version}"
                if any(filter_signature):
                    _trk_key += f"_{hash(filter_signature)}"
                def _tracking_grid_changed():
                    if sel_row(st.session_state.get(_trk_key, {})) is None:
                        _trk_unpick()
                column_labels = {
                    "trk_item_preview": st.column_config.TextColumn("Dòng hàng khớp", width=340,
                        help="Tối đa 3 dòng hàng khớp từ khóa. Dấu — nghĩa là không có dòng hàng khớp trực tiếp."),
                    "HẠN GIAO": "Hạn giao", "po_no": "Số PO", "order_type": "Loại PO", "trk_stage": "Công đoạn",
                    "partner": "Đối tác", "status": "Trạng thái", "eta": "Ngày dự kiến",
                    "TRANG_THAI_TIEN": "Thanh toán", "last_update": "Cập nhật lần cuối",
                    "proof_image": None, "proof_folder": None, "proof_files": None, "carrier": "Hãng vận chuyển",
                    "tracking_no": "Mã vận đơn", "awb": "Mã vận đơn", "note": "Ghi chú",
                }
                _grid = None
                if sel_po is not None and not show.empty:
                    queue_table.markdown("**PO đang chọn**")
                    queue_table.container(key="trk_selected_record").dataframe(
                        show[front], column_config=column_labels, width="stretch", hide_index=True,
                        height=76, row_height=38,
                    )
                elif not show.empty:
                    _grid = queue_table.dataframe(show, column_config=column_labels,
                                 width="stretch", hide_index=True, height=_tracking_table_height, row_height=38,
                                 on_select=_tracking_grid_changed, selection_mode=ROW_PICK, key=_trk_key)
                _picked_rows = [] if (_grid is None or (_selr := sel_row(_grid)) is None) else [_selr]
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
              with detail.container(border=True, key="trk_form"):
                _alert_ctx = st.session_state.get("_tracking_focus_context") or {}
                if _alert_ctx.get("po") and po_key(_alert_ctx["po"]) == po_key(sel_po):
                    st.info("🎯 CẢNH BÁO: **" + safe_str(_alert_ctx.get("po")) +
                            "** · " + safe_str(_alert_ctx.get("customer")) +
                            ". **Cần làm:** " + safe_str(_alert_ctx.get("next")) +
                            ". Kiểm tra trạng thái và ngày dự kiến trước khi lưu.")
                if not _o_tbl and st.button("✖ Bỏ chọn", key="trk_unpick_hidden", help="Bảng đang ẩn: bỏ PO đang chọn"):
                    _trk_unpick(); rerun_local(st)
                curr = df_track_active[df_track_active['po_no'] == sel_po].iloc[0]
                otype = safe_str(curr.get("order_type"))
                payment_summary = ""
                if otype == "KH" and curr.get("status") == "Delivered":
                    payment_summary = f' · Thanh toán {_esc(safe_str(curr.get("TRANG_THAI_TIEN")))}'
                st.markdown(
                    f'<div class="trk-record"><span>{_esc(safe_str(curr.get("partner")))} · {_esc(otype)}</span>'
                    f'<strong>{_esc(sel_po)}</strong><span>{_esc(safe_str(curr.get("HẠN GIAO")))}'
                    f'{payment_summary}</span></div>',
                    unsafe_allow_html=True,
                )

                show_receipt_matching(curr, df_track.to_dict("records"))
                show_items(curr)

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
                if otype == "KH" and st_now != "Delivered":
                    with st.popover("🚚 Giao hàng", help="Giao đủ hoặc giao một phần theo số lượng thực tế"):
                        render_delivery_batch_preview(po_follow_rows()[0], selected=(safe_str(curr.get("partner")).strip(), sel_po))
                if otype == "KH" and st_now != "Delivered":
                    ops = [v for v in ops if v != "Delivered"]
                st.markdown('<h4 class="trk-section-title">Cập nhật tiến độ</h4>', unsafe_allow_html=True)
                _fc1, _fc2 = st.columns([3, 2])
                new_st = _fc1.selectbox("Trạng thái", ops, index=ops.index(st_now) if st_now in ops else 0, key=f"sel_st_act_{sel_po}",
                                      format_func=lambda v: f"Chưa giao · {po_state_vi(sel_po, 'KH', 'Waiting')}"
                                      if otype == "KH" and v == "Waiting" else track_status_vi(v, otype))
                _line_due = otype == "KH" and (po_key(sel_po), norm_key(curr.get("partner"))) in kh_line_due(po_follow_rows()[0])
                new_eta = _fc2.date_input("Ngày dự kiến", value=parse_date(curr.get("eta")) or datetime.now().date(), format="DD/MM/YYYY", key=f"eta_act_{sel_po}",
                                        disabled=_line_due, help="PO khách: hạn = dòng hàng chưa giao sớm nhất – sửa hạn từng dòng ở ⏱️ Đếm ngược" if _line_due else None)
                customer_delivered = otype == "KH" and new_st == "Delivered"
                batch_delivery = customer_delivered and table_has_col("crm_delivery_batches", "id")
                supplier_received = otype == "NCC" and new_st in ("Arrived", "Delivered")
                actual_day = vn_now().date()
                up_imgs = []
                if batch_delivery and st_now != "Delivered":
                    st.info("Xác nhận số lượng, ngày giao và bằng chứng trong đợt giao hàng.")
                elif customer_delivered or supplier_received:
                    with st.container(key="trk_evidence"):
                        st.markdown(
                            '<h4 class="trk-section-title">Bằng chứng giao hàng</h4>' if customer_delivered else
                            '<h4 class="trk-section-title">Bằng chứng nhận hàng</h4>',
                            unsafe_allow_html=True,
                        )
                        date_field = "delivered_on" if customer_delivered else "received_on"
                        if batch_delivery:
                            st.caption(f"Ngày giao thực tế: {safe_str(curr.get(date_field)) or 'Xem đợt giao hàng'}")
                        else:
                            if customer_delivered or new_st == "Arrived":
                                actual_day = st.date_input(
                                    "Ngày giao thực tế" if customer_delivered else "Ngày nhận thực tế",
                                    value=parse_date(curr.get(date_field)) or actual_day, max_value=vn_now().date(),
                                    format="DD/MM/YYYY", key=f"actual_act_{sel_po}",
                                )
                            up_imgs = st.file_uploader("Đính kèm ảnh, biên bản hoặc phiếu xuất kho",
                                                       accept_multiple_files=True, key=f"up_img_act_{sel_po}")
                        if has_link(curr.get("proof_image")):
                            st.image(drive_img_url(curr.get("proof_image")), caption="Ảnh đã lưu", width=150)
                        if has_link(curr.get("proof_folder")):
                            st.link_button("Bằng chứng đã lưu", curr.get("proof_folder"))
                        if customer_delivered:
                            st.caption(doc_po_summary(_docs_po.get(po_key(sel_po), [])))

                direct_delivery = customer_delivered and not batch_delivery and st_now != "Delivered"
                _qc_ok = qc_confirm([sel_po], f"trk_qc_override_{sel_po}") if direct_delivery else True
                _urg = urgent_box([sel_po], f"trk_urgent_{sel_po}") if direct_delivery else False
                _stk_block = stock_issue_guard([sel_po]) if direct_delivery else False
                _trk_ambiguous = len({safe_str(r.get("partner")).strip().casefold() for r in df_track.to_dict("records")
                                      if po_key(r.get("po_no")) == po_key(sel_po)}) > 1
                if _trk_ambiguous:
                    st.error("⛔ Trùng số PO giữa nhiều đối tác. Dừng cập nhật và đối chiếu PO trước khi lưu.")
                if can("danger"):
                    with actions.popover("⋯", help="Thao tác khác"):
                        po_delete_btn(safe_str(curr.get("partner")), sel_po, safe_str(curr.get("partner")) if otype == "NCC" else "", key="trk")
                if batch_delivery:
                    actions.button("Đến màn giao hàng", type="primary", on_click=open_delivery_workspace,
                                   args=(curr.get("partner"),))
                elif actions.button("Lưu trạng thái", key="btn_sv_act", type="primary",
                                  disabled=not _qc_ok or _trk_ambiguous or _stk_block or curr.get("id") is None):
                    has_proof = bool(up_imgs) or has_link(curr.get("proof_image")) or has_link(curr.get("proof_folder"))
                    if otype=="NCC" and new_st in ("Arrived","Delivered") and shipment_order_managed(sel_po):
                        st.error("PO đã chia kiện: cập nhật nhận item trong Tracking › Kiện hàng hoặc Giao nhận › Invoice HQ, không chốt toàn PO tại đây.")
                    elif otype == "KH" and new_st == "Delivered":
                        st.error("Giao khách chỉ ghi từ nút Giao hàng theo số lượng thực tế.")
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

        else:
            st.success("🎉 Tất cả đơn hàng đã hoàn tất (Đã qua Lịch Sử).")

        if _o_bill and sel_po is None:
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
                    if actions.button("Gán vận đơn", key=key, type="primary"):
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
            b_awb = b2.text_input("Mã vận đơn (AWB)", key="bill_awb")
            b_car = b3.selectbox("Hãng vận chuyển", ["DHL", "FedEx", "UPS", "SF Express", "TNT", "Khác"], key="bill_car")
            if actions.button("Gán vận đơn", key="btn_bill_save", type="primary"):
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
