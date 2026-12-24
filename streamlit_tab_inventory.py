from erp_hint import hint as ihint  # 23/11: chữ giải thích → nút ⓘ
from crm_tab_fragment import crm_tab_fragment, rerun_local
from crm_action_hub import data_surface


def _render_crm_balance(st, pd, read_balance, read_cache, query, history_rows):
    from erp_stock import crm_inventory_rows
    st.markdown("#### Tồn thực tế CRM")
    st.caption("Theo mã hàng: đã nhập − đã xuất + điều chỉnh kiểm kê. Không phải tồn MISA hay Q'ty lịch sử.")
    relevant = ("db_customer_orders", "db_supplier_orders", "crm_tracking", "crm_po_follow",
                "crm_stock_moves", "crm_item_aliases", "crm_items", "crm_misa_stock")
    try:
        balance, key_of = read_balance()
        if any(read_cache.get(f"_err_{table}") for table in relevant):
            raise ValueError("incomplete source")
        matched = set()
        if query:
            for r in history_rows:
                for code in (r.get("sku"), r.get("item_code")):
                    if code:
                        matched.add(key_of(code, r.get("customer")))
        rows = crm_inventory_rows(balance, query, matched)
    except Exception:
        st.warning("Chưa đọc đủ dữ liệu để hiển thị tồn CRM. Làm mới dữ liệu rồi thử lại.")
        return
    if not rows:
        st.caption("Không có số tồn CRM cho mã hàng khớp bộ lọc." if query else "Chưa có phát sinh tồn CRM để hiển thị.")
        return
    columns = {c: st.column_config.NumberColumn(c, format="localized")
               for c in ("Tồn thực tế CRM", "Đã nhập", "Đã xuất", "Điều chỉnh")}
    st.dataframe(pd.DataFrame(rows), column_config=columns, hide_index=True, width="stretch",
                 height="content", row_height=32)

@crm_tab_fragment
def render(
    entry_hub,
    CACHE_TTL,
    CURRENT_USER,
    CUSTOMS_EN_COL,
    IMAGE_RESET_PAYLOAD,
    IS_MOBILE,
    ITEM_NAME_FIELDS,
    KHO_FORM,
    KHO_HISTORY_LOCK,
    MISA_CODE_MAX,
    SUPABASE_URL,
    VAT_NAME_COL,
    _RUN_CACHE,
    _bump,
    _launch_kho_quote,
    _queue_kho_quote,
    _raw_supabase,
    _shared,
    action_bar,
    audit,
    auto_link_sku,
    autonumber_edited,
    build_alias_index,
    can,
    clear_data_cache,
    cleared,
    code_import_plan,
    customs_name_of,
    customs_names,
    datetime,
    db_insert,
    db_update,
    del_ok,
    del_pass,
    drive_img_url,
    eval_cell_formula,
    extract_excel_images,
    fetch_all_rows,
    fmt_num,
    image_clear_payload,
    image_reset_plan,
    image_targets,
    io,
    is_cell_formula,
    is_kho_history,
    item_image_name,
    kho_compact,
    kho_dup_plan,
    kho_grid_geometry,
    kho_overwrite_plan,
    kho_overwrite_rows,
    kho_search_mask,
    render_quote_target_prices,
    kho_sig,
    load_workbook,
    match_customer_name,
    note,
    panel_cb,
    parse_number,
    pd,
    po_customer_identity,
    po_pick_one,
    po_quote_selection,
    po_related_index,
    price_history_records,
    pw_button,
    re,
    read_kho_file,
    rename_customer_po,
    rename_err,
    render_auto_images,
    render_unified_po_hub,
    safe_str,
    search_box,
    sec,
    sel_slot,
    selection_bar,
    set_ticks,
    st,
    supabase,
    ticks_all,
    time,
    to_float,
    trash_drive_files,
    upload_to_drive_simple,
    urlparse,
    verify_password,
    xlsx_bytes,
    stock_now=None,
):
    from erp_web_grid_embed import render as render_web_grid   # LOCAL SERVER: Web Grid (FastAPI :8000); "Bản cũ" = tab Streamlit gốc
    if render_web_grid(st, "inventory", "inventory"):
        return
    _inv_rows = fetch_all_rows("crm_purchases")
    state = st.session_state
    if "ondemand_stock_open" not in state: state["ondemand_stock_open"] = False
    _kho_pending = state.get("_kho_quote_replace_pending")
    _inv_panel = state.get("_panel_inv") or ("import" if state.get("import_step") else None)
    if state.get("_pending_unified_po") or state.get("_pending_hub_search_po"):
        state["_inv_workflow"] = "Nhập/Xuất"
        state["ondemand_stock_open"] = True
    elif not _inv_panel and state.get("_gsearch_page") == "Kho hàng":
        if state.get("_gsearch_applied", {}).get("search_pur", 0) < state.get("_gsearch_revision", 0):
            state["_inv_workflow"] = "Lịch sử mua bán"
            state["ondemand_stock_open"] = True

    if _kho_pending or _inv_panel or state.get("_inv_workflow") in ("Tồn kho", "Nhập/Xuất", "Kiểm kê"):
        # Streamlit dọn widget ẩn sau rerun. Giữ các tùy chọn của bảng khi đổi màn hình.
        for key in ("inv_full_hist", "inv_fit", "inv_full", "inv_wrap", "inv_show_zero"):
            if key in state:
                state[key] = state[key]
    if (_kho_pending or _inv_panel) and "_inv_workflow" in state:
        state["_inv_workflow"] = state["_inv_workflow"]
    if _kho_pending:
        st.warning(f"⚠️ Báo giá đang làm chưa lưu. Chuẩn bị thay bằng {_kho_pending['po']} · {_kho_pending['customer']} · {len(_kho_pending['stock_ids'])} item; dữ liệu đang làm sẽ bị thay thế.")
        _kcp1, _kcp2 = st.columns([2, 1])
        if _kcp1.button("✅ Xác nhận thay báo giá đang làm", key="kho_quote_replace_confirm", type="primary"):
            st.session_state.quote_df = pd.DataFrame()
            st.session_state.pop("_kho_quote_replace_pending", None)
            _launch_kho_quote(_kho_pending)
        if _kcp2.button("Hủy · Giữ báo giá hiện tại", key="kho_quote_replace_cancel"):
            st.session_state.pop("_kho_quote_replace_pending", None)
            st.rerun()
        return


    if st.session_state.get("_inv_msg"): st.success(st.session_state.pop("_inv_msg"))

    if _inv_panel in (None, "import") and st.session_state.get("_inv_bad"):
        _bad = st.session_state["_inv_bad"]
        with st.expander(f"⚠️ {len(_bad)} dòng import bị lỗi – chưa vào kho", expanded=False):
            st.dataframe(pd.DataFrame(_bad).reindex(columns=["po_no", "customer", "item_name", "specs", "hev_code", "_loi"]), hide_index=True)
            if st.button("Đã xem, ẩn", key="hide_inv_bad"): st.session_state.pop("_inv_bad", None); st.rerun()

    from t6_ui import t6_head
    if not _inv_panel:
        def _inv_open(wf):
            return lambda: state.update(_inv_workflow=wf, ondemand_stock_open=True)
        if not state.get("ondemand_stock_open"):
            # 05/12 T6 (anh Alex duyệt): mở tab = màn lối vào gọn như Báo giá, bấm mới hiện bảng (vẫn nhẹ máy: chưa dựng lưới)
            entry_hub("kho", "KHO HÀNG", "Kho hàng",
                      new=dict(label="Xem tồn kho", create=False, on_click=_inv_open("Tồn kho")),
                      tiles=[
                          dict(id="history", icon="📚", label="Lịch sử mua bán", hint="Tra cứu theo mã hàng", on_click=_inv_open("Lịch sử mua bán")),
                          dict(id="io", icon="📥", label="Nhập / Xuất", hint="Hồ sơ PO", on_click=_inv_open("Nhập/Xuất")),
                          dict(id="count", icon="🧮", label="Kiểm kê", hint="Đối chiếu tồn kho",
                               on_click=panel_cb("_pending_nav", "Master data", master_view_mode="import")),
                          dict(id="imp", icon="＋", label="Nhập kho từ Excel", hint="Tải danh mục kho",
                               on_click=panel_cb("_panel_inv", "import")),
                      ])
            return
        with data_surface(st, "inventory_actions"):
            nav, actions = action_bar("kho")
        t6_head(st, nav, "kho", "KHO HÀNG", "Kho hàng", "",
                on_back=lambda: state.update(ondemand_stock_open=False))
        workflow = nav.radio(
            "Luồng kho", ("Tồn kho", "Lịch sử mua bán", "Nhập/Xuất", "Kiểm kê"), horizontal=True,
            key="_inv_workflow", label_visibility="collapsed",
            on_change=lambda: state.update(ondemand_stock_open=True),
        )
        if workflow == "Tồn kho":
            from erp_stock import EPS, crm_inventory_rows

            search = search_box("inv_crm_stock_search", "Tìm mã hoặc tên hàng…", width=240)
            with actions:
                po_only = st.toggle("Chỉ theo PO", key="inv_stock_po_only")
                show_zero_stock = st.toggle("Hiện mã hết hàng", key="inv_stock_show_zero")
            st.caption("Tồn theo PO: thực nhận trừ thực giao." if po_only else
                       "Tồn thực tế CRM: đã nhập trừ đã xuất, cộng điều chỉnh kiểm kê đã ghi nhận. Không phải bảng tồn MISA.")
            relevant = ("db_customer_orders", "db_supplier_orders", "crm_tracking", "crm_po_follow",
                        "crm_stock_moves", "crm_item_aliases", "crm_items", "crm_misa_stock")
            try:
                balances, _ = stock_now(po_only=True) if po_only else stock_now()
                if any(_RUN_CACHE.get(f"_err_{t}") for t in relevant):
                    raise ValueError("incomplete source")
            except Exception:
                st.warning("Chưa đọc đủ dữ liệu tồn kho. Làm mới rồi thử lại.")
                return
            rows = [r for r in crm_inventory_rows(balances, search)
                    if abs(r["Tồn thực tế CRM"]) > EPS or show_zero_stock]
            if rows:
                st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
            else:
                st.info("Không có mã hàng nào phù hợp.")
            return
        if workflow == "Kiểm kê":
            actions.button("Mở Master data", key="inv_open_stock_count", type="primary",
                           on_click=panel_cb("_pending_nav", "Master data", master_view_mode="import"))
            ihint(st, "Mở Master data › Import › Tồn kho MISA để lập phiếu, xem tồn âm hoặc duyệt kiểm kê.")
            return
        # Nhóm PHẢI theo QUY_TAC_BO_CUC: phụ (Import) → ⋯ → chính (Lưu / Báo giá) → ⬇ Excel
        _a_imp, _a_more, _a_pri, _a_xl = (actions.container(width="content", horizontal=True, gap="small") for _ in range(4))
        _a_imp.button("＋ Import Excel", key="inv_bar_import", on_click=panel_cb("_panel_inv", "import"))
        with _a_more.popover("⋯", help="Hồ sơ PO, gắn mã, ảnh và công cụ quản trị kho"):
            st.button("Đổi số PO", key="inv_open_rename", on_click=panel_cb("_panel_inv", "rename"),
                      width="stretch", disabled=not any(r.get("customer") and r.get("po_no") for r in _inv_rows))
            if st.button("🔗 Tự gắn SKU (MISA)", key="tool_inv_sku", width="stretch",
                         help="Dòng chưa có SKU mà P/N / HEV CODE / IMV CODE khớp TUYỆT ĐỐI mã MISA hoặc mã bí danh ở Master data"):
                links = auto_link_sku(_inv_rows, build_alias_index())
                for rid, sku in links: db_update("crm_purchases", {"sku": sku}, "id", rid)
                st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1
                st.session_state["_inv_msg"] = f"🔗 Đã gắn SKU MISA cho {len(links)} dòng" if links else \
                    "Không có dòng nào khớp tuyệt đối mã MISA / bí danh (gắn thêm bí danh ở Master data › MÃ HÀNG (SKU))"
                st.rerun()
            st.button("🖼 Tự tìm ảnh hàng tiêu chuẩn", key="tool_inv_img", width="stretch", on_click=panel_cb("_panel_inv", "images"),
                      help="Driver, motor, inverter, sensor… có mã chuẩn: tìm ảnh đúng mã trên mạng → lưu Google Drive")
            if can("danger"):
                st.divider(); st.caption("Quản trị · thao tác hàng loạt")
                st.button("🗑 Xoá toàn bộ ảnh…", key="tool_inv_imgreset", width="stretch", on_click=panel_cb("_panel_inv", "imgreset"),
                          help="Ảnh sai hàng loạt: xoá ảnh trong app + cho file ảnh trên Google Drive vào Thùng rác, rồi tìm lại theo luật mới")
                st.button("🏷 Import mã nội bộ…", key="tool_inv_codeimp", width="stretch", on_click=panel_cb("_panel_inv", "codeimp"),
                          help="Upload Excel: cột Code + (id / HEV CODE / Name + Specs) – gán mã cho mọi dòng cùng sản phẩm, 1 mã = 1 sản phẩm")
                st.button("♊ Dọn dòng trùng…", key="tool_inv_dedup", width="stretch", on_click=panel_cb("_panel_inv", "dedup"),
                          help="Dòng PO giống hệt nhau (PO, khách, ngày, HEV, tên, quy cách, SL, giá) -> giữ 1 dòng, bỏ dòng thừa")
                st.button("🧹 Xoá toàn bộ mã nội bộ…", key="tool_inv_codereset", width="stretch", on_click=panel_cb("_panel_inv", "codereset"),
                          help="Xoá trắng cột Code (nội bộ) của mọi dòng – giữ cột, sau này import mã lại")
                st.button("⚠️ Xóa sạch kho…", key="tool_inv_reset", width="stretch",
                          on_click=panel_cb("_panel_inv", "reset"))
        if _inv_rows:
            # Xuất đúng FORM KHO (tiêu đề + thứ tự như mẫu) rồi các cột phụ -> sửa xong import lại được ngay
            _xd = pd.DataFrame(_inv_rows)
            for f, _ in KHO_FORM:
                if f not in _xd.columns: _xd[f] = ""
            _extra = [c for c in ("item_code", "buying_price_vnd", "leadtime", "type", "note") if c in _xd.columns]
            _xd = _xd[[f for f, _ in KHO_FORM] + _extra].rename(columns=dict(KHO_FORM) | {"item_code": "Code (nội bộ)",
                  "buying_price_vnd": "Buying price (VND)", "leadtime": "Leadtime", "type": "Type", "note": "Ghi chú"})
            _a_xl.download_button("⬇ Excel", lambda d=_xd: xlsx_bytes({"Sheet1": d}), f"KHO_HANG_{datetime.now():%Y%m%d}.xlsx", key="dl_inv")
        if workflow == "Nhập/Xuất":
            render_unified_po_hub(_inv_rows, expanded=True)   # 20/11 (duyệt): luồng Nhập/Xuất -> hồ sơ PO mở sẵn
            return

    # --- HÀM LÀM SẠCH DỮ LIỆU ---
    def clean_strict(val):
        if val is None: return ""
        return re.sub(r'\s+', '', str(val)).lower()

    # --- PANEL CÔNG CỤ (chỉ hiện khi chọn trong menu ⋯) ---
    if _inv_panel:
        _pb = st.container(key="card_panel_inv")
        with _pb:
            panel_titles = {
                "import": "Nhập kho từ Excel",
                "images": "Tự tìm ảnh hàng tiêu chuẩn",
                "imgreset": "Xoá toàn bộ ảnh để tìm lại",
                "codereset": "Xoá toàn bộ mã nội bộ",
                "codeimp": "Nhập mã nội bộ",
                "dedup": "Dọn dòng trùng",
                "rename": "Đổi số PO",
                "item": "Chi tiết mặt hàng",
                "reset": "Xóa sạch kho",
            }
            panel_heading = st.container(horizontal=True, vertical_alignment="center")
            panel_heading.button("← Quay lại", key="close_panel_inv",
                                 on_click=panel_cb("_panel_inv", None, import_step=None, _inv_detail_id=None))
            panel_heading.subheader(panel_titles.get(_inv_panel, "Công cụ kho"))
            if _inv_panel == "images":
                render_auto_images(_inv_rows)
            if _inv_panel == "rename":
                pairs=sorted({(safe_str(r.get("customer")),safe_str(r.get("po_no"))) for r in _inv_rows if r.get("customer") and r.get("po_no")})
                if pairs:
                    inv_idx=[None]
                    def _stock_search(pair):
                        if inv_idx[0] is None: inv_idx[0] = po_related_index(pairs, fetch_all_rows, _inv_rows)
                        return inv_idx[0].get((pair[0].upper(), pair[1].upper()), "")
                    inv_pair=po_pick_one("Tìm PO trong kho",pairs,key="inv_po_pair",
                        display=lambda p:f"{p[0]} · {p[1]}",index=_stock_search)
                    customer,old=inv_pair if inv_pair else ("","")
                    new=st.text_input("Số PO mới",key="inv_po_new")
                    pw=st.text_input("Mật khẩu xác nhận",type="password",key="inv_po_pw")
                    confirm=st.checkbox("Xác nhận đổi số PO và đồng bộ liên kết",key="inv_po_confirm")
                    if st.button("Đổi số PO",key="inv_po_save",disabled=not inv_pair):
                        try:
                            if not confirm or not verify_password(pw): raise ValueError("Cần mật khẩu và xác nhận.")
                            rename_customer_po(customer,old,new,stock_only=None)
                            st.session_state.pop("_panel_inv", None)
                            st.toast("Đã đổi số PO và đồng bộ liên kết.")
                            st.rerun()
                        except Exception as e: st.error(f"Chưa đổi số PO: {rename_err(e)}")
                else: st.caption("Chưa có PO khách liên kết với kho.")
            if _inv_panel == "item":
                row = next((r for r in _inv_rows if r.get("id") == st.session_state.get("_inv_detail_id")), None)
                if row is None:
                    st.warning("Dòng đã chọn hiện không còn trong kho.")
                else:
                    st.subheader(safe_str(row.get("item_name")) or "Chi tiết mặt hàng")
                    image_url = drive_img_url(row.get("image_path"))
                    if image_url:
                        st.image(image_url, width=240)
                    fields = [(label, safe_str(row.get(field))) for field, label in KHO_FORM
                              if field not in {"item_name", "image_path"} and safe_str(row.get(field))]
                    if fields:
                        st.dataframe(pd.DataFrame(fields, columns=["Thông tin", "Giá trị"]), hide_index=True)
                    if safe_str(row.get("note")):
                        with st.expander("Ghi chú", expanded=False):
                            st.text(safe_str(row.get("note")))
            if _inv_panel == "imgreset":
                n_auto = len(image_reset_plan(_inv_rows, True)[0]); n_all = len(image_reset_plan(_inv_rows, False)[0])
                scope = st.radio("Xoá ảnh nào?", [f"Chỉ ảnh app TỰ TÌM trên mạng ({n_auto} dòng)", f"TẤT CẢ ảnh, kể cả ảnh upload tay / ảnh trong file Excel ({n_all} dòng)"],
                                 key="imgreset_scope")
                only_auto = scope.startswith("Chỉ")
                st.warning("Xoá link ảnh trong app + cho file ảnh trên Google Drive vào **Thùng rác** (khôi phục được trong 30 ngày). "
                           "Sau đó app tự tìm lại ảnh theo luật mới (đúng mã + đúng chuyên ngành); hàng không chắc chắn để trống.")
                rs_pass = st.text_input("Nhập mật khẩu của bạn để xác nhận", type="password", key="adm_imgreset")
                if st.button("🗑 Xoá ảnh", key="btn_imgreset", type="primary"):
                    if not verify_password(rs_pass): st.error("Sai mật khẩu – chưa xoá.")
                    else:
                        ids, files = image_reset_plan(_inv_rows, only_auto)
                        for a in range(0, len(ids), 200):
                            chunk = ids[a:a + 200]
                            try: supabase.table("crm_purchases").update(IMAGE_RESET_PAYLOAD).in_("id", chunk).execute()
                            except Exception: supabase.table("crm_purchases").update({"image_path": "", "image_source": ""}).in_("id", chunk).execute()
                        n_tr = trash_drive_files(files)
                        st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1; st.session_state.pop("_panel_inv", None)
                        st.session_state["_inv_msg"] = f"Đã xoá ảnh ở {len(ids)} dòng · {n_tr}/{len(files)} file ảnh trên Google Drive đã vào Thùng rác."
                        st.rerun()
            if _inv_panel == "codeimp":
                note(f"File Excel có cột **Code** + 1 trong: **id** (từ file sao lưu mã) / **HEV CODE** / **Name + Specs**. "
                           f"Mã tối đa {MISA_CODE_MAX} ký tự (MISA); 1 mã chỉ cho 1 sản phẩm – trùng sản phẩm khác sẽ bị bỏ qua.")
                f_code = st.file_uploader("File mã nội bộ", type=["xlsx", "xls"], key="up_codeimp")
                if f_code:
                    try: plan, errs = code_import_plan(_inv_rows, f_code.getvalue())
                    except Exception as e: plan, errs = {}, [f"Không đọc được file: {e}"]
                    st.markdown(f"Sẽ gán mã cho **{len(plan):,} dòng** kho" + (f" · {len(errs)} dòng lỗi" if errs else ""))
                    if errs:
                        with st.expander(f"⚠️ {len(errs)} dòng bị bỏ qua"): st.text("\n".join(errs[:300]))
                    if plan and st.button(f"💾 Gán mã cho {len(plan):,} dòng", key="btn_codeimp", type="primary"):
                        by_code = {}
                        for rid, c in plan.items(): by_code.setdefault(c, []).append(rid)
                        for c, ids in by_code.items():
                            for a in range(0, len(ids), 200): supabase.table("crm_purchases").update({"item_code": c}).in_("id", ids[a:a + 200]).execute()
                        clear_data_cache()
                        st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1; st.session_state.pop("_panel_inv", None)
                        st.session_state["_inv_msg"] = f"Đã gán mã nội bộ cho {len(plan):,} dòng ({len(by_code):,} sản phẩm)."; st.rerun()
            if _inv_panel == "dedup":
                _upd, _drop = kho_dup_plan(_inv_rows)
                if not _drop: st.success("Kho không có dòng trùng.")
                else:
                    st.warning(f"Bỏ **{len(_drop):,} dòng trùng** (giữ dòng có Code nội bộ / ảnh; ô trống của dòng giữ được điền từ dòng bị bỏ). "
                               "Tải file sao lưu trước – khôi phục được bằng Import kho.")
                    _byid = {r.get("id"): r for r in _inv_rows}
                    _bk = io.BytesIO(); pd.DataFrame([_byid[i] for i in _drop]).to_excel(_bk, index=False)
                    st.download_button("⬇️ Tải sao lưu dòng trùng", _bk.getvalue(), f"SAOLUU_DONG_TRUNG_{datetime.now():%Y%m%d_%H%M}.xlsx", key="dl_dedupbk")
                    dd_pass = st.text_input("Nhập mật khẩu của bạn để xác nhận", type="password", key="adm_dedup")
                    if st.button(f"♊ Dọn {len(_drop):,} dòng trùng", key="btn_dedup", type="primary"):
                        if not verify_password(dd_pass): st.error("Sai mật khẩu – chưa dọn.")
                        else:
                            with st.spinner("Đang dọn…"):
                                for rid, pay in _upd.items(): db_update("crm_purchases", pay, "id", rid)
                                for a in range(0, len(_drop), 200): supabase.table("crm_purchases").delete().in_("id", _drop[a:a + 200]).execute()
                            clear_data_cache()
                            st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1; st.session_state.pop("_panel_inv", None)
                            st.session_state["_inv_msg"] = f"Đã dọn {len(_drop):,} dòng trùng · cập nhật {len(_upd):,} dòng giữ lại."; st.rerun()
            if _inv_panel == "codereset":
                _has = [r for r in _inv_rows if safe_str(r.get("item_code"))]
                st.warning(f"Xoá trắng Code (nội bộ) ở **{len(_has):,} dòng** (giữ cột, các thông tin khác không đổi). "
                           "Tải file sao lưu trước – khôi phục được bằng cách import lại.")
                _bk = io.BytesIO(); pd.DataFrame([{"id": r.get("id"), "item_code": r.get("item_code"), "item_name": r.get("item_name"),
                                                    "specs": r.get("specs"), "hev_code": r.get("hev_code")} for r in _has]).to_excel(_bk, index=False)
                st.download_button("⬇️ Tải sao lưu mã nội bộ", _bk.getvalue(), f"SAOLUU_MA_NOI_BO_{datetime.now():%Y%m%d_%H%M}.xlsx", key="dl_codebk")
                cr_pass = st.text_input("Nhập mật khẩu của bạn để xác nhận", type="password", key="adm_codereset")
                if st.button("🧹 Xoá mã nội bộ", key="btn_codereset", type="primary", disabled=not _has):
                    if not verify_password(cr_pass): st.error("Sai mật khẩu – chưa xoá.")
                    else:
                        ids = [r.get("id") for r in _has]
                        with st.spinner(f"Đang xoá mã ở {len(ids):,} dòng…"):     # 1 lệnh cho cả bảng (trước: 200 dòng / lệnh -> chậm)
                            supabase.table("crm_purchases").update({"item_code": ""}).neq("item_code", "").execute()
                        clear_data_cache()
                        st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1; st.session_state.pop("_panel_inv", None)
                        st.session_state["_inv_msg"] = f"Đã xoá mã nội bộ ở {len(ids):,} dòng."; st.rerun()
            if _inv_panel == "reset":
                st.info("Dùng ⚠️ Reset tab này (cuối menu trái) để lưu bản chụp và xoá an toàn; có thể khôi phục một nút.")
    if _inv_panel == "import":
      with _pb:
        if not st.session_state.get("import_step"):
            _rates = [to_float(r.get("exchange_rate")) for r in _inv_rows if to_float(r.get("exchange_rate")) > 0]
            default_rate = float(sorted(_rates)[len(_rates) // 2]) if _rates else 0.0
            current_rate = st.session_state.get("inv_rate", default_rate)
            history_label = "lưu lịch sử giá" if st.session_state.get("inv_to_hist", True) else "bỏ qua lịch sử giá"
            with st.expander(f"Cấu hình nhập · {current_rate:,.0f} VND/RMB · {history_label}", expanded=False):
                note("Form mới: " + " · ".join(h for _, h in KHO_FORM) + ". Đọc THEO TÊN CỘT (file PROFIT CALCULATION: Ngày mua / Khách hàng / "
                           "PO KH / Nhà cung cấp cũng nhận). Ghép cột THEO TÊN – thứ tự cột đổi không sao. Ảnh dán trong file được tự lấy.")
                def_rate = st.number_input("Tỷ giá RMB→VND khi file không có", 0.0, 100000.0, default_rate,
                                            step=10.0, key="inv_rate", help="Dùng để tính giá mua VND = RMB × tỷ giá (0 = không tính)")
                to_hist = st.checkbox("Đồng thời lưu giá bán (PO Unit Price) vào Lịch sử giá đã báo – để làm báo giá tự hiện giá cũ", value=True,
                                       key="inv_to_hist")
            up_file = st.file_uploader("Upload Excel", type=["xlsx"], key="inv_up")

            if up_file and st.button("🚀 Kiểm tra & Import"):
                try:
                    file_bytes = up_file.getvalue()
                    wb = load_workbook(io.BytesIO(file_bytes), data_only=False); ws = wb.worksheets[0]
                    recs_in, kinfo = read_kho_file(file_bytes, def_rate)
                    spec_col = kinfo["map"].get("specs", kinfo["map"].get("item_code", 3)) + 1

                    # --- ẢNH: đọc cả ảnh nổi, ảnh trong ô (WPS DISPIMG, Excel 365 Place-in-cell) ---
                    row_imgs = extract_excel_images(file_bytes, 0)
                    img_map, n_up_fail = {}, 0
                    for r_idx in sorted(row_imgs):
                        specs_val = safe_str(ws.cell(row=r_idx, column=spec_col).value)
                        safe_name = re.sub(r'[\\/*?:"<>|]', "", specs_val).strip() or f"NO_SPECS_R{r_idx}"
                        link, _ = upload_to_drive_simple(io.BytesIO(row_imgs[r_idx]), "CRM_PRODUCT_IMAGES", f"{safe_name}.png")
                        if link: img_map[r_idx] = link
                        else: n_up_fail += 1
                    st.session_state.import_img_report = f"🖼️ Tìm thấy {len(row_imgs)} ảnh, upload Drive OK {len(img_map)}" + (f", LỖI {n_up_fail}" if n_up_fail else "")

                    raw_records = []
                    for d in recs_in:
                        if not d.get("image_path") and d["_row"] in img_map: d["image_path"] = img_map[d["_row"]]
                        d["row_order"] = d.pop("_row") - kinfo["header_row"]
                        raw_records.append(d)
                    st.session_state["_inv_kinfo"] = (kinfo["format"], len(raw_records))
                    if to_hist and any(to_float(d.get("po_unit_price_vnd")) > 0 for d in raw_records):
                        from erp_quote_import_cost import history_import_cost_fields
                        st.session_state["_inv_hist_src"] = [{"customer": d.get("customer", ""), "date": d.get("po_date", "")[:10],
                                                              "quote_no": d.get("po_no", ""), "code": d.get("hev_code") or d.get("item_code", ""),
                                                              "name": d.get("item_name", ""), "specs": d.get("specs", ""), "qty": to_float(d.get("qty")) or 1.0,
                                                              "unit_price": to_float(d.get("po_unit_price_vnd")), **history_import_cost_fields(d)}
                                                             for d in raw_records if to_float(d.get("po_unit_price_vnd")) > 0]

                    if raw_records:
                        sig_of = kho_sig
                        best_records_map = {}
                        for rec in raw_records:        # dòng giá mua kiểu cũ trùng nhau: giữ giá RẺ nhất; dòng PO: mỗi dòng PO giữ 1
                            sig = sig_of(rec)
                            if sig not in best_records_map or to_float(rec.get('buying_price_rmb')) < to_float(best_records_map[sig].get('buying_price_rmb')):
                                best_records_map[sig] = rec
                        processed_records = list(best_records_map.values())

                        existing = {}  # sig -> [id,...]
                        _stock_snapshot = fetch_all_rows("crm_purchases")
                        _expected_fields = ("customer", "po_no", "po_date", "item_name", "specs",
                                            "hev_code", "qty", "po_unit_price_vnd")
                        st.session_state.import_dup_expected = {
                            str(r["id"]): {f: r.get(f) for f in _expected_fields}
                            for r in _stock_snapshot if r.get("id") is not None}
                        for r in _stock_snapshot:
                            existing.setdefault(sig_of(r), []).append(r.get('id'))

                        dups = [rec for rec in processed_records if sig_of(rec) in existing]
                        non_dups = [rec for rec in processed_records if sig_of(rec) not in existing]
                        st.session_state.import_dups = dups
                        st.session_state.import_dup_ids = [i for rec in dups for i in existing[sig_of(rec)]]
                        st.session_state.import_non_dups = non_dups
                        st.session_state.import_step = "confirm" if dups else "auto_import"
                        st.rerun()
                    else:
                        st.warning("File không có dòng dữ liệu nào (cần Code/Name/Specs).")

                except Exception as e: st.error(f"Lỗi xử lý file: {e}")

        if st.session_state.get("import_img_report"): st.caption(st.session_state.import_img_report)
        step = st.session_state.get("import_step", None)
        if step == "confirm":
            st.warning(f"⚠️ Có {len(st.session_state.import_dups)} item đã có trong kho.")
            with st.expander("Xem chi tiết"):
                _dv = ["po_no", "po_date", "customer", "item_code", "hev_code", "item_name", "specs", "qty", "po_unit_price_vnd"]   # file không có cột Code -> trước đây KeyError
                st.dataframe(pd.DataFrame(st.session_state.import_dups).reindex(columns=_dv).dropna(axis=1, how="all"), hide_index=True)

            c1, c2 = st.columns(2)
            if c1.button("✅ Chỉ Import dòng mới", help="Dòng trùng: chỉ điền ô đang trống, không đổi giá / SL đã có"):
                st.session_state.final_import_list = st.session_state.import_non_dups
                st.session_state.final_delete_ids = []
                st.session_state.import_mode = "new"
                st.session_state.import_step = "executing"; st.rerun()
            if pw_button("♻️ Import & GHI ĐÈ dòng trùng", "btn_imp_overwrite", c2,
                         help="Dòng trùng: lấy giá trị trong file ghi đè lên dòng cũ (ô trống trong file giữ nguyên). Ghi nhật ký trước/sau – cần mật khẩu"):
                st.session_state.final_import_list = st.session_state.import_dups + st.session_state.import_non_dups
                st.session_state.final_delete_ids = st.session_state.import_dup_ids
                st.session_state.import_mode = "overwrite"
                st.session_state.import_step = "executing"; st.rerun()

        elif step == "auto_import":
            st.session_state.final_import_list = st.session_state.import_non_dups
            st.session_state.final_delete_ids = []
            st.session_state.import_mode = "new"
            st.session_state.import_step = "executing"; st.rerun()

        elif step == "executing":
            final_list = [dict(r) for r in st.session_state.get("final_import_list", [])]
            planned_dup_ids = [int(i) for i in st.session_state.get("final_delete_ids", []) if i is not None]
            overwrite = st.session_state.pop("import_mode", "new") == "overwrite"
            st.session_state.import_step = None   # uncertain RPC result: never retry blindly
            if final_list:
                try:
                    # 08/11 chuẩn bị lên main: Import chạy được cả main (hàm SQL crm_import_kho_safe đã có trên main).
                    # Chỉ chặn khi cấu hình lệch: secrets ghi 'staging' nhưng lại trỏ Supabase khác (tránh nhập nhầm DB thật).
                    if (safe_str(st.secrets.get("environment", "")).lower() == "staging"
                            and urlparse(SUPABASE_URL).hostname != "qxmmqwrnbfibhvdimusl.supabase.co"):
                        raise ValueError("Cấu hình lệch: secrets ghi môi trường staging nhưng Supabase không phải APL-CRM-STAGING – không import.")
                    if len(set(planned_dup_ids)) != len(planned_dup_ids):
                        raise ValueError("ID dòng trùng lặp trong kế hoạch import.")
                    current_rows = fetch_all_rows("crm_purchases")
                    by_id = {int(r["id"]): r for r in current_rows if r.get("id") is not None}
                    dups_by_sig = {kho_sig(r): r for r in st.session_state.get("import_dups", [])}
                    expected_snapshot = st.session_state.get("import_dup_expected", {})
                    enrich = []
                    for rid in planned_dup_ids:
                        existing = by_id.get(rid)
                        expected = expected_snapshot.get(str(rid))
                        if existing is None or expected is None:
                            raise ValueError(f"ID {rid} không còn hợp lệ sau preview. Hãy kiểm tra lại.")
                        record = dups_by_sig.get(kho_sig(existing))
                        if record is None:
                            raise ValueError(f"ID {rid} đã thay đổi khóa trùng. Không được ghi đè.")
                        if overwrite and any(safe_str(existing.get(f)) != safe_str(v) for f, v in expected.items()):
                            raise ValueError(f"Dòng kho {rid} đã bị sửa từ khi xem trước. Hãy tải lại rồi import lại.")
                        enrich.append({"id": rid, "expected": expected, "record": record, "_cur": existing})
                    new_rows = [r for r in final_list
                                if not (planned_dup_ids and kho_sig(r) in dups_by_sig)]
                    if len(new_rows) + len(enrich) > 5000:
                        raise ValueError("Mỗi lần tối đa 5000 dòng. Hãy chia nhỏ Excel.")
                    existing_signatures = {kho_sig(r) for r in current_rows}
                    if any(kho_sig(r) in existing_signatures for r in new_rows):
                        raise ValueError("Dòng mới đã trùng kho kể từ preview. Hãy kiểm tra lại.")
                    alias_idx = build_alias_index()
                    auto_sku = 0
                    for record in new_rows:
                        if not safe_str(record.get("sku")):
                            match = auto_link_sku([record], alias_idx)
                            if match:
                                record["sku"] = match[0][1]
                                auto_sku += 1
                    # GHI ĐÈ (đã nhập mật khẩu): ghi giá trị file lên dòng trùng TRƯỚC, có nhật ký trước/sau; thêm dòng mới lỗi -> trả lại giá trị cũ
                    n_over, pairs = 0, [(e.pop("_cur"), e["record"]) for e in enrich]
                    if overwrite:
                        n_over = kho_overwrite_rows(pairs)
                        rpc_existing = []
                    else: rpc_existing = [{k: v for k, v in e.items() if k != "_cur"} for e in enrich]
                    try:
                        # ONE transaction: thêm dòng mới (+ chế độ thường: chỉ điền ô trống dòng trùng)
                        result = _raw_supabase.rpc("crm_import_kho_safe", {
                            "p_new": new_rows, "p_existing": rpc_existing,
                            "p_actor": safe_str(CURRENT_USER.get("username")) or "staging-user"
                        }).execute().data or {}
                    except Exception:
                        if n_over:
                            for cur, rec in pairs:
                                pay = kho_overwrite_plan(cur, rec)
                                if pay: db_update("crm_purchases", {f: cur.get(f) for f in pay}, "id", cur["id"])
                        raise
                    if isinstance(result, list): result = result[0] if result else {}
                    inserted, enriched = int(result.get("inserted", -1)), int(result.get("enriched", -1))
                    if inserted != len(new_rows) or enriched != len(rpc_existing):
                        raise RuntimeError("Kết quả SQL không khớp, cần kiểm tra trước khi tiếp tục.")
                    _RUN_CACHE.clear()
                    _bump("crm_purchases")
                    audit("import kho", "crm_purchases",
                          f"{inserted} mới, {enriched} bổ sung ô trống, {n_over} ghi đè (nhật ký trước/sau từng dòng)")
                    msg = (f"✅ Import {inserted} dòng mới" + (f" · tự gắn SKU MISA {auto_sku} dòng" if auto_sku else "") +
                           (f" · GHI ĐÈ {n_over}/{len(pairs)} dòng trùng (dòng còn lại đã giống file) – xem nhật ký để biết giá trị cũ" if overwrite
                            else f" · bổ sung ô trống {enriched} dòng cũ · không đổi giá / SL đã có") + ".")
                    hist = st.session_state.pop("_inv_hist_src", None)
                    if hist:
                        try:
                            custs = fetch_all_rows("crm_customers")
                            cmap = {n: match_customer_name(n, custs) for n in {h["customer"] for h in hist}}
                            hrecs, n_dup, n_noc = price_history_records([{"sheet": "KHO", "rows": hist}],
                                         cmap, fetch_all_rows("crm_quotations_log"), f"IMP-KHO-{int(time.time())}")
                            from erp_quote_import_cost import carry_inventory_history_costs
                            hrecs = carry_inventory_history_costs(hrecs, hist, cmap)
                            for k in range(0, len(hrecs), 200):
                                db_insert("crm_quotations_log", hrecs[k:k + 200])
                            msg += f" · Lịch sử giá đã báo: thêm {len(hrecs)}" + (f", đã có {n_dup}" if n_dup else "") + \
                                   (f", {n_noc} dòng chưa ghép được khách (bỏ qua – thêm khách ở Master data rồi import lại)" if n_noc else "")
                        except Exception as exc:
                            msg += f" · ⚠️ Lịch sử giá chưa đồng bộ: {exc}"
                    st.session_state["_inv_msg"] = msg
                    clear_data_cache()
                    st.rerun()
                except Exception as e:
                    st.error(f"Import an toàn thất bại (không tự retry): {e}")
                    st.info("Tải lại kho và preview lại file Excel trước khi import lần nữa.")
            else:
                st.caption("Không có dòng mới để import.")

    # --- BẢNG KHO (rộng hết màn hình) ---
    if _inv_panel:
        return

    def render_stock_list():
        try:
            # Load Data và giữ ID
            df_pur = pd.DataFrame(_inv_rows)
            if not df_pur.empty and 'row_order' in df_pur.columns:
                df_pur = df_pur.sort_values(by='row_order', ascending=True)
        except:
            df_pur = pd.DataFrame()

        # Drop cột rác
        cols_to_drop = ['created_at', 'row_order']
        df_pur = df_pur.drop(columns=[c for c in cols_to_drop if c in df_pur.columns], errors='ignore')


        with nav:
            search = search_box("search_pur", "Tìm tên, mã, quy cách…", width=240)
        target_price_for = render_quote_target_prices(search)
        if search and not df_pur.empty:
            df_pur = df_pur[kho_search_mask(df_pur, search)]
        if callable(stock_now):
            _render_crm_balance(st, pd, stock_now, _RUN_CACHE, search,
                                df_pur.to_dict("records") if search and not df_pur.empty else ())
        st.markdown("#### Lịch sử giá mua")

        _vbar = nav.container(key="inv_view_bar", width="content")
        history_view = "Toàn bộ lịch sử" if st.session_state.get("inv_full_hist") else "Lịch sử gọn"
        zero_view = "Hiện SL 0" if st.session_state.get("inv_show_zero") else "Ẩn SL 0"
        if st.session_state.get("inv_fit", True):
            columns_view = "Vừa màn hình"
        else:
            columns_view = "Đủ cột" if st.session_state.get("inv_full") else "Cột theo form"
        row_view = "Xuống dòng" if st.session_state.get("inv_wrap", True) else "1 dòng/ô"
        _n_loc = sum((bool(st.session_state.get("inv_full_hist")), bool(st.session_state.get("inv_show_zero")),
                      not st.session_state.get("inv_fit", True), not st.session_state.get("inv_wrap", True)))
        # 05/12 T6: nút Lọc gọn (cũ: nhãn dài "Bộ lọc · …"); số = công tắc khác mặc định, chi tiết ở dòng help
        with _vbar.popover("⏷ Lọc" + (f"  `{_n_loc}`" if _n_loc else ""), help=f"{history_view} · {zero_view} · {columns_view} · {row_view}"):
            show_zero = st.toggle("Hiện dòng có SL bằng 0", key="inv_show_zero",
                                  help="Lọc theo số lượng hiển thị trong bảng giá mua.")
            full_hist = st.toggle("📚 Xem toàn bộ lịch sử", key="inv_full_hist",
                                  help="Tắt để gộp các lần cùng giá và chỉ giữ các mức giá đại diện cho mỗi mặt hàng và khách.")
            fit_cols = st.toggle("🖥 Vừa màn hình", value=True, key="inv_fit",
                                   help="Bật: chỉ hiện cột chính – xem hết trong 1 màn hình, không phải kéo ngang. Tắt: đủ cột theo form kho "
                                        "(kéo thanh cuộn ngang dưới bảng, hoặc giữ Shift + lăn chuột).")
            full_cols = st.toggle("Đủ cột", key="inv_full", disabled=fit_cols,
                                    help="Hiện thêm: tổng tiền RMB, giá mua VND, tổng VND, leadtime, ghi chú")
            inv_wrap = st.toggle("↵ Xuống dòng", value=True, key="inv_wrap",
                                   help="Bật: dòng cao 68px, chữ tự xuống khoảng 2–3 dòng. Nội dung dài hơn xem trong chi tiết mặt hàng. Tắt: 1 dòng cao 36px.")

        if not df_pur.empty:
            if not full_hist:
                _ck = (_shared()["ver"]["crm_purchases"], int(time.time() // CACHE_TTL) if CACHE_TTL > 0 else time.time(), search, len(df_pur))
                _cm = st.session_state.get("_kho_cmp_memo")
                if not _cm or _cm[0] != _ck: _cm = st.session_state["_kho_cmp_memo"] = (_ck, kho_compact(df_pur.to_dict("records")))
                _cmp, _n_hid = _cm[1]
                if _n_hid:
                    df_pur = pd.DataFrame(_cmp)
                    df_pur["_gop"] = [(f"×{r['_n']} lần" if r["_n"] > 1 else "") + (f" · ẩn {r['_hidden']} giá" if r["_hidden"] else "") for r in _cmp]
        zero_hidden = False
        if not show_zero and "qty" in df_pur.columns:
            qty = pd.to_numeric(df_pur["qty"], errors="coerce")
            zero_hidden = bool(qty.eq(0).any())
            df_pur = df_pur[qty.ne(0)]
            # 20/11 (duyệt): chỉ báo khi thật sự đang ẩn dòng SL 0 (không ẩn gì thì không hiện chữ)
            if zero_hidden: st.caption(f"Đang ẩn {int(qty.eq(0).sum())} dòng SL 0 · bật \"Hiện dòng có SL bằng 0\" trong Bộ lọc để xem.")

        if not df_pur.empty:
            _inv_group = dict(zip(df_pur["id"], df_pur["_ids"])) if "_ids" in df_pur.columns else {}
            df_pur = df_pur.drop(columns=[c for c in ("_ids", "_n", "_hidden") if c in df_pur.columns])

            # --- 1. CHUẨN HÓA DỮ LIỆU (FIX TRIỆT ĐỂ LỖI TYPE) ---
            # Thêm cột Select (Boolean)
            df_pur.insert(0, "Select", ticks_all("inv_ver"))

            # Ép kiểu cột Qty (Float/Int)
            if 'qty' in df_pur.columns:
                df_pur['qty'] = pd.to_numeric(df_pur['qty'], errors='coerce').fillna(0)

            # Định dạng các cột tiền (Về String)
            for f, _ in KHO_FORM:                      # DB chưa chạy SQL mới -> vẫn hiện đủ cột của form (trống)
                if f not in df_pur.columns: df_pur[f] = ""
            # TỔNG TIỀN MUA luôn tính lại = đơn giá × SL đang hiện (user 25/10: dòng gộp ×N lần cộng SL nhưng Total vẫn là của 1 lần -> sai)
            if "qty" in df_pur.columns:
                _num = lambda c: pd.to_numeric(df_pur[c], errors="coerce").fillna(0) if c in df_pur.columns else pd.Series(0.0, index=df_pur.index)
                _rmb, _rate, _vnd = _num("buying_price_rmb"), _num("exchange_rate"), _num("buying_price_vnd")
                _vnd = _vnd.where(_vnd > 0, (_rmb * _rate).round(0))       # chưa có giá VND -> RMB × tỷ giá
                df_pur["buying_price_vnd"] = _vnd
                df_pur["total_buying_price_rmb"] = (_rmb * df_pur["qty"]).round(2)
                df_pur["total_buying_price_vnd"] = (_vnd * df_pur["qty"]).round(0)
            cols_money = ["buying_price_vnd", "total_buying_price_vnd", "buying_price_rmb", "total_buying_price_rmb",
                          "po_unit_price_vnd", "po_total_price_vnd", "exchange_rate"]
            for c in cols_money:
                if c in df_pur.columns: df_pur[c] = df_pur[c].apply(fmt_num)

            # ÉP TẤT CẢ CÁC CỘT CÒN LẠI VỀ STRING (Trừ Select, qty, id)
            # Điều này ngăn chặn việc Streamlit hiểu nhầm None/NaN là float trong cột Text
            exclude_cols = ['Select', 'qty', 'id']
            for col in df_pur.columns:
                if col not in exclude_cols:
                    df_pur[col] = df_pur[col].fillna("").astype(str)

            # Ảnh: link Drive cũ (sz=w200 / link xem file) -> ảnh xem trước độ phân giải cao, bấm vào ô ảnh là phóng to rõ nét
            if "image_path" in df_pur.columns: df_pur["image_path"] = df_pur["image_path"].apply(drive_img_url)

            # --- 2. THỨ TỰ CỘT = FORM KHO MỚI (No. … New/Used) + ảnh; cột phụ (tên hàng, tỷ giá, giá VND, leadtime…) trong công tắc "Đủ cột" ---
            _rh, _grid_height = kho_grid_geometry(inv_wrap, len(df_pur))
            # user 25/10: bỏ cột type (đã có ở báo giá); Nguồn ảnh dời ra cuối bên phải
            extra_cols = ["total_buying_price_rmb", "buying_price_vnd", "total_buying_price_vnd", "leadtime", "note", "image_auto"]
            _main = [f for f, _ in KHO_FORM]
            col_order = ["Select", "_gop"] + _main + (extra_cols if full_cols else []) + ["image_source"]
            if fit_cols:      # user 24/10: ưu tiên xem hết trong 1 màn hình -> cột chính (điện thoại càng gọn hơn)
                col_order = (["Select", "_gop", "no", "sku", "hev_code", "item_name", "specs", "customer", "qty", "po_unit_price_vnd", "image_path"] if IS_MOBILE else
                             ["Select", "_gop", "no", "sku", "hev_code", "po_date", "customer", "po_no", "supplier_name", "item_name", "specs", "qty",
                              "po_unit_price_vnd", "buying_price_rmb", "image_path"])
            # Keep legacy internal codes in storage, not in the visible grid.
            leading_stock = ["no", "sku", "item_name", "customs_name", "vat_name", "hev_code"]
            if customs_names():   # English name for customs: đọc từ bảng gốc (chỉ xem, sửa ở Báo giá / PO)
                for _f in ITEM_NAME_FIELDS.values():
                    df_pur[_f] = [next((v for v in (customs_name_of(r.get(c), "", _f) for c in ("item_code", "hev_code", "sku")) if v), "") or customs_name_of("", r.get("item_name"), _f)
                                  for r in df_pur.to_dict("records")]
            col_order = ["Select", "_gop", *leading_stock] + [
                c for c in col_order if c not in {"Select", "_gop", "item_code", *leading_stock}]
            col_order = [c for c in col_order if c in df_pur.columns]
            if callable(target_price_for):
                anchor = "po_unit_price_vnd"
                position = col_order.index(anchor) + 1 if anchor in col_order else len(col_order)
                col_order.insert(position, "_target_price")

            # --- 3. CẤU HÌNH HIỂN THỊ ---
            column_config = {f: st.column_config.TextColumn(h) for f, h in KHO_FORM}
            column_config.update({
                "Select": st.column_config.CheckboxColumn("☐", width="small", help="Tick để sao chép / xóa"),
                "no": st.column_config.TextColumn("No.", width="small", help="Kéo / chép số xuống như Excel: số trùng hoặc ô trống tự đánh tiếp"),
                "po_date": st.column_config.TextColumn("PO date", width="small", disabled=True, help="🔒 Lịch sử – không sửa"),
                "customs_name": st.column_config.TextColumn(CUSTOMS_EN_COL, width="medium", disabled=True, help="Tên tiếng Anh khai HQ – nhập ở Báo giá / PO, mọi tab dùng chung"),
                "vat_name": st.column_config.TextColumn(VAT_NAME_COL, width="medium", disabled=True, help="Tên tiếng Việt xuất hoá đơn VAT – nhập ở Báo giá / PO, mọi tab dùng chung"),
                "customer": st.column_config.TextColumn("Customer", width="medium", disabled=True, help="🔒 Lịch sử – không sửa"),
                "po_no": st.column_config.TextColumn("PO No", disabled=True, help="🔒 Lịch sử – không sửa"),
                "po_unit_price_vnd": st.column_config.TextColumn("PO Unit Price (VND)", disabled=True, help="🔒 Lịch sử – không sửa"),
                "po_total_price_vnd": st.column_config.TextColumn("PO Total Price (VND)", disabled=True, help="🔒 Lịch sử – không sửa"),
                "id": None, # Ẩn cột ID (Dùng None là chuẩn nhất)
                "image_path": st.column_config.ImageColumn("Image", width="small", help="Ảnh lưu ở Google Drive – bấm vào ảnh để phóng to. "
                                                           "Chưa có ảnh: app tự tìm ảnh ĐÚNG MÃ trên mạng (chạy nền), không chắc chắn thì để trống"),
                "image_auto": st.column_config.TextColumn("Tự tìm ảnh", disabled=True, help="ok = đã tự lấy ảnh; none = chưa có ảnh khớp đúng mã (thử lại sau 30 ngày)"),
                "image_source": st.column_config.LinkColumn("Nguồn ảnh", width="small", display_text="nguồn", disabled=True,
                                                            help="Trang web lấy ảnh (ảnh tự tìm)"),
                "item_code": st.column_config.TextColumn("Code (nội bộ)", width="medium", max_chars=MISA_CODE_MAX,
                                                         help=f"Mã định danh item theo MISA (tối đa {MISA_CODE_MAX} ký tự) – 1 mã cho 1 sản phẩm. Import ở ⋯ Công cụ"),
                "item_name": st.column_config.TextColumn("Name", width="large"),
                "specs": st.column_config.TextColumn("Specs", width="large"),
                "nuoc": st.column_config.TextColumn("New/Used", width="small"),
                "buying_price_vnd": st.column_config.TextColumn("Buying (VND)"),
                "exchange_rate": st.column_config.TextColumn("Exchange", help="Tỷ giá RMB→VND"),
                "qty": st.column_config.NumberColumn("Q'ty"),
                "total_buying_price_vnd": st.column_config.TextColumn("Total (VND)", disabled=True),
                "total_buying_price_rmb": st.column_config.TextColumn("Total (RMB)", disabled=True),
                "sku": st.column_config.TextColumn("SKU(Misa)", help="Mã hàng MISA – tự gắn khi P/N / HEV CODE / IMV CODE khớp TUYỆT ĐỐI mã MISA hoặc "
                                                   "mã bí danh ở Master data › MÃ HÀNG (SKU); sửa tay được"),
                "_gop": st.column_config.TextColumn("Gộp", width="small", disabled=True, help="×N lần = N lần cùng giá gộp 1 dòng (SL cộng tổng); "
                                                    "ẩn K giá = còn K mức giá khác của item này cho khách này (bật 'Xem toàn bộ lịch sử')"),
            })
            if _inv_group:                              # dòng gộp: SL là tổng nhiều lần -> không sửa ở chế độ gọn
                column_config["qty"] = st.column_config.NumberColumn("Q'ty", disabled=True, help="Tổng SL các lần cùng giá – sửa ở 'Xem toàn bộ lịch sử'")

            _slot_inv = sel_slot("inv")
            editor_rows = df_pur
            if callable(target_price_for):
                column_config["_target_price"] = st.column_config.TextColumn(
                    "Giá target", width="large", disabled=True,
                    help="Giá nội bộ gần nhất theo từng loại, cùng khách hàng và mặt hàng.")
                editor_rows = df_pur.assign(_target_price=[
                    target_price_for(row) for row in df_pur.to_dict("records")
                ])
            edited_df = st.data_editor(
                editor_rows,
                column_config=column_config, column_order=col_order,
                width="stretch",
                height=_grid_height, row_height=_rh,
                hide_index=True,
                key=f"data_editor_inventory_{st.session_state.get('inv_ver', 0)}"
            )
            edited_df = edited_df.drop(columns=["_target_price"], errors="ignore")
            # Cột No kiểu Excel: kéo 1 số xuống / để trống -> tự đánh tiếp (chỉ khi xem cả bảng, không lọc)
            if "no" in edited_df.columns and not search and not _inv_group and not zero_hidden:
                edited_df = edited_df.copy(); edited_df["no"] = autonumber_edited(df_pur["no"].tolist(), edited_df["no"].tolist())

            # --- LƯU CHỈNH SỬA TRỰC TIẾP TRÊN BẢNG (trước đây sửa xong không có cách lưu) ---
            EDIT_COLS = ["no", "item_code", "item_name", "specs", "qty", "buying_price_rmb", "exchange_rate", "buying_price_vnd",
                         "leadtime", "supplier_name", "type", "nuoc", "sku", "po_date", "customer", "po_no", "hev_code", "imv_code",
                         "po_unit_price_vnd", "po_total_price_vnd", "note"]
            NUM_EDIT = ("qty", "buying_price_rmb", "exchange_rate", "buying_price_vnd", "po_unit_price_vnd", "po_total_price_vnd")
            orig = {r["id"]: r for r in df_pur.to_dict("records")} if "id" in df_pur.columns else None   # dict: tra 1 dòng nhanh hơn .loc
            changes, n_locked, n_bad_f, n_long = [], 0, 0, 0
            if orig is not None:
                for r in edited_df.to_dict("records"):
                    rid = r.get("id")
                    if rid not in orig: continue
                    o = orig[rid]
                    # Công thức trong ô kiểu Excel (=RMB*RATE, =BUY*1.1 … kéo xuống): tính theo số của chính dòng đó
                    fv = {"RMB": parse_number(o.get("buying_price_rmb")), "RATE": parse_number(o.get("exchange_rate")),
                          "BUY": parse_number(o.get("buying_price_vnd")), "QTY": parse_number(o.get("qty"))}
                    for c, k, nd in [("buying_price_rmb", "RMB", 2), ("exchange_rate", "RATE", 2), ("buying_price_vnd", "BUY", 0)]:
                        if is_cell_formula(r.get(c)):
                            val = eval_cell_formula(r[c], fv)
                            if val is None: r[c] = o.get(c); n_bad_f += 1
                            else: r[c] = fmt_num(round(val, nd)); fv[k] = round(val, nd)
                    diff = {c: r[c] for c in EDIT_COLS if c in r and safe_str(r[c]) != safe_str(o.get(c))}
                    if len(safe_str(diff.get("item_code"))) > MISA_CODE_MAX: diff.pop("item_code"); n_long += 1
                    if is_kho_history(o):        # dòng LỊCH SỬ PO: không cho sửa dữ liệu lịch sử (user 23/10)
                        locked = [c for c in diff if c in KHO_HISTORY_LOCK]
                        n_locked += len(locked)
                        for c in locked: diff.pop(c)
                    if diff: changes.append((rid, diff, r))
            if n_locked: st.caption(f"🔒 {n_locked} ô thuộc dòng LỊCH SỬ PO không sửa được (đã bỏ qua) – chỉ sửa được No., Exchange, SKU(Misa), ảnh, ghi chú.")
            if n_long: st.caption(f"⚠️ {n_long} mã nội bộ dài quá {MISA_CODE_MAX} ký tự (giới hạn mã hàng MISA) – không lưu, sửa ngắn lại.")
            if n_bad_f: st.caption(f"⚠️ {n_bad_f} ô có công thức không hiểu – giữ số cũ. Dùng: RMB, RATE, BUY, QTY (vd =RMB*RATE)")
            if changes:
                _eb = st.container(horizontal=True, vertical_alignment="center", gap="small")
                _eb.markdown(f'<span class="crm-selcount">✏️ Có <b>{len(changes)}</b> dòng đã sửa – chưa lưu</span>', unsafe_allow_html=True)
                _ok_inv = del_ok("inv", cleared(f"data_editor_inventory_{st.session_state.get('inv_ver', 0)}", df_pur), "ô đang có dữ liệu (xoá trắng)")
                if _a_pri.button("💾 Lưu chỉnh sửa kho", key="btn_save_inv_edits", type="primary") and del_pass(_ok_inv):
                    try:
                        for rid, diff, r in changes:
                            pay = {}
                            for c in diff:
                                pay[c] = parse_number(r[c]) if c in NUM_EDIT else (safe_str(r[c]).upper() if c == "sku" else safe_str(r[c]))
                            rmb, rate = parse_number(r.get("buying_price_rmb")), parse_number(r.get("exchange_rate"))
                            vnd, qty = parse_number(r.get("buying_price_vnd")), parse_number(r.get("qty")) or 1
                            grp = _inv_group.get(rid, [rid])
                            own_q = {x.get("id"): to_float(x.get("qty")) or 1 for x in _inv_rows if x.get("id") in set(grp)}
                            if len(grp) > 1: qty = own_q.get(rid, qty)     # dòng gộp: SL hiện là TỔNG -> tổng tiền mỗi lần tính theo SL của lần đó
                            if ("buying_price_rmb" in diff or "exchange_rate" in diff) and "buying_price_vnd" not in diff and rmb > 0 and rate > 0:
                                vnd = round(rmb * rate, 0); pay["buying_price_vnd"] = vnd
                            pay["total_buying_price_rmb"] = round(rmb * qty, 2); pay["total_buying_price_vnd"] = round(vnd * qty, 0)
                            if ("po_unit_price_vnd" in diff or "qty" in diff) and "po_total_price_vnd" not in diff:
                                pay["po_total_price_vnd"] = round(parse_number(r.get("po_unit_price_vnd")) * qty, 0)
                            db_update("crm_purchases", pay, "id", rid)
                            same = {c: v for c, v in pay.items() if c in ("exchange_rate", "sku", "note", "nuoc", "leadtime", "supplier_name")}
                            if {"buying_price_rmb", "exchange_rate", "buying_price_vnd"} & set(diff): same["buying_price_vnd"] = vnd
                            for oid in grp:            # dòng gộp (cùng giá): SKU / tỷ giá / giá / ghi chú áp cho mọi lần, tổng tiền theo SL từng lần
                                if oid == rid or not same: continue
                                q = own_q.get(oid, 1)
                                tot = {"total_buying_price_rmb": round(rmb * q, 2), "total_buying_price_vnd": round(vnd * q, 0)} if "buying_price_vnd" in same else {}
                                db_update("crm_purchases", {**same, **tot}, "id", oid)
                        st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1
                        st.toast(f"Đã lưu {len(changes)} dòng!", icon="✅"); rerun_local(st)
                    except Exception as e: st.error(f"Lỗi lưu: {e}")

            # --- THANH HÀNH ĐỘNG KHI TICK DÒNG: sao chép / xóa (cần mật khẩu) ---
            selected_rows = edited_df[edited_df["Select"] == True]
            _sel_ids = [i for i in selected_rows["id"].tolist() if i is not None] if "id" in selected_rows.columns else []
            _sel_ids = list(dict.fromkeys(x for i in _sel_ids for x in _inv_group.get(i, [i])))   # dòng gộp = mọi lần cùng giá
            if _sel_ids:
                _grouped_quote_selection = bool(_inv_group) and not full_hist
                if _grouped_quote_selection:
                    st.caption("📄 Muốn báo giá CHÍNH XÁC các dòng tick: bật 'Xem toàn bộ lịch sử' rồi tick lại. Chế độ gộp có thể đại diện nhiều PO.")
                if changes:
                    st.caption("📄 Lưu các chỉnh sửa kho chưa lưu trước khi tạo báo giá để bảo đảm dữ liệu mới nhất.")
                if not (_grouped_quote_selection or changes) and _a_pri.button(
                    f"📄 Báo giá ({len(_sel_ids)})", key="kho_quote_selected", type="primary"
                ):
                    try:
                        _payload = po_quote_selection(_inv_rows, selected_ids=_sel_ids)
                        po_customer_identity(_payload["customer"], fetch_all_rows("crm_customers"))
                        _queue_kho_quote(_payload)
                    except Exception as exc:
                        st.error(f"Không thể tạo báo giá từ các dòng tick: {exc}")
            def _inv_del():
                hist = [r for r in _inv_rows if r.get("id") in set(_sel_ids) and is_kho_history(r)]
                if hist and not can("danger"):         # dòng lịch sử PO: chỉ Giám đốc / Admin xóa được
                    st.error(f"🔒 {len(hist)} dòng đã chọn là LỊCH SỬ PO – chỉ Giám đốc / Admin được xóa."); return
                supabase.table("crm_purchases").delete().in_("id", _sel_ids).execute()
                st.toast(f"Đã xóa {len(_sel_ids)} dòng", icon="🗑️"); st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1; rerun_local(st)
            def _inv_copy():
                src = [dict(r) for r in fetch_all_rows("crm_purchases") if r.get("id") in set(_sel_ids)]
                for r in src: r.pop("id", None); r.pop("created_at", None)
                if src: db_insert("crm_purchases", src)
                st.toast(f"Đã sao chép {len(src)} dòng", icon="📋"); st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1; rerun_local(st)
            def _inv_img():   # tick dòng (cả dòng gộp) -> XOÁ ảnh sai / upload ảnh đúng; áp cho mọi dòng cùng ảnh / cùng item
                if not _sel_ids: return
                tgt = image_targets(_inv_rows, _sel_ids)
                has_img = [r for r in _inv_rows if r.get("id") in set(tgt) and safe_str(r.get("image_path")).startswith("http")]
                with st.popover("Thao tác khác", help="Chi tiết và ảnh của dòng đã chọn"):
                    if len(_sel_ids) == 1:
                        st.button("Xem chi tiết mặt hàng", key="inv_open_item", disabled=bool(changes),
                                  help="Lưu chỉnh sửa trên bảng trước khi mở chi tiết.",
                                  on_click=panel_cb("_panel_inv", "item", _inv_detail_id=_sel_ids[0]))
                    if has_img:
                        st.image(drive_img_url(has_img[0].get("image_path"), 400), width=160)
                        if safe_str(has_img[0].get("image_source")): st.caption(f"[Nguồn ảnh]({has_img[0]['image_source']})")
                        _img_pw = st.text_input("Mật khẩu (để xoá ảnh)", type="password", key="inv_img_del_pw")
                        if st.button(f"🗑 Xoá ảnh ({len(has_img)} dòng)", key="btn_inv_img_del", width="stretch", disabled=not verify_password(_img_pw),
                                     help="Ảnh sai: bỏ ảnh ở mọi dòng đang dùng ảnh này. App sẽ KHÔNG tự gắn lại ảnh cho các dòng này."):
                            pay = image_clear_payload()
                            for r in has_img:
                                try: db_update("crm_purchases", pay, "id", r.get("id"))
                                except Exception: db_update("crm_purchases", {"image_path": "", "image_source": ""}, "id", r.get("id"))
                            st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1
                            st.toast(f"Đã xoá ảnh ở {len(has_img)} dòng", icon="🗑️"); rerun_local(st)
                        st.divider()
                    f = st.file_uploader("Ảnh đúng (thay / thêm mới)", type=["png", "jpg", "jpeg", "webp"], key=f"inv_img_up_{_sel_ids[0]}")
                    if f and st.button(f"💾 Lưu ảnh cho {len(tgt)} dòng", key="btn_inv_img_save", type="primary"):
                        from PIL import Image as _Image
                        try:
                            im = _Image.open(io.BytesIO(f.getvalue())).convert("RGB"); im.thumbnail((1600, 1600))
                            b = io.BytesIO(); im.save(b, "JPEG", quality=92)
                            row = next(r for r in _inv_rows if r.get("id") == _sel_ids[0])
                            link, _fid = upload_to_drive_simple(io.BytesIO(b.getvalue()), "CRM_PRODUCT_IMAGES", item_image_name(row))
                            if link:
                                for rid in tgt:
                                    try: db_update("crm_purchases", {"image_path": link, "image_source": "upload", "image_auto": "ok"}, "id", rid)
                                    except Exception: db_update("crm_purchases", {"image_path": link}, "id", rid)
                                st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1; st.toast("Đã lưu ảnh lên Google Drive", icon="🖼️"); rerun_local(st)
                            else: st.error("☁️ Chưa lưu được lên Google Drive – kiểm tra kết nối Drive.")
                        except Exception as e: st.error(f"Ảnh lỗi: {e}")
            clear_ticks = set_ticks("inv_ver", f"data_editor_inventory_{st.session_state.get('inv_ver', 0)}", "Select")
            if _sel_ids:
                selection_bar(len(_sel_ids), "sel_inv", on_delete=_inv_del, on_copy=_inv_copy,
                              what="dòng", extra=_inv_img, slot=_slot_inv, total=len(df_pur), on_clear=clear_ticks)
            else:
                _slot_inv.button("☑ Tất cả", key="sel_inv_all", on_click=clear_ticks, args=(True,),
                                 help=f"Chọn cả {len(df_pur)} dòng đang hiện")
        elif search or zero_hidden:
            st.caption("Không có dòng khớp bộ lọc.")
        else:
            st.caption("Kho chưa có dữ liệu. Bấm ＋ Import Excel trên thanh để nhập.")

    render_stock_list()
