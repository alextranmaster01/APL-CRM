from erp_hint import hint as ihint  # 23/11: chữ giải thích → nút ⓘ
from crm_action_hub import route_focus, set_view
from erp_document_dossier import (build_dossiers, dossier_key, document_positions, folder_url,
                                  resolve_document_entity, search_dossiers, verified_document_folder)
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
    drive_context=None,
    entry_hub=None,
):
    state = st.session_state
    focus = state.get("_workflow_focus") or {}
    supplier_access = can("pay_supplier")
    if focus.get("po") and (focus.get("group") == "doc_review" or focus.get("kind") == "payment"):
        if state.get("_dossier_seen_source") is not focus:
            state["_dossier_pending_focus"] = dict(focus)
            state["_dossier_seen_source"] = focus
    target = ("supplier_pay" if focus.get("kind") == "supplier_payment" and supplier_access else
              "documents" if focus.get("group") == "doc_review" else
              "payment_invoice" if focus.get("kind") == "payment" else None)
    route_focus(st, "docs_view_mode", focus, target)
    has_hub = entry_hub is not None
    if state.pop("_ondemand_doc_find", False):
        state.pop("_dossier_selected", None)
        if has_hub:
            state["docs_view_mode"] = "lookup"
    list_views = {"documents", "lookup", "recent"}
    mode = state.get("docs_view_mode")
    allowed = list_views | {"add", "admin", "invoice", "collect", "supplier_pay", "payment_invoice", "hub"}
    if mode not in allowed or (mode == "supplier_pay" and not supplier_access) or (mode == "hub" and not has_hub):
        mode = "hub" if has_hub else "documents"

    def navigate(view, clear=False):
        if clear:
            state.pop("_dossier_selected", None)
            state.pop("_dossier_pending_focus", None)
            state.pop("_dossier_lookup_id", None)
        state.pop("_doc_dl", None)
        state.pop("_dossier_file", None)
        set_view(st, "docs_view_mode", view)
    if mode != "hub":
        title, action = st.columns([4, 1], vertical_alignment="center")
        title.subheader({
            "documents": "Chứng từ theo PO", "lookup": "Tra cứu chứng từ",
            "recent": "Gần đây", "payment_invoice": "Thanh toán",
            "supplier_pay": "Trả NCC", "add": "Thêm chứng từ",
        }.get(mode, "Hồ sơ chứng từ") if has_hub else "Hồ sơ chứng từ")
        if not has_hub or mode in list_views:
            action.button("＋ Thêm chứng từ", key="dossier_add", type="primary", on_click=navigate,
                          args=("add", mode not in list_views), width="stretch")
        if not has_hub and mode == "documents":
            with st.container(horizontal=True, gap="small"):
                st.button("Xuất hóa đơn", key="dossier_invoice", on_click=navigate, args=("invoice",))
                st.button("Thu khách", key="dossier_collect", on_click=navigate, args=("collect",))
                if supplier_access:
                    st.button("Trả NCC", key="dossier_supplier", on_click=navigate, args=("supplier_pay",))
        else:
            pending_dossier = bool(state.get("_dossier_pending_focus"))
            back = "documents" if not has_hub or pending_dossier else (
                "payment_invoice" if mode in {"invoice", "collect"} else "hub"
            )
            st.button("← Về Hồ sơ chứng từ", key="dossier_home", on_click=navigate,
                      args=(back, has_hub and not pending_dossier))
    if mode in {"payment_invoice", "invoice", "collect"}:
        render_payments(section=mode)
        return
    if mode == "supplier_pay":
        render_supplier_payments()
        if st.toggle("💱 Quỹ ngoại tệ (tỷ giá xuất quỹ bình quân)", key="fx_show"):
            render_fx_fund()
        return
    try:
        _docs = read_table_cached(DOC_TABLE); _docs_ok = True
    except Exception:
        _docs, _docs_ok = [], False
        st.error("Không đọc được kho chứng từ. Thử tải lại trang trước khi thao tác.")
    _live = [r for r in _docs if not is_true(r.get("deleted")) and not is_true(r.get("purged"))]
    if _drive_err:
        st.error("Không thể xác thực Google Drive. **KHÔNG** đánh dấu chứng từ đã lưu; việc tải lên/tải xuống đang bị chặn.")
        with st.expander("Cách khắc phục Google Drive TEST", expanded=False):
            st.write("Streamlit Cloud → apl-crm-test → Settings → Secrets → mục [google_oauth].")
            st.write("Đối chiếu `client_id` + `client_secret` cùng OAuth Web Client đã dùng cấp `refresh_token` từ OAuth Playground. Tài khoản Gmail phải là tài khoản TEST được cấp quyền.")
            st.caption(f"Thông tin chẩn đoán: {_drive_err}")
            if st.button("Kiểm tra lại kết nối Google Drive", key="docs_drive_recheck"):
                drive_health.clear(); rerun_local(st)
    if (_m := state.pop("_doc_msg", None)):
        st.success(_m)
        _render_links(st, state.pop("_dossier_saved_links", []))
    _pays = fetch_all_rows("crm_payments") if mode != "admin" else []
    orders = fetch_all_rows("db_customer_orders") if mode != "admin" else []
    entries = build_dossiers(orders, _pays, _live, ENTITIES)
    by_key = {e["key"]: e for e in entries}
    entries_by_po = {}
    for e in entries:
        entries_by_po.setdefault(e["po"], []).append(e)
    def stage(e):
        if not e["po"]:
            return "Chưa gắn PO"
        p = next(iter(e["payments"]), {})
        # Only consider the documents attached to the exact customer/entity dossier.
        if p:
            _, _, missing = po_doc_missing(p, e["docs"])
            return "Thiếu " + ", ".join(missing) if missing else ("Đủ chứng từ" if e["invoices"] else "Chờ xuất hóa đơn")
        return "Chưa có chứng từ" if not e["docs"] else "Có chứng từ"

    recent_docs = sorted(
        _live,
        key=lambda row: (parse_date(row.get("doc_date")) or pd.Timestamp.min.date(), str(row.get("id"))),
        reverse=True,
    )[:5] if mode in {"hub", "recent"} else []
    if mode == "hub":
        pos = [e for e in entries if e["po"]]
        missing = sum(stage(e).startswith(("Thiếu", "Chưa có")) for e in pos)
        status = f"{len(_live)} chứng từ · {missing} PO thiếu"
        if not _docs_ok:
            status = "Chưa xác minh được danh sách chứng từ"
        tiles = [
            dict(id="documents", icon="📎", label="Chứng từ theo PO", hint="Biên bản giao hàng và hóa đơn",
                 count=len(pos) if _docs_ok else None, warn=f"{missing} thiếu" if _docs_ok and missing else None),
            dict(id="payment_invoice", icon="🧾", label="Thanh toán", hint="Xuất hóa đơn và ghi thu tiền", count=len(_pays)),
            dict(id="lookup", icon="🗂", label="Tra cứu chứng từ", hint="Lọc, tải về và sửa chứng từ", count=len(_live) if _docs_ok else None),
        ]
        if supplier_access:
            tiles.append(dict(id="supplier_pay", icon="🏭", label="Trả NCC", hint="Lịch trả, UNC và quỹ ngoại tệ"))
        tiles.append(dict(id="recent", icon="🕒", label="Gần đây", hint="Chứng từ và hóa đơn mới nhất",
                          count=len(recent_docs) if _docs_ok else None))
        entry_hub("hoa_don", "HOÁ ĐƠN · CHỨNG TỪ", "Hóa đơn & Chứng từ", sub=status,
                  help="Tệp gốc lưu riêng tư trên Drive theo pháp nhân, năm/tháng chứng từ, khách hàng và PO.",
                  new=dict(label="Thêm chứng từ", on_click=navigate, args=("add", True)) if _docs_ok else None,
                  tiles=[dict(tile, on_click=navigate, args=(tile["id"], True)) for tile in tiles])
        return

    if mode in {"lookup", "recent"}:
        if mode == "lookup":
            with toolbar():
                f_q = search_box("doc_file_q", "Số chứng từ, số PO, khách hoặc tên tệp…", width=320)
                f_e = st.selectbox("Pháp nhân", [""] + ENTITIES, key="doc_file_entity",
                                   format_func=lambda v: v or "Mọi pháp nhân", width=160)
                years = sorted({str(day.year) for r in _live if (day := parse_date(r.get("doc_date")))}, reverse=True)
                f_y = st.selectbox("Năm", [""] + years, key="doc_file_year",
                                   format_func=lambda v: v or "Tất cả năm", width=150)
            files = doc_filter(_live, q=f_q, entity=f_e, year=f_y)
        else:
            files = recent_docs
            st.button("Tra cứu tất cả", key="docs_recent_all", on_click=navigate, args=("lookup", True))
        if not files:
            st.caption("Chưa có chứng từ khớp bộ lọc." if mode == "lookup" else "Chưa có chứng từ hoặc hóa đơn.")
        else:
            pick = state.get("_dossier_lookup_id")
            selected_file = next((r for r in files if str(r.get("id")) == pick), None)
            if selected_file is None:
                if pick is not None:
                    state.pop("_dossier_lookup_id", None)
                    state.pop("_dossier_file", None)
                st.caption(f"{len(files)} tệp")
                total_pages = (len(files) - 1) // 15 + 1
                page_key = f"doc_file_page_{mode}"
                if state.get(page_key, 1) > total_pages:
                    state[page_key] = 1
                page = st.number_input("Trang", min_value=1, max_value=total_pages, step=1,
                                       key=page_key, width=120) if total_pages > 1 else 1
                shown = files[(page - 1) * 15:page * 15]
                ids = [str(r["id"]) for r in shown]
                import hashlib
                sig = hashlib.sha256(repr(ids).encode()).hexdigest()[:18]
                rev = state.get("_dossier_file_view_rev", 0)
                key = f"doc_files_{mode}_{sig}_{rev}"
                def select_file(file_id):
                    state["_dossier_lookup_id"] = file_id
                    state.pop("_dossier_file", None)
                    state["_dossier_file_view_rev"] = rev + 1
                def choose_file():
                    sel = state.get(key, {}).get("selection", {})
                    where, cells = sel.get("rows", []), sel.get("cells", [])
                    cell = cells[0] if cells else None
                    idx = (where[0] if where else cell[0] if isinstance(cell, (tuple, list))
                           else cell.get("row") if isinstance(cell, dict) else None)
                    if isinstance(idx, int) and 0 <= idx < len(ids):
                        select_file(ids[idx])
                st.dataframe(pd.DataFrame([{
                    "Loại chứng từ": safe_str(r.get("doc_type")),
                    "Số chứng từ": safe_str(r.get("doc_no")),
                    "Khách hàng": safe_str(r.get("customer")),
                    "Số PO": safe_str(r.get("po_no")),
                    "Ngày chứng từ": safe_str(r.get("doc_date")),
                    "Pháp nhân": safe_str(r.get("entity")),
                    "Tệp": safe_str(r.get("file_name")),
                } for r in shown]), hide_index=True, width="stretch", height="content", row_height=32,
                    key=key, on_select=choose_file, selection_mode=["single-row", "single-cell"])
                with st.expander("Mở chứng từ bằng nút (bàn phím / trợ năng)", expanded=False):
                    for r, file_id in zip(shown, ids):
                        st.button("Mở tệp · " + safe_str(r.get("file_name")), key=f"doc_file_open_{mode}_{file_id}",
                                  on_click=select_file, args=(file_id,))
            else:
                st.button("← Danh sách chứng từ", key="doc_file_list_back", on_click=navigate, args=(mode, True))
                st.subheader(safe_str(selected_file.get("file_name")))
                st.caption(" · ".join(safe_str(selected_file.get(k)) for k in ("doc_type", "doc_no", "customer", "entity")))
                if (url := folder_url(selected_file)):
                    st.link_button("Mở nơi lưu bản gốc" if len(document_positions(selected_file)) > 1 else "Mở thư mục chứng từ", url)
                if st.button("Tải tệp", key="doc_file_prepare", disabled=bool(_drive_err)):
                    data, checksum = doc_get(selected_file)
                    state["_dossier_file"] = (pick, data, checksum)
                pending = state.get("_dossier_file")
                if pending and pending[0] == pick:
                    if pending[1] is None:
                        st.error("Không tải được tệp từ Drive.")
                    else:
                        if pending[2] == "SAI MÃ":
                            st.warning("Tệp không khớp mã SHA-256 lúc tải lên.")
                        st.download_button("Tải về", pending[1], file_name=selected_file["file_name"],
                                           key="doc_file_download")
                scopes = [e for e in entries
                          if any(str(r.get("id")) == pick for r in e["docs"])]
                if scopes:
                    scope = st.selectbox("Hồ sơ", [e["key"] for e in scopes], key=f"doc_file_scope_{pick}",
                                         format_func=lambda k: " · ".join(str(by_key[k][f] or "—")
                                                                         for f in ("po", "customer", "entity"))) if len(scopes) > 1 else scopes[0]["key"]
                    def edit_in_dossier():
                        navigate("documents", True)
                        state["_dossier_selected"] = scope
                    st.button("Mở hồ sơ để chỉnh sửa", key="doc_file_edit_dossier", on_click=edit_in_dossier)
        st.button("⋯ Thùng rác & sao lưu", key="dossier_admin", on_click=navigate, args=("admin", True))
        return

    if mode == "add":
        k = state.get("_dossier_selected")
        selected = by_key.get(k)
        po_context = selected if selected and selected["po"] else None
        _po_opts = [""] + sorted({e["po"] for e in entries if e["po"]})
        _custs = load_data("crm_customers")
        _cust_opts = [""] + (sorted(_custs["short_name"].dropna().astype(str).unique().tolist()) if not _custs.empty and "short_name" in _custs.columns else [])
        with st.form("f_doc_add", clear_on_submit=True):
            a1, a2, a3 = grid_row(n=3)
            n_type = a1.selectbox("Loại chứng từ *", list(DOC_TYPES))
            n_no = a2.text_input("Số chứng từ / số hoá đơn", help="Hoá đơn: bỏ trống -> lấy số HĐ đã nhập ở Hóa đơn & Chứng từ › Thanh toán của PO")
            n_date = a3.date_input("Ngày chứng từ *", value=vn_now().date(), format="DD/MM/YYYY",
                                   help="Thư mục Drive dùng năm/tháng của ngày này, không dùng ngày tải tệp.")
            b1, b2, b3 = grid_row(n=3)
            fixed_entity = po_context["entity"] if po_context and po_context["entity"] in ENTITIES else ""
            n_ent = b1.selectbox("Pháp nhân *", [""] + ENTITIES, index=([""] + ENTITIES).index(fixed_entity), disabled=bool(fixed_entity))
            if po_context:
                n_cus = b2.text_input("Khách hàng *", value=po_context["customer"], disabled=bool(po_context["customer"]))
                n_po = b3.text_input("PO", value=po_context["po"], disabled=True)
            else:
                n_cus = b2.selectbox("Khách hàng *", _cust_opts, accept_new_options=True, help="Nếu bỏ trống, nhập số PO có đúng một khách.")
                n_po = b3.selectbox("PO", _po_opts, accept_new_options=True,
                                     help="Chứng từ chung: nhập các số PO cách nhau bằng dấu chấm phẩy. PO đầu tiên giữ bản gốc.")
            c1, c2 = grid_row(1, 2, n=3)
            n_amt = c1.number_input("Số tiền (VND)", min_value=0.0, step=1000.0, format="%.0f")
            n_note = c2.text_input("Ghi chú")
            n_files = st.file_uploader("File (PDF, ảnh, Word, Excel, XML hoá đơn điện tử…) *", accept_multiple_files=True, key="doc_up")
            if st.form_submit_button("💾 Lưu chứng từ", type="primary", disabled=not _docs_ok):
                possible = entries_by_po.get(po_key(n_po), ())
                owners = {r["customer"] for r in possible if r["customer"] and r["entity"] == n_ent}
                cus = safe_str(n_cus).strip() or (next(iter(owners)) if len(owners) == 1 else "")
                exact = by_key.get(dossier_key(n_po, cus, n_ent))
                invoices = exact["invoices"] if exact else set()
                no = n_no.strip() or (next(iter(invoices)) if n_type == "Hóa đơn GTGT" and len(invoices) == 1 else "")
                miss = [x for x, v in (("file", n_files), ("ngày chứng từ", n_date), ("pháp nhân", n_ent), ("khách hàng", cus)) if not v]
                if n_type == "Hóa đơn GTGT" and not no: miss.append("số hoá đơn")
                if miss: st.error("Thiếu: " + ", ".join(miss) + ". Chưa lưu gì.")
                elif len(positions := document_positions({"po_no": n_po})) > 1:
                    ok, err = doc_link_po(positions, n_files, n_type, cus, no, n_date, n_amt, n_ent,
                                          note=n_note.strip(), order_rows=orders)
                    if ok:
                        state["_doc_msg"] = f"Đã lưu bản gốc ở PO {positions[0]} và lối tắt cho các PO còn lại."
                        state["_dossier_selected"] = dossier_key(positions[0], cus, n_ent)
                        state["docs_view_mode"] = "documents"
                        rerun_local(st)
                    else:
                        st.error(err)
                elif not resolve_document_entity([n_po], cus, n_ent, orders, ENTITIES):
                    st.error("PO không khớp khách/pháp nhân đã chọn. Chưa lưu tệp.")
                else:
                    meta = {"doc_type": n_type, "doc_no": no, "doc_date": n_date.strftime("%d/%m/%Y"), "entity": n_ent, "customer": cus,
                            "po_no": safe_str(n_po).strip(), "amount": float(n_amt or 0), "note": n_note.strip()}
                    saved, dups, errs = doc_save(n_files, meta, _docs)
                    if dups: st.warning("Đã có sẵn, không lưu lại: " + "; ".join(f"**{n}** = {w}" for n, w in dups))
                    if errs: st.error(f"Không tải lên Drive được: {', '.join(errs)} – chưa lưu các file này, thử lại.")
                    if saved:
                        st.session_state["_doc_msg"] = f"Đã lưu {len(saved)} file vào {'/'.join(doc_folder(n_ent, cus, n_po, meta['doc_date']))}."
                        urls = sorted({u for r in saved if (u := folder_url(r))})
                        if not dups and not errs:
                            state["_dossier_saved_links"] = urls
                            state["_dossier_selected"] = dossier_key(n_po, cus, n_ent)
                            state["docs_view_mode"] = "documents"
                            rerun_local(st)
                        st.success(st.session_state.pop("_doc_msg"))
                        _render_links(st, urls)
        return

    if mode in list_views:
        pending_focus = state.pop("_dossier_pending_focus", None)
        if pending_focus:
            choices = [e for e in entries_by_po.get(po_key(pending_focus["po"]), ())
                       if (not pending_focus.get("customer") or dossier_key("", pending_focus["customer"], "")[1] == e["key"][1])
                       and (not pending_focus.get("entity") or dossier_key("", "", pending_focus["entity"])[2] == e["key"][2])]
            state.pop("_dossier_selected", None)
            if len(choices) == 1:
                state["_dossier_selected"] = choices[0]["key"]
            elif choices:
                st.info("PO này có nhiều hồ sơ. Chọn đúng khách và pháp nhân ở danh sách.")
        selected = by_key.get(state.get("_dossier_selected"))
        def open_dossier(k):
            state["_dossier_selected"] = k
            state.pop("_doc_dl", None)
            state.pop("_dossier_file", None)
        if selected is None:
            st.caption("Tìm chứng từ theo PO, số hóa đơn hoặc tên khách.")
            with toolbar():
                f_q = search_box("doc_q", "Số PO, số hóa đơn, khách…", width=320)
                f_e = st.selectbox("Pháp nhân", [""] + ENTITIES, key="doc_f_ent", format_func=lambda v: v or "Mọi pháp nhân", width=160)
                years = sorted(set().union(*(e["years"] for e in entries)), reverse=True) if entries else []
                f_y = st.selectbox("Năm", [""] + years, key="doc_f_year", format_func=lambda v: v or "Tất cả năm", width=150)
                only = st.toggle("Chỉ PO còn thiếu", key="dossier_missing")
            base_entries = entries
            if has_hub and mode == "documents":
                base_entries = [e for e in base_entries if e["po"]]
            rows = search_dossiers(base_entries, f_q, f_e, f_y)
            rows = [(e, stage(e)) for e in rows]
            if only:
                rows = [(e, label) for e, label in rows if label.startswith("Thiếu") or label == "Chưa có chứng từ"]
            st.caption(f"{len(rows)} hồ sơ")
            if not rows:
                st.info("Không có hồ sơ khớp bộ lọc.")
            else:
                max_page = (len(rows) - 1) // 15 + 1
                if state.get("dossier_page", 1) > max_page:
                    state["dossier_page"] = 1
                pagebar, _spacer = st.columns([1, 5], gap="small", vertical_alignment="center")
                page = pagebar.number_input("Trang", min_value=1, max_value=max_page, step=1, key="dossier_page") if max_page > 1 else 1
                shown = rows[(page-1)*15:page*15]
                ids = [e["key"] for e, _label in shown]
                import hashlib
                sig = hashlib.sha256(repr(ids).encode("utf-8")).hexdigest()[:20]
                rev = state.get("_dossier_grid_rev", 0)
                table_key = f"dossier_table_{sig}_{rev}"
                def choose_dossier():
                    selected_row = state.get(table_key, {}).get("selection", {})
                    chosen_rows, chosen_cells = selected_row.get("rows", []), selected_row.get("cells", [])
                    cell = chosen_cells[0] if chosen_cells else None
                    idx = (chosen_rows[0] if chosen_rows else cell[0] if isinstance(cell, (list, tuple))
                           else cell.get("row") if isinstance(cell, dict) else None)
                    if isinstance(idx, int) and 0 <= idx < len(ids):
                        open_dossier(ids[idx])
                        state["_dossier_grid_rev"] = rev + 1
                table = [{
                    "Số PO": e["po"] or "Không có PO",
                    "Khách hàng": e["customer"] or "Chưa rõ khách",
                    "Pháp nhân": e["entity"] or "Chưa rõ pháp nhân",
                    "Hóa đơn": ", ".join(sorted(e["invoices"])) or "—",
                    "Chứng từ": len(e["docs"]),
                    "Tình trạng": status,
                } for e, status in shown]
                st.dataframe(pd.DataFrame(table), key=table_key, hide_index=True, width="stretch",
                             height="content", row_height=32, on_select=choose_dossier,
                             selection_mode=["single-row", "single-cell"])
                with st.expander("Mở hồ sơ bằng nút (bàn phím / trợ năng)", expanded=False):
                    for e, _status in shown:
                        name, action = st.columns([4, 1], vertical_alignment="center")
                        name.text(" · ".join((e["po"] or "Không có PO", e["customer"] or "Chưa rõ khách",
                                              e["entity"] or "Chưa rõ pháp nhân")))
                        action.button("Mở hồ sơ", key="dossier_open_" + repr(e["key"]),
                                      on_click=open_dossier, args=(e["key"],), width="stretch")
            st.button("⋯ Thùng rác & sao lưu", key="dossier_admin", on_click=navigate, args=("admin",))
            return
        st.button("← Tất cả hồ sơ", key="dossier_all", on_click=navigate, args=(mode, True))
        st.subheader(selected["po"] or "Chứng từ chưa gắn PO")
        st.caption(f'{selected["customer"] or "Chưa rõ khách"} · {selected["entity"] or "Chưa rõ pháp nhân"} · {stage(selected)}')
        p = next(iter(selected["payments"]), {})
        if p and selected["po"] and selected["customer"] and selected["entity"] in ENTITIES and _docs_ok and not _drive_err:
            _, _, missing = po_doc_missing(p, selected["docs"])
            need = [kind for label, kind in (("biên bản giao hàng", "Biên bản giao hàng"), ("file hoá đơn", "Hóa đơn GTGT")) if label in missing]
            if need:
                with st.expander("Bổ sung chứng từ còn thiếu cho PO này", expanded=True):
                    with st.form("f_dossier_missing_add", clear_on_submit=True):
                        c1, c2, c3 = st.columns([1, 1, 2])
                        kind = c1.selectbox("Loại chứng từ cần bổ sung", need, key="dossier_missing_kind")
                        doc_day = c2.date_input("Ngày chứng từ *", value=vn_now().date(), format="DD/MM/YYYY",
                                                key="dossier_missing_date", help="Thư mục Drive dùng năm/tháng của ngày này.")
                        files = c3.file_uploader("Tệp chứng từ", accept_multiple_files=True, key="dossier_missing_files")
                        if st.form_submit_button("Lưu vào đúng hồ sơ PO này", type="primary"):
                            no = safe_str(p.get("invoice_no")).strip() if kind == "Hóa đơn GTGT" else ""
                            if not files or not doc_day or (kind == "Hóa đơn GTGT" and not no):
                                st.error("Chưa đủ tệp, ngày chứng từ hoặc số hóa đơn. Chưa lưu gì.")
                            else:
                                ok, error = doc_link_po([selected["po"]], files, kind, selected["customer"],
                                                        no, doc_date=doc_day, entity=selected["entity"])
                                if ok:
                                    state["_doc_msg"] = f'Đã lưu {kind} cho PO {selected["po"]}.'
                                    rerun_local(st)
                                else:
                                    st.error(error)
        _view = doc_filter(selected["docs"])
        if not _view:
            st.info("Chưa có tệp. Dùng Thêm chứng từ để bổ sung cho hồ sơ này.")
            return
        f_t = st.multiselect("Loại chứng từ", list(DOC_TYPES), key="dossier_type", placeholder="Mọi loại")
        if f_t:
            _view = doc_filter(_view, types=f_t)
        if not _view:
            st.info("Không có tệp khớp loại đã chọn.")
            return
        st.write("**Chứng từ của PO**" if selected["po"] else "**Chứng từ**")
        folder_members = {}
        drive_checked, drive_service = False, None
        for idx, r in enumerate(_view, 1):
            name, kind, date, link, download = st.columns([3, 2, 1, 1.4, 1.15], vertical_alignment="center")
            name.text(safe_str(r.get("file_name"))); name.caption(safe_str(r.get("doc_no")))
            kind.text(safe_str(r.get("doc_type"))); date.text(safe_str(r.get("doc_date")))
            link_url = folder_url(r)
            if link_url and selected["po"] and len(document_positions(r)) > 1 and drive_context:
                get_service, root, escape = drive_context
                args = (r["entity"], r["customer"], selected["po"], r["doc_date"])
                paths = [doc_folder(*args), doc_folder(*args, include_month=False)]
                if not drive_checked:
                    drive_checked = True
                    try:
                        drive_service = get_service()
                    except Exception:
                        pass
                target = verified_document_folder(drive_service, root, paths, r, escape, folder_members)
                if target:
                    link.link_button(f"Mở thư mục PO · {idx}", folder_url({**r, "folder_id":target}), width="stretch")
                else:
                    link.link_button(f"Mở nơi lưu bản gốc · {idx}", link_url, width="stretch")
            elif link_url:
                link.link_button(f"Mở thư mục · {idx}", link_url, width="stretch")
            if download.button("Tải tệp", key=f'dossier_file_{r["id"]}', width="stretch"):
                data, check = doc_get(r)
                state["_dossier_file"] = (r["id"], data, check)
            pending = state.get("_dossier_file")
            if pending and pending[0] == r["id"]:
                if pending[1] is None:
                    st.error("Không tải được tệp từ Drive.")
                else:
                    if pending[2] == "SAI MÃ": st.warning("Tệp không khớp mã SHA-256 lúc tải lên.")
                    st.download_button("Tải về " + safe_str(r.get("file_name")), pending[1], file_name=r["file_name"], key=f'dossier_download_{r["id"]}')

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
    if mode in list_views:
        with st.expander("Sửa thông tin, tải nhiều tệp hoặc chuyển vào thùng rác", expanded=False):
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
                    n_ch, bad, move_failed = 0, [], []
                    for r in _recs:
                        o = _old[r["id"]]
                        pay = {c: (to_float(r[c]) if c == "amount" else safe_str(r[c]).strip()) for c in _ec
                               if (to_float(r[c]) != to_float(o.get(c)) if c == "amount" else safe_str(r[c]).strip() != safe_str(o.get(c)))}
                        if not pay: continue
                        if "doc_date" in pay and not parse_date(pay["doc_date"]): bad.append(safe_str(o.get("file_name"))); continue
                        if any(c in pay for c in DOC_MOVE_COLS):
                            new_row = {**o, **pay}
                            if len(document_positions(o)) > 1 or len(document_positions(new_row)) > 1:
                                move_failed.append(safe_str(o.get("file_name"))); continue
                            import re
                            positions = re.split(r"[;,]", safe_str(new_row.get("po_no")))
                            if not resolve_document_entity(positions, new_row.get("customer"), new_row.get("entity"), orders, ENTITIES):
                                move_failed.append(safe_str(o.get("file_name"))); continue
                            nf = doc_move(new_row)
                            if not nf:
                                move_failed.append(safe_str(o.get("file_name"))); continue
                            pay["folder_id"] = nf
                        db_update(DOC_TABLE, pay, "id", r["id"]); n_ch += 1
                    if n_ch: audit("sửa chứng từ", DOC_TABLE, f"{n_ch} dòng")
                    if bad: st.error(f"Ngày không đúng dạng dd/mm/yyyy, chưa lưu: {', '.join(bad)}")
                    if move_failed: st.error(f"Không xác minh được đích hoặc chưa chuyển được tệp trên Drive; giữ nguyên danh mục: {', '.join(move_failed)}")
                    if not bad and not move_failed:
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
                        if not st.session_state.get("_doc_dl"): st.error("Không tải được file từ Drive.")
                    if pw_button(f"🗑 Cho {len(_pick)} chứng từ vào thùng rác", "btn_doc_trash"):
                        doc_trash(_pick); st.session_state["_doc_msg"] = f"Đã cho {len(_pick)} chứng từ vào 🗑 Thùng rác (khôi phục được)."
                        st.session_state["doc_ed_ver"] = _ver + 1; rerun_local(st)
                if st.session_state.get("_doc_dl"):
                    _b, _n = st.session_state["_doc_dl"]
                    st.download_button(f"💾 Tải về: {_n}", _b, file_name=_n, key="btn_doc_dl_get", type="primary")

    if mode == "admin":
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

    if mode == "admin":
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

def _render_links(st, urls):
    if not urls:
        return
    for i, url in enumerate(urls, 1):
        label = "Mở thư mục chứng từ" + (f" {i}" if len(urls) > 1 else "")
        st.link_button(label, url, type="primary")

