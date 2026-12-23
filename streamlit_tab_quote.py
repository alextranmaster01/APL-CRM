from erp_hint import hint as ihint  # 23/11: chữ giải thích → nút ⓘ
from crm_tab_fragment import crm_tab_fragment, rerun_local

from types import FunctionType


@crm_tab_fragment
def render(app_globals):
    # These statements originally ran at the Streamlit entry point.
    # Keep bindings shared with entry-point helpers during this run.
    return FunctionType(_render.__code__, app_globals)()


def _render():
    from crm_tab_fragment import crm_tab_fragment, rerun_local
    from erp_quote_history_entity import ENTITY_ALL, ENTITY_COLUMN, quote_history_entities
    from crm_quote_draft import DraftQueue, apply_grid_edits, browser, edit_digest, recovery_status
    from crm_nexga_category import infer_category as infer_nexga_category
    from crm_quote_history_drive import find_history_files, latest_export_batch
    from crm_quote_business_date import parse_quote_business_date, put_quote_business_date, quote_history_path, unique_quote_folder
    from hashlib import sha256
    from uuid import uuid4
    global CUSTOMER_COLS, FORMULA_HELP, PN_MATCH_TAG, QUOTE_MODES, ROUND_OPTS, _, _B, _F
    global _age, _all, _all_drafts, _apm, _auto, _buy, _bv
    global _c, _cfg_bar, _cfg_left, _cfg_rows, _cheapest, _cidx, _custs_h, _cut
    global _dd, _desc, _dfh, _dfh_txt, _disp, _ev, _fb, _fcust
    global _fi, _field, _fmonth, _formulas, _fq_no, _fresh, _fyear, _go_ncc
    global _go_po, _h, _have, _hc, _hc1, _hc2, _hc3, _hc4
    global _hfd, _hids, _hist, _history_actions, _history_displays, _history_selected, _i, _idx
    global _iid, _img_on, _k, _keys, _kho_hit, _kids, _last, _lbl
    global _lines, _link_args, _linked, _ln, _logs, _lr, _me, _me_d
    global _n, _n_img, _n_kho, _n_link, _nb_aliases, _nb_orders, _nb_purchases, _new
    global _new_p, _nl, _no_ncc, _now, _nw, _oc_all, _oc_idx, _ocs
    global _off, _open_draft, _open_history_selection, _opts_h, _ow, _owb, _pb, _pc1
    global _pc2, _pick, _pick_ed, _po_no_q, _pq, _px, _q_actions_bar
    global _q_auto, _q_copy, _q_del, _q_img, _q_more, _q_other_cust, _q_other_user, _q_panel
    global _q_rows, _q_save_stock, _q_shadow, _q_src_cap, _q_src_full, _q_stock_msg, _q_sup, _q_then_export
    global _q_title, _qa, _qa_d, _qa_lock, _qa_rows, _qa_st, _qb, _qc
    global _qd, _qh_one, _qh_unpick, _qp, _r, _r1, _r2, _r3
    global _rows_ow, _rows_sel, _same_cust, _same_q, _sel_lines, _selr, _slot_drafts
    global _slot_q, _sold, _stock_origin, _sts, _sub, _sum, _sup_opts, _t
    global _taken, _today, _unk, _vat_amt, _vo, _warehouse_quote, _wd, _years
    global _z, a, after, age, already_stored
    global ap, ap_f, ap_tot, apply_all_costs, b_no, b_yes, bad_ap, before
    global blank, bo, bp, bs, build_master_index, build_quote_workbook, bump_editor, buy
    global buy_options, buy_rmb, buy_tot, buy_unit, c, c0, c1, c2
    global c_exp, c_form1, c_form2, c_form3, c_id, c_rev, c_src1, c_src2
    global c_sv, c_w, candidate_params, cat_default, cf1, cf2, cfgp, check_row
    global cit_in, clean_config_for_ui, clean_number_for_db, clean_params, clean_row, code, code1, code2
    global codes, col, col_cfg, cols, cols_check, cols_log, cols_rmb_fmt, cols_vnd_fmt
    global compact, config_dict, config_json, config_light, config_loaded, cur, current_stock, cust
    global cust_db, cust_name, cust_opts, customer_changed, customer_code, d, data_bytes, db_recs
    global dc1, dc2, decided, default_val, delete_draft, denom, df_check, df_display
    global df_full, df_hist, df_hist_idx, df_items, df_load, df_nb, df_off, df_opt
    global df_pn, df_po, df_review, df_rfq, df_save, df_sim, dflt, display_cols
    global dk, dkey, draft_key, draft_payload, drafts, e, ed_nb, ed_off
    global ed_opt, ed_pn, ed_sim, edited_df, empty_rows, entity, exc, exists
    global extra, fh, fid, find_in_master, fname, forms, formula, found
    global fresh, fresh_purchases, full_cols, full_data, full_data_list, get_num, h, h_search
    global h_view, hand, hist_row, hist_rows, history_aliases, history_id_gen, history_orders, hlp
    global how, i, ids, idx, idx_m, image_on, index, is_service
    global it, item, item_map, items, j, k, k_px, k_row
    global key, keys, lab, labels, labels_d, labels_seen, lbl, lc1
    global lc2, learned, line_vat_default, lines, link_quote_df, linked, lk, ln
    global lnk, loaded_workspace, local_eval_formula, local_fmt_rmb, local_fmt_vnd, local_parse_money, logs, low
    global low_margin, lp, lt, m, make_quote_row, manual_source, mask, master_hits
    global match, match_working_quote, math, msg, multi, mv_key, n_fail, n_learn
    global n_link, n_miss, n_ok, n_old, n_used, name, nb, nego_on
    global new_ap, new_df, new_row, new_rows, new_source, new_unit, nk_name, nk_short
    global nk_term, nondeduct, normalize_match_str, note, note_buy_options, note_similar, now_str, o
    global od, offers, ok, old, old_o, old_source, old_w, opt_done
    global opt_map, opt_rows, opts, ordered_cols, out, p, params, params_vat_default
    global path_list, path_list_hist, payloads, pb, pdf, pe, pending_link, pick
    global picked, picks, pid, pm, pn_done, pn_map, pn_rows, pn_slot
    global pname, po_map, pos, pp, prepared, prev, prev_mode, previous_workspace
    global probe, profile, profile_key, pt, pv, px_idx, q, q_imgs
    global q_input_source, q_no, qdf_, qh_l, qh_r, qty, quote_first, quote_mode
    global quote_no, quote_type, r, r1, r2, r3, rate, rate_in
    global rec, recalculate_quote_logic, record, recs, remark_on, request_match, required_cols_order, res
    global restore_costs, results, rfq, rfq_append, rmb, round_price, round_step, row
    global row_height, rr, s, save_no, sd, search_kw, sel, sel_quote_hist
    global selected_ids, short, show_cols, sim_done, sim_line_key, sim_map, sim_offers, sku
    global specs, sub, suggest_quote_no, sum_cols, synced, t, t_price, t_profit
    global table_labels, tag, target_pct, tax, tax_est, title, to_float, today
    global total_price, total_qty, total_row, trans, u, u_tot, unit_f, unit_now
    global up_src, use, uuid, v, v2, v_cost, v_row, val
    global valid_cols, vals, vat_on, vat_out, vat_rate, view, visible, w
    global warning, warranty, wb, why, widths, workspace, ws, x
    global xlsx_buffer
    state = st.session_state
    QUOTE_MODES = ["🆕 HÀNG MỚI", "🔧 SỬA CHỮA & DỊCH VỤ"]
    manual = "✍️ Nhập tay"
    sources = (manual, "📥 Import Excel/CSV")
    draft_owner = CURRENT_USER.get("username", "")
    filters = ("qh_cust", "qh_year", "qh_month")
    cost_fields = ("end", "buy", "tax", "vat", "pay", "mgmt", "trans", "rate", "cit", "hqm", "vatr")
    _draft_inputs = ("f_ap", "f_unit", "target_pct", "q_round", "q_nondeduct",
                     *(f"input_{key}" for key in cost_fields))
    editor_widgets = (
        "q_input_source", "q_entity", "q_cust", "q_no", "q_issue_date", "q_warranty", "q_full_cols", "input_vat",
        "q_vat_on", "q_vat_rate", "q_nego_on", "q_remark_on", "q_image_on", "q_cit_on_sales",
        "q_target_on", "q_show_replacement", "q_hang_g_on", "rfq_append", "nk_short", "nk_name", "nk_term",
        *(f"q_cat_default_{mode}" for mode in QUOTE_MODES), *_draft_inputs,
    )
    _q_shadow = state.setdefault("_q_widget_keep", {})

    def quote_export_stem(customer, number):
        prefix = f"QUOTE_{safe_fname(customer)}-"
        base = safe_fname(quote_base(number))
        if not base.casefold().startswith(prefix.casefold()):
            base = prefix + base
        return f"{base}-R{quote_rev_num(number) or 1}"

    def go(view, editor_back=None):
        state.quote_view_mode = view
        if editor_back is not None:
            state.quote_editor_back = editor_back

    def quote_log_full_data(rows):
        """Dòng log không có config_data.full_data (IMP-KHO / Sheet cũ) -> bảng soạn thảo, ngược lại với lúc LƯU."""
        cols = {"Item code": "item_code", "Item name": "item_name", "Specs": "specs", "Q'ty": "qty", "Unit price(VND)": "unit_price",
                "Total price(VND)": "total_price_vnd", "Profit(VND)": "profit_vnd", "Buying price(RMB)": "buying_price_rmb",
                "Exchange rate": "exchange_rate", "Buying price(VND)": "buying_price_vnd", "AP price(VND)": "ap_price_vnd",
                "Supplier": "supplier_name", "Leadtime": "leadtime", "SKU": "sku", "Item code 2": "cust_item_code", CAT_COL: "category"}
        out = []
        for r in rows:
            if not (safe_str(r.get("item_code")) or safe_str(r.get("item_name"))): continue
            d = {"No": str(len(out) + 1)}
            for col, f in cols.items():
                v = r.get(f)
                d[col] = "" if v is None or (isinstance(v, float) and v != v) else v
            out.append(d)
        return out

    def record_mode(value):
        return QUOTE_MODES[1] if norm_key(value) in ("service", "suachua", norm_key(QUOTE_MODES[1])) else QUOTE_MODES[0]

    def history_metadata(rows):
        kind = ""
        categories = set()
        for row in rows:
            category = safe_str(row.get("category"))
            if category:
                categories.add(category)
            raw_config = row.get("config_data")
            try:
                config = json.loads(raw_config) if isinstance(raw_config, str) else raw_config
            except ValueError:
                config = None
            config = config if isinstance(config, dict) else {}
            kind = kind or safe_str(config.get("quote_type") or row.get("quote_type"))
            for item in config.get("full_data") or []:
                if isinstance(item, dict) and (category := safe_str(item.get(CAT_COL))):
                    categories.add(category)
        kind_label = {
            "new": "Hàng mới", "hangmoi": "Hàng mới",
            "service": "Sửa chữa & Dịch vụ", "suachuadichvu": "Sửa chữa & Dịch vụ",
            "suachua": "Sửa chữa & Dịch vụ",
        }.get(norm_key(kind), "Chưa rõ")
        return kind_label, ", ".join(sorted(categories, key=str.casefold)) or "Chưa phân loại"

    def reset_editor(mode):
        # Detach the previous editor from its saved drafts. The queue and database
        # retain their draft keys so a new quotation cannot overwrite them.
        reset_keys = (*editor_widgets, *(f"pct_{field}" for field in cost_fields),
                      "_pending_q_cust", "_pending_q_no", "_pending_q_entity", "_pending_q_warranty", "_pending_q_issue_date",
                      "_q_cfg_cust", "_q_costs_active", "_q_tax_seen", "_q_restore_costs", "_q_reset_source",
                      "_q_entry_context", "_draft_saved_hash", "_skip_draft_once", "_quote_browser_recovery",
                      "_quote_project", "_quote_kho_origin", "quote_code_labels", "loaded_quote_id",
                      "_q_confirm_save", "_q_overwrite_ask", "_q_newbuy_open", "_q_match_msg", "quote_msg", "_q_hang_g_log", "_q_remark_seen", "_q_remark_turned",
                      "_q_export_go", "_q_export_date", "_q_export_snapshot", "_q_drive_overwrite_warn")
        for key in reset_keys:
            state.pop(key, None)
            _q_shadow.pop(key, None)
        _q_shadow.pop("rfq_upload", None)
        for key in (f"_quote_cost_profile_{mode}", f"_manual_input_{mode}", f"_quote_store_{mode}"):
            state.pop(key, None)
        for source in sources:
            state.pop(f"_draft_key_{mode}_{source}", None)
            state.pop(f"_q_workspace_{mode}_{source}", None)
        for key in ("editor_ver", "rfq_upload_ver", f"q_man_ver_{mode}"):
            state[key] = state.get(key, 0) + 1
        state.update(quote_mode=mode, _active_quote_mode=mode, quote_df=pd.DataFrame(),
                     q_entity="", q_cust="", q_no="", q_input_source=manual,
                     show_review=False, _q_loaded_workspace=True)

    def start_new(mode):
        reset_editor(mode)
        clear_quote_history_selection()
        go("editor", "select_type")

    state.setdefault("quote_view_mode", "hub")
    if state.pop("_panel_q", None):   # Links from other tabs and the save workflow.
        go("history")
    inbound = state.get("_kho_to_quote") or state.get("_prj_to_quote")
    if inbound and state.get("_q_inbound_opened") != inbound:
        reset_editor(QUOTE_MODES[0])
        state["_pending_q_cust"] = inbound.get("customer", "")
        state["_q_inbound_opened"] = inbound
        go("editor", "hub")
    elif not inbound:
        state.pop("_q_inbound_opened", None)
    view_mode = state.quote_view_mode
    _q_panel = view_mode == "history"
    quote_mode = record_mode(state.get("quote_mode", QUOTE_MODES[0]))
    is_service = quote_mode == QUOTE_MODES[1]
    state.setdefault("quote_df", pd.DataFrame())

    # Preserve widgets while their view is hidden or another CRM tab is open.
    for _k in (*editor_widgets, *filters):
        if _k in state:
            _q_shadow[_k] = state[_k]
        elif _k in _q_shadow:
            state[_k] = _q_shadow[_k]
        if _k in state:
            state[_k] = state[_k]

    # --- A. CÁC HÀM HỖ TRỢ NỘI BỘ ---
    def local_parse_money(val):
        # Hiểu cả cách gõ VN: 500.000 / 1.234.567,5 / 12,5 / 500k / 1,5tr
        return parse_number(val, 0.0)

    def local_fmt_vnd(val):
        try:
            if pd.isna(val): return "0"
            return "{:,.0f}".format(round(float(val)))
        except: return str(val)

    def local_fmt_rmb(val):
        try:
            if pd.isna(val): return "0.00"
            return "{:,.2f}".format(float(val))
        except: return str(val)
    
    def to_float(val): return local_parse_money(val)

    # Seven editable cost inputs; GAP follows the existing AP/selling-price equation.
    _line_cost_inputs = {**LINE_PARAM_COLS, "tax": TAX_PCT_COL, "vat": "VAT %"}
    def _line_cost_value(row, k, cfg):
        col = _line_cost_inputs[k]
        return local_parse_money(row.get(col)) if safe_str(row.get(col)) else local_parse_money(cfg.get(k, 0))

    def _merge_line_costs(synced, edited, cfg):
        # The canonical editor preserves active incoming row order; costs are inputs,
        # never overrides of calculated VND columns.
        active = [r for r in edited.to_dict("records") if safe_str(r.get("No")) != "TOTAL" and quote_row_active(r)]
        if len(active) != len(synced): return synced
        changed = False
        for idx, row in zip(synced.index, active):
            for k, col in _line_cost_inputs.items():
                if col not in row or not safe_str(row[col]): continue
                value = local_parse_money(row[col])
                if value != _line_cost_value(synced.loc[idx], k, cfg):
                    synced.at[idx, col] = value
                    changed = True
        return quote_calculate(synced, cfg) if changed else synced

    def clean_number_for_db(val):
        try:
            f = float(val)
            if f.is_integer(): return int(f) 
            return f
        except: return val

    def normalize_match_str(val):
        return norm_key(val)   # bỏ dấu tiếng Việt -> 'Day quay' khớp 'Dây quay'

    def local_eval_formula(formula_str, val_buy, val_ap, val_rmb=0.0):
        if not formula_str: return 0.0
        s = str(formula_str).strip().upper()
        if s.startswith("="): s = s[1:]
        s = re.sub(r"\s+", " ", s)  # 'buying  price' / 'ap   price' vẫn nhận
        s = s.replace("RMB", f"({val_rmb})")     # giá mua RMB, vd: =RMB*3650*1.3
        s = s.replace("AP PRICE", f"({val_ap})").replace("BUYING PRICE", f"({val_buy})")
        s = s.replace("BUYING", f"({val_buy})").replace("AP", f"({val_ap})").replace("BUY", f"({val_buy})")
        # x/X/× = nhân, :/÷ = chia, dấu phẩy = thập phân, % = /100
        s = s.replace(",", ".").replace("%", "/100").replace("X", "*").replace("×", "*").replace(":", "/").replace("÷", "/")
        s = re.sub(r'[^0-9.+\-*/()]', '', s)
        try: 
            if not s: return 0.0
            return safe_math_eval(s)
        except: return 0.0

    # --- B. HÀM TÍNH TOÁN LOGIC TAB 3 ---
    def recalculate_quote_logic(df, params):
        return quote_calculate(df, params)

    def browser_scope(mode):
        return sha256(f"{draft_owner}\0{mode}".encode()).hexdigest()

    draft_scope = browser_scope(quote_mode)
    if "_quote_draft_queue" not in state:
        state["_quote_draft_queue"] = DraftQueue()
    draft_queue = state["_quote_draft_queue"]
    draft_writer = state.setdefault("_quote_draft_writer", uuid4().hex)
    recovery_key = "_quote_browser_recovery"

    def draft_browser(mode):
        scope = browser_scope(mode)
        return browser(scope=scope, remove=state.get(f"_quote_browser_remove_{scope}"),
                       key=f"quote_browser_restore_{scope}", default=None
                       ) if st.__version__ == "1.52.1" else {"unavailable": True}

    browser_result = draft_browser(quote_mode) if view_mode == "editor" else None
    draft_slot = quote_draft_slot(quote_mode)

    def draft_key():
        return st.session_state.setdefault(quote_draft_slot(quote_mode), uuid4().hex[:12])

    def remove_quote_draft(k, mode=quote_mode):
        draft_queue.forget(k)
        st.session_state.pop(f"_quote_draft_ack_{k}", None)
        supabase.table("crm_quote_drafts").delete().eq("draft_key", k).execute()
        _bump("crm_quote_drafts")
        st.session_state[f"_quote_browser_remove_{browser_scope(mode)}"] = k

    def delete_draft():
        k = st.session_state.pop(quote_draft_slot(quote_mode), None)
        if k:
            try:
                remove_quote_draft(k)
            except Exception:
                st.session_state["_quote_draft_delete_failed"] = True

    def _open_draft(d, recovery=None):
        try:
            data = json.loads(d.get("data") or "{}")
        except (ValueError, TypeError):
            st.error("Không đọc được nội dung bản nháp.")
            return
        mode = record_mode(d.get("quote_mode") or data.get("mode"))
        reset_editor(mode)
        key = d["draft_key"]
        pending = key in draft_queue.pending
        if not pending:
            draft_queue.forget(key)
            if "updated_at" in d:
                draft_queue.revisions[key] = d["updated_at"]
        state[recovery_key] = recovery
        state.quote_df = pd.DataFrame(data.get("rows", []))
        quote_restore_costs(data)
        state["_pending_q_no"] = data.get("quote_no", "")
        state["_pending_q_issue_date"] = parse_quote_business_date(data.get("quote_date")) or vn_now().date()
        for field in ("entity", "warranty"):
            if field in data:
                state[f"_pending_q_{field}"] = data[field]
        state["_pending_q_cust"] = data.get("customer", "")
        state["_q_cfg_cust"] = data.get("customer", "")
        for field, value in (data.get("inputs") or {}).items():
            if field in _draft_inputs:
                state[field] = value
        state[quote_draft_slot(mode)] = key
        state["_skip_draft_once"] = recovery is None and not pending
        go("editor", "drafts")
        st.rerun()

    def saved_drafts():
        records = {}
        for row in fetch_all_rows("crm_quote_drafts"):
            try:
                data = json.loads(row.get("data") or "{}")
            except (ValueError, TypeError):
                continue
            if isinstance(data, dict) and data.get("owner") == draft_owner:
                records[row["draft_key"]] = row
        for key, (_, encoded) in draft_queue.pending.items():
            data = json.loads(encoded)
            if data.get("owner") == draft_owner:
                records[key] = {**records.get(key, {}), "draft_key": key, "data": encoded,
                                "customer": data["customer"], "quote_no": data["quote_no"],
                                "quote_mode": data["mode"]}
        return sorted(records.values(), key=lambda d: safe_str(d.get("updated_at")), reverse=True)

    _gs_draft = state.pop("_q_open_draft", None)      # 28/11: bấm "Mở nháp báo giá" ở popup 🔎
    if _gs_draft:
        _gs_row = next((r for r in saved_drafts() if safe_str(r.get("draft_key")) == _gs_draft), None)
        if _gs_row: _open_draft(_gs_row)
        else: st.toast("Không mở được nháp: đã lưu, đã xoá hoặc của người khác.", icon="⚠️")

    def sync_quote_drafts():
        timer_key = "quote_draft_sync_timer"
        acks = []
        due = min((next_write for next_write, _ in draft_queue.pending.values()), default=float("inf"))
        if due <= time.monotonic() and st.session_state.get(timer_key) == str(due):
            if time.monotonic() - st.session_state.get("_auth_checked_at", 0) >= 60:
                st.rerun()
            pending = set(draft_queue.pending)
            draft_queue.flush(supabase, _bump)
            for saved_key in pending.difference(draft_queue.pending):
                ack = st.session_state.pop(f"_quote_draft_ack_{saved_key}", None)
                if ack:
                    acks.append(ack)
            due = min((next_write for next_write, _ in draft_queue.pending.values()), default=float("inf"))
        timer = None
        if due != float("inf"):
            timer = {"token": str(due), "delay": max(30, int((due - time.monotonic()) * 1000) + 30)}
        browser(timer=timer, acks=acks, scope=draft_scope, key=timer_key)
        if view_mode != "editor":
            return
        key = st.session_state.get(draft_slot)
        box = st.container(key="q_sync_status")   # FOCUS 2: chữ nhỏ căn phải dưới bảng (lỗi đồng bộ vẫn nổi bật)
        if key in draft_queue.errors:
            box.caption(draft_queue.errors[key])
        elif key in draft_queue.pending:
            box.caption("Đang chờ đồng bộ bản nháp…")
        elif key in draft_queue.saved:
            box.caption("💾 Đã đồng bộ bản nháp")

    if view_mode != "editor" and draft_queue.pending:
        st.fragment(sync_quote_drafts)()

    if view_mode == "hub":
        history = load_data("crm_quotations_log", order_by="date", ascending=False)
        if "history_id" in history:
            history = history[~history["history_id"].astype(str).str.startswith("IMP-")]
        history = history.reindex(columns=["date", "customer", "quote_no"], fill_value="")
        history = history[history["quote_no"].map(safe_str).ne("")].drop_duplicates()

        def open_recent_quote(display):
            hub_go("quote", None)
            clear_quote_history_selection()
            state["qh_sel"] = display
            go("history")

        recent = [
            dict(label=safe_str(row.quote_no), sub=safe_str(row.customer), value=safe_str(row.date),
                 on_click=open_recent_quote, args=(f"{row.date} | {row.customer} | Quote: {row.quote_no}",))
            for row in history.head(5).itertuples(index=False)
        ]
        target = entry_hub(
            "quote", "BÁO GIÁ", "Quản lý báo giá",
            new=dict(label="Tạo mới báo giá", on_click=go, args=("select_type",)),
            tiles=[
                dict(id="drafts", icon="📝", label="Nháp đang lưu",
                     hint="Tiếp tục báo giá đang soạn", count=len(saved_drafts())),
                dict(id="history", icon="📁", label="Lịch sử báo giá",
                     hint="Tra cứu và mở lại báo giá đã lưu", count=len(history)),
            ],
            recent=recent, recent_empty="Chưa có báo giá đã lưu.",
            recent_card=True,
        )
        if target:
            hub_go("quote", None)
            go(target)
            st.rerun()
        return

    if view_mode == "select_type":
        st.html("""
        <style>
        html body .stApp.stApp .st-key-quote_type_picker {
            width: min(100%, 720px); max-width: 720px; margin-inline: auto;
            gap: 12px; padding-block-start: 8px;
        }
        html body .stApp.stApp .st-key-quote_type_head {
            min-height: 48px; align-items: center; gap: 12px;
            padding: 6px 8px; border-radius: 12px; background: #192234;
            border: 1px solid rgba(130,170,255,.17); flex-wrap: wrap;
        }
        html body .stApp.stApp .st-key-quote_type_head .quote-type-title {
            margin: 0; color: #EAF2FB; font-size: 16px; line-height: 1.35; font-weight: 650;
        }
        html body .stApp.stApp .st-key-quote_type_picker
        :is(.st-key-quote_new_type, .st-key-quote_service_type) button {
            box-sizing: border-box; min-height: 64px !important; height: 64px !important;
            max-height: none !important; border-radius: 12px !important; padding: 8px 12px !important;
            width: 100% !important; background: #192234 !important;
            border: 1px solid rgba(130,170,255,.25) !important;
            color: #EAF2FB !important; font-weight: 650;
        }
        html body .stApp.stApp .st-key-quote_type_picker
        :is(.st-key-quote_new_type, .st-key-quote_service_type) button p {
            white-space: normal !important; line-height: 1.3;
        }
        html body .stApp.stApp .st-key-quote_type_picker
        :is(.st-key-quote_new_type, .st-key-quote_service_type) button:is(:hover,:focus-visible) {
            border-color: #2F9BFF !important; background: #203D56 !important;
        }
        html body .stApp.stApp .st-key-quote_type_picker button:focus-visible {
            outline: 2px solid #2F9BFF; outline-offset: -2px;
        }
        @media (max-width: 700px) {
            html body .stApp.stApp .st-key-quote_type_choices [data-testid="stHorizontalBlock"] {
                flex-direction: column; align-items: stretch;
            }
            html body .stApp.stApp .st-key-quote_type_choices [data-testid="stColumn"] {
                width: 100% !important; min-width: 0; flex: auto !important;
            }
        }
        </style>
        """)
        with st.container(key="quote_type_picker"):
            with st.container(key="quote_type_head", horizontal=True, vertical_alignment="center", gap="small"):
                st.button("← Quay lại", key="quote_type_back", on_click=go, args=("hub",))
                st.html('<h2 class="quote-type-title">Chọn loại báo giá muốn tạo</h2>')
            with st.container(key="quote_type_choices", gap="small"):
                left, right = st.columns(2)
                left.button("🆕 Báo giá hàng mới", key="quote_new_type", on_click=start_new,
                            args=(QUOTE_MODES[0],), width="stretch")
                right.button("🔧 Báo giá sửa chữa & dịch vụ", key="quote_service_type", on_click=start_new,
                             args=(QUOTE_MODES[1],), width="stretch")
        return

    if view_mode == "drafts":
        st.button("← Quay lại", key="quote_drafts_back", on_click=go, args=("hub",))
        st.subheader("Nháp đang lưu")
        drafts = saved_drafts()
        if drafts:
            records = {d["draft_key"]: d for d in drafts}

            def label_draft(key):
                row = records[key]
                data = json.loads(row["data"])
                return " · ".join((record_mode(row.get("quote_mode") or data.get("mode")),
                                   safe_str(row.get("customer")) or "Chưa chọn khách",
                                   safe_str(row.get("quote_no")) or "Chưa có số BG",
                                   f"{len(data.get('rows', []))} dòng",
                                   safe_str(row.get("updated_at")) or "Đang đồng bộ"))

            selected = st.selectbox("Chọn bản nháp", records, format_func=label_draft, key="draft_pick")
            dc1, dc2 = st.columns(2)
            if dc1.button("📂 Mở bản nháp", key="btn_open_draft"):
                _open_draft(records[selected])
            if pw_button("🗑️ Xóa bản nháp này", "btn_del_draft", dc2):
                remove_quote_draft(selected, record_mode(records[selected].get("quote_mode")))
                rerun_local(st)
        else:
            st.caption("Chưa có bản nháp.")
        for mode in QUOTE_MODES:
            result = draft_browser(mode) or {}
            for entry in result.get("entries", []):
                if not (isinstance(entry, dict) and isinstance(entry.get("payload"), dict)
                        and entry["payload"].get("owner") == draft_owner
                        and entry["payload"].get("mode") == mode
                        and all(isinstance(entry.get(k), str) for k in ("draft", "writer", "widget"))
                        and all(isinstance(entry.get(k), dict) for k in ("grid", "delta"))):
                    continue
                stored = next((d for d in drafts if d["draft_key"] == entry["draft"]), None)
                status = recovery_status(entry, stored)
                if status == "saved":
                    continue
                label = "Mở bản trên trình duyệt thành nháp mới" if status == "conflict" else "Khôi phục nháp trên trình duyệt"
                if st.button(f"{label} · {mode}", key=f"quote_recover_{browser_scope(mode)}_{entry['draft']}"):
                    key = uuid4().hex[:12] if status == "conflict" else entry["draft"]
                    _open_draft({**(stored if status == "restore" and stored else {}), "draft_key": key,
                                 "data": json.dumps(entry["payload"])}, recovery=entry)
        return

    _q_edit_cm = None
    def customer_item_rows(qdf):
        fields = ["Item name", "Item code", "Specs"]
        data = qdf.reindex(columns=fields)
        clean = [quote_item_fields(*values) for values in data.itertuples(index=False, name=None)]
        return qdf.assign(**dict(pd.DataFrame(clean, index=qdf.index, columns=fields)))

    def render_customer_review(warranty, entity, customer_cols, vat_out, review_day=None):
        from crm_grid_scroll import with_scrollbar_room
        st.markdown(f"**📋 BẢNG REVIEW (Bản khách hàng nhìn thấy)** · 🛡 Bảo hành: **{warranty}**"   # 1 dòng: không còn caption đè tiêu đề
                    + (f" · Pháp nhân: **{entity}**" if entity else " · Chưa chọn pháp nhân (xuất form mặc định)"))
        if review_day:
            st.caption(f"Ngày báo giá: {review_day:%d/%m/%Y}")
        valid_cols = [c for c in customer_cols if c in st.session_state.quote_df.columns]
        if "Item code 2" in valid_cols and not st.session_state.quote_df["Item code 2"].apply(safe_str).any():
            valid_cols.remove("Item code 2")       # user 25/10: không có mã thứ 2 -> bỏ cột
        if VAT_NAME_COL not in valid_cols:
            valid_cols.insert(valid_cols.index("Item name") + 1 if "Item name" in valid_cols else len(valid_cols), VAT_NAME_COL)
        df_review = customer_item_rows(st.session_state.quote_df).reindex(columns=valid_cols).copy()
        df_review[VAT_NAME_COL] = df_review[VAT_NAME_COL].map(safe_str)
        total_qty = df_review["Q'ty"].apply(local_parse_money).sum() if "Q'ty" in df_review.columns else 0
        total_price = df_review["Total price(VND)"].apply(local_parse_money).sum() if "Total price(VND)" in df_review.columns else 0
        for c in ["Unit price(VND)", NEGO_COL, "Total price(VND)"]:
            if c in df_review.columns: df_review[c] = df_review[c].apply(local_fmt_vnd)
        if "Q'ty" in df_review.columns: df_review["Q'ty"] = df_review["Q'ty"].apply(fmt_num)
        df_review = pd.concat([df_review, pd.DataFrame([{"No": "TOTAL", "Q'ty": fmt_num(total_qty), "Total price(VND)": local_fmt_vnd(total_price)}])], ignore_index=True)
        df_review = df_review.astype(object).where(df_review.notna(), "")   # dòng TOTAL: ô trống thay vì "None"
        df_review["No"] = df_review["No"].astype(str)
        if IMAGE_COL in df_review: df_review[IMAGE_COL] = df_review[IMAGE_COL].map(lambda v: drive_img_url(v, 200) or None)
        with_scrollbar_room(_st_base(st.dataframe))(df_review, width="stretch", hide_index=True, row_height=32 if IMAGE_COL not in df_review else 68,   # FOCUS 2: bảng xem trước gọn, không tự giãn dòng
                     height=min(36 + 32 * len(df_review) + 3 if IMAGE_COL not in df_review else 68 * len(df_review) + 40, 720), column_config={IMAGE_COL: st.column_config.ImageColumn("Image", width="small"),
                                                                                "No": st.column_config.TextColumn("No", width=70),
                                                                                 VAT_NAME_COL: st.column_config.TextColumn(VAT_NAME_COL, width="medium")})   # "TOTAL" không gãy dòng
        if vat_out:
            _vat_amt = round(total_price * vat_out / 100)
            st.markdown(f'<div class="total-view">Cộng tiền hàng: {local_fmt_vnd(total_price)} · VAT {vat_out:g}%: {local_fmt_vnd(_vat_amt)} · '
                        f'💰 TỔNG GỒM VAT: {local_fmt_vnd(total_price + _vat_amt)} VND</div>', unsafe_allow_html=True)
        else: st.markdown(f'<div class="total-view">💰 TỔNG CỘNG: {local_fmt_vnd(total_price)} VND (chưa gồm VAT)</div>', unsafe_allow_html=True)

    if (view_mode == "editor" and state.get("show_review") and state.get("_q_review_snapshot")
            and not state.quote_df.empty):
        def close_quote_review():
            state.show_review = False
            state.pop("_q_review_snapshot", None)

        st.button("← Quay lại sửa (Esc)", key="q_close_review", on_click=close_quote_review)
        st.html('<span class="q-review-on" hidden></span>')
        from streamlit.components.v1 import html as _review_html
        _review_html(r"""<script>
(() => {
  const w = window.parent, d = w.document, k = "__aplExclusiveQuoteReview";
  if (w[k]) w.removeEventListener("keydown", w[k], true);
  w[k] = e => {
    if (e.key !== "Escape" || e.repeat || !d.querySelector(".q-review-on")) return;
    const b = d.querySelector(".st-key-q_close_review button");
    if (!b || b.disabled) return;
    e.preventDefault(); e.stopImmediatePropagation(); b.click();
  };
  w.addEventListener("keydown", w[k], true);
})();
</script>""", height=0)
        render_customer_review(*state["_q_review_snapshot"])
        if draft_queue.pending:
            st.fragment(sync_quote_drafts)()
        return

    if view_mode == "editor":
        # FOCUS (04/12, anh Alex duyệt): 1 thanh trên duy nhất. Trái: ← · tên báo giá · chip thông tin · ⚙.
        # Giữa: chế độ xem + nguồn + Matching. Phải: ⋯ (việc ít dùng) · Review · Lưu · Xuất. Chỉ đổi CHỖ đặt nút, thứ tự chạy giữ nguyên.
        with st.container(key="q_focus_top", horizontal=True, vertical_alignment="center", gap="small"):
            qh_l = st.container(key="q_focus_l", horizontal=True, vertical_alignment="center", gap="small", width="content")
            _q_focus_mid = st.container(key="q_focus_mid", horizontal=True, vertical_alignment="center", gap="small", width="content")
            qh_r = st.container(key="q_focus_r", horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small")
        with qh_l:
            st.button("←", key="quote_editor_back_button", on_click=go,
                      args=(state.get("quote_editor_back", "hub"),), help="Quay lại")
            _q_top_title = st.container(key="q_focus_title", width="content")
            _q_top_info = st.container(key="q_focus_info", horizontal=True, vertical_alignment="center", gap="small", width="content")
        with _q_focus_mid:
            _q_top_src = st.container(key="q_focus_src", width="content")
            _q_top_match = st.container(key="q_focus_match", width="content")
            _q_top_warn = st.container(key="q_focus_warn", width="content")
        with qh_r:
            _q_pop = st.popover("⋯", help="Lịch sử · Nháp · Số tự động · KH mới · Thao tác dòng · Xoá bảng")
            _q_menu = _q_pop.container(key="q_more_menu", gap="small")   # 05/12: khung có tên để CSS làm menu dạng danh sách gọn
            _q_more, _q_more_rows, _q_more_end = _q_menu.container(key="q_more_a"), _q_menu.container(key="q_more_rows"), _q_menu.container(key="q_more_end")
            _q_top_actions = st.container(key="q_focus_actions", horizontal=True, vertical_alignment="center", gap="small", width="content")
        st.markdown("""<style>
/* FOCUS (04/12): trang Soạn thảo báo giá. Giữ màu theme (#0A1626 / #2F9BFF / Inter); chỉ bố cục. */
.st-key-q_focus_top { position: sticky; top: 0; z-index: 50; flex-wrap: nowrap !important; row-gap: 8px !important;
  padding: 8px 10px !important; margin: 0 0 4px !important; border-radius: 14px; background: var(--crm-glass-solid);
  border: 1px solid var(--crm-edge, rgba(130,170,255,.17)); box-shadow: 0 8px 24px rgba(0,0,0,.25); }
.st-key-q_focus_top button, .st-key-q_focus_top [data-testid="stPopover"] button { min-height: 34px !important; height: 34px !important;
  border-radius: 9px !important; padding: 0 12px !important; white-space: nowrap !important; transform: none !important; }
.st-key-q_focus_top .stButton p, .st-key-q_focus_top [data-testid="stPopover"] p { white-space: nowrap !important; font-size: 13px !important; }
.st-key-q_focus_l, .st-key-q_focus_mid { flex: 0 1 auto !important; flex-wrap: nowrap !important; min-width: 0 !important; }
/* 05/12 anh Alex: màn hẹp thì ⋯ · Review · Lưu · Xuất bị xếp dọc (thanh trên cao ~200px, Lưu tụt xuống). Nay nhóm phải KHÔNG co,
   nhóm giữa co lại và dòng cảnh báo tự cắt "…" (di chuột vào ⓘ vẫn xem đủ). */
.st-key-q_focus_r { flex: 0 0 auto !important; margin-left: auto !important; flex-wrap: nowrap !important; width: auto !important; }
.st-key-q_focus_actions { flex-wrap: nowrap !important; }
/* khối con nằm trong lớp bọc của Streamlit -> lớp bọc mới là phần tử flex: đặt co/giãn cho lớp bọc */
.st-key-q_focus_top > div:has(> .st-key-q_focus_r) { flex: 0 0 auto !important; width: auto !important; min-width: max-content !important; margin-left: auto !important; }
.st-key-q_focus_top > div:has(> .st-key-q_focus_mid) { flex: 0 3 auto !important; min-width: 0 !important; overflow: hidden; }
.st-key-q_focus_top > div:has(> .st-key-q_focus_l) { flex: 0 0 auto !important; min-width: max-content !important; }
.st-key-q_focus_rows_menu { flex-direction: column !important; align-items: stretch !important; gap: 2px !important; }
.st-key-q_focus_rows_menu > * { width: 100% !important; }
.st-key-q_more_menu [data-testid="stPopover"] button > div { justify-content: space-between !important; width: 100%; }
.st-key-q_more_menu [data-testid="stPopover"] button [data-testid="stMarkdownContainer"] { flex: 1 1 auto !important; width: auto !important; text-align: left !important; }
.st-key-q_more_menu [data-testid="stPopover"] button [data-testid="stMarkdownContainer"] p { text-align: left !important; }
.st-key-q_more_menu [data-testid="stPopover"] button > div > div:first-child { justify-content: flex-start !important; flex: 1 1 auto !important; }
.st-key-q_more_menu [data-testid="stExpander"], .st-key-q_more_menu [data-testid="stExpander"] > * { border: 0 !important; box-shadow: none !important; background: transparent !important; }
.st-key-q_focus_mid > div:has(> .st-key-q_focus_warn) { flex: 0 1 auto !important; min-width: 0 !important; overflow: hidden; }
.st-key-q_focus_r > div:has(> .st-key-q_focus_actions) { flex: 0 0 auto !important; }
.st-key-q_focus_mid { flex: 0 1 auto !important; }
.st-key-q_focus_warn { flex: 0 1 auto !important; min-width: 0 !important; overflow: hidden; }
.st-key-q_focus_warn [data-testid="stCaptionContainer"] p { overflow: hidden; text-overflow: ellipsis; }
.st-key-q_focus_title { min-width: 0 !important; flex: 0 1 auto !important; }
.q-focus-title { max-width: 230px !important; min-width: 0; }
.q-focus-title b { font-size: 15px !important; }
/* ⋯: menu dạng danh sách – mọi mục cùng cao 32px, canh trái, rộng bằng nhau; mục xoá màu đỏ ở cuối */
[data-testid="stPopoverBody"]:has(.st-key-q_more_menu) { width: 250px !important; min-width: 250px !important; padding: 6px !important; }
.st-key-q_more_menu, .st-key-q_more_menu [data-testid="stVerticalBlock"] { gap: 2px !important; }
.st-key-q_more_menu .stElementContainer, .st-key-q_more_menu .stButton, .st-key-q_more_menu [data-testid="stPopover"],
.st-key-q_more_menu [data-testid="stExpander"] { width: 100% !important; }
.st-key-q_more_menu button:not([data-testid="stExpanderDetails"] button) { width: 100% !important; min-height: 32px !important; height: 32px !important; padding: 0 10px !important;
  justify-content: flex-start !important; background: transparent !important; border: 0 !important; box-shadow: none !important; border-radius: 7px !important; }
.st-key-q_more_menu button:not([data-testid="stExpanderDetails"] button) > div, .st-key-q_more_menu button:not([data-testid="stExpanderDetails"] button) [data-testid="stMarkdownContainer"] { justify-content: flex-start !important; text-align: left !important; width: 100%; }
.st-key-q_more_menu button:not([data-testid="stExpanderDetails"] button) p { font-size: 13px !important; font-weight: 500 !important; text-align: left !important; }
.st-key-q_more_menu button:not([data-testid="stExpanderDetails"] button):hover { background: rgba(47,155,255,.13) !important; }
.st-key-q_more_menu [data-testid="stExpander"] details { border: 0 !important; background: transparent !important; }
.st-key-q_more_menu [data-testid="stExpander"] summary { min-height: 32px; padding: 0 10px !important; border-radius: 7px; }
.st-key-q_more_menu [data-testid="stExpander"] summary:hover { background: rgba(47,155,255,.13); }
.st-key-q_more_menu [data-testid="stExpander"] summary p { font-size: 13px !important; font-weight: 500 !important; }
.st-key-q_more_rows [data-testid="stCaptionContainer"] p { font-size: 10.5px !important; letter-spacing: .08em; color: #8FA6C1 !important; margin: 6px 10px 2px !important; }
.st-key-q_more_rows { border-top: 1px solid rgba(130,170,255,.14); padding-top: 4px; margin-top: 4px; }
.st-key-q_more_end { border-top: 1px solid rgba(130,170,255,.14); padding-top: 4px; margin-top: 2px; }
.st-key-q_more_end button p { color: #FF8A8A !important; }
.st-key-q_focus_mid { padding-left: 10px; border-left: 1px solid rgba(130,170,255,.17); }
.q-focus-title { display: flex; flex-direction: column; line-height: 1.15; max-width: 300px; }
.q-focus-title span { font: 600 10.5px/1.2 'IBM Plex Mono', Consolas, monospace; letter-spacing: .06em; color: #8FA6C1; }
.q-focus-title b { font-size: 16px; font-weight: 700; color: #EAF2FB; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.q-chips { display: flex; gap: 6px; flex-wrap: nowrap; }
.q-chip { display: inline-flex; gap: 5px; align-items: baseline; padding: 4px 9px; border-radius: 999px; font-size: 12px; white-space: nowrap;
  color: #EAF2FB; background: rgba(47,155,255,.07); border: 1px solid rgba(130,170,255,.16); max-width: 190px; overflow: hidden; text-overflow: ellipsis; }
.q-chip i { font-style: normal; color: #8FA6C1; }
.q-chip-w { border-color: rgba(255,181,71,.45); color: #FFB547; }

/* Phone only: keep action groups reachable without horizontal page scrolling. */
@media (max-width:600px) {
  .st-key-q_focus_top { position:static !important; flex-wrap:wrap !important; width:100% !important; min-width:0 !important; }
  .st-key-q_focus_top > div:has(> :is(.st-key-q_focus_l,.st-key-q_focus_mid,.st-key-q_focus_r)) {
    flex:1 1 100% !important; width:100% !important; min-width:0 !important; max-width:100% !important; margin-left:0 !important;
  }
  .st-key-q_focus_top :is(.st-key-q_focus_l,.st-key-q_focus_mid,.st-key-q_focus_r,.st-key-q_focus_info,
      .st-key-q_focus_actions,.st-key-q_focus_src,.q-chips) {
    flex-wrap:wrap !important; width:auto !important; min-width:0 !important; max-width:100% !important;
  }
  .st-key-q_focus_l > div:has(> .st-key-q_focus_info),
  .st-key-q_focus_info > div:has(> .st-key-q_focus_chips) {
    flex:1 1 100% !important; width:100% !important; min-width:0 !important; max-width:100% !important;
  }
  .st-key-q_focus_top :is(.st-key-q_focus_mid,.st-key-q_focus_r) > div { min-width:0 !important; max-width:100% !important; }
  .st-key-q_focus_mid { padding-left:0; border-left:none; }
  .st-key-q_focus_src [data-testid="stRadio"] [role="radiogroup"] { flex-wrap:wrap !important; }
  .st-key-q_focus_top :is(.stButton,[data-testid="stPopover"]) button { max-width:100% !important; }
}

.st-key-q_editor_settings_toggle button { background: transparent !important; }
.st-key-q_focus_top [data-testid="stSegmentedControl"] button, .st-key-q_focus_top [data-testid="stButtonGroup"] button { padding: 0 11px !important; }
.st-key-q_focus_src [data-testid="stRadio"] [role="radiogroup"] { gap: 2px !important; padding: 2px; border-radius: 9px; border: 1px solid rgba(130,170,255,.17); flex-wrap: nowrap !important; }
.st-key-q_focus_src [data-testid="stRadio"] label { padding: 4px 10px; border-radius: 7px; margin: 0 !important; }
.st-key-q_focus_src [data-testid="stRadio"] label:has(input:checked) { background: rgba(47,155,255,.18); }
.st-key-q_focus_src [data-testid="stRadio"] label > div:first-child { display: none !important; }
.st-key-q_focus_src [data-testid="stRadio"] p { font-size: 13px !important; white-space: nowrap; }
.st-key-q_focus_warn [data-testid="stCaptionContainer"] p { color: #FFB547 !important; white-space: nowrap; margin: 0; }
.st-key-q_focus_match:empty, .st-key-q_focus_warn:empty { display: none; }
.st-key-q_focus_srccap { display: none !important; }
.st-key-q_focus_actions .st-key-q_btn_save { order: 1; } .st-key-q_focus_actions .st-key-q_btn_export { order: 2; }
[data-testid="stMainBlockContainer"]:has(.st-key-q_focus_top) [data-testid="stAlert"] > div { padding: 6px 12px !important; min-height: 0 !important; }
.st-key-q_cost_legacy { display: none !important; }
.st-key-q_sync_status { margin-top: -6px !important; } .st-key-q_sync_status p { font-size: 11.5px !important; text-align: right; opacity: .65; margin: 0; }
/* Review = 1 màn hình: ẩn vùng soạn + nút soạn; chỉ còn ← · tên · Quay lại sửa (Esc) · Lưu · Xuất */
/* tick dòng -> thanh thao tác NỔI giữa đáy màn hình (Xoá · Nhân bản · Vị trí · NCC · Ảnh) */
.st-key-selbar_sel_q { position: fixed !important; left: 50%; bottom: 76px; transform: translateX(-50%); z-index: 999; width: max-content !important; max-width: calc(100vw - 40px);
  flex-wrap: nowrap !important; background: #152740 !important; border: 1px solid rgba(47,155,255,.45) !important; border-radius: 14px !important;
  box-shadow: 0 14px 44px rgba(0,0,0,.55); padding: 8px 12px !important; }
.st-key-selidle_sel_q { display: none !important; }
/* 05/12: nút 📎 Upload RFQ nằm cùng hàng với Nhập tay | Import Excel */
.st-key-q_focus_src { flex-direction: row !important; flex-wrap: nowrap !important; align-items: center !important; gap: 6px !important; }
.st-key-q_focus_src > div { width: auto !important; }
/* 05/12 anh Alex: khoảng trống dưới thanh trên quá rộng – các khối ẩn (style / iframe 0px / ô trống / Cấu hình đang đóng) cao 0 nhưng vẫn ăn 6px khoảng cách mỗi khối */
.st-key-q_edit_area > :is(.stElementContainer:has(> .stMarkdown style), .stElementContainer:has(> [data-testid="stEmpty"]),
  .stElementContainer:has(iframe[height="0"]), :has(> .st-key-q_focus_srccap), :has(> .st-key-q_editor_full_settings)) { margin-bottom: -6px !important; }
.st-key-q_undo_bar { position: fixed !important; left: 50%; bottom: 76px; transform: translateX(-50%); z-index: 999; width: max-content !important;
  flex-wrap: nowrap !important; background: #152740 !important; border: 1px solid rgba(47,155,255,.45) !important; border-radius: 14px !important;
  box-shadow: 0 14px 44px rgba(0,0,0,.55); padding: 8px 12px !important; }
/* ⚙ Cấu hình: khung nổi đè lên bảng ngay dưới thanh trên (không đẩy bảng xuống); Esc / bấm ra ngoài để đóng như cũ */
html.apl-q-open body .stApp .st-key-q_edit_area .st-key-q_editor_full_settings {
  position: absolute !important; inset-inline: 0; margin-inline: auto;
  width: calc(100% - 24px) !important; max-width: 64rem !important; min-width: 0 !important;
  max-height: 68dvh; overflow: auto; box-sizing: border-box;
  z-index: 60; background: #0D182A !important;
  border: 1px solid rgba(47,155,255,.35) !important; border-radius: 14px !important; box-shadow: 0 18px 50px rgba(0,0,0,.55); }
/* khung ẩn (script/nháp trình duyệt cao 0px) không chiếm khoảng trống giữa thanh trên và bảng */
[data-testid="stMainBlockContainer"]:has(.st-key-q_focus_top) .stElementContainer:has(> iframe[height="0"], > div > iframe[height="0"], iframe[title="st.iframe"][height="0"]),
[data-testid="stMainBlockContainer"]:has(.st-key-q_focus_top) .stElementContainer:has(iframe[height="0"]) { position: absolute !important; width: 0 !important; height: 0 !important; overflow: hidden !important; margin: 0 !important; }
[data-testid="stMainBlockContainer"]:has(.st-key-selbar_sel_q) { padding-bottom: 150px !important; }
.st-key-q_sel_slot:has(.st-key-selidle_sel_q), .st-key-q_sel_slot:empty { display: none !important; }
</style>""", unsafe_allow_html=True)
        _q_more.button("🗂 Lịch sử báo giá", key="tool_q_hist", on_click=go, args=("history",),
                       help="Tìm, mở lại, sửa báo giá đã lưu", width="stretch")
        _q_more.button("📝 Nháp", key="tool_q_drafts", on_click=go, args=("drafts",), width="stretch")
        # FOCUS 2: mỗi lúc 1 việc. Mọi phần SOẠN (cấu hình, bảng, thẻ gợi ý…) vào 1 vùng; mở Review thì vùng này ẩn hẳn, Esc quay lại.
        _q_edit_cm = st.container(key="q_edit_area")
        _q_edit_cm.__enter__()
        if browser_result and browser_result.get("unavailable"):
            st.warning("Lưu nháp trên trình duyệt chưa khả dụng. Hãy đợi đồng bộ trước khi tải lại trang.")
        if state.pop("_quote_draft_delete_failed", False):
            st.warning("Báo giá đã lưu nhưng chưa xóa được bản nháp trên máy chủ.")

    # Danh sách cột đầy đủ của 1 dòng báo giá
    def make_quote_row(no, code, name, specs, qty, match=None, warning="", buying_vnd_manual=0.0, sku="", code2="", vat=None):
        buying_rmb = 0.0
        exchange_rate = 0.0
        buying_vnd = float(buying_vnd_manual or 0.0)
        if buying_rmb > 0 and exchange_rate > 0: buying_vnd = buying_rmb * exchange_rate
        row = {
            "Select": False, "No": no, "Cảnh báo": warning, "SKU": "" if ORG.UNSURE in safe_str(warning) else safe_str(sku).upper(),
            "Item code": code, "Item code 2": code2, "Item name": name, "Specs": specs, "Q'ty": float(qty or 1.0), UNIT_COL: "EA",
            "Buying price(RMB)": float(buying_rmb), "Exchange rate": float(exchange_rate), "Buying price(VND)": float(buying_vnd),
            "AP price(VND)": 0.0, "Unit price(VND)": 0.0, "Total price(VND)": 0.0,
            "VAT %": float(vat if vat is not None else params_vat_default()),
            "Leadtime": LEADTIME_DEFAULT, "Supplier": safe_str(match.get('supplier_name')) if match and ORG.UNSURE not in safe_str(warning) else ""
        }
        if match: row["__stock_ref"] = quote_stock_reference(row, match)
        return row

    def params_vat_default():
        return local_parse_money(st.session_state.get("_q_costs_active", {}).get("vat", st.session_state.get("pct_vat", "0")))

    def line_vat_default(item):
        """VAT tính chi phí cho dòng mới: mặc định của báo giá; nếu đang tính VAT (>0) và mã hàng có quy định 8%/10% riêng -> theo mã hàng."""
        d = params_vat_default()
        iv = to_float((item or {}).get("vat_pct"))
        return iv if d > 0 and iv in (8.0, 10.0) else d

    def build_master_index(db_recs):
        """Index kho 1 lần (trước đây so từng dòng RFQ với cả kho -> chậm khi kho vài nghìn mã)."""
        idx = {"triple": {}, "code": {}, "sku": {}, "alias": build_alias_index(),
               "items": {safe_str(i.get("sku")).upper(): i for i in fetch_all_rows("crm_items") if safe_str(i.get("sku"))}}
        for c in db_recs:
            k_code = normalize_match_str(c.get('item_code'))
            idx["triple"].setdefault((k_code, normalize_match_str(c.get('item_name')), normalize_match_str(c.get('specs'))), []).append(c)
            if not safe_str(c.get('item_name')) and safe_str(c.get('specs')):   # 08/11 dữ liệu thật: 88 dòng kho cũ ghi tên vào cột Specs
                idx["triple"].setdefault((k_code, normalize_match_str(c.get('specs')), ""), []).append(c)
            if k_code: idx["code"].setdefault(k_code, []).append(c)
            for alt in ("hev_code", "imv_code"):      # form Kho mới: mã của khách (HEV / IMV) cũng tra được giá mua
                k_alt = normalize_match_str(c.get(alt))
                if k_alt and k_alt != k_code: idx["code"].setdefault(k_alt, []).append(c)
            if safe_str(c.get("sku")): idx["sku"].setdefault(safe_str(c["sku"]).upper(), []).append(c)
        idx["sim"] = kho_sim_prep(db_recs)
        idx["pn"] = pn_index(db_recs)      # mã chính nằm trong tên/specs/ô mã ('Vaccum pad  ZP3-T10UMNK6-B5')
        return idx

    PN_MATCH_TAG = "ℹ️ Khớp theo mã chính"

    def note_similar(index, code, name, specs, warning):
        """Không khớp tuyệt đối -> tìm hàng kho giống >= 95%; nhớ ứng viên để người bán xác nhận ở khung '🔎 Có thể đã có trong kho'."""
        if sim_line_key(code, name, specs) in (st.session_state.get("_q_pnconf") or {}): return warning   # đã chờ xác nhận mã trong tên
        cands = similar_kho(index.get("sim"), code, name, specs)
        if not cands: return warning
        st.session_state.setdefault("_q_sim", {})[sim_line_key(code, name, specs)] = cands
        return (warning + " | " if warning else "") + f"🔎 Giống kho {cands[0]['score'] * 100:.0f}% – xác nhận"

    def sim_line_key(code, name, specs):   # 01/12: bỏ dòng tiếng Anh tự thêm -> quyết định đã chọn cho dòng vẫn khớp
        from erp_item_en import split_bi
        return "|".join(norm_key(v) for v in (code, split_bi(safe_str(name))[0], specs))

    def _cheapest(cands):
        def cost(c):
            r, x, v = to_float(c.get('buying_price_rmb')), to_float(c.get('exchange_rate')), to_float(c.get('buying_price_vnd'))
            p = r * x if r > 0 and x > 0 else v
            return p if p > 0 else float("inf")
        return min(cands, key=cost)

    def find_in_master(index, code, name, specs, codes=None, customer=""):
        """Trả (dòng giá mua, ghi chú, SKU).
        1) Tìm MÃ CHUẨN (SKU) qua bảng bí danh – ưu tiên mã của chính khách (IMV CODE của IMV), rồi HEV CODE...
        2) Có SKU -> lấy giá mua của SKU đó. 3) Không có -> khớp tuyệt đối 3 biến / theo Code như cũ.
        Kho có nhiều dòng cùng mã (nhiều NCC/giá) -> lấy giá mua MỚI NHẤT (giá NCC báo gần đây) và báo giá thấp nhất trước đây để tham khảo."""
        hits, note, sku = master_hits(index, code, name, specs, codes, customer)
        if not hits: return None, (note or "⚠️ Không tìm thấy data"), sku
        if PN_MATCH_TAG in note:      # khớp theo MÃ CHÍNH (không tuyệt đối) -> CHƯA dùng, người làm báo giá kiểm tra rồi bấm OK (user 25-26/10)
            lk = sim_line_key(code, name, specs)
            st.session_state.setdefault("_q_pnconf", {})[lk] = {"opts": hits, "texts": [name, specs]}
            st.session_state.setdefault("_pnconf_decided", set()).discard(lk)      # Matching lại -> hỏi lại
            o = hits[0]
            return None, f"❓ Khớp {'quy cách' if o['kind'] == 'specs' else 'mã chính'} {o['pn']}" + (f" (+{len(hits) - 1} mã gần giống)" if len(hits) > 1 else "") + " – kiểm tra & bấm OK", sku
        priced = [h for h in hits if to_float(h.get("buying_price_rmb")) > 0 or to_float(h.get("buying_price_vnd")) > 0]
        hits = priced or hits          # Kho giờ có cả dòng lịch sử PO chưa có giá mua -> ưu tiên dòng có giá mua
        best = pick_latest_buy(hits) if len(hits) > 1 else hits[0]
        if len(hits) > 1:
            sups = sorted({safe_str(h.get('supplier_name')) for h in hits if safe_str(h.get('supplier_name'))})
            d = kho_row_date(best)
            note = (note + " | " if note else "") + f"ℹ️ {len(hits)} giá trong kho ({', '.join(sups)}) – lấy giá mới nhất" + \
                   (f" {d:%d/%m/%Y}" if d else "")
            low = _cheapest(hits)
            if kho_buy_vnd(low) > 0 and kho_buy_vnd(low) < kho_buy_vnd(best) - 0.5:
                ld = kho_row_date(low)
                note += f" (thấp nhất trước đây {kho_buy_vnd(low):,.0f} – {safe_str(low.get('supplier_name')) or '?'}" + (f" {ld:%d/%m/%Y}" if ld else "") + ")"
        return best, note, (sku or safe_str(best.get("sku")).upper())

    def buy_options(index, code, name, specs, codes=None, customer=""):
        """Các mức giá mua KHÁC NHAU trong kho cho hàng này (mỗi giá + NCC 1 dòng, lần gần nhất), mới nhất trước. < 2 mức -> []."""
        hits, note, _ = master_hits(index, code, name, specs, codes, customer)
        if PN_MATCH_TAG in note: return []           # ứng viên theo mã chính: chọn ở khung xác nhận riêng
        hits = [h for h in hits if kho_buy_vnd(h) > 0 or to_float(h.get("buying_price_rmb")) > 0]
        by = {}
        for h in hits:
            k = (round(kho_buy_vnd(h)),to_float(h.get("buying_price_rmb")),safe_str(h.get("supplier_name")).upper())
            if k not in by or pick_latest_buy([by[k], h]) is h: by[k] = h
        if not by: return []
        return sorted(by.values(), key=lambda h: (kho_row_date(h) or datetime.min.date(), safe_str(h.get("created_at")), to_float(h.get("id"))), reverse=True)[:12]   # 16/11: đủ các NCC / mốc giá để chọn

    def note_buy_options(index, code, name, specs, codes, customer, warning):
        """Nhiều giá mua khác nhau -> nhớ các lựa chọn, cảnh báo để người làm báo giá CHỌN giá (khung '⚖️ Chọn giá mua')."""
        opts = buy_options(index, code, name, specs, codes, customer)
        if not opts: return warning
        st.session_state.setdefault("_q_buyopt", {})[sim_line_key(code, name, specs)] = opts
        st.session_state.setdefault("_buyopt_decided",set()).discard(sim_line_key(code,name,specs))
        return (warning + " | " if warning else "") + "⚖️ Chờ xác nhận giá mua từ kho"

    def master_hits(index, code, name, specs, codes=None, customer=""):
        """Các dòng kho khớp TUYỆT ĐỐI hàng này (qua SKU/bí danh, 3 biến, rồi theo Code). Trả (hits, ghi chú, SKU)."""
        all_codes = [c for c in ([code] + list((codes or {}).values())) if safe_str(c)]
        if not all_codes: all_codes = lead_codes(name, specs)        # file không có cột mã: mã nằm đầu tên ('213510 (Vòi phun 3510)')
        sku = lookup_sku(index.get("alias", {}), all_codes, customer) if all_codes else ""
        note, hits = "", []
        if sku:
            hits = index["sku"].get(sku, [])
            note = f"🔗 {sku}" if hits else f"🔗 {sku} – chưa có giá mua"
        if not hits:
            n_code, n_name, n_specs = normalize_match_str(code), normalize_match_str(name), normalize_match_str(specs)
            hits = index["triple"].get((n_code, n_name, n_specs), [])
            if not hits:
                for cc in [code] + [c for c in all_codes if c != code]:      # mã chính, rồi mã thứ 2 (HEV CODE / IMV CODE…)
                    hits = index["code"].get(normalize_match_str(cc), []) if normalize_match_str(cc) else []
                    if hits: note = (note + " | " if note else "") + "ℹ️ Khớp theo Code"; break
        if not hits:      # mã chính (ô mã / trong tên / specs) -> danh sách ỨNG VIÊN cho người dùng chọn (find_in_master)
            hits = pn_candidates(index.get("pn", {}), [code] + list((codes or {}).values()), name, specs)
            sim = similar_kho(index.get("sim"), code, name, specs, top=1) if hits else []
            if sim and (all(o["kind"] == "specs" for o in hits) or not any(h is sim[0]["row"] for o in hits for h in o["hits"])):
                hits = []      # mã gõ sai 1 ký tự (cùng tên/quy cách, hoặc ứng viên mã chính không có dòng đó) -> '🔎 Giống kho' (note_similar)
            if hits: note = (note + " | " if note else "") + PN_MATCH_TAG
        found = bool(hits)
        hits, unsure = ORG.best_first(hits, ORG.label(name, specs)) if hits and isinstance(hits[0], dict) and "hits" not in hits[0] else (hits, False)
        if found and not hits: note = "🏷️ Kho chỉ có hàng khác loại Original/Copy"
        elif unsure: note = (note + " | " if note else "") + ORG.UNSURE
        return hits, note, sku

    # -------------------------------------------------------------------------
    # UI TAB 3
    # -------------------------------------------------------------------------
    def _back_to_quote_history():
        st.session_state.pop("qh_sel", None)
        st.session_state.pop("_qh_sel_seen", None)
        st.session_state.pop("_qh_autoload", None)

    def _close_quote_history():
        _back_to_quote_history()
        go("hub")

    if _q_panel:
        with st.container(key="card_panel_q"):
            _history_nav = st.container(key="qh_history_nav", horizontal=True, vertical_alignment="center", gap="small")
            if not st.session_state.get("qh_sel"):
                _history_nav.button("← Quay lại", key="toggle_panel_q", on_click=_close_quote_history)
            _history_view = st.container()
            if not st.session_state.get("qh_sel"):
                h_view, h_search = _history_view.tabs(["📂 Danh sách báo giá", "🔎 Tra cứu & trạng thái"])
    if _q_panel and not st.session_state.get("qh_sel"):
        @crm_tab_fragment(enabled_by_default=True)
        def _render_history_search():
            from quote_lookup_import import UPLOAD_TYPES, apply_ocr_review, read_lookup_file
            search_kw = search_box("qh_history_lookup_q", "Tìm kiếm trong lịch sử")
            lookup_info, lookup_actions = action_bar("quote_lookup")
            lookup_info.caption("Tìm từ khóa bằng 🔍 trên cùng, hoặc đối chiếu danh sách hàng từ tệp.")
            def lookup_item_lines(raw_rows):
                """raw_rows: list các dòng (list ô). Trả về (DataFrame chuẩn, thông tin header)."""
                def code_cols(row, used):
                    """Mọi cột mã khác: 'HEV CODE', 'IMV CODE', 'Customer P/N', 'Mã KH'... (giữ nguyên tên cột làm nhãn)."""
                    out = []
                    for i, c in enumerate(row):
                        k = norm_key(c)
                        if i in used or not k: continue
                        if k.endswith(("code", "pn", "partno")) or k == "itemcode2" or safe_str(c).strip().lower().startswith("mã"):   # không bắt 'Maker', 'Material'
                            out.append((i, safe_str(c).replace("\n", " ").strip()))
                    return out
                hdr_idx, hmap, extra = None, {}, []
                for i, row in enumerate(raw_rows[:40]):
                    m = _map_header_row(row)
                    ex = code_cols(row, set(m.values()))
                    if "code" not in m and ex: m["code"] = ex[0][0]                 # không có cột 'Item code' -> lấy cột mã đầu tiên (vd HEV CODE)
                    if ("code" in m or "name" in m or "specs" in m):
                        hdr_idx, hmap = i, m
                        main_lbl = safe_str(row[m["code"]]).replace("\n", " ").strip() if "code" in m else ""
                        extra = [(j, lbl) for j, lbl in code_cols(row, set(m.values()))]
                        if main_lbl: extra = [(m["code"], main_lbl)] + extra
                        break
                if hdr_idx is None: return pd.DataFrame(), {}
                # Specs = Part number (user 24/10): cột Part No / P/N chưa dùng làm Specs -> đưa vào Specs (vẫn giữ làm mã nếu không có cột mã khác)
                PN_KEYS = ("partnumber", "partno", "partnum", "pn")
                hrow = raw_rows[hdr_idx]
                pn_col = None if "specs" in hmap else next((j for j, c in enumerate(hrow) if norm_key(c) in PN_KEYS or norm_key(re.sub(r"\(.*?\)", "", safe_str(c))) in PN_KEYS), None)
                out = []
                for row_number, row in enumerate(raw_rows[hdr_idx + 1:], hdr_idx + 2):
                    get = lambda f: safe_str(row[hmap[f]]) if f in hmap and hmap[f] < len(row) else ""
                    num = lambda f: to_float(row[hmap[f]]) if f in hmap and hmap[f] < len(row) else 0.0   # ô số Excel giữ nguyên (1.125 ≠ 1125)
                    code, name, specs = get("code"), get("name"), get("specs")
                    if pn_col is not None and pn_col < len(row) and not specs: specs = safe_str(row[pn_col])
                    codes = {lbl: safe_str(row[j]) for j, lbl in extra if j < len(row) and safe_str(row[j])}
                    if any(norm_key(x).startswith(("total", "grandtotal", "tongcong")) for x in row) and not num("qty") and not specs: break   # dòng TOTAL -> hết bảng hàng
                    if not (code or name or specs or codes): continue          # dòng tổng / dòng trống / chữ ký
                    if all(norm_key(x) in HDR_WORDS for x in (code, name, specs) if x): continue      # tiêu đề bảng lặp lại (sang trang)
                    if any(_norm_header(x) in ("total", "tongcong", "tong", "subtotal", "grandtotal", "vat", "cong")
                           or _norm_header(x).startswith(("grandtotal", "subtotal", "tongcong")) for x in (code, name, specs)): continue
                    qty, price, amt = num("qty"), num("unit_price"), num("amount")
                    if is_terms_line(code, name, specs): continue
                    if price == 0 and amt > 0 and qty > 0: price = round(amt / qty, 2)     # PO chỉ ghi Thành tiền
                    out.append({"code": code, "name": name, "specs": specs, "qty": qty,
                                "unit_price": price, "po_no": re.sub(r"^(số|so|no)\s*[:.]\s*", "", get("po_no"), flags=re.I).strip(),
                                "customer": get("customer"), "leadtime": get("leadtime"), "po_date": get("po_date"), "codes": codes, "excel_row": row_number})
                return pd.DataFrame(out), hmap

            def quote_lookup_excel(file):
                sheets = []
                with pd.ExcelFile(file, engine="openpyxl") as workbook:
                    for sheet in workbook.book.worksheets:
                        if sheet.sheet_state != "visible":
                            continue
                        raw = workbook.parse(sheet.title, header=None, dtype=str, keep_default_na=False)
                        lines, _ = lookup_item_lines(raw.values.tolist())
                        if not lines.empty:
                            sheets.append(lines.assign(sheet=sheet.title))
                return pd.concat(sheets, ignore_index=True) if sheets else pd.DataFrame()

            def quote_lookup_results(lines, history, orders, purchases, see_cost, see_price):
                """Expand each Excel line into its quotation and customer PO history."""
                from collections import defaultdict

                def keys(codes, name, specs):
                    for code in dict.fromkeys(map(norm_key, codes)):
                        if code:
                            yield ("code", code)
                    if norm_key(name):
                        yield ("name", norm_key(name), norm_key(specs))

                def index(rows):
                    found = defaultdict(dict)
                    for position, row in enumerate(rows):
                        codes = [row.get(field) for field in ("item_code", "cust_item_code", "sku", "hev_code", "imv_code")]
                        for key in keys(codes, row.get("item_name"), row.get("specs")):
                            found[key][position] = row
                    return found

                def matches(source, lookup_keys):
                    found = {}
                    for key in lookup_keys:
                        found.update(source.get(key, {}))
                    return list(found.items())

                quotes_by_item, orders_by_item, buys_by_item = map(index, (history, orders, purchases))
                # 11/12 anh Alex: "Vòi phun 3510" (cột mã = mã HS 84799090) không khớp vì chỉ so mã/tên tuyệt đối.
                # Không thấy -> dùng luật khớp chung Báo giá/Tải PO (PH.same_item: số nhận dạng, '3510' = đuôi P/N 213510).
                _ph_cols = ("item_code", "item_name", "specs", "cust_item_code", "sku", "hev_code", "imv_code")
                _ph_toks = {}
                def similar(name_src, rows, q):
                    toks = _ph_toks.get(name_src)
                    if toks is None:
                        toks = _ph_toks[name_src] = [PH._tokens(*(r.get(c) for c in _ph_cols)) for r in rows]
                    return [(i, r) for i, (r, t) in enumerate(zip(rows, toks)) if PH.same_item(q, (), t)]
                results = []
                for item in lines:
                    code, name, specs = (item.get(key, "") for key in ("code", "name", "specs"))
                    lookup_keys = list(keys([code, *item.get("codes", {}).values()], name, specs))
                    code_keys = [key for key in lookup_keys if key[0] == "code"]
                    lookup_keys = code_keys or lookup_keys
                    quote_hits, order_hits, buy_hits = (matches(src, lookup_keys) for src in (quotes_by_item, orders_by_item, buys_by_item))
                    if not (quote_hits or order_hits):
                        q = PH.item_identity(" ".join([code, *item.get("codes", {}).values()]), name, specs)
                        quote_hits, order_hits = similar("q", history, q), similar("o", orders, q)
                        buy_hits = buy_hits or similar("k", purchases, q)
                        code_keys = []      # khớp theo tên/quy cách, không phải mã tuyệt đối
                    quotes = sorted(quote_hits, key=lambda pair: parse_date(pair[1].get("date")) or datetime.min.date(), reverse=True)
                    po_rows = [(i, row) for i, row in order_hits
                               if safe_str(row.get("po_number") or row.get("po_no")) and safe_str(row.get("customer"))]
                    buy_rows = [r for _, r in buy_hits
                                if kho_buy_vnd(r) > 0 or to_float(r.get("buying_price_rmb")) > 0]
                    latest = pick_latest_buy(buy_rows) if see_cost and buy_rows else {}
                    base = {"Sheet": item.get("sheet"), "Dòng Excel": item.get("excel_row"),
                            "Mã hàng Excel": code, "Tên hàng Excel": name, "Quy cách Excel": specs}
                    if see_cost:
                        base.update({"Giá mua kho (VND)": kho_buy_vnd(latest) or None,
                                     "Giá mua kho (RMB)": to_float(latest.get("buying_price_rmb")) or None,
                                     "Ngày giá mua kho": str(kho_row_date(latest) or "")})

                    def append_result(status, quote=None, order=None):
                        quote, order = quote or {}, order or {}
                        result = {**base, "Trạng thái": status, "Mã hàng khớp": safe_str((quote or order or latest).get("item_code")),
                                  "Khách hàng": safe_str((quote or order).get("customer")),
                                  "Số báo giá": safe_str(quote.get("quote_no") or order.get("quote_ref")),
                                  "Ngày báo giá": safe_str(quote.get("date")),
                                  "Số PO khách": safe_str(order.get("po_number") or order.get("po_no")),
                                  "Ngày PO": safe_str(order.get("order_date") or order.get("po_date"))}
                        if see_cost:
                            result.update({"Giá mua lưu trong báo giá (VND)": to_float(quote.get("buying_price_vnd")) or None,
                                           "Giá mua lưu trong báo giá (RMB)": to_float(quote.get("buying_price_rmb")) or None})
                        if see_price:
                            result.update({"Giá báo khách (VND)": to_float(quote.get("unit_price")) if safe_str(quote.get("unit_price")) else None,
                                           "Giá bán theo PO (VND)": to_float(order.get("unit_price")) if safe_str(order.get("unit_price")) else None})
                        results.append(result)

                    linked = set()
                    for _, quote in quotes:
                        quote_no = safe_str(quote.get("quote_no")).casefold()
                        hits = [(i, po) for i, po in po_rows
                                if quote_no and safe_str(po.get("quote_ref")).casefold() == quote_no
                                and norm_key(po.get("customer")) == norm_key(quote.get("customer"))]
                        if not hits:
                            append_result("Đã báo giá", quote)
                        for i, po in hits:
                            append_result("Đã báo giá · có PO", quote, po)
                            linked.add(i)
                    for i, po in po_rows:
                        if i not in linked:
                            append_result("Có PO theo mã hàng" if code_keys else "Có PO theo tên và quy cách", order=po)
                    if not quotes and not po_rows:
                        append_result("Chỉ có giá mua kho" if latest else "Chưa có lịch sử phù hợp")
                return pd.DataFrame(results)

            def quote_lookup_workbook(results):
                wb = Workbook()
                ws = wb.active
                ws.title = "Tra cứu báo giá"
                ws.append(list(results.columns))
                for row in results.astype(object).where(results.notna(), None).itertuples(index=False, name=None):
                    ws.append(row)
                    for cell in ws[ws.max_row]:
                        if isinstance(cell.value, str):
                            cell.data_type = "s"
                ws.freeze_panes = "A2"
                ws.auto_filter.ref = ws.dimensions
                out = io.BytesIO()
                wb.save(out)
                return out.getvalue()

            def clear_excel_lookup():
                st.session_state.pop("_quote_excel_lookup", None)
                st.session_state.pop("_quote_ocr_review", None)

            with lookup_actions.popover("Đối chiếu tệp", icon="📎"):
                up_src = st.file_uploader("Chọn Excel, PDF, Word hoặc ảnh", type=UPLOAD_TYPES, key="src_up",
                                         on_change=clear_excel_lookup, help="Tối đa 15 MB. Tệp scan có thể cần OCR; hãy kiểm tra lại mã nhận dạng.")
                import_clicked = st.button("Đối chiếu", key="quote_excel_lookup", type="primary", disabled=not up_src)
            status_clicked = lookup_actions.button("Kiểm tra trạng thái", key="quote_lookup_status", disabled=not search_kw)
            see_cost, see_price = can("see_cost"), can("see_price")
            lookup_user = (CURRENT_USER["username"], see_cost, see_price)
            def finish_file_lookup(lines, is_excel):
                tables = ["crm_quotations_log", "db_customer_orders"]
                if see_cost:
                    tables.append("crm_purchases")
                sources = {table: fetch_all_rows(table) for table in tables}
                if not all(table in _RUN_CACHE for table in tables):
                    st.error("Chưa đọc đủ dữ liệu để đối chiếu. Hãy thử lại.")
                    return
                preview = quote_lookup_results(lines, sources["crm_quotations_log"], sources["db_customer_orders"],
                                               sources.get("crm_purchases", []), see_cost, see_price)
                if not is_excel:
                    preview = preview.rename(columns={"Sheet":"Nguồn", "Dòng Excel":"Dòng nhận dạng",
                        "Mã hàng Excel":"Mã hàng trong tệp", "Tên hàng Excel":"Tên hàng trong tệp",
                        "Quy cách Excel":"Quy cách trong tệp"})
                st.session_state["_quote_excel_lookup"] = (lookup_user, len(lines), preview, is_excel, "")

            if up_src and import_clicked:
                clear_excel_lookup()
                try:
                    with st.spinner("Đang đọc tệp đối chiếu…"):
                        lines, note = read_lookup_file(up_src, read_excel=quote_lookup_excel, parse_table=lookup_item_lines,
                                                       read_ocr=read_po_file, pdf_words=_pdf_words_rows, convert_word=office_po_pdf)
                        if not lines:
                            st.warning(note or "Không tìm thấy dòng hàng. Cần tiêu đề Mã hàng, Item Code, Part Number hoặc Tên hàng.")
                        elif note:
                            from hashlib import sha256 as lookup_sha
                            signature = lookup_sha(up_src.getvalue()).hexdigest()[:16]
                            st.session_state["_quote_ocr_review"] = (lookup_user, lines, note, signature)
                        else:
                            finish_file_lookup(lines, up_src.name.lower().endswith(".xlsx"))
                except (ValueError, OSError) as exc:
                    st.error(f"Không thể đọc tệp: {exc}")
                except Exception:
                    import logging
                    logging.getLogger(__name__).exception("Quote lookup input failed")
                    st.error("Không thể đối chiếu tệp này. Hãy kiểm tra định dạng hoặc thử tệp khác.")

            review = st.session_state.get("_quote_ocr_review")
            if up_src and review and review[0] == lookup_user:
                _, detected, note, signature = review
                st.warning("Cần rà lại mã hàng trước khi đối chiếu. " + note)
                draft = pd.DataFrame([{k: safe_str(row.get(k)) for k in ("code", "name", "specs")} for row in detected])
                edits = st.data_editor(draft, key=f"quote_file_review_{signature}", hide_index=True, width="stretch",
                    column_config={"code":"Mã hàng", "name":"Tên hàng", "specs":"Quy cách"})
                if st.button("Xác nhận mã và đối chiếu", key=f"quote_file_review_submit_{signature}", type="primary"):
                    try:
                        rows = apply_ocr_review(detected, edits.to_dict("records"))
                        finish_file_lookup(rows, False)
                        if st.session_state.get("_quote_excel_lookup"):
                            st.session_state.pop("_quote_ocr_review", None)
                            rerun_local(st)
                    except ValueError as exc:
                        st.error(str(exc))

            saved_lookup = st.session_state.get("_quote_excel_lookup")
            if up_src and saved_lookup and len(saved_lookup) == 5 and saved_lookup[0] == lookup_user:
                _, line_count, preview, is_excel, note = saved_lookup
                if note:
                    st.warning(note)
                st.caption(f"{line_count} dòng {'Excel' if is_excel else 'trong tệp'} · {len(preview)} dòng kết quả. Giá theo đơn vị. PO ghép với báo giá khi có đúng số tham chiếu.")
                st.dataframe(preview, hide_index=True, width="stretch")
                st.download_button("Xuất kết quả ra Excel", quote_lookup_workbook(preview),
                                   file_name="tra_cuu_lich_su_bao_gia.xlsx",
                                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                   key="quote_excel_export", on_click="ignore")

            if status_clicked:
                df_hist = load_data("crm_quotations_log")
                df_po = load_data("db_customer_orders")
                df_items = load_data("crm_purchases")
                item_map = {}
                if not df_items.empty:
                    for r in df_items.to_dict('records'):
                        k = clean_key(r['item_code'])
                        item_map[k] = f"{safe_str(r['item_name'])} {safe_str(r['specs'])}"
                po_map = {}
                if not df_po.empty:
                    for r in df_po.to_dict('records'):
                        k = f"{clean_key(r['customer'])}_{clean_key(r['item_code'])}"
                        po_map[k] = r['po_number']
                results = []
                if search_kw and not df_hist.empty:
                    def check_row(row):
                        kw = search_kw.lower()
                        if kw in str(row.get('customer','')).lower(): return True
                        if kw in str(row.get('quote_no','')).lower(): return True
                        if kw in str(row.get('item_code','')).lower(): return True
                        code = clean_key(row['item_code'])
                        info = item_map.get(code, "").lower()
                        if kw in info: return True
                        return False

                    mask = df_hist.apply(check_row, axis=1)
                    found = df_hist[mask]
                    for _, r in found.iterrows():
                        key = f"{clean_key(r['customer'])}_{clean_key(r['item_code'])}"
                        results.append({
                            "Trạng thái": "✅ Đã báo giá", "Customer": r['customer'], "Date": r['date'],
                            "Item Code": r['item_code'], "Info": item_map.get(clean_key(r['item_code']), ""),
                            "Unit Price": local_fmt_vnd(r['unit_price']), "Quote No": r['quote_no'], "PO No": po_map.get(key, "---")
                        })
                if results: st.dataframe(pd.DataFrame(results), width="stretch")
                else: st.caption("Không tìm thấy kết quả.")

        with h_search:
            _render_history_search()

    if _q_panel:
        with (h_view if not st.session_state.get("qh_sel") else _history_view):
            df_hist_idx = load_data("crm_quotations_log", order_by="date")
            if not df_hist_idx.empty:
                for c in ["date", "customer", "quote_no", "config_data"]:
                    if c not in df_hist_idx.columns: df_hist_idx[c] = ""
                df_hist_idx[ENTITY_COLUMN] = quote_history_entities(df_hist_idx, ENTITIES)
                df_hist_idx['display'] = df_hist_idx.apply(lambda x: f"{x['date']} | {x['customer']} | Quote: {x['quote_no']}", axis=1)
                _opts_h = list(df_hist_idx["display"].unique())
                if st.session_state.get("qh_sel") and st.session_state["qh_sel"] not in _opts_h:
                    _back_to_quote_history()
                    st.rerun()
                sel_quote_hist = st.session_state.get("qh_sel", "")
                if not sel_quote_hist:
                    _all = ENTITY_ALL
                    _entity_choices = [_all] + sorted(set(df_hist_idx[ENTITY_COLUMN]) - {_all}, key=str.casefold)
                    if st.session_state.get("qh_entity", _all) not in _entity_choices:
                        st.session_state.pop("qh_entity", None)
                    _hc4 = st.container()
                    _filter_summary = " · ".join(f"{label} {st.session_state.get(key, _all)}"
                                                 for label, key in (("Pháp nhân", "qh_entity"), ("Khách", "qh_cust"), ("Năm", "qh_year"), ("Tháng", "qh_month")))
                    with st.expander(f"Bộ lọc nâng cao · {_filter_summary}", expanded=False):
                        with st.form("quote_history_filters", border=False):
                            _he, _hc1, _hc2, _hc3 = st.columns([2, 2, 1, 1])
                            _fentity = _he.selectbox("Pháp nhân", _entity_choices, key="qh_entity")
                            _custs_h = sorted({safe_str(c) for c in df_hist_idx["customer"] if safe_str(c)}, key=str.lower)
                            _years = sorted({d[:4] for d in df_hist_idx["date"].astype(str) if d[:4].isdigit()}, reverse=True)
                            _fcust = _hc1.selectbox("Khách hàng", [_all] + _custs_h, key="qh_cust")
                            _fyear = _hc2.selectbox("Năm", [_all] + _years, key="qh_year")
                            _fmonth = _hc3.selectbox("Tháng", [_all] + [f"{m:02d}" for m in range(1, 13)], key="qh_month")
                            st.form_submit_button("Áp dụng", type="primary")
                    with _hc4:
                        _fq_no = search_box("qh_qno", "Số báo giá, item, specs…")
                    # 28/11: danh sách mặc định ẩn báo giá import (IMP-…); GÕ TÌM thì tìm cả báo giá import (721 BG cũ) – trước đó ra "Không tìm thấy"
                    _dfh = df_hist_idx[~df_hist_idx["history_id"].astype(str).str.startswith("IMP-")] if "history_id" in df_hist_idx.columns and not _fq_no.strip() else df_hist_idx
                    _dfh = filter_quote_hist(_dfh, *("" if v == _all else v for v in (_fcust, _fyear, _fmonth)), keep_import=True)
                    if _fentity != _all:
                        _dfh = _dfh[_dfh[ENTITY_COLUMN].eq(_fentity)]
                    _dfh_txt = quote_history_search(_dfh, _fq_no)
                    if _fq_no.strip():      # gộp thêm báo giá khớp HEV/IMV code của item trong Kho
                        _kho_hit = filter_quote_hist(_dfh, kw=_fq_no, kho_rows=fetch_all_rows("crm_purchases"), keep_import=True)
                        _dfh = _dfh[_dfh.index.isin(_dfh_txt.index) | _dfh.index.isin(_kho_hit.index)]
                    else: _dfh = _dfh_txt
                    if not _dfh.empty:
                        _sum = (_dfh.assign(_tot=_dfh.get("total_price_vnd", 0)).groupby(["date", "customer", "quote_no"], as_index=False)
                                .agg(**{"Người lưu": ("created_by" if "created_by" in _dfh.columns else "quote_no",
                                                    lambda x: ", ".join(sorted({safe_str(v) for v in x if safe_str(v)})) if "created_by" in _dfh.columns else ""),
                                       "Số dòng": ("quote_no", "size"), "Tổng (VND)": ("_tot", lambda x: sum(to_float(v) for v in x))})
                                .sort_values("date", ascending=False))
                        _sum["Tổng (VND)"] = _sum["Tổng (VND)"].apply(local_fmt_vnd)
                        # Group quotation revisions visually; preserve exact quote_no for navigation/deletion.
                        _sum.insert(2, "Phiên bản", _sum["quote_no"].apply(
                            lambda no: "Bản gốc" if safe_str(no).lower() == quote_base(no).lower()
                            else safe_str(no)[len(quote_base(no)):].lstrip("-") or "Bản gốc"))
                        try: _oc_all = quote_outcomes_index(fetch_all_rows("crm_quote_outcomes"))
                        except Exception: _oc_all = {}
                        _keys = {}
                        for _h in _dfh.to_dict("records"):
                            _keys.setdefault((_h.get("date"), _h.get("customer"), _h.get("quote_no")), []).append(quote_item_key(_h.get("item_code"), _h.get("item_name"), _h.get("specs")))
                        _sum["Kết quả"] = [quote_result(_keys.get((d, c, q), []), _oc_all, c, q, d) for d, c, q in zip(_sum["date"], _sum["customer"], _sum["quote_no"])]
                        quote_ids = ["date", "customer", "quote_no"]
                        visible_quotes = df_hist_idx.merge(_sum[quote_ids], on=quote_ids)
                        metadata = {
                            key: history_metadata(group.to_dict("records"))
                            for key, group in visible_quotes.groupby(quote_ids, sort=False)
                        }
                        labels = [metadata[key] for key in _sum[quote_ids].itertuples(index=False, name=None)]
                        _sum.insert(4, "Chủng loại mặt hàng", [categories for _, categories in labels])
                        entity_by_quote = df_hist_idx.drop_duplicates(quote_ids).set_index(quote_ids)[ENTITY_COLUMN]
                        _sum.insert(2, "Pháp nhân", [entity_by_quote.at[key]
                                    for key in _sum[quote_ids].itertuples(index=False, name=None)])
                        _sum = _sum.reset_index(drop=True)
                        _history_displays = tuple(f"{r['date']} | {r['customer']} | Quote: {r['quote_no']}" for r in _sum.to_dict("records"))

                        def _open_history_selection(displays=_history_displays):
                            selected_row = sel_row(st.session_state.get("qh_sum", {}))
                            if selected_row is not None and 0 <= selected_row < len(displays):
                                selected = displays[selected_row]
                                st.session_state["_qh_sel_seen"] = selected
                                st.session_state["qh_sel"] = selected

                        st.dataframe(_sum.rename(columns={"date": "Ngày", "customer": "Khách", "quote_no": "Số BG"}), hide_index=True, width="stretch",
                                     height=min(260, 38 + 35 * (len(_sum) + 1)), on_select=_open_history_selection,
                                     selection_mode=ROW_PICK, key="qh_sum")
                    else:
                        st.caption("Không tìm thấy báo giá phù hợp.")
                else:
                    hist_rows = df_hist_idx[df_hist_idx['display'] == sel_quote_hist]
                    _qh_detail_info = st.container(border=True, key="qh_compact_summary")
                    _qh_info_left, _drive_bar = _qh_detail_info.columns([1, 1], gap="small", vertical_alignment="top")
                    _q_tl_box = _qh_info_left.container()
                    _history_summary_bar = _qh_info_left.container(key="qh_status_summary", horizontal=True, vertical_alignment="center", gap="small")
                    _qh_file_group = _drive_bar.container(key="qh_file_group", gap="small")
                    _qh_revision_slot = _qh_file_group.container(key="qh_revision", gap="small")
                    _qh_drive_buttons = _qh_file_group.container()
                    # Every saved revision is an independent choice; never merge or mutate historical rows.
                    _sel_quote_no = safe_str(hist_rows.iloc[0]["quote_no"])
                    _sel_quote_customer = safe_str(hist_rows.iloc[0]["customer"])
                    _family = df_hist_idx[
                        (df_hist_idx["customer"].astype(str).str.casefold() == _sel_quote_customer.casefold())
                        & (df_hist_idx["quote_no"].astype(str).apply(lambda no: quote_base(no).casefold()) == quote_base(_sel_quote_no).casefold())
                    ].drop_duplicates(subset=["quote_no"]).copy()
                    if len(_family) > 1:
                        _family = _family.sort_values(["date", "quote_no"], ascending=[False, False])
                        _family_displays = _family["display"].tolist()
                        if sel_quote_hist not in _family_displays: _family_displays.insert(0, sel_quote_hist)
                        _family_choice = _qh_revision_slot.selectbox(
                            "Phiên bản báo giá",
                            _family_displays, index=_family_displays.index(sel_quote_hist),
                            format_func=lambda disp: ("Bản gốc" if safe_str(disp.split(" | Quote: ")[-1]).lower() == quote_base(_sel_quote_no).lower()
                                else safe_str(disp.split(" | Quote: ")[-1])[len(quote_base(_sel_quote_no)):].lstrip("-"))
                                + " · " + disp,
                            key=f"qh_family_version_{sel_quote_hist}", label_visibility="collapsed")
                        if _family_choice != sel_quote_hist:
                            st.session_state["qh_sel"] = _family_choice
                            rerun_local(st)
                        _qh_revision_slot.caption("Mỗi phiên bản giữ riêng dữ liệu. Xóa bản đang mở: ⋯ › 🗑 Xoá báo giá; bản khác không bị xóa.")
                    _hfd = hist_rows["config_data"].astype(str).str.contains("full_data", regex=False) if "config_data" in hist_rows else None
                    hist_row = (hist_rows[_hfd] if _hfd is not None and _hfd.any() else hist_rows).iloc[0]   # 17/11: full_data chỉ ở 1 dòng
                    _qh_back_col, _qh_title_col, _qh_actions_col = _history_nav.columns([1, 5, 4], gap="small", vertical_alignment="center")
                    _qh_back_col.button("← Lịch sử", key="pickv_qh", on_click=_back_to_quote_history, shortcut="Esc", help="Quay lại danh sách")
                    st.html("""
                    <style>
                    .st-key-qh_sum_one {display:none!important}
                    html body .stApp .st-key-qh_history_nav {
                        min-height:48px; padding:6px 8px; border-radius:10px;
                        border:1px solid rgba(130,170,255,.18); background:#192234;
                    }
                    html body .stApp .st-key-qh_history_nav :is(button, [data-testid="stPopoverButton"]) {
                        min-height:32px!important; height:auto!important;
                        padding:4px 8px!important; line-height:1.2!important;
                    }
                    html body .stApp .st-key-qh_history_nav h4 {font-size:16px; padding:0; overflow-wrap:anywhere}
                    html body .stApp .st-key-qh_top_actions button {white-space:nowrap}
                    html body .stApp .st-key-qh_status_summary {margin-top:10px!important}
                    html body .stApp .st-key-qh_compact_summary {background:#101c2c}
                    html body .stApp .st-key-qh_compact_summary .apl-tl.h li small {display:block; margin-left:0}
                    html body .stApp .st-key-qh_file_group [data-testid="stCaptionContainer"] p {margin:0; font-size:12px}
                    html body .stApp .st-key-qh_footer_actions {
                        gap:8px!important; min-height:40px; flex-wrap:wrap!important;
                        align-items:center; padding-block:4px;
                    }
                    html body .stApp .st-key-qh_footer_actions button:focus-visible {
                        outline:2px solid #2f9bff; outline-offset:2px;
                    }
                    @media(max-width:760px) {
                        html body .stApp :is(.st-key-qh_history_nav,.st-key-qh_compact_summary) [data-testid="stHorizontalBlock"] {
                            flex-wrap:wrap; gap:6px;
                        }
                        html body .stApp :is(.st-key-qh_history_nav,.st-key-qh_compact_summary) [data-testid="stColumn"] {
                            min-width:min(140px, 100%);
                        }
                    }
                    </style>
                    """)
                    st.dataframe(hist_rows[["date", "customer", "quote_no"]].head(1).rename(
                        columns={"date": "Ngày", "customer": "Khách", "quote_no": "Số BG"}),
                        hide_index=True, width="stretch", height=75, key="qh_sum_one", on_select=_back_to_quote_history,
                          selection_mode=ROW_PICK)
                    config_loaded = {}
                    if hist_row.get('config_data'):
                        try: config_loaded = json.loads(hist_row['config_data'])
                        except Exception: pass
                    # cấu hình mới: {"params": {...}}; rất cũ: phẳng {"end":..}; giá cũ nhập từ Sheet: {"source": "import"} -> KHÔNG có cấu hình phí
                    if not isinstance(config_loaded, dict): config_loaded = {}
                    if "params" in config_loaded: clean_config_for_ui = config_loaded["params"] or {}
                    else: clean_config_for_ui = config_loaded if any(k in config_loaded for k in ("end", "buy", "tax", "pay", "mgmt")) else {}
                    full_data = config_loaded.get("full_data", []) or quote_log_full_data(hist_rows.to_dict("records"))   # 28/11: BG nhập từ Kho/Sheet (IMP-) sửa được như BG thường
                    history_kind, history_categories = history_metadata(hist_rows.to_dict("records"))
                    _qh_title_row = _qh_title_col.container(horizontal=True, horizontal_alignment="left", vertical_alignment="center", gap="small")
                    _qh_title_row.markdown(f"#### {_esc(_sel_quote_no)}")
                    _qh_title_row.caption(f"{history_kind} · {history_categories}")
                    _qh_top_actions = _qh_actions_col.container(key="qh_top_actions", horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small")
                    _qh_edit_col = _qh_top_actions.container(width="content")
                    _qh_clone_col = _qh_top_actions.container(width="content")
                    _qh_menu_slot = _qh_top_actions.container(width="content")

                    # Read existing Drive files only; never regenerate or save a quotation here.
                    _history_issue_date = parse_quote_business_date(config_loaded.get("quote_date"))
                    _history_saved_at = config_loaded.get("quote_saved_at")
                    _history_drive_key = ("_qh_drive_files_v6_exact_snapshot", sel_quote_hist, _history_issue_date, _history_saved_at)
                    if st.session_state.get("_qh_drive_current") != _history_drive_key:
                        with st.spinner("Đang tìm file báo giá đã lưu…"):
                            st.session_state["_qh_drive_result"] = find_history_files(
                                _sel_quote_customer, _sel_quote_no, get_service=get_drive_service,
                                root_folder_id=ROOT_FOLDER_ID, escape_query=drive_q, sanitize_name=safe_fname,
                                export_stem=quote_export_stem, expected_day=_history_issue_date, expected_saved_at=_history_saved_at,
                            )
                        st.session_state["_qh_drive_current"] = _history_drive_key
                    _drive_customers, _drive_matches, _drive_error, _exact_folder_id = st.session_state["_qh_drive_result"]
                    if _drive_error:
                        _qh_file_group.caption(_drive_error)
                    elif not _drive_matches:
                        if _exact_folder_id:
                            _drive_bar.link_button("📂 Folder", f"https://drive.google.com/drive/folders/{_exact_folder_id}", use_container_width=True)
                            _drive_bar.caption("Chưa có Excel/PDF khớp bản lưu này; không dùng tệp cũ.")
                        else:
                            _drive_bar.caption("Chưa tìm thấy folder chứa đúng số báo giá này." if _drive_customers else "Không tìm thấy thư mục khách hàng trong QUOTATION_HISTORY của môi trường này.")
                    else:
                        _drive_batch = latest_export_batch(_drive_matches)
                        _drive_folder, _drive_excel, _drive_pdf, _drive_refresh = _qh_drive_buttons.columns([2, 2, 2, 0.7], gap="small", vertical_alignment="center")
                        _drive_folder.link_button("📂 Folder", f"https://drive.google.com/drive/folders/{_exact_folder_id}", use_container_width=True)
                        for _drive_col, _drive_ext, _drive_label in ((_drive_excel, "xlsx", "📥 Excel"), (_drive_pdf, "pdf", "📄 PDF")):
                            _drive_doc = _drive_batch.get(_drive_ext)
                            if _drive_doc:
                                _drive_col.link_button(_drive_label, f"https://drive.google.com/file/d/{_drive_doc['id']}/view", use_container_width=True)
                            else:
                                _drive_col.caption(f"Chưa có {_drive_ext.upper()}")
                    if _drive_error or not _drive_matches:
                        _drive_refresh = _qh_file_group
                    if _drive_refresh.button("↻", key="qh_drive_refresh", help="Tìm lại file đã lưu", use_container_width=True):
                        st.session_state.pop("_qh_drive_current", None)
                        rerun_local(st)


                    st.markdown("""<style>
                    .st-key-qh_compact_summary .apl-tl.h {padding: 0 !important; margin: 0 !important; border: 0 !important; background: transparent !important;}
                    .st-key-qh_compact_summary .apl-tl.h h4 {display:none;}
                    .st-key-qh_compact_summary .apl-tl.h ol {margin:0 !important; padding-top:4px !important;}
                    .st-key-qh_compact_summary .apl-tl.h li {margin-bottom:0 !important;}

                    </style>""", unsafe_allow_html=True)
                    if clean_config_for_ui:
                        _saved_cost_summary = " · ".join(f"{label} {clean_config_for_ui.get(key, 0)}"
                                                         for label, key in (("Thuế NK", "tax"), ("VAT", "vat"), ("Tỷ giá RMB", "rate")))
                        with _history_summary_bar.popover(_saved_cost_summary):
                            st.write({k.upper(): clean_config_for_ui.get(k, 0) for k in ("end", "buy", "tax", "vat", "pay", "mgmt", "trans", "rate", "cit", "hqm", "vatr")})

                    # 20/11 (Gate 1 duyệt): 🗑 Xoá báo giá đang chọn – hàng điều hướng trên cùng; mật khẩu + bản chụp khôi phục được.
                    # Giám đốc: mọi báo giá. Sales: khách mình phụ trách vào ngày báo giá (bảng gán Sales; khách chưa gán -> sales_owner) hoặc BG do mình lưu.
                    # Báo giá đã có item TRÚNG / gắn PO: khoá (xoá / sửa PO trước). DB kiểm tra lại cùng quy tắc (crm_recover_data).
                    _qd_c, _qd_q, _qd_d = safe_str(hist_row["customer"]), safe_str(hist_row["quote_no"]), safe_str(hist_row.get("date"))
                    _qd_role, _qd_me = safe_str(CURRENT_USER.get("role")), safe_str(CURRENT_USER.get("username"))
                    def _quote_owned():
                        if _qd_me in {safe_str(v) for v in hist_rows.get("created_by", pd.Series(dtype=str))}: return True
                        _per = sales_periods(fetch_all_rows("crm_sales_assignments"))
                        if _per.get(norm_key(_qd_c)): return sales_of(_per, _qd_c, _qd_d) == _qd_me
                        return any(norm_key(c.get("short_name")) == norm_key(_qd_c) and safe_str(c.get("sales_owner")) == _qd_me for c in fetch_all_rows("crm_customers"))
                    _q_more_h = _qh_menu_slot.popover("⋯", help="🗑 Xoá báo giá")
                    if _qd_role == "Giám đốc" or (_qd_role == "Sales" and _quote_owned()):
                        _qd_won = [o for o in fetch_all_rows("crm_quote_outcomes") if safe_str(o.get("status")) == "won" and norm_key(o.get("customer")) == norm_key(_qd_c)
                                   and quote_base(o.get("quote_no")).lower() == quote_base(_qd_q).lower() and (not safe_str(o.get("quote_rev")) or safe_str(o.get("quote_rev")).lower() == _qd_q.lower())]
                        if _qd_won:   # 28/11: luôn hiện nút 🗑 (mờ) + lý do, để người dùng thấy chức năng xoá ở đâu và vì sao bị khoá
                            _q_more_h.button("🗑 Xoá báo giá", key=f"qh_delete_locked_{sel_quote_hist}", disabled=True)
                            _q_more_h.caption("🔒 Không xoá được: báo giá đã có item TRÚNG (PO " + ", ".join(sorted({safe_str(o.get("po_no")) or "?" for o in _qd_won}))
                                              + "). Xoá / sửa PO ở Quản lý PO trước để không lệch doanh số, giá vốn.")
                        else:
                            from crm_recovery_ui import quick_delete
                            st.html("""<style>
                            [data-testid="stPopoverBody"]:has(.st-key-qh_delete_compact) {
                                box-sizing: border-box;
                                width: min(228px, calc(100vw - 32px)) !important;
                                max-width: calc(100vw - 32px) !important;
                                min-width: 0 !important;
                                max-height: 75vh;
                                overflow: auto;
                                padding: 8px !important;
                            }
                            .st-key-qh_delete_compact { gap: 4px !important; }
                            .st-key-qh_delete_compact p { overflow-wrap: anywhere; }
                            .st-key-qh_delete_compact [data-testid="stMarkdownContainer"] p { margin: 0; }
                            </style>""")
                            _q_delete_box = _q_more_h.container(key="qh_delete_compact")
                            quick_delete(st, _raw_supabase, _qd_me, verify_password,
                                         lambda c=_qd_c, q=_qd_q: (recovery_invalidate(), clear_deleted_quote_cache(c, q)),
                                         f"qh_delete_{sel_quote_hist}", "quote", f"báo giá {_qd_q} · {_qd_c}",
                                         {"quotes": [{"customer": _qd_c, "quote_no": _qd_q, "date": _qd_d}]},
                                         note="Chỉ xoá phiên bản này (bản -R khác giữ nguyên); kết quả trượt / chờ chỉ xoá khi không còn bản nào. "
                                              "Tự lưu bản chụp, khôi phục ở 🗂 Lịch sử báo giá › ↩ Khôi phục báo giá đã xoá.",
                                         box=_q_delete_box, compact=True)
                    else:
                        _q_more_h.button("🗑 Xoá báo giá", key=f"qh_delete_locked_{sel_quote_hist}", disabled=True)
                        _q_more_h.caption(f"🔒 Chỉ Sales phụ trách khách {_qd_c} hoặc Giám đốc được xoá báo giá này.")

                    # Bảng chi tiết lấy thẳng từ DB (config_data.full_data) -> không phụ thuộc file trên Drive nữa
                    if full_data:
                        _quick_open = _qh_edit_col.button("✏️ Sửa nhanh", key="qh_quick_edit", width="content",
                                                         help="Mở bảng tính để sửa ngay. Bấm Lưu để tạo phiên bản mới.")
                        clone_history = _qh_clone_col.button("📋 Nhân bản", key="btn_clone_old_quote", width="content")
                        df_full = pd.DataFrame(full_data)
                        show_cols = [c for c in ["No", "Item code", "Item name", "Specs", CAT_COL, "Q'ty", "Buying price(RMB)", "Buying price(VND)", "AP price(VND)",
                                                 LIST_COL, "Unit price(VND)", "Total price(VND)", "Profit(VND)", "Profit(%)", "Supplier", "Leadtime"] if c in df_full.columns]
                        # Chọn item TRÚNG PO -> Quản lý PO: giữ cấu hình và giá của đúng phiên bản báo giá này
                        try: _oc_idx = quote_outcomes_index(fetch_all_rows("crm_quote_outcomes"))
                        except Exception: _oc_idx = {}
                        _qb, _qc = quote_base(hist_row["quote_no"]), safe_str(hist_row["customer"]).lower()
                        _ocs = [_oc_idx.get((_qc, _qb, quote_item_key(it.get("Item code"), it.get("Item name"), it.get("Specs")))) for it in full_data]
                        _can_history_cost = can("see_cost")
                        _pick = df_full[[c for c in show_cols if _can_history_cost or not c.startswith("Buying price(")]].copy()
 
                        _sts = [outcome_state(o, hist_row.get("date")) for o in _ocs]
                        _nw = _sts.count("won")
                        _pick.insert(0, "Trạng thái", [outcome_label(o, hist_row.get("date"), batch=_nw > 0) for o in _ocs])
                        # PO nhiều đợt: chỉ tick sẵn item đang CHỜ (chưa trúng / chưa trượt) -> đợt sau chọn phần còn lại; item hết hạn vẫn tick tay được
                        _pick.insert(0, "Chọn", [x == "pending" for x in _sts])
                        _nl = _sts.count("lost") + _sts.count("expired")
                        _history_summary_bar.caption(f"{len(_ocs)} item · ✅ trúng {_nw} · ❌ trượt {_nl} · ⏳ chờ PO {len(_ocs) - _nw - _nl}")
                        # Native numeric money cells keep thousands separators after every edit.
                        _history_money_cols = [c for c in ("Buying price(RMB)", "Buying price(VND)", "AP price(VND)", LIST_COL,
                                                            "Unit price(VND)", "Total price(VND)", "Profit(VND)") if c in _pick.columns]
                        for _c in _pick.columns:
                            if _c in _history_money_cols:
                                _pick[_c] = _pick[_c].apply(local_parse_money).astype(float)
                            elif _c != "Chọn": _pick[_c] = _pick[_c].apply(lambda v: (f"{int(v):,}" if float(v).is_integer() else f"{v:,.2f}")
                                                                           if isinstance(v, (int, float)) and not isinstance(v, bool) else safe_str(v))
                        _history_money_cfg = {c: st.column_config.NumberColumn(c, format="localized") for c in _history_money_cols}
                        if _can_history_cost and not config_loaded.get("full_data"):
                            from erp_quote_import_cost import is_inventory_history, matched_import_costs, needs_stock_reference
                            _import_rows = [r for r in hist_rows.to_dict("records")
                                            if safe_str(r.get("item_code")) or safe_str(r.get("item_name"))]
                            if len(_import_rows) == len(_pick) and any(is_inventory_history(r) for r in _import_rows):
                                _legacy_mask = [is_inventory_history(r) for r in _import_rows]
                                for _currency in ("RMB", "VND"):
                                    _cost_col = f"Buying price({_currency})"
                                    if _cost_col in _pick:
                                        _pick[_cost_col] = _pick[_cost_col].mask(_pick[_cost_col].eq(0) & _legacy_mask)
                                if any(needs_stock_reference(r) for r in _import_rows):
                                    try:
                                        _stock_query = supabase.table("crm_purchases").select(
                                            "customer,po_no,po_date,hev_code,item_code,specs,qty,po_unit_price_vnd,"
                                            "buying_price_rmb,buying_price_vnd,exchange_rate"
                                        ).eq("customer", _qd_c).eq("po_no", _qd_q).eq("po_date", _qd_d[:10]).limit(1000)
                                        _stock_exact = _stock_query.execute().data or []
                                        _stock_costs = matched_import_costs(_import_rows, _stock_exact if len(_stock_exact) < 1000 else [])
                                    except Exception:
                                        _stock_costs = []
                                    if any(_stock_costs):
                                        for _currency in ("RMB", "VND"):
                                            _ref_label = f"Giá kho đối chiếu ({_currency})"
                                            _pick[_ref_label] = [r.get("buying_price_" + _currency.lower()) or None for r in _stock_costs]
                                            _history_money_cfg[_ref_label] = st.column_config.NumberColumn(
                                                _ref_label, format="localized", help="Dòng Kho trùng giao dịch; không phải giá đã lưu trong báo giá.")
                                    st.caption("Ô giá mua trống: báo giá nhập cũ không lưu giá mua. Giá kho đối chiếu, nếu có, hiển thị riêng và không thay đổi số liệu báo giá.")
                        _pick_ed = st.data_editor(_pick, hide_index=True, width="stretch", key=f"qh_pick_{sel_quote_hist}",
                                                  disabled=[c for c in _pick.columns if c != "Chọn"],
                                                  column_config={**_history_money_cfg, "Supplier": st.column_config.SelectboxColumn("Supplier", options=supplier_options(_pick["Supplier"])),
                                                                 "Chọn": st.column_config.CheckboxColumn("☐ Chọn", help="Item trúng PO (hoặc để đánh dấu trượt)"),
                                                                 "Trạng thái": st.column_config.TextColumn("Trạng thái", width="medium"),
                                                                 "Q'ty": st.column_config.TextColumn("Q'ty PO", help="Sửa nếu SL trên PO khác báo giá")})
                        _sel_lines = [i for i, v in enumerate(_pick_ed["Chọn"].tolist()) if is_true(v)]
                        _qa = qa_cfg(); _qa_st = QA.status(full_data, _qa, qa_approvals(), safe_str(hist_row["customer"]), safe_str(hist_row["quote_no"]))
                        _qa_lock = bool(_qa_st) and not QA.can_send(full_data, _qa, qa_approvals(), safe_str(hist_row["customer"]), safe_str(hist_row["quote_no"]), CURRENT_USER.get("role", ""))
                        if _qa_st == QA.REJECTED:
                            _qa_d = QA.decision(qa_approvals(), safe_str(hist_row["customer"]), safe_str(hist_row["quote_no"]), QA.content_sig(full_data)) or {}
                            st.error(f"❌ Giám đốc TỪ CHỐI báo giá này ({safe_str(_qa_d.get('decided_by'))}): {safe_str(_qa_d.get('reason'))} – sửa giá rồi lưu lại để gửi duyệt.")
                        elif _qa_st == QA.PENDING: st.warning(qa_block_msg(full_data, _qa))
                        elif _qa_st == QA.APPROVED: st.caption("✅ Báo giá lãi thấp đã được Giám đốc duyệt.")
                        # 22/11 khung tiến độ dọc (anh Alex chọn): chỉ đọc trạng thái đã có (_qa_st, _sts, _ocs), không tính lại
                        import erp_ui_kit as UIK
                        _q_pos = sorted({safe_str((o or {}).get("po_no")) for o, x in zip(_ocs, _sts) if x == "won" and safe_str((o or {}).get("po_no"))})
                        _q_wait = len(_sts) - _nw - _nl
                        with _q_tl_box: UIK.timeline(st, "Tiến độ báo giá", [
                            ("Đã lưu báo giá", safe_str(hist_row.get("date")), "done"),
                            ("Giám đốc duyệt (lãi thấp)", {QA.PENDING: "Chờ duyệt", QA.APPROVED: "Đã duyệt", QA.REJECTED: "Bị từ chối"}.get(_qa_st, "Không cần duyệt"),
                             {QA.PENDING: "doing", QA.APPROVED: "done", QA.REJECTED: "bad"}.get(_qa_st, "na")),
                            ("Trúng / Trượt", f"Trúng {_nw} · trượt {_nl} · chờ {_q_wait}", "done" if not _q_wait else "doing" if _nw or _nl else "todo"),
                            ("Thành PO", ", ".join(_q_pos), "done" if _q_pos else "todo")], horizontal=True)
                        _pb = st.container(key="qh_footer_actions", horizontal=True, vertical_alignment="center", gap="small")
                        _can_decide = bool(_sel_lines) and all(_sts[i] in ("pending", "expired") for i in _sel_lines)
                        _can_order = bool(_sel_lines) and all(_sts[i] != "lost" for i in _sel_lines)
                        _go_po = _can_decide and not _qa_lock and _pb.button(f"📤 ĐƠN BÁN: chuyển {len(_sel_lines)} item sang PO khách", key="btn_qh_to_po", type="primary", 
                                            help="Đơn bán (PO khách) cho công đoạn sau: giá bán theo báo giá này, "
                                                                          "giá mua gần nhất trong Kho; lưu PO -> item TRÚNG")
                        _go_ncc = _can_order and _pb.button(f"🏭 ĐƠN MUA: đặt NCC {len(_sel_lines)} item", key="btn_qh_to_ncc", 
                                             help="Đơn mua (order cho nhà cung cấp): giá mua gần nhất trong Kho, tách theo từng NCC")
                        _can_reset = can("danger") and any(_ocs[i] for i in _sel_lines)
                        _po_no_q = ""
                        if _can_order or _can_reset:
                            _more_history = _pb.popover("Thao tác khác")
                            if _can_order:
                                _po_no_q = _more_history.text_input("Số PO khách (nếu có)", key=f"qh_pono_{sel_quote_hist}")
                        # Ghi TRÚNG ngay theo số PO khách, không cần tạo đơn (PR #45)
                        if _can_decide and not _qa_lock and _more_history.button(f"✅ Ghi TRÚNG ({len(_sel_lines)})", key="btn_qh_won", disabled=not _po_no_q.strip(),
                                      help="Nhập Số PO khách rồi bấm: item đã chọn -> trạng thái TRÚNG"):
                            _wd = pd.DataFrame([{"_quote_no": safe_str(hist_row["quote_no"]), "Item code": safe_str(full_data[i].get("Item code")),
                                                 "Item name": safe_str(full_data[i].get("Item name")), "SPECS": safe_str(full_data[i].get("Specs")),
                                                 "Q'ty": local_parse_money(_pick_ed.iloc[i]["Q'ty"]) or local_parse_money(full_data[i].get("Q'ty"))}
                                                for i in _sel_lines if i < len(full_data)])
                            _n = record_quote_wins(safe_str(hist_row["customer"]), _po_no_q.strip(), _wd, CURRENT_USER["username"])
                            st.toast(f"Đã ghi {_n} item TRÚNG · PO {_po_no_q.strip()}", icon="✅"); st.rerun()
                        if _can_decide:
                            with _more_history.expander(f"❌ Đánh dấu trượt ({len(_sel_lines)})", expanded=False):
                                _lr = st.selectbox("Lý do", LOST_REASONS, key="qh_lost_reason")
                                _ln = st.text_input("Ghi chú (tùy chọn)", key="qh_lost_note")
                                if st.button("Xác nhận TRƯỢT", key="btn_qh_lost", type="primary"):
                                    _have = quote_outcomes_index(fetch_all_rows("crm_quote_outcomes"))
                                    for i in _sel_lines:
                                        it = full_data[i] if i < len(full_data) else {}
                                        k = quote_item_key(it.get("Item code"), it.get("Item name"), it.get("Specs"))
                                        rec = {"quote_no": _qb, "quote_rev": safe_str(hist_row["quote_no"]), "customer": safe_str(hist_row["customer"]),
                                               "item_key": k, "item_code": safe_str(it.get("Item code")), "item_name": safe_str(it.get("Item name")),
                                               "status": "lost", "reason": _lr, "note": _ln.strip(), "po_no": "", "qty": 0,
                                               "updated_by": CURRENT_USER["username"], "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M")}
                                        old_o = _have.get((_qc, _qb, k))
                                        if old_o: db_update("crm_quote_outcomes", rec, "id", old_o.get("id"))
                                        else: db_insert("crm_quote_outcomes", [rec])
                                    st.toast(f"Đã ghi {len(_sel_lines)} item TRƯỢT ({_lr})", icon="❌"); st.rerun()
                        if _can_reset and pw_button("↩️ Bỏ trạng thái", "btn_qh_reset_oc", _more_history,
                                                                         help="Đưa item đã chọn về 'Chờ PO' (đánh dấu nhầm)"):
                            ids = [_ocs[i].get("id") for i in _sel_lines if _ocs[i] and _ocs[i].get("id") is not None]
                            if ids: supabase.table("crm_quote_outcomes").delete().in_("id", ids).execute()
                            st.rerun()
                        if (_go_po or _go_ncc) and _sel_lines:
                            _lines = []
                            for i in _sel_lines:
                                it = full_data[i] if i < len(full_data) else {}
                                _lines.append({"code": safe_str(it.get("Item code")), "name": safe_str(it.get("Item name")), "specs": safe_str(it.get("Specs")),
                                               "replacement": safe_str(it.get(PO_REPLACEMENT_COL)),
                                               "qty": local_parse_money(_pick_ed.iloc[i]["Q'ty"]) or local_parse_money(it.get("Q'ty")) or 1.0,
                                               "unit_price": local_parse_money(it.get("Unit price(VND)")),
                                               "codes": ({"code2": safe_str(it.get("Item code 2"))} if safe_str(it.get("Item code 2")) else {}),
                                               "leadtime": safe_str(it.get("Leadtime")), "customer": safe_str(hist_row["customer"]),
                                               "po_no": _po_no_q.strip(), "ocr": False})
                            st.session_state["_po_from_quote"] = {"customer": safe_str(hist_row["customer"]), "quote_no": safe_str(hist_row["quote_no"]),
                                                                  "po_no": _po_no_q.strip(), "lines": _lines, "open_parts": bool(_go_ncc)}
                            st.session_state["_pending_nav"] = "Quản lý PO"
                            st.rerun()
                        if _quick_open or clone_history:
                            reset_editor(record_mode(config_loaded.get("quote_type") or hist_row.get("quote_type")))
                            if clean_config_for_ui:
                                if sel_quote_hist != st.session_state.get('loaded_quote_id') or 'params' not in config_loaded:
                                    for k in ["end", "buy", "tax", "vat", "pay", "mgmt", "trans", "rate", "cit"]:
                                        v = str(clean_config_for_ui.get(k, "" if k == "rate" else f"{CIT_DEFAULT:g}" if k == "cit" else 0))
                                        if k == "rate" and v in ("0", "0.0"): v = ""
                                        st.session_state[f"pct_{k}"] = v
                                        st.session_state[f"input_{k}"] = v
                                        if k == "tax": st.session_state["_q_tax_seen"] = local_parse_money(v)   # giữ % thuế NK từng dòng của báo giá cũ
                                    for k in ("hqm", "vatr"):   # 17/11: M, R của báo giá cũ (chưa có -> mặc định 5 / 0)
                                        st.session_state[f"pct_{k}"] = st.session_state[f"input_{k}"] = f"{to_float(clean_config_for_ui.get(k, HQ_PCT_DEFAULT[k])):g}"
                                    st.session_state.loaded_quote_id = sel_quote_hist
                            df_load = df_full.drop(columns=[c for c in ["Profit_Pct_Raw"] if c in df_full.columns])
                            if "Select" not in df_load.columns: df_load.insert(0, "Select", False)
                            df_load["Select"] = False
                            st.session_state.quote_df = quote_nego_load(df_load.reset_index(drop=True))
                            quote_restore_costs(config_loaded)
                            # Số BG + khách + pháp nhân + bảo hành của bản cũ -> lưu lại = bản sửa đổi của CHÍNH báo giá này (không thành báo giá mới)
                            _hc = safe_str(hist_row["customer"])
                            saved_number = safe_str(hist_row["quote_no"])
                            saved_prefix = f"QUOTE_{safe_fname(hist_row['customer'])}-"
                            display_name = (quote_base(saved_number)[len(saved_prefix):]
                                            if saved_number.startswith(saved_prefix) else saved_number)
                            st.session_state["_pending_q_no"] = "" if clone_history else display_name
                            saved_day = parse_quote_business_date(config_loaded.get("quote_date")) or parse_quote_business_date(hist_row.get("date"))
                            st.session_state["_pending_q_issue_date"] = (saved_day if not clone_history else None) or vn_now().date()
                            st.session_state["_pending_q_cust"] = _hc; st.session_state["_q_cfg_cust"] = _hc   # giữ cấu hình phí của bản này
                            st.session_state["_pending_q_entity"] = config_loaded.get("entity") if config_loaded.get("entity") in ENTITIES else ""
                            st.session_state["_pending_q_warranty"] = config_loaded.get("warranty") or WARRANTY_DEFAULT
                            if config_loaded.get("code_labels"): st.session_state["quote_code_labels"] = config_loaded["code_labels"]
                            st.session_state.show_review = False
                            st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1
                            _back_to_quote_history()
                            go("editor", "history")
                            if clone_history:
                                st.toast(f"Đã nhân bản {hist_row['quote_no']} thành báo giá mới.", icon="📋")
                            else:
                                st.toast(f"Đã mở {hist_row['quote_no']} để sửa – bấm 💾 LƯU rồi chọn ghi đè hoặc tạo phiên bản mới", icon="📝")
                            st.rerun()
                    else:
                        # Báo giá rất cũ không có full_data: hiển thị các dòng log trong DB
                        cols_log = [c for c in ["item_code", "item_name", "specs", "qty", "unit_price", "total_price_vnd", "profit_vnd"] if c in hist_rows.columns]
                        if "category" in hist_rows.columns:
                            cols_log.insert(3, "category")
                        st.dataframe(hist_rows[cols_log].rename(columns={"category": CAT_COL}), width="stretch", hide_index=True)
                        q_no, cust = safe_str(hist_row['quote_no']), safe_str(hist_row['customer'])
                        fid, fname, pid = search_file_in_drive_by_name(f"HIST_{q_no}_{cust}")
                        if fid and st.button(f"📥 Tải file chi tiết trên Drive: {fname}"):
                            fh = download_from_drive(fid)
                            if fh:
                                if fname.lower().endswith('.csv'): st.dataframe(pd.read_csv(fh), width="stretch")
                                else: st.dataframe(pd.read_excel(fh), width="stretch")
                try: _qd_snaps = _list_backups(("quote",)) if CURRENT_USER.get("role") == "Giám đốc" and not sel_quote_hist else []
                except Exception: _qd_snaps = []
                if _qd_snaps:   # chỉ ở màn danh sách, chỉ khi thật sự có bản chụp chưa khôi phục (không chiếm chỗ)
                    with st.expander(f"↩ Khôi phục báo giá đã xoá ({len(_qd_snaps)} bản chụp)", expanded=False):
                        from crm_recovery_ui import render_restore
                        render_restore(st, _raw_supabase, safe_str(CURRENT_USER.get("username")), verify_password, recovery_invalidate,
                                       "qh_restore", ("quote",), _list_backups)
            else:
                if st.session_state.get("qh_sel"):
                    _back_to_quote_history()
                    st.rerun()
                st.caption("Chưa có lịch sử.")
        return


    # 3. INPUTS CHÍNH
    if st.session_state.get("_pending_q_no") is not None: st.session_state["q_no"] = st.session_state.pop("_pending_q_no")   # "" = Làm mới xoá số BG
    if "q_input_source" in st.session_state:   # rerun trước khi radio được vẽ -> Streamlit dọn state widget, nguồn tự về Nhập tay
        st.session_state["q_input_source"] = st.session_state["q_input_source"]
    if st.session_state.get("_pending_q_cust"): st.session_state["q_cust"] = st.session_state.pop("_pending_q_cust")
    for _k in ("q_entity", "q_warranty", "q_issue_date"):  # nạp đúng ngày, pháp nhân và bảo hành của nháp/bản cũ
        if f"_pending_{_k}" in st.session_state: st.session_state[_k] = st.session_state.pop(f"_pending_{_k}")
    if st.session_state.get("q_warranty") not in WARRANTY_OPTS: st.session_state["q_warranty"] = WARRANTY_DEFAULT
    # FOCUS: dòng thông tin cũ (khung viền riêng) -> chip gọn trên thanh trên; nút ⚙ mở khung Thông tin & Công thức như cũ
    _editor_info = _q_top_info
    _editor_summary = _editor_info.container(width="content", key="q_focus_chips")
    # 28/11 anh Alex: bật/tắt khung NGAY TRÊN TRÌNH DUYỆT (lớp html.apl-q-open), KHÔNG chạy lại app.
    # JS chặn click nút ở pha capture trước Streamlit; nút Python chỉ là dự phòng khi JS chưa nạp.
    if _editor_info.button("⚙ Cấu hình", key="q_editor_settings_toggle", help="Sửa thông tin & Công thức: pháp nhân, khách, tên báo giá, bảo hành, chi phí, công thức giá"):
        st.session_state["_q_settings_flip"] = st.session_state.get("_q_settings_flip", 0) + 1
    # Keep widgets mounted even when closed: no widget cleanup or calculation changes.
    _editor_settings = st.container(border=True, key="q_editor_full_settings")
    st.markdown("<style>html:not(.apl-q-open) .st-key-q_editor_full_settings{display:none!important}</style>", unsafe_allow_html=True)
    import streamlit.components.v1 as _qh_settings_components
    _qh_settings_components.html(r"""<script>
(() => {
  const w = window.parent, d = w.document, root = d.documentElement, marker = "__aplQuoteSettingsToggle";
  const flip = __FLIP__;
  if (flip && w.__aplQFlip !== flip) { w.__aplQFlip = flip; root.classList.toggle("apl-q-open"); }
  if (w[marker]) w[marker]();
  const panel = () => d.querySelector(".st-key-q_editor_full_settings");
  const isOpen = () => root.classList.contains("apl-q-open");
  const onToggle = e => e.target && e.target.closest && e.target.closest(".st-key-q_editor_settings_toggle, .st-key-q_focus_chips");
  const portal = '[data-baseweb="popover"],[data-baseweb="menu"],[role="listbox"],[role="option"],[data-testid="stPopoverBody"]';
  const onClick = e => {
    if (!e.isTrusted || !e.target || !e.target.closest) return;
    if (onToggle(e)) { e.preventDefault(); e.stopImmediatePropagation(); root.classList.toggle("apl-q-open"); return; }
    if (!isOpen() || !panel()) return;
    if (panel().contains(e.target) || e.target.closest(portal)) return;
    w.setTimeout(() => root.classList.remove("apl-q-open"), 80);   // để ô đang gõ blur/commit xong
  };
  const onKey = e => { if (isOpen() && e.key === "Escape" && !e.repeat) root.classList.remove("apl-q-open"); };
  w.addEventListener("click", onClick, true);
  d.addEventListener("keydown", onKey, true);
  w[marker] = () => { w.removeEventListener("click", onClick, true); d.removeEventListener("keydown", onKey, true); };
})();
</script>""".replace("__FLIP__", str(int(st.session_state.get("_q_settings_flip", 0)))), height=0)

    _q_has_cust = bool(safe_str(state.get("q_cust")))
    if _q_has_cust:
        c0, c1, c_id, c2, c_w = _editor_settings.columns([1.2, 2.2, 1, 2.5, 1.2], vertical_alignment="bottom")
    else:
        c0, c1, c2, c_w = _editor_settings.columns([1.2, 2.2, 2.5, 1.2], vertical_alignment="bottom")
        c_id = None
    # Pháp nhân: chọn NGAY TỪ ĐẦU (user 24/10) – quyết định form báo giá + tiền tố số BG; khách nào cũng báo được bằng PN nào
    # Pháp nhân KHÔNG bắt buộc khi làm báo giá (user 26/10): chọn khách là đủ để khớp mã / SKU / NCC; pháp nhân chỉ quyết định form + tiền tố số BG khi xuất
    entity = c0.selectbox("Pháp nhân", [""] + ENTITIES, key="q_entity", help="Không bắt buộc khi làm báo giá. Chọn khi xuất: dùng mẫu báo giá của pháp nhân này")
    cust_db = load_data("crm_customers")
    cust_opts = [""] + (cust_db["short_name"].astype(str).tolist() if not cust_db.empty and "short_name" in cust_db.columns else [])
    cust_name = c1.selectbox("Chọn Khách Hàng", cust_opts, key="q_cust")
    customer_code = safe_str(customer_info(cust_name).get("cust_code")) if cust_name else ""
    st.session_state["q_customer_code"] = customer_code
    if c_id is not None:
        _q_code_html = _esc(customer_code) if customer_code else '<i style="font-weight:400;opacity:.7">Chưa có mã</i>'
        c_id.markdown('<div title="Mã định danh trong Master data, tự cập nhật khi chọn khách hàng." style="display:flex;flex-direction:column;gap:4px;margin-bottom:14px">'
                      '<span style="font-size:14px;opacity:.8">Mã khách hàng</span>'
                      '<span style="min-height:38px;display:flex;align-items:center;font-weight:700">' + _q_code_html + '</span></div>',
                      unsafe_allow_html=True)
    if not st.session_state.quote_df.empty:
        st.session_state.quote_df["Mã khách hàng"] = customer_code
    typed_name = c2.text_input("Tên báo giá tự đặt", key="q_no",
                              help="Nhập tên báo giá. App tự thêm tên khách hàng và phiên bản.").strip()
    quote_no = quote_export_stem(cust_name, typed_name) if cust_name and typed_name else typed_name
    warranty = c_w.selectbox("🛡 Bảo hành", WARRANTY_OPTS, key="q_warranty", help="In trên báo giá gửi khách; lưu cùng lịch sử báo giá")

    quote_day = _editor_settings.date_input(
        "Ngày báo giá", value=vn_now().date(), format="DD/MM/YYYY", key="q_issue_date",
        help="Ngày in trên báo giá và dùng để lưu thư mục Drive, không phải ngày thao tác.",
    )

    def suggest_quote_no():
        prefix = f"BG{vn_now().strftime('%y%m%d')}-"
        used = [safe_str(r.get("quote_no")) for t in ("crm_quotations_log", "crm_quote_drafts") for r in fetch_all_rows(t)]   # cả số đang làm dở của người khác
        names = [quote_base(q) for q in used]
        suffixes = [name.rsplit(prefix, 1)[-1] for name in names
                    if name.startswith(prefix) or (name.startswith("QUOTE_") and f"-{prefix}" in name)]
        nums = [int(suffix) for suffix in suffixes if suffix.isascii() and suffix.isdigit()]
        return f"{prefix}{(max(nums) + 1) if nums else 1:02d}"

    if _q_more.button("🔢 Số tự động", help="Tạo số báo giá BGyymmdd-NN chưa dùng"):
        st.session_state["_pending_q_no"] = suggest_quote_no(); st.rerun()
    with _q_more.expander("＋ KH mới", expanded=False):
        with st.form("quote_new_customer", border=False, enter_to_submit=False):
            nk_short = st.text_input("Tên viết tắt *", key="nk_short")
            nk_name = st.text_input("Tên công ty", key="nk_name")
            nk_term = st.text_input("Payment term (ngày)", value="30", key="nk_term")
            save_customer = st.form_submit_button("💾 Lưu khách hàng", key="btn_nk_save")
        if save_customer:
            short = nk_short.strip()
            if not short: st.error("Nhập tên viết tắt!")
            elif short.upper() in [c.strip().upper() for c in cust_opts if c]: st.error(f"Khách '{short}' đã có!")
            elif pay_term_error(nk_term): st.error(f"Chưa lưu: {pay_term_error(nk_term)}")
            else:
                db_insert("crm_customers", [{"short_name": short, "eng_name": nk_name.strip(), "vn_name": nk_name.strip(), "payment_term": nk_term.strip()}])
                st.session_state["_pending_q_cust"] = short
                st.rerun()
    def clear_working_quote():
        source = state.get("q_input_source", manual)
        delete_draft()
        reset_editor(quote_mode)
        state.q_input_source = source
        clear_quote_history_selection()

    _q_more_end.button("🗑 Xoá bảng đang làm",
                   help="Xóa các dòng, pháp nhân, khách hàng và số báo giá để bắt đầu lại",
                   on_click=clear_working_quote)

    def link_quote_df(df, kho=None):
        """Điền mã nội bộ của khách / SKU / NCC cho các dòng (từ Kho + mã đã học) – xem link_cust_info."""
        if df is None or df.empty or not cust_name: return df, 0
        recs = df.to_dict("records")
        n = link_cust_info(recs, cust_name, kho if kho is not None else load_data("crm_purchases").to_dict("records"),
                           fetch_all_rows("crm_item_aliases"), cust_db.to_dict("records") if not cust_db.empty else [])
        return (pd.DataFrame(recs) if n else df), n

    # Chọn khách -> tự nạp cấu hình phí lần báo giá gần nhất của khách đó (mỗi khách 1 cấu hình riêng)
    if cust_name and st.session_state.get("_q_cfg_cust") != cust_name:
        st.session_state["_q_cfg_cust"] = cust_name
        st.session_state.quote_df, _n_link = link_quote_df(st.session_state.quote_df)    # đã có dòng rồi mới chọn khách -> tự link luôn
        if _n_link:
            st.session_state["_q_match_msg"] = f"🔗 Đã tự điền mã nội bộ / SKU / NCC của {cust_name} cho {_n_link} dòng."
            st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1
        logs = [r for r in fetch_all_rows("crm_quotations_log") if safe_str(r.get("customer")).lower() == cust_name.lower() and r.get("config_data")]
        logs.sort(key=lambda r: (safe_str(r.get("date")), safe_str(r.get("history_id"))), reverse=True)
        for r in logs:
            try: cfgp = json.loads(r["config_data"]).get("params", {})
            except Exception: cfgp = {}
            if cfgp:
                v2 = json.loads(r["config_data"]).get("vat_mode") == "buy"   # cấu hình cũ: VAT tính trên giá bán -> không dùng lại
                for k in ["end", "buy", "tax", "vat", "pay", "mgmt", "trans", "rate", "cit"]:
                    if k == "vat" and not v2: continue
                    v = str(cfgp.get(k, "" if k == "rate" else f"{CIT_DEFAULT:g}" if k == "cit" else 0))
                    if k == "rate" and v in ("0", "0.0"): v = ""
                    if k == "vat": v = vat_opt(v)
                    st.session_state[f"pct_{k}"] = v; st.session_state[f"input_{k}"] = v
                for k in ("hqm", "vatr"):
                    if k in cfgp: st.session_state[f"pct_{k}"] = st.session_state[f"input_{k}"] = f"{to_float(cfgp[k]):g}"
                st.session_state["_q_cfg_msg"] = f"📊 Đã nạp cấu hình phí của lần báo giá gần nhất cho {cust_name} ({safe_str(r.get('quote_no'))})."
                break
        if not any(json.loads(x["config_data"]).get("vat_mode") == "buy" for x in logs[:1] if x.get("config_data")):
            # Chưa có cấu hình VAT kiểu mới: khách chế xuất -> mặc định 10% (VAT đầu vào không lấy lại được = chi phí); khách thường -> 0%
            v = "10" if is_epe_customer(cust_name) else "0"
            st.session_state["pct_vat"] = v; st.session_state["input_vat"] = v
    if st.session_state.get("_q_cfg_msg"): st.toast(st.session_state.pop("_q_cfg_msg"), icon="📊")

    apply_all_costs = False
    # Cấu hình chi phí + Công thức giá: 2 nút XỔ XUỐNG gọn 1 hàng bên phải (user 26/10, kiểu menu ☰) – tóm tắt phí hiện bên trái
    _applied_costs = st.session_state.get(f"_quote_cost_profile_{quote_mode}", {}).get("params", {})
    def _cost_value(field):
        if (_applied_costs and not st.session_state.get("q_apply_costs")
                and not st.session_state.get("_q_restore_costs")
                and st.session_state.get("_q_cost_customer") == cust_name):
            return _applied_costs.get(field, 0)
        return local_parse_money(st.session_state.get(f"input_{field}", st.session_state.get(f"pct_{field}", "0")))
    _cost_summary = f"Thuế NK {_cost_value('tax'):g}% · VAT {_cost_value('vat'):g}%"
    _rate_summary = _cost_value("rate")
    _cost_summary += f" · RMB {_rate_summary:g}" if _rate_summary else " · Tỷ giá theo kho"
    # FOCUS: cùng nội dung dòng tóm tắt cũ, hiện thành tên báo giá + chip (rê chuột xem đủ)
    _q_top_title.html(f'<div class="q-focus-title" title="{_esc(quote_no or "Chưa có số BG")}"><span>BÁO GIÁ · {_esc(re.sub(r"^[^A-Za-zÀ-ỹ]+", "", quote_mode).upper())}</span>'
                      f'<b>{_esc(quote_no or "Báo giá mới")}</b></div>')
    _q_chip = lambda label, value, tip="", warn=False: (f'<span class="q-chip{" q-chip-w" if warn else ""}" title="{_esc(tip or label)}">'
                                                         f'<i>{_esc(label)}</i>{_esc(value)}</span>')
    _q_rate_txt = f"{_rate_summary:g}" if _rate_summary else "theo kho"
    _editor_summary.html('<div class="q-chips">'
                         + _q_chip("Khách", cust_name or "Chưa chọn", f"Khách hàng · mã {customer_code or '—'} · Pháp nhân {entity or 'chưa chọn'} · Bảo hành {warranty}", warn=not cust_name)
                         + _q_chip("VAT", f"{_cost_value('vat'):g}%", f"Thuế NK {_cost_value('tax'):g}% · VAT {_cost_value('vat'):g}%")
                         + _q_chip("RMB", _q_rate_txt, "Tỷ giá RMB")
                         + (_q_chip("Ngày", f"{quote_day:%d/%m/%Y}", "Ngày báo giá") if quote_day else "")
                         + '</div>')
    _cfg_bar = _editor_settings.container()
    # FOCUS 2: bỏ tiêu đề "Cấu hình chi phí & Công thức giá" (đè lên nhãn vùng "Chi phí"); 2 nhãn vùng Chi phí / Công thức giá đã đủ
    st.markdown("""<style>
    .st-key-q_editor_full_settings .st-key-q_cfg_box [data-testid="stWidgetLabel"],
    .st-key-q_editor_full_settings .st-key-q_cfg_box [data-testid="stWidgetLabel"] p {white-space:normal!important;overflow:visible!important;text-overflow:clip!important;}
    .st-key-q_editor_full_settings .st-key-q_cfg_box :is(.stButton,.stFormSubmitButton) button p {white-space:normal!important;}
    .st-key-q_editor_full_settings .st-key-q_cfg_box :is(.stButton,.stFormSubmitButton) button {height:auto!important;}
    .st-key-q_editor_full_settings .st-key-q_cfg_box [data-testid="stColumn"]:has(.q-zone-2) .stFormSubmitButton button {padding-inline:5px!important;}
    .st-key-q_editor_full_settings [data-testid="InputInstructions"] {display:none!important;}
    </style>""", unsafe_allow_html=True)
    with _cfg_bar, st.container(key="q_cfg_box"):   # 16/11 lần 2: anh Alex "giảm 50%" -> CSS gọn riêng khối này (.st-key-q_cfg_box)
        # 16/11 V2 anh Alex: LƯỚI thẳng hàng – trái 8 ô đơn vị (chi phí), phải Công thức giá + nút Apply cùng hàng.
        # gap=None + padding cột (CSS .st-key-q_cfg_box) -> ô rộng 2 đơn vị = đúng 2 ô 1 đơn vị => mép trên/dưới thẳng nhau.
        _qh_cost_left, _qh_formula_right = st.columns([7, 3], gap="medium")
        _qh_cost_left.html('<div class="q-zone-h q-zone-1">Chi phí</div>')
        _qh_formula_right.html('<div class="q-zone-h q-zone-2">Công thức giá</div>')
        # 28/11 anh Alex: gõ End user, Buyer… / công thức KHÔNG chạy lại app -> 2 st.form; chỉ bấm Apply (hoặc Enter) mới gửi 1 lần
        _qh_cost_form = _qh_cost_left.form("q_cost_form", border=False)
        _qh_formula_form = _qh_formula_right.form("q_formula_form", border=False, enter_to_submit=False)
        _r1 = list(_qh_cost_form.columns(4, gap="small", vertical_alignment="bottom")) + list(_qh_cost_form.columns(4, gap="small", vertical_alignment="bottom"))
        _r2 = _qh_cost_form.columns([1.2, 1, 1.3, 2], gap="small", vertical_alignment="bottom")
        _r3 = _qh_cost_form.columns([2, 1, 1], gap="small", vertical_alignment="bottom")
        _qh_f1, _qh_a1 = _qh_formula_form.columns([3, 2], gap="small", vertical_alignment="bottom")
        _qh_f2, _qh_a2 = _qh_formula_form.columns([3, 2], gap="small", vertical_alignment="bottom")
        _qh_f3, _qh_a3 = _qh_formula_form.columns([3, 2], gap="small", vertical_alignment="bottom")
        _cfg_rows = [(_qh_f1.container(key="q_z2_r1"), _qh_a1), (_qh_f2.container(key="q_z2_r2"), _qh_a2),
                     (_qh_f3.container(key="q_z2_r3"), _qh_a3)]
        _cfg_left = _qh_cost_left.container()
        with _cfg_left:
            cols = list(_r1[:8])
            keys = ["end", "buy", "pay", "mgmt", "tax", "vat", "trans"]
            labels = {"end": "End user %", "buy": "Buyer %", "tax": "Thuế NK %", "vat": "VAT %",
                      "pay": "Payback %", "mgmt": "Quản lý %", "trans": "Vận chuyển"}
            params = {}
            for i, k in enumerate(keys):
                default_val = st.session_state.get(f"pct_{k}", "0")
                if k == "vat":
                    # Chỉ để TỰ TÍNH giá & lợi nhuận (VAT đầu vào không lấy lại được = chi phí). Báo giá gửi khách luôn CHƯA gồm VAT.
                    if st.session_state.get("input_vat") not in VAT_OPTS: st.session_state["input_vat"] = vat_opt(default_val)
                    val = cols[i].selectbox(labels[k], VAT_OPTS, key="input_vat",
                                            help="Mặc định cho dòng mới. Từng dòng chọn lại 0/8/10% ở cột 'VAT %' trong bảng. Khách chế xuất thường 8% hoặc 10%; khách thường 0%.")
                else:
                    st.session_state.setdefault(f"input_{k}", str(default_val))
                    val = cols[i].text_input(labels[k], key=f"input_{k}",
                                             help="Chi phí vận chuyển cho mỗi dòng hàng." if k == "trans" else None)
                st.session_state[f"pct_{k}"] = val
                params[k] = local_parse_money(val)
            # 17/11 anh Alex: M (lãi giả định khai HQ, mặc định 5%) + R (VAT NK được khấu trừ, mặc định 0%) -> Thuế NK/VAT theo giá khai
            for _c, (k, lab, hlp) in zip(_r3[0].columns(2, gap="small"), (
                    ("hqm", "Lãi khai HQ %", "M: giá khai D = giá bán × (1 − M) / (1 + Thuế NK%). Thuế NK = D × Thuế%, VAT NK = (D + Thuế NK) × VAT%"),
                    ("vatr", "VAT khấu trừ %", "R: phần VAT NK được khấu trừ. 100 = không tính VAT vào chi phí; 0 = tính hết (mặc định)"))):
                st.session_state.setdefault(f"input_{k}", str(st.session_state.get(f"pct_{k}", "") or f"{HQ_PCT_DEFAULT[k]:g}"))
                val = _c.text_input(lab, key=f"input_{k}", help=hlp)
                st.session_state[f"pct_{k}"] = val
                params[k] = local_parse_money(val) if safe_str(val) else HQ_PCT_DEFAULT[k]
            r1, r2 = cols[7], _r2[0]
            st.session_state.setdefault("input_rate", str(st.session_state.get("pct_rate", "")))
            rate_in = r1.text_input("Tỷ giá RMB", key="input_rate", help="Để trống = lấy tỷ giá theo kho")
            st.session_state["pct_rate"] = rate_in
            params["rate"] = local_parse_money(rate_in)
            ROUND_OPTS = {"Không làm tròn": 0, "Làm tròn lên 100": 100, "Làm tròn lên 1.000": 1000, "Làm tròn lên 10.000": 10000}
            round_step = ROUND_OPTS[r2.selectbox("Làm tròn giá", list(ROUND_OPTS), key="q_round", format_func=lambda o: o.replace("Làm tròn lên", "Lên").replace("Không làm tròn", "Không"))]
            st.session_state.setdefault("input_cit", str(st.session_state.get("pct_cit", "") or f"{CIT_DEFAULT:g}"))
            cit_in = _r2[1].text_input("TNDN %", key="input_cit",
                                   help="Thuế TNDN được trừ vào Profit của báo giá sửa chữa & dịch vụ.")
            st.session_state["pct_cit"] = cit_in
            params["cit"] = local_parse_money(cit_in)
            st.session_state.setdefault("q_nondeduct", list(NONDEDUCT_DEFAULT))
            params["cit_on_sales"] = False
            if is_service:
                invoice_field = _r2[3].container(key="q_cfg_invoice")
                params["cit_on_sales"] = invoice_field.selectbox(
                    "Hóa đơn đầu vào", [False, True], key="q_cit_on_sales",
                    format_func=lambda missing: "Không có hóa đơn" if missing else "Có hóa đơn",
                    help="Có hóa đơn đầu vào: tính trên doanh thu trừ chi phí được trừ, đều chưa VAT. End user, Buyer, GAP và vận chuyển không được trừ. Không có hóa đơn đầu vào: tính trên doanh thu chưa VAT.")
                nondeduct = list(st.session_state["q_nondeduct"])
            else:
                nondeduct = _r2[3].multiselect("Chi không hóa đơn", list(NONDEDUCT_OPTS), key="q_nondeduct",
                                              help="Áp dụng cho ước tính TNDN trên báo giá hàng mới.")
            params["cit_on_profit"] = is_service and not params["cit_on_sales"]
            qdf_ = st.session_state.quote_df
            # Loại hàng (Machine / Spare part / Service...): mặc định cho dòng chưa chọn + nút áp cho tất cả; sửa từng dòng ở cột 'Loại hàng'
            lc1, lc2 = _r2[2], _r3[1]
            cat_default = lc1.selectbox("Loại hàng", PRODUCT_CATS, index=PRODUCT_CATS.index("Service" if is_service else "Spare part"),
                                        key=f"q_cat_default_{quote_mode}", help="Dùng cho dòng chưa chọn loại. Mặt hàng đã báo trước đây tự lấy loại cũ.")
            if not qdf_.empty and lc2.form_submit_button("↻ Áp mọi dòng", key="btn_cat_all", help=f"Đặt loại hàng '{cat_default}' cho tất cả dòng", width="stretch"):
                qdf_[CAT_COL] = cat_default
                st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1
                st.toast(f"Đã đặt loại hàng '{cat_default}' cho {len(qdf_)} dòng", icon="✅")
            apply_all_costs = _r3[2].form_submit_button("✓ Apply chi phí", width="stretch", key="q_apply_costs", type="primary",
                                        help="Tính lại tiền cho tất cả dòng trong bảng đang làm.")
            candidate_params = dict(params, round_step=round_step)
            profile_key = f"_quote_cost_profile_{quote_mode}"
            profile = st.session_state.get(profile_key)
            restore_costs = st.session_state.pop("_q_restore_costs", False)
            customer_changed = st.session_state.get("_q_cost_customer") != cust_name
            if apply_all_costs or profile is None or restore_costs or customer_changed:
                profile = {"params": candidate_params, "nondeduct": list(nondeduct)}
                st.session_state[profile_key] = profile
                st.session_state["_q_cost_customer"] = cust_name
            if apply_all_costs and not qdf_.empty:
                for k, col in {**LINE_PARAM_COLS, "tax": TAX_PCT_COL, "vat": "VAT %", "hqm": HQ_M_COL, "vatr": HQ_R_COL}.items():
                    qdf_[col] = float(candidate_params[k])
                if "Buying price(RMB)" in qdf_:
                    for idx, record in qdf_.iterrows():
                        if candidate_params.get("rate", 0) > 0:
                            if not safe_str(record.get("__rate_before_global")):
                                qdf_.at[idx, "__rate_before_global"] = to_float(record.get("Exchange rate"))
                            qdf_.at[idx, "Exchange rate"] = candidate_params["rate"]
                        elif safe_str(record.get("__rate_before_global")):
                            qdf_.at[idx, "Exchange rate"] = to_float(record.get("__rate_before_global"))
                st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1
            params = dict(profile["params"])
            if is_service:
                for key in ("cit", "cit_on_sales", "cit_on_profit"):
                    params[key] = candidate_params[key]
            nondeduct = list(profile["nondeduct"])
            round_step = params.get("round_step", 0)
            st.session_state["_q_costs_active"] = params
            if candidate_params != params:
                st.caption("Có thay đổi chưa áp dụng — bấm Apply để tính lại.")
        quote_options = st.container(key="q_cfg_toggles", horizontal=True, vertical_alignment="center", gap="small")
        vat_on = quote_options.toggle("VAT", key="q_vat_on", help="Bật: báo giá + file xuất có dòng VAT và Tổng gồm VAT. Tắt: chưa gồm VAT (như cũ).")
        vat_rate = st.session_state.get("q_vat_rate", "8")
        if vat_on:
            vat_rate = quote_options.selectbox("VAT ghi báo giá", ["8", "10"], key="q_vat_rate", format_func=lambda v: f"{v}%",
                                               label_visibility="collapsed", width=72)
        # 17/11 anh Alex: Remark bật/tắt như VAT & Nego – bật: cột Remark hiện trên bảng + Review + file báo giá; tắt: ẩn hết (giữ chữ đã gõ)
        # 18/11 anh Alex: Image bật/tắt như Remark – khách nào cần ảnh thì bật; bật lần đầu tự lấy ảnh từ Kho cho dòng chưa có ảnh
        if st.session_state.pop("_q_image_turn_on", False): st.session_state["q_image_on"] = True
        image_on = quote_options.toggle("Image", key="q_image_on", help="Bật: thêm cột ảnh sản phẩm vào bảng + Review + file báo giá (tự lấy ảnh từ Kho theo item; "
                              "tick dòng → 📷 upload ảnh tay). Tắt: ẩn khỏi bảng và file (ảnh đã gắn vẫn giữ).")
        remark_on = quote_options.toggle("Remark", key="q_remark_on", on_change=lambda: st.session_state.update(_q_remark_turned=True),
                               help="Bật: thêm cột Remark (ghi chú từng dòng) vào bảng báo giá và file gửi khách; dòng có nhãn Original / Copy mà Remark trống thì tự điền nhãn đó, "
                                    "chữ đã gõ không bị thay. Tắt: ẩn khỏi bảng và file.")
        nego_on = quote_options.toggle("Nego", key="q_nego_on",
                                help="Bật: thêm cột Nego price (giá sau giảm) ngay sau Unit price. Thành tiền, lãi, PO tính theo Nego; dòng để trống Nego = theo Unit price.")
        target_on = False
        if "TARGET_TYPE_COL" in globals():
            # 01/12 anh Alex: RFQ nhiều item -> tự khớp GIÁ TARGET (Master data) vào ô Giá target còn trống, khớp được thì tự bật cột
            if cust_name and fill_target_prices(st.session_state.quote_df, cust_name, st.session_state.setdefault("_q_tgt_done", set())):
                st.session_state["q_target_on"] = True
                st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1
            target_on = quote_options.toggle("Giá target", key="q_target_on",
                                      help="Bật để nhập giá target nội bộ và lưu để tra trong Kho hàng. Dòng khớp Master data › Giá target tự điền. Tắt để ẩn cột, giá đã nhập vẫn được giữ.")
        quote_options.toggle(PO_REPLACEMENT_COL, key="q_show_replacement",
                      help="Hiện cột mã thay thế dùng khi tạo PO nhà cung cấp. Tắt để ẩn cột và giữ mã đã nhập.")
        if can("see_cost"):   # 04/12 Hàng G: chỉ HIỆN/ẨN cột (cuối bảng); không áp cho mọi dòng, ẩn đi vẫn giữ số và tổng tiền
            quote_options.toggle("Hàng G", key="q_hang_g_on",
                                 help="Hiện cột Hàng G ở cuối bảng: bật riêng từng dòng + nhập tiền mua điều chỉnh cho cả dòng (VND). "
                                      "Tắt chỉ ẩn cột, dữ liệu từng dòng và tổng tiền giữ nguyên.")
        params = dict(params, vat_out=float(vat_rate) if vat_on else 0.0, nego=bool(nego_on), remark=bool(remark_on), image=bool(image_on), target_on=target_on)
        if image_on and not st.session_state.quote_df.empty:   # Image bật: dòng MỚI (chưa thử) tự lấy ảnh Kho 1 lần; ảnh đã gắn/đã bỏ giữ nguyên
            _qd = st.session_state.quote_df
            _new = [i for i in _qd.index if not safe_str(_qd.at[i, IMAGE_COL] if IMAGE_COL in _qd else "")
                    and not is_true(_qd.at[i, "__img_try"] if "__img_try" in _qd else False)]
            if _new:
                _qd, _n_img = quote_fill_images(_qd, _new)
                _qd.loc[_new, "__img_try"] = True
                st.session_state.quote_df = _qd
                st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1
                if _n_img: st.toast(f"Đã lấy {_n_img} ảnh từ Kho", icon="🖼")
        _remark_turned = st.session_state.pop("_q_remark_turned", False)
        if remark_on and not st.session_state.quote_df.empty:   # 23/12 anh Alex: bật Remark -> tự điền Original / Copy vào ô còn trống
            _qd = st.session_state.quote_df
            if "__row_id" not in _qd: _qd["__row_id"] = [uuid.uuid4().hex for _ in range(len(_qd))]
            st.session_state.quote_df, _filled = ORG.remark_frame(_qd, st.session_state, _remark_turned)
            if _filled: st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1
        if st.session_state.get("_q_nego_prev", False) != bool(nego_on):   # bật/tắt Nego -> tính lại thành tiền + lãi ngay
            st.session_state["_q_nego_prev"] = bool(nego_on)
            if not st.session_state.quote_df.empty:
                st.session_state.quote_df = quote_calculate(st.session_state.quote_df, params)
                st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1

    import math
    def round_price(v):
        """Làm tròn LÊN (không bao giờ làm giảm lợi nhuận)."""
        return math.ceil(v / round_step - 1e-9) * round_step if round_step and v > 0 else v

    def bump_editor():
        """Đổi key bảng sửa -> bỏ các ô sửa tay cũ, tránh đè lên kết quả công thức (lỗi 'ấn Apply không tác dụng')."""
        st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1

    # 4. NHẬP DỮ LIỆU: (a) Upload RFQ  (b) Thêm thủ công
    if st.session_state.get("_q_match_msg"): st.success(st.session_state.pop("_q_match_msg"))
    if "_q_reset_source" in st.session_state:
        st.session_state["q_input_source"] = st.session_state.pop("_q_reset_source")
    # 17/11 anh Alex (vừa 1 màn zoom 100%): Nhập tay|Import + "N hạng mục…" + Đủ cột chung 1 hàng (2 ô sau điền ở phần bảng bên dưới)
    st.markdown("""<style>
    .st-key-q_editor_summary_card, .st-key-q_src_row {background:var(--crm-glass-solid)!important;padding:6px 8px!important;}
    .st-key-q_src_row [data-testid="stHorizontalBlock"] {gap:4px!important;}
    .st-key-q_src_row [data-testid="stColumn"] {min-width:0!important;}
    .st-key-q_src_row button p, .st-key-q_src_row [data-testid="stMarkdownContainer"] p {white-space:normal!important;overflow:visible!important;text-overflow:clip!important;}
    </style>""", unsafe_allow_html=True)
    # FOCUS: hàng "Nhập tay | Import · N hạng mục · Chi phí · Matching · Tài chính · ☰" (khung viền riêng) -> rải lên thanh trên.
    # Chế độ xem Gọn / Chi phí / Đủ cột = 2 công tắc cũ (Đủ cột, Sửa chi phí từng dòng) gộp 1 nút chọn.
    _q_view_modes = {"Gọn": (False, False), "Chi phí": (False, True), "Đủ cột": (True, True)}
    st.session_state.setdefault("q_line_costs", False)
    st.session_state["q_view_mode"] = ("Đủ cột" if st.session_state.get("q_full_cols")
                                       else "Chi phí" if st.session_state.get("q_line_costs") else "Gọn")
    q_input_source = _q_top_src.radio("Nguồn dữ liệu", ["✍️ Nhập tay", "📥 Import Excel/CSV"], horizontal=True,
                                      key="q_input_source", label_visibility="collapsed",
                                      format_func=lambda o: "Nhập tay" if o.startswith("✍️") else "Import Excel")
    _q_src_cap = st.container(key="q_focus_srccap")   # dòng "N hạng mục · Đơn vị" cũ: tổng nay ở thanh tổng dưới bảng
    _q_cost_slot = None   # FOCUS: "N khoản chi phí" + "Tài chính" nay nằm ở thanh tổng dưới bảng (tạo trong render_quote_grid)
    _q_margin_slot = _q_top_warn
    _slot_q = _q_top_match
    _q_finance_slot = None
    _q_more_rows.caption("THAO TÁC DÒNG")
    _q_src_full = _q_more_rows.container(key="q_focus_rows_menu")
    _q_sel_slot = st.container(key="q_sel_slot")   # 28/11 anh Alex: tick dòng -> thanh 📋 / ↕ / 🗑 Xóa dòng (FOCUS: nổi giữa đáy màn hình)
    manual_source = q_input_source == "✍️ Nhập tay"
    workspace = (quote_mode, q_input_source)
    previous_workspace = st.session_state.get("_q_entry_context")
    loaded_workspace = st.session_state.pop("_q_loaded_workspace", False)
    if previous_workspace and previous_workspace != workspace and previous_workspace[0] == quote_mode and not loaded_workspace:
        st.session_state[f"_q_workspace_{previous_workspace[0]}_{previous_workspace[1]}"] = st.session_state.quote_df.copy()
        st.session_state.quote_df = st.session_state.get(f"_q_workspace_{quote_mode}_{q_input_source}", pd.DataFrame()).copy()
        for k, col in {**LINE_PARAM_COLS, "tax": TAX_PCT_COL, "vat": "VAT %"}.items():
            if not st.session_state.quote_df.empty: st.session_state.quote_df[col] = float(params[k])
        st.session_state["_q_entry_context"] = workspace
        st.session_state[f"_q_entry_source_{quote_mode}"] = q_input_source
        bump_editor(); st.rerun()
    st.session_state["_q_entry_context"] = workspace
    st.session_state[f"_q_entry_source_{quote_mode}"] = q_input_source
    # 05/12 anh Alex: bảng đã có hàng -> ô Upload RFQ tự thu gọn (đỡ chiếm chỗ); mở lại bằng nút "📎 Upload RFQ" cố định trên thanh trên
    _q_rfq_has_rows = not manual_source and not st.session_state.quote_df.empty
    _q_rfq_open = (not manual_source) and bool(st.session_state.get("q_rfq_open", not _q_rfq_has_rows))
    if not manual_source:
        _q_top_src.button("📎 Upload RFQ" if not _q_rfq_open else "▴ Thu gọn RFQ", key="q_rfq_toggle",
                          help="Mở lại ô tải file RFQ (Excel / CSV / PDF / Word / Ảnh)" if not _q_rfq_open else "Ẩn ô tải RFQ cho bảng rộng chỗ",
                          on_click=lambda v=not _q_rfq_open: st.session_state.__setitem__("q_rfq_open", v))
    if _q_rfq_open:
        cf2 = st.container(key="q_rfq_box")   # 20/11 (duyệt): chế độ Import -> ô tải RFQ hiện thẳng, không giấu trong menu
        _rfq_key = f"rfq_file_{st.session_state.get('rfq_upload_ver',0)}"

        def _remember_rfq():
            _q_shadow["rfq_upload"] = (_rfq_key, st.session_state.get(_rfq_key))

        rfq = cf2.file_uploader("Upload RFQ (Excel / CSV / PDF / Word / Ảnh)",
                                type=["xlsx", "xls", "csv", "pdf", "docx", "doc", "png", "jpg", "jpeg", "webp", "bmp", "tif", "tiff"],
                                key=_rfq_key, on_change=_remember_rfq)
        if rfq is not None:
            _q_shadow["rfq_upload"] = (_rfq_key, rfq)
        else:
            _kept_key, _kept_file = _q_shadow.get("rfq_upload", (None, None))
            if _kept_key == _rfq_key and _kept_file is not None:
                rfq = _kept_file
                if cf2.button(f"✕ Bỏ tệp {rfq.name}", key="q_forget_rfq"):
                    _q_shadow.pop("rfq_upload", None)
                    st.rerun()
        note("Tự tìm dòng tiêu đề (file có logo/tiêu đề phía trên vẫn đọc được). Cột: Item code / Part No / Mã hàng, "
                    "Item name / Description / Tên hàng, Specs / Quy cách, Q'ty / Quantity / Số lượng.", box=cf2)
        rfq_append = cf2.checkbox("➕ Thêm vào bảng đang làm (không xóa các dòng hiện có)", key="rfq_append")
        if rfq and cf2.button("🔍 Matching (3 Biến Tuyệt Đối)"):
            db_recs = load_data("crm_purchases").to_dict('records')
            index = build_master_index(db_recs)
            df_rfq, msg = quote_read_file(rfq)
            if df_rfq.empty:
                st.warning(msg or "⚠️ Không đọc được dòng hàng nào trong file RFQ.")
            else:
                # Chỉ upload form + chọn pháp nhân (user 25/10): chưa chọn khách -> lấy khách theo nhãn trên form ('Customer:', 'Company Name'…);
                # chưa có số BG -> <PN>-<tên file>-<yyyymmdd>
                _auto = rfq_auto_header(rfq, cust_db.to_dict("records") if not cust_db.empty else [], cust_name, quote_no, entity)
                if _auto.get("customer"): cust_name = _auto["customer"]; st.session_state["_pending_q_cust"] = cust_name
                cur = st.session_state.quote_df if rfq_append else pd.DataFrame()
                res = []
                labels_seen = []
                for r in df_rfq.to_dict("records"):
                    codes = r.get("codes") or {}
                    for lbl in codes:
                        if lbl not in labels_seen: labels_seen.append(lbl)
                    vals = list(codes.values())
                    code1 = r["code"] or (vals[0] if vals else "")
                    code2 = next((v for v in vals if norm_key(v) != norm_key(code1)), "")
                    match, warning, sku = find_in_master(index, code1, r["name"], r["specs"], codes, cust_name)
                    if match is None: warning = note_similar(index, code1, r["name"], r["specs"], warning)
                    item = index["items"].get(sku, {})
                    if match is not None: warning = note_buy_options(index, code1, r["name"] or safe_str(item.get("item_name")), r["specs"] or safe_str(item.get("specs")), codes, cust_name, warning)
                    new_row = make_quote_row(len(cur) + len(res) + 1, code1, r["name"] or safe_str(item.get("item_name")),
                                              r["specs"] or ORG.printed(item.get("specs")), r["qty"] or 1.0, match, warning,
                                              sku=sku, code2=code2, vat=line_vat_default(item))
                    extra = r.get("__quote_inputs") if isinstance(r.get("__quote_inputs"), dict) else {}
                    new_row.update(extra)
                    if not extra and to_float(r.get("unit_price")) > 0: new_row["Unit price(VND)"] = to_float(r["unit_price"])
                    if to_float(extra.get("Buying price(VND)")) > 0 and not to_float(extra.get("Buying price(RMB)")) > 0:
                        new_row["Buying price(RMB)"] = 0.0; new_row["__manual_buy"] = True
                    res.append(new_row)
                if labels_seen: st.session_state["quote_code_labels"] = labels_seen[:2]
                if not db_recs: st.session_state["quote_msg"] = "⚠️ Kho hàng (Master data) đang trống – chưa có giá mua để khớp."
                new_df, n_link = link_quote_df(pd.DataFrame(res), db_recs)
                new_df = recalculate_quote_logic(new_df, params)
                # Giá đã báo cho khách này (lịch sử + giá cũ nhập) -> tự điền vào dòng chưa có giá bán (user 25/10)
                n_old = 0
                if cust_name and not new_df.empty:
                    _px = price_history_index(fetch_all_rows("crm_quotations_log"), cust_name, safe_str(_auto.get("quote_no") or quote_no).strip())
                    for i, r in enumerate(new_df.to_dict("records")):
                        h = find_old_price(_px, r)[1]
                        if not h or local_parse_money(r.get("Unit price(VND)")) > 0: continue
                        if (local_parse_money(r.get("Buying price(VND)")) > 0 or local_parse_money(r.get("Buying price(RMB)")) > 0
                                or isinstance(r.get("__stock_ref"), dict)
                                or sim_line_key(safe_str(r.get("Item code")), safe_str(r.get("Item name")), safe_str(r.get("Specs"))) in (st.session_state.get("_q_buyopt") or {})): continue   # có giá vốn kho -> hỏi ở thẻ 'đã từng báo' (tránh giá cũ < vốn)
                        p, ap = h[0]["price"], h[0]["ap"]
                        new_df.at[i, "Unit price(VND)"] = p
                        new_df.at[i, "AP price(VND)"] = ap if 0 < ap <= p else p
                        w = safe_str(r.get("Cảnh báo"))
                        new_df.at[i, "Cảnh báo"] = (w + " | " if w else "") + f"📜 Giá cũ {fmt_dmy(h[0]['date'])} ({h[0]['quote_no']})"
                        n_old += 1
                    if n_old: new_df = recalculate_quote_logic(new_df, params)
                st.session_state.quote_df = pd.concat([cur, new_df], ignore_index=True) if not cur.empty else new_df
                n_miss = sum(1 for x in res if "Không tìm thấy" in x["Cảnh báo"])
                st.session_state["_q_match_msg"] = f"✅ Đọc {len(res)} dòng RFQ – khớp kho {len(res) - n_miss}/{len(res)}" + (f" ({n_miss} dòng chưa có giá mua)" if n_miss else "") + \
                    (f" · tự điền giá đã báo cho {n_old} dòng" if n_old else "") + (f" · khách {cust_name} (theo form)" if _auto.get("customer") else "") + \
                    (f" · 🔗 mã nội bộ KH / SKU / NCC: {n_link} dòng" if n_link else "")
                st.session_state.pop("q_rfq_open", None)   # matching xong -> ô Upload RFQ tự thu gọn (mở lại bằng 📎 Upload RFQ)
                bump_editor()
                st.rerun()

    # Manual and imported lines use the same canonical working table below.
    def quote_price_sources(cur_quote=""):
        """Dòng giá chuẩn hoá cho PH.price_history: Kho + PO NCC + Lịch sử BG (trừ chính BG đang soạn)."""
        return PH.build_rows(fetch_all_rows("crm_purchases"), fetch_all_rows("db_supplier_orders"), fetch_all_rows("crm_quotations_log"),
                             kho_date=kho_row_date, kho_vnd=kho_buy_vnd, parse_date=parse_date, num=to_float, exclude_quote=cur_quote)

    def quote_ph_options(hits, skip_ids=()):
        """Dòng lịch sử (Kho cũ / PO NCC / BG) -> phương án giá mua cho khung ⚖️ (cùng dạng dòng kho, có cột Nguồn)."""
        out, seen = [], set()
        for h in hits:
            if (h["buy_vnd"] <= 0 and h["buy_rmb"] <= 0) or (h.get("id") is not None and h.get("id") in skip_ids): continue
            k = (round(h["buy_vnd"]), h["buy_rmb"], norm_key(h["supplier"]), h.get("date"))
            if k in seen: continue
            seen.add(k)
            ok = h["buy_rmb"] > 0 and h["rate"] > 0
            out.append({"buying_price_rmb": h["buy_rmb"] if ok else 0.0, "exchange_rate": h["rate"] if ok else 0.0, "buying_price_vnd": float(h["buy_vnd"]),
                        "supplier_name": h["supplier"], "po_date": h["date"].isoformat() if h.get("date") else "", "leadtime": "", "_src": PH.source_label(h)})
        return out[:12]

    def quote_sell_note(s):
        return f"💬 Đã báo {s['sell']:,.0f} – {PH.source_label(s)}" + (f" ({s['customer']})" if safe_str(s.get("customer")) and not customer_match(cust_name, s.get("customer")) else "")

    def quote_apply_price_history(r, ph):
        """Điền giá mua mới nhất (dòng chưa có giá mua) + NCC; cùng khách đã báo -> giữ đơn giá đã báo. Trả ghi chú nguồn giá."""
        notes, b, s = [], ph["buy"], ph["sell"]
        if b:
            # History is a suggestion; do not silently fill cost from a non-exact identity.
            _amt = f"{b['buy_rmb']:,.2f} RMB" if b["buy_rmb"] > 0 else f"{b['buy_vnd']:,.0f}"
            notes.append(f"💡 Giá mua tham khảo {_amt} – {PH.source_label(b)} (chưa áp dụng)")
        if s:
            f0 = r.get("__formulas")
            try: forms = dict(f0) if isinstance(f0, dict) else (json.loads(safe_str(f0) or "{}") or {})
            except Exception: forms = {}
            if customer_match(cust_name, s.get("customer")) and "Unit price(VND)" not in forms:   # đơn lặp lại: giữ giá đã báo (chưa sửa tay)
                forms["Unit price(VND)"] = f"={round(s['sell'])}"
                r["__formulas"] = forms
            notes.append(quote_sell_note(s))
        return " | ".join(notes)

    def match_working_quote():
        current = st.session_state.quote_df
        if current.empty:
            st.warning("Nhập ít nhất một hạng mục trong bảng.")
            return
        index = build_master_index(load_data("crm_purchases").to_dict("records"))
        _ph_rows = quote_price_sources(quote_no)
        matched_rows, hits = [], 0
        for r in current.to_dict("records"):
            code, name, specs = (safe_str(r.get(c)) for c in ["Item code", "Item name", "Specs"])
            match, warning, sku = find_in_master(index, code, name, specs, None, cust_name)
            _ph = PH.price_history(code, name, specs, _ph_rows, cust_name)
            _ph_all = PH.history(code, name, specs, _ph_rows)
            if not match and (_ph["buy"] or _ph["sell"]):     # 21/11: Kho không khớp tuyệt đối -> giá đã mua/đã báo mới nhất ở Kho/PO NCC/Lịch sử BG
                hits += 1
                warning = quote_apply_price_history(r, _ph)
            elif match:
                hits += 1
                r["SKU"] = (sku if ORG.UNSURE not in warning else "") or r.get("SKU", "")
                for src, dst in [("item_name", "Item name"), ("specs", "Specs"), ("supplier_name", "Supplier")]:
                    if dst == "Supplier" and ORG.UNSURE in warning: continue   # chưa rõ Original / Copy thì chưa chọn NCC
                    if not safe_str(r.get(dst)): r[dst] = ORG.printed(match.get(src))   # không tự gắn nhãn Original / Copy
                # Matching identifies the item; applying stock prices requires explicit consent below.
                warning = note_buy_options(index, code, r.get("Item name"), r.get("Specs"), None, cust_name, warning)
                r["__stock_ref"] = quote_stock_reference(r, match)
                # 21/11 anh Alex: Kho khớp (vd dòng vừa lưu hôm nay) vẫn phải hiện đủ giá cũ: Kho tên khác, PO NCC, Lịch sử BG
                _lk = sim_line_key(code, r.get("Item name"), r.get("Specs"))
                _base = (st.session_state.get("_q_buyopt") or {}).get(_lk) or [match]
                _extra = quote_ph_options(_ph_all, {b.get("id") for b in _base})
                if _extra:
                    st.session_state.setdefault("_q_buyopt", {})[_lk] = sorted(_base + _extra, key=lambda o: kho_row_date(o) or datetime.min.date(), reverse=True)[:12]
                    st.session_state.setdefault("_buyopt_decided", set()).discard(_lk)
                    if "⚖️" not in warning: warning = (warning + " | " if warning else "") + "⚖️ Chờ xác nhận giá mua từ kho"
                st.session_state.setdefault("_q_phhist", {})[_lk] = PH.history_text(_ph_all)
            elif parse_number(r.get("Buying price(VND)"), 0) > 0 or parse_number(r.get("Buying price(RMB)"), 0) > 0:
                warning = "✍️ Giá mua nhập tay"
            else: warning = note_similar(index, code, name, specs, warning)
            if match and _ph["sell"]: warning = (warning + " | " if warning else "") + quote_apply_price_history(r, {"buy": None, "sell": _ph["sell"]})
            if to_float(r.get("Buying price(VND)")) <= 0 and to_float(r.get("Buying price(RMB)")) <= 0:
                _lk = sim_line_key(code, r.get("Item name"), r.get("Specs"))
                _refs = PH.reference_candidates(code, name, specs, _ph_rows)
                if _refs:
                    _opts = []
                    for _ref in _refs:
                        _o = quote_ph_options([_ref])
                        if _o:
                            _opts.append(dict(_o[0], _similarity=_ref["similarity"], _source_customer=_ref.get("customer"), _source_specs=_ref.get("source_specs"), _source_id=_ref.get("id"), _source_note=_ref.get("note"), _source_ref=_ref.get("ref")))
                    if _opts:
                        st.session_state.setdefault("_q_buyopt", {})[_lk] = _opts
                        st.session_state.setdefault("_buyopt_decided", set()).discard(_lk)
                        warning = (warning + " | " if warning else "") + "⚖️ Giá tham khảo – cần xác nhận"
            r["Cảnh báo"] = warning
            r["Mã khách hàng"] = customer_code
            matched_rows.append(r)
        linked, _ = link_quote_df(pd.DataFrame(matched_rows))
        st.session_state.quote_df = recalculate_quote_logic(linked, params)
        bump_editor()
        st.session_state["_q_match_msg"] = f"Đã cập nhật tại bảng này: {len(matched_rows)} dòng, khớp kho {hits}/{len(matched_rows)}."
        st.rerun()

    # Từ trang Dự án › Hạng mục nháp › 📤 Tạo báo giá: khớp kho như thêm thủ công; chưa có trong kho -> giá vốn ước tính của dự án
    _pq = st.session_state.pop("_prj_to_quote", None)
    if _pq and _pq.get("lines"):
        idx_m = build_master_index(load_data("crm_purchases").to_dict('records'))
        cur, new_rows = st.session_state.quote_df, []
        for ln in _pq["lines"]:
            match, warning, sku = find_in_master(idx_m, ln["code"], ln["name"], ln["specs"], None, cust_name)
            if not match: warning = "" if ln["cost"] > 0 else note_similar(idx_m, ln["code"], ln["name"], ln["specs"], warning)
            else: warning = note_buy_options(idx_m, ln["code"], ln["name"], ln["specs"], None, cust_name, warning)
            item = idx_m["items"].get(sku, {})
            new_rows.append(make_quote_row(len(cur) + len(new_rows) + 1, ln["code"], ln["name"], ln["specs"], ln["qty"], match, warning,
                                           0.0 if match else ln["cost"], sku=sku, vat=line_vat_default(item)))
        _new_p = link_quote_df(pd.DataFrame(new_rows))[0]
        st.session_state.quote_df = pd.concat([cur, _new_p], ignore_index=True) if not cur.empty else _new_p
        st.session_state["_quote_project"] = {"project": _pq["project"], "items": [ln["id"] for ln in _pq["lines"] if ln.get("id") is not None]}
        bump_editor()
        st.success(f"📤 Đã đưa {len(new_rows)} hạng mục từ dự án {_pq['project']} vào báo giá. Lưu báo giá xong, dự án tự gắn số báo giá.")   # không rerun: bảng bên dưới vẽ luôn dữ liệu mới
    _warehouse_quote = st.session_state.get("_kho_to_quote")
    if _warehouse_quote:
        try:
            if safe_str(_warehouse_quote["customer"]).upper() != safe_str(cust_name).upper():
                raise ValueError("Khách hàng trong báo giá không trùng với hồ sơ PO.")
            po_customer_identity(cust_name, fetch_all_rows("crm_customers"))
            selected_ids = [int(x) for x in _warehouse_quote["stock_ids"]]
            if not selected_ids or len(selected_ids) != len(set(selected_ids)):
                raise ValueError("Danh sách item kho rỗng hoặc có ID trùng.")
            current_stock = fetch_all_rows("crm_purchases")
            # Revalidate original stock IDs and customer + PO before loading.
            fresh = po_quote_selection(current_stock, selected_ids=selected_ids)
            if (fresh["customer"], fresh["po"]) != po_identity_key(cust_name, _warehouse_quote["po"]):
                raise ValueError("PO/khách đã thay đổi sau khi chọn. Cần tải lại kho.")
            items = po_quote_from_stock([r for r in current_stock if int(r["id"]) in set(selected_ids)], cust_name, _warehouse_quote["po"])
            if len(items) != len(selected_ids):
                raise ValueError("Item kho đã thay đổi kể từ khi chọn. Phải chọn lại PO.")
            new_rows = []
            for item in items:
                code = safe_str(item.get("item_code")) or safe_str(item.get("hev_code")) or safe_str(item.get("imv_code"))
                new_rows.append(make_quote_row(len(new_rows)+1, code, safe_str(item.get("item_name")),
                    safe_str(item.get("specs")), item.get("qty"), item,
                    "⚠️ Từ PO kho: xác nhận giá mua, phí và giá bán trước khi lưu", 0.0,
                    sku=safe_str(item.get("sku")),code2=safe_str(item.get("hev_code"))))
            linked,_ = link_quote_df(pd.DataFrame(new_rows))
            prepared = recalculate_quote_logic(linked, params)
            if len(new_rows) != len(items) or len(linked) != len(items) or len(prepared) != len(items):
                raise ValueError(f"Số item sai lệch trong quá trình tạo báo giá (kho {len(items)}, bảng {len(prepared)}); chưa thay dữ liệu cũ.")
            st.session_state.quote_df = prepared
            st.session_state["_quote_kho_origin"] = _warehouse_quote
            st.session_state.pop("_kho_to_quote", None)
            bump_editor()
            st.toast(f"Đã đưa ĐỦ {len(items)} item PO {_warehouse_quote['po']} vào bảng báo giá ({'đã tick' if _warehouse_quote.get('mode') == 'selected' else 'toàn PO'}). Chưa lưu chính thức: kiểm tra và bấm LƯU LỊCH SỬ.", icon="✅")
        except Exception as exc:
            st.error(f"Không thể tạo báo giá từ PO kho: {exc}")
    if st.session_state.get("_quote_kho_link_error"):
        st.warning("Có liên kết báo giá–PO kho CHƯA hoàn thành. Không được coi dữ liệu đã đồng bộ.")
        if st.button("↻ Thử gắn lại báo giá với PO kho",key="quote_retry_stock_link"):
            pending_link = st.session_state.get("_quote_kho_pending_saved")
            if pending_link:
                try:
                    _raw_supabase.rpc("crm_link_stock_to_quote", pending_link).execute()
                    st.session_state.pop("_quote_kho_link_error",None)
                    st.session_state.pop("_quote_kho_origin",None)
                    st.session_state.pop("_quote_kho_pending_saved",None)
                    st.toast("Đã khôi phục liên kết PO – báo giá", icon="✅")
                    st.rerun()
                except Exception as exc: st.error(f"Chưa thể liên kết: {exc}")
            else: st.error("Không có yêu cầu chờ liên kết; kiểm tra lại hồ sơ nguồn trong lịch sử báo giá.")
    if st.session_state.get("_quote_project"):
        st.caption(f"🔗 Báo giá này thuộc dự án **{st.session_state['_quote_project']['project']}** – lưu xong sẽ tự gắn số báo giá vào dự án.")
    # --- KHỐI FORMULA BUTTONS ---
    FORMULA_HELP = ("Dùng BUY (giá mua VND), RMB (giá mua RMB), AP (giá AP); phép tính + − x * : / %, dấu phẩy thập phân. "
                    "VD: buy*1,1 · ap x 1.2 · RMB*3650*1.3 · (buy+50000)/0.9")
    # Nằm trong nút xổ xuống '🧮 Công thức giá' cạnh Cấu hình chi phí (user 26/10: gọn sang 1 bên); mỗi ô nhập + nút cùng 1 hàng
    # 16/11 V2: Công thức giá nằm cùng hàng lưới Cấu hình chi phí (_cfg_rows), nhãn thẳng hàng nhãn bên trái
    c_form1, c_form2, c_form3 = (r[0] for r in _cfg_rows)
    with c_form1:
        _fi, _fb = _cfg_rows[0]
        ap_f = _fi.text_input("🧮 AP (mọi dòng)", key="f_ap", placeholder="vd BUY*1.1", help=FORMULA_HELP)
        if _fb.form_submit_button("Apply AP", width="stretch"):
            if "__formulas" not in st.session_state.quote_df: st.session_state.quote_df["__formulas"] = [{} for _ in range(len(st.session_state.quote_df))]
            if st.session_state.quote_df.empty: st.warning("Chưa có dòng nào trong bảng báo giá.")
            elif not ap_f.strip(): st.warning("Chưa nhập công thức AP.")
            else:
                for idx, row in st.session_state.quote_df.iterrows():
                    buy = local_parse_money(row.get("Buying price(VND)", 0))
                    ap = local_parse_money(row.get("AP price(VND)", 0))
                    formula = ap_f if ap_f.startswith("=") else "=" + ap_f
                    new_ap = eval_cell_formula(formula, quote_formula_values(row, params))
                    if new_ap is None:
                        st.toast("Công thức AP không hợp lệ — giữ giá cũ.", icon="⚠️")
                        continue
                    st.session_state.quote_df.at[idx, "AP price(VND)"] = new_ap
                    forms = dict(row.get("__formulas")) if isinstance(row.get("__formulas"), dict) else {}
                    formula = ap_f if ap_f.startswith("=") else "=" + ap_f
                    if "AP" not in quote_formula_deps(formula): forms["AP price(VND)"] = formula
                    else: forms.pop("AP price(VND)", None)
                    st.session_state.quote_df.at[idx, "__formulas"] = forms
                bump_editor()
                st.toast("Đã áp dụng công thức AP!", icon="✨")
                st.rerun()

    with c_form2:
        _fi, _fb = _cfg_rows[1]
        unit_f = _fi.text_input("🧮 Giá bán (mọi dòng)", key="f_unit", placeholder="vd AP*1.2", help=FORMULA_HELP)
        if _fb.form_submit_button("Apply Unit", width="stretch"):
            if "__formulas" not in st.session_state.quote_df: st.session_state.quote_df["__formulas"] = [{} for _ in range(len(st.session_state.quote_df))]
            if st.session_state.quote_df.empty: st.warning("Chưa có dòng nào trong bảng báo giá.")
            elif not unit_f.strip(): st.warning("Chưa nhập công thức Unit.")
            else:
                for idx, row in st.session_state.quote_df.iterrows():
                    buy = local_parse_money(row.get("Buying price(VND)", 0))
                    ap = local_parse_money(row.get("AP price(VND)", 0))
                    formula = unit_f if unit_f.startswith("=") else "=" + unit_f
                    new_unit = eval_cell_formula(formula, quote_formula_values(row, params))
                    if new_unit is None:
                        st.toast("Công thức giá bán không hợp lệ — giữ giá cũ.", icon="⚠️")
                        continue
                    st.session_state.quote_df.at[idx, "Unit price(VND)"] = round_price(new_unit)
                    if "__explicit_unit_formula" not in st.session_state.quote_df: st.session_state.quote_df["__explicit_unit_formula"] = False
                    st.session_state.quote_df.at[idx, "__explicit_unit_formula"] = True
                    forms = dict(row.get("__formulas")) if isinstance(row.get("__formulas"), dict) else {}
                    formula = unit_f if unit_f.startswith("=") else "=" + unit_f
                    if "UNIT" not in quote_formula_deps(formula): forms["Unit price(VND)"] = formula
                    else: forms.pop("Unit price(VND)", None)
                    st.session_state.quote_df.at[idx, "__formulas"] = forms
                bump_editor()
                st.toast("Đã áp dụng công thức Unit Price!", icon="✨")
                st.rerun()

    with c_form3:
        # % lợi nhuận mong muốn (workflow): tự tính giá để Profit(%) = mục tiêu
        _fi, _fb = _cfg_rows[2]
        st.session_state.setdefault("target_pct", 15.0)
        target_pct = _fi.number_input("🎯 % lãi mục tiêu", min_value=0.0, max_value=90.0, step=1.0, key="target_pct",
                                      help="Tự tính giá để lãi trước thuế (đã gồm Payback) = % này. Dòng đã có giá bán: giữ giá bán, tính AP.")
        if _fb.form_submit_button("🎯 Theo % lãi", width="stretch", help="Tính giá theo % lãi mục tiêu cho mọi dòng"):
            if st.session_state.quote_df.empty: st.warning("Chưa có dòng nào trong bảng báo giá.")
            else:
                if "__formulas" in st.session_state.quote_df:
                    st.session_state.quote_df["__formulas"] = [{} for _ in range(len(st.session_state.quote_df))]
                t = target_pct / 100.0
                cit_rate = quote_cit_rate(params)
                pcit = cit_rate if params.get("cit_on_sales") else 0.0
                profit_cit = cit_rate if params.get("cit_on_profit") else 0.0
                pe, pb, pt, pv, pm, pp = (params.get(k, 0) / 100.0 for k in ["end", "buy", "tax", "vat", "mgmt", "pay"])
                trans = float(params.get("trans", 0))
                n_fail = 0
                for idx, row in st.session_state.quote_df.iterrows():
                    lp = {k: line_param(row, k, params) for k in LINE_PARAM_COLS}    # biến số của TỪNG dòng
                    pe, pb, pm, pp = (lp[k] / 100.0 for k in ("end", "buy", "mgmt", "pay")); trans = lp["trans"]
                    qty = local_parse_money(row.get("Q'ty", 0)) or 1.0
                    buy_rmb = local_parse_money(row.get("Buying price(RMB)", 0)); rate = local_parse_money(row.get("Exchange rate", 0))
                    if params.get("rate", 0) > 0 and buy_rmb > 0: rate = params["rate"]
                    buy_unit = round(buy_rmb * rate, 0) if buy_rmb > 0 and rate > 0 else local_parse_money(row.get("Buying price(VND)", 0))
                    lt = row.get(TAX_PCT_COL)
                    buy_tot = buy_unit * qty; tax = buy_tot * (pt if lt is None or safe_str(lt) == "" else local_parse_money(lt) / 100.0)
                    v_cost = buy_tot * local_parse_money(row.get("VAT %", params_vat_default())) / 100.0   # VAT không lấy lại được = chi phí trên giá mua
                    unit_now = quote_sell_price(row, params)
                    # Profit = AP_tot*(1-pe) - buy - tax - trans - VATcost - U_tot*(pb+pm) + pp*(U_tot-AP_tot)
                    if unit_now > 0:   # Giữ giá bán, tính AP
                        u_tot = unit_now * qty
                        tax, v_cost = quote_import_cost(u_tot, {**row, TAX_PCT_COL: pt * 100 if lt is None or safe_str(lt) == "" else lt,
                                                                "VAT %": row.get("VAT %", params_vat_default())})   # 17/11: theo giá khai HQ
                        denom = 1 - pe - pp
                        income_tax = profit_cit * max(u_tot * (1 - pm) - buy_tot - tax, 0)
                        ap_tot = (t * u_tot + buy_tot + tax + trans + v_cost + income_tax + u_tot * (pb + pm + pcit - pp)) / denom if denom > 0 else 0
                        if 0 < ap_tot <= u_tot:
                            st.session_state.quote_df.at[idx, "AP price(VND)"] = round(ap_tot / qty, 0)
                        else: n_fail += 1
                    else:              # Chưa có giá bán: AP = Unit (không GAP)
                        _r = {**row, TAX_PCT_COL: pt * 100 if lt is None or safe_str(lt) == "" else lt, "VAT %": row.get("VAT %", params_vat_default())}
                        duty_rate, vat_cost_rate = quote_import_cost(1.0, _r)
                        denom = 1 - pe - pb - pm - t - pcit - duty_rate - vat_cost_rate
                        cost = buy_tot + trans
                        taxable_share = 1 - pm - duty_rate
                        if denom > 0 and cost / denom * taxable_share > buy_tot:
                            denom -= profit_cit * taxable_share
                            cost -= profit_cit * buy_tot
                        if denom > 0 and buy_tot > 0:
                            u = round_price(round(cost / denom / qty, 0))
                            st.session_state.quote_df.at[idx, "AP price(VND)"] = u
                            st.session_state.quote_df.at[idx, "Unit price(VND)"] = u
                        else: n_fail += 1
                bump_editor()
                if n_fail: st.session_state.quote_msg = f"⚠️ {n_fail} dòng không đạt được % mục tiêu (thiếu giá vốn hoặc Unit price quá thấp)."
                st.toast(f"🎯 Đã tính giá theo LN {target_pct:.0f}%", icon="🎯")
                st.rerun()
    if st.session_state.get("quote_msg"): st.warning(st.session_state.pop("quote_msg"))
    draft_slot = quote_draft_slot(quote_mode)
    draft_fields = {
        "params": dict(params), "nondeduct": nondeduct, "input_source": q_input_source,
        "inputs": {k: st.session_state[k] for k in _draft_inputs if k in st.session_state},
        "customer": cust_name, "quote_no": typed_name, "mode": quote_mode,
        "entity": entity, "warranty": warranty, "owner": draft_owner,
        "quote_date": quote_day.isoformat() if quote_day else None,
    }

    def quote_draft_payload():
        rows = json.loads(st.session_state.quote_df.to_json(orient="records", force_ascii=False))
        return {**draft_fields, "rows": rows}

    def quote_has_input_errors(frame):
        return any(is_true(r.get("__formula_error")) or to_float(r.get("Q'ty")) <= 0
                   or (is_true(r.get(HANG_G_ON)) and bool(hang_g_state(r)[2]))   # Hàng G bật mà thiếu / sai số hoặc lý do
                   for r in frame.to_dict("records"))

    def save_quote_draft():
        if _q_panel or (browser_result is None and not st.session_state.get(draft_slot)):
            return
        payload = quote_draft_payload()
        key = st.session_state.get(draft_slot)
        if st.session_state.pop("_skip_draft_once", False):
            if key:
                draft_queue.queue(key, payload, already_saved=True)
            st.session_state[f"_quote_draft_suppressed_{draft_slot}"] = payload
            return
        if payload == st.session_state.get(f"_quote_draft_suppressed_{draft_slot}"):
            return
        if payload["rows"] or cust_name or quote_no or entity or key in draft_queue.revisions or key in draft_queue.pending:
            key = key or draft_key()
            marker = st.session_state.get(f"_quote_draft_grid_{key}", {"writer": draft_writer, "edit": None})
            draft_queue.queue(key, payload, marker)

    # 5. ONE QUOTATION WORKSHEET
    # A Streamlit fragment can briefly run newer code with the previous app globals.
    target_columns = (TARGET_TYPE_COL, TARGET_PRICE_COL) if "TARGET_TYPE_COL" in globals() else ()
    show_quote_grid = manual_source or not st.session_state.quote_df.empty
    if show_quote_grid:
        if st.session_state.quote_df.empty:
            st.session_state.quote_df = pd.DataFrame(columns=["Select", "__row_id", "Cảnh báo", "SKU", *QUOTE_SHEET_LABELS])
        st.session_state.quote_df = recalculate_quote_logic(st.session_state.quote_df, params)
        # Loại hàng còn trống: lấy loại đã dùng lần trước cho mặt hàng này (cùng khách) > đoán (dịch vụ / mã DV) > loại mặc định
        _qd = st.session_state.quote_df
        _qd["Mã khách hàng"] = customer_code
        if UNIT_COL not in _qd.columns: _qd[UNIT_COL] = "EA"                # báo giá cũ / bản nháp trước khi có cột ĐVT
        _qd[UNIT_COL] = _qd[UNIT_COL].apply(lambda u: safe_str(u).upper() or "EA")
        if CAT_COL not in _qd.columns: _qd[CAT_COL] = ""
        if (_qd[CAT_COL].apply(safe_str) == "").any():
            _cidx = price_history_index(fetch_all_rows("crm_quotations_log"), cust_name) if cust_name else {}
            for i, r in enumerate(_qd.to_dict("records")):
                if safe_str(r.get(CAT_COL)): continue
                learned = next((x["cat"] for x in find_old_price(_cidx, r)[1] if x.get("cat") in PRODUCT_CATS), "")
                _qd.at[i, CAT_COL] = (infer_nexga_category(safe_str(r.get('Item name'))) if entity == 'NEXGA' else '') or learned or guess_category(r, is_service) or cat_default

        ordered_cols = ["Select", *QUOTE_SHEET_LABELS, PO_REPLACEMENT_COL, "Cảnh báo", "__row_id"]
        if PO_REPLACEMENT_COL not in _qd.columns: _qd[PO_REPLACEMENT_COL] = ""
        if is_service: ordered_cols.append("TNDN(VND)")
        import uuid
        if "__row_id" not in _qd.columns: _qd["__row_id"] = [uuid.uuid4().hex for _ in range(len(_qd))]
        for col in QUOTE_SHEET_LABELS:
            if col not in _qd.columns: _qd[col] = None
        customs_fill(_qd)   # English name for customs: ô trống lấy từ bảng gốc theo mã hàng
        import erp_item_en   # 01/12: Item name chỉ tiếng Việt (có mã) -> thêm dòng tiếng Anh (Kho/Lịch sử BG/tên HQ/từ điển, không trả phí)
        _bm, _bi_v = _app_memo("item_en"), tuple(_shared()["ver"][t] for t in ("crm_purchases", "crm_quotations_log", "crm_items"))
        if _bm.get("v") != _bi_v or time.time() - _bm.get("t", 0) > 600:
            _bm.update(v=_bi_v, t=time.time(), idx=erp_item_en.index_names([*fetch_all_rows("crm_purchases"), *fetch_all_rows("crm_quotations_log"), *fetch_all_rows("crm_items")]))
        erp_item_en.bilingual_fill(_qd, customs_of=customs_name_of, done=st.session_state.setdefault("_q_bi_done", set()),
                                   learned=_bm["idx"][0], by_code=_bm["idx"][1])
        st.session_state.quote_df["Leadtime"] = st.session_state.quote_df["Leadtime"].map(
            lambda value: safe_str(value) or LEADTIME_DEFAULT
        )
        for _k, _col in _line_cost_inputs.items():
            if _col not in _qd.columns:
                _qd[_col] = float(params.get(_k, 0))
        ordered_cols = list(dict.fromkeys([*ordered_cols, *_line_cost_inputs.values()]))
        display_cols = [c for c in ordered_cols if c in st.session_state.quote_df.columns]
        df_display = st.session_state.quote_df[display_cols].copy()
        for _k, _col in _line_cost_inputs.items():
            df_display[_col] = [_line_cost_value(r, _k, params) for r in df_display.to_dict("records")]

        # Giá đã báo gần nhất cho KHÁCH NÀY cùng mã hàng -> giữ giá nhất quán, tránh báo lệch lần trước
        # (gồm cả giá cũ nhập từ Google Sheet / Excel – Master Data > GIÁ CŨ)
        px_idx = price_history_index(fetch_all_rows("crm_quotations_log"), cust_name, quote_no.strip()) if cust_name else {}
        if px_idx:
            pos = df_display.columns.get_loc("Unit price(VND)") + 1
            def _last(row):
                h = find_old_price(px_idx, row)[1]
                return f"{local_fmt_vnd(h[0]['price'])} ({h[0]['quote_no']} · {fmt_dmy(h[0]['date'])})" + (f" +{len(h) - 1} lần" if len(h) > 1 else "") if h else ""
            df_display.insert(pos, "Giá đã báo", [_last(r) for r in st.session_state.quote_df.to_dict("records")])
        df_display[ORG.COL] = [ORG.label(r.get("Item name"), r.get("Specs")) for r in st.session_state.quote_df.to_dict("records")]

        # --- TOTAL ROW ---
        total_row = {"Select": False, "No": "TOTAL", "Cảnh báo": "", "Item code": "", "Item name": "", "Specs": "", "Q'ty": 0}
        sum_cols = ["Q'ty", "Buying price(RMB)", "Total buying price(rmb)", 
                    "Buying price(VND)", "Total buying price(VND)",
                    "AP price(VND)", "AP total price(VND)", 
                    "Unit price(VND)", NEGO_COL, "Total price(VND)", "GAP",
                    "End user(%)", "Buyer(%)", "Import tax(%)", "VAT", 
                    "Transportation", "Management fee(%)", "Payback(%)", "Profit(VND)"]
        for c in sum_cols:
            if c in st.session_state.quote_df.columns:
                val = st.session_state.quote_df[c].apply(local_parse_money).sum()
                if "RMB" in c or "rmb" in c: total_row[c] = local_fmt_rmb(val)
                else: total_row[c] = local_fmt_vnd(val)
        
        t_profit = local_parse_money(total_row.get("Profit(VND)", "0"))
        t_price = local_parse_money(total_row.get("Total price(VND)", "0"))
        total_row["Profit(%)"] = f"{(t_profit / t_price * 100) if t_price > 0 else 0:.1f}%"
        
        # Totals appear once in the summary, never as an editable data row.
        if manual_source:
            empty_rows = max(0, 3 - len(df_display)) if len(df_display) < 3 else 1
            blank = [{**{c: None for c in df_display.columns}, "Select": False,   # 28/11: dòng trống để trống hẳn (không hiện sẵn Q'ty 1); gõ item rồi Q'ty bỏ trống vẫn tính = 1
                      "Mã khách hàng": customer_code} for _ in range(empty_rows)]
            df_display = pd.DataFrame(df_display.to_dict("records") + blank, columns=df_display.columns)

        bad_ap = ap_over_rows(st.session_state.quote_df)
        if bad_ap: _q_margin_slot.caption(f"🔴 AP > giá bán: dòng {', '.join(bad_ap[:6])}{'…' if len(bad_ap) > 6 else ''}",   # FOCUS 2: banner đỏ to -> chip
                                          help=f"Dòng {', '.join(bad_ap)}: AP price > Unit price (GAP âm) → lãi đang bị tính cao hơn thực tế. Kiểm tra lại AP.")
        low_margin=quote_low_margin_rows(st.session_state.quote_df,target_pct)
        if low_margin:
            _q_margin_slot.caption(f"⚠️ Lãi thấp ({len(low_margin)})", help=f"Dòng {', '.join(low_margin)}: lãi % thấp hơn mục tiêu {target_pct:g}% trong Công thức giá.")

        # Mặt hàng ĐÃ TỪNG BÁO cho khách này (kể cả giá cũ nhập từ Google Sheet) -> hỏi có dùng lại giá cũ không
        decided = st.session_state.setdefault("_oldpx_decided", set())
        offers = []
        for i, r in enumerate(st.session_state.quote_df.to_dict("records")):
            k_px, h = find_old_price(px_idx, r)
            if not h: continue
            dkey = (cust_name.lower(), k_px, h[0]["price"])
            if dkey in decided or abs(local_parse_money(r.get("Unit price(VND)")) - h[0]["price"]) < 0.5: continue
            offers.append((i, dkey, h, r))
        if offers:
            with st.container(key="card_oldpx"):
                st.markdown(f"📜 **{len(offers)} mặt hàng đã từng báo cho {cust_name}** – dùng lại giá cũ? (bỏ tick dòng nào muốn tính như hàng mới)")
                df_off = pd.DataFrame([{"Dùng giá cũ": True, "No": safe_str(r.get("No")), "Mặt hàng": safe_str(r.get("Item code")) or safe_str(r.get("Item name")),
                                        "Giá cũ": local_fmt_vnd(h[0]["price"]), "Ngày báo": fmt_dmy(h[0]["date"]), "Số BG": h[0]["quote_no"],
                                        "Các lần trước": "; ".join(f"{local_fmt_vnd(x['price'])} ({fmt_dmy(x['date'])})" for x in h[1:4]),
                                        "Giá đang tính": local_fmt_vnd(local_parse_money(r.get("Unit price(VND)")))} for i, _, h, r in offers])
                ed_off = st.data_editor(df_off, hide_index=True, width="stretch", disabled=[c for c in df_off.columns if c != "Dùng giá cũ"],
                                        key=f"oldpx_ed_{st.session_state.get('editor_ver', 0)}")
                b_yes = b_no = st.container(horizontal=True, vertical_alignment="center", gap="small")
                if b_yes.button("✅ Dùng giá cũ cho dòng đã chọn", key="btn_oldpx_yes", type="primary"):
                    n_used = 0
                    for (i, dkey, h, r), use in zip(offers, ed_off["Dùng giá cũ"].tolist()):
                        decided.add(dkey)
                        if not is_true(use): continue
                        p, ap = h[0]["price"], h[0]["ap"]
                        st.session_state.quote_df.at[i, "Unit price(VND)"] = p
                        st.session_state.quote_df.at[i, "AP price(VND)"] = ap if 0 < ap <= p else p
                        w = safe_str(st.session_state.quote_df.at[i, "Cảnh báo"])
                        st.session_state.quote_df.at[i, "Cảnh báo"] = (w + " | " if w else "") + f"📜 Giá cũ {fmt_dmy(h[0]['date'])}"
                        n_used += 1
                    st.session_state.quote_df = recalculate_quote_logic(st.session_state.quote_df, params)
                    bump_editor(); st.toast(f"Đã dùng giá cũ cho {n_used} dòng", icon="📜"); st.rerun()
                if b_no.button("✖ Bỏ qua – tính như hàng mới", key="btn_oldpx_no"):
                    decided.update(d for _, d, _, _ in offers); st.rerun()

        # Khớp kho theo MÃ CHÍNH (ô mã / trong tên / specs, không tuyệt đối) -> người làm báo giá kiểm tra mã phụ (loại hàng Việt/Anh), ảnh kho,
        # ảnh trên mạng rồi CHỌN 1 ứng viên: OK = lấy giá mua + giá ĐÃ BÁN; không chọn = hàng mới chưa bán bao giờ (user 25-26/10). Mọi pháp nhân.
        pn_map = st.session_state.get("_q_pnconf") or {}
        pn_done = st.session_state.setdefault("_pnconf_decided", set())
        pn_rows = []
        for i, r in enumerate(st.session_state.quote_df.to_dict("records")):
            lk = sim_line_key(r.get("Item code"), r.get("Item name"), r.get("Specs"))
            if lk in pn_map and lk not in pn_done: pn_rows.append((i, lk, r, pn_map[lk]))
        pn_slot = st.empty()
        if pn_rows:
            _logs = fetch_all_rows("crm_quotations_log")
            _px = price_history_index(_logs, cust_name) if cust_name else {}
            def _same_cust(k):
                a, b = norm_key(k.get("customer")), norm_key(cust_name)
                return bool(a and b and (a in b or b in a))
            def _sold(hits):
                """Giá đã bán: lịch sử báo giá của khách này (theo mã/tên của hàng kho), rồi giá PO trong kho (ưu tiên khách này). -> (giá, ngày, nguồn, AP) | None"""
                for k in sorted(hits, key=lambda k: kho_row_date(k) or datetime.min.date(), reverse=True):
                    h = find_old_price(_px, {"SKU": k.get("sku"), "Item code": k.get("item_code") or k.get("hev_code"), "Item name": k.get("item_name"), "Specs": k.get("specs")})[1]
                    if h: return h[0]["price"], h[0]["date"], f"BG {h[0]['quote_no']}", h[0]["ap"]
                sold = [k for k in hits if to_float(k.get("po_unit_price_vnd")) > 0]
                k = max(sold, key=lambda k: (_same_cust(k), kho_row_date(k) or datetime.min.date())) if sold else None
                if k: return to_float(k["po_unit_price_vnd"]), safe_str(k.get("po_date")), " · ".join(v for v in (f"PO {safe_str(k.get('po_no'))}" if safe_str(k.get("po_no")) else "", safe_str(k.get("customer"))) if v), 0.0
                return None
            def _sub(texts, k):
                v = sub_code_check(texts, k)
                if v[0] == "same": return "✅ cùng loại " + ", ".join(sorted(v[1]))
                if v[0] == "diff": return f"⚠️ KHÁC loại: báo giá {', '.join(sorted(v[1]))} ≠ kho {', '.join(sorted(v[2]))}"
                return "❔ chưa rõ loại"
            with pn_slot.container(key="card_pnconf"):
                st.markdown(f"❓ **{len(pn_rows)} mặt hàng khớp kho theo MÃ CHÍNH** (không khớp tuyệt đối). Kiểm tra mã chính, mã phụ (loại hàng), "
                            "ảnh kho / ảnh trên mạng rồi **tick 1 dòng đúng** cho mỗi mặt hàng và bấm OK (lấy giá mua + giá đã bán). "
                            "Không tick dòng nào = **hàng mới** chưa bán bao giờ.")
                history_orders = fetch_all_rows("db_customer_orders") + load_data("crm_purchases").to_dict("records")   # đọc 1 lần, không lặp theo từng dòng
                history_aliases = fetch_all_rows("crm_item_aliases")
                lines = []
                for i, lk, r, c in pn_rows:
                    for j, o in enumerate(c["opts"]):
                        k = pick_latest_buy(o["hits"]); sd = _sold(o["hits"]); sub = _sub(c["texts"], k)
                        lines.append((i, lk, o, k, sd, {
                            "Chọn": j == 0 and o["kind"] == "exact" and not sub.startswith("⚠️"),
                            "No": safe_str(r.get("No")), "Hàng báo giá": safe_str(r.get("Item name")) or safe_str(r.get("Specs")),
                            "Hàng trong kho": " · ".join(dict.fromkeys(v for v in (safe_str(k.get("item_name")), safe_str(k.get("specs"))) if v)),
                            "Mã chính": o["pn"] + {"exact": "", "specs": " (cùng quy cách)"}.get(o["kind"], " (gần giống)"), "Mã phụ": sub,
                            "Ảnh kho": drive_img_url(k.get("image_path")) or None,
                            "Ảnh trên mạng": "https://www.google.com/search?tbm=isch&q=" + __import__("urllib.parse").parse.quote(f"{o['pn']} {' '.join(sorted(text_types(*c['texts'])))}".strip()),
                            "Khách đã mua": quote_sales_history_text(dict(r,__stock_ref=quote_stock_reference(r,k)),history_orders,history_aliases),
                            "Giá đã bán (VND)": f"{local_fmt_vnd(sd[0])} ({fmt_dmy(sd[1])} · {sd[2]})" if sd else "chưa có",
                            "Giá mua (VND)": local_fmt_vnd(kho_buy_vnd(k)) if kho_buy_vnd(k) > 0 else "chưa có (kho chỉ có giá bán)"}))
                df_pn = pd.DataFrame([x[5] for x in lines])
                ed_pn = st.data_editor(df_pn, hide_index=True, width="stretch", disabled=[c for c in df_pn.columns if c != "Chọn"],
                                       column_config={"Ảnh kho": st.column_config.ImageColumn("Ảnh kho", width="small"),
                                                      "Ảnh trên mạng": st.column_config.LinkColumn("Ảnh trên mạng", display_text="🔎 Xem ảnh", width="small"),
                                                      "Mã phụ": st.column_config.TextColumn("Mã phụ (loại hàng)", width="medium")},
                                       key=f"pnconf_ed_{st.session_state.get('editor_ver', 0)}")
                bp = st.container(horizontal=True, vertical_alignment="center", gap="small")
                if bp.button("✅ OK – dùng data kho cho dòng đã tick", key="btn_pnconf_ok", type="primary"):
                    picks = {}
                    for (i, lk, o, k, sd, _), ok in zip(lines, ed_pn["Chọn"].tolist()):
                        if is_true(ok): picks.setdefault(i, []).append((o, k, sd))
                    multi = sorted({safe_str(st.session_state.quote_df.at[i, "No"]) for i, v in picks.items() if len(v) > 1})
                    if multi: st.error(f"Dòng {', '.join(multi)}: chỉ tick 1 mã kho cho mỗi mặt hàng.")
                    else:
                        q, n_ok = st.session_state.quote_df, 0
                        for i in dict.fromkeys(i for i, *_ in lines):
                            ws = [w for w in safe_str(q.at[i, "Cảnh báo"]).split(" | ") if w and not w.startswith(("❓ Khớp mã", "⚠️ Không tìm thấy"))]
                            if i in picks:
                                (o, k, sd), = picks[i]
                                rmb, rate = to_float(k.get("buying_price_rmb")), to_float(k.get("exchange_rate"))
                                q.at[i, "Buying price(RMB)"] = rmb if rmb > 0 and rate > 0 else 0.0
                                q.at[i, "Exchange rate"] = rate if rmb > 0 and rate > 0 else 0.0
                                q.at[i, "Buying price(VND)"] = float(kho_buy_vnd(k))
                                q.at[i, "Supplier"] = safe_str(k.get("supplier_name"))
                                if not safe_str(q.at[i, "SKU"]) and safe_str(k.get("sku")): q.at[i, "SKU"] = safe_str(k.get("sku")).upper()
                                quote_set_stock(q, i, k)
                                ws.append(f"✔️ Data kho (mã {o['pn']}, người dùng xác nhận)" + ("" if kho_buy_vnd(k) > 0 else " – chưa có giá mua"))
                                if sd and local_parse_money(q.at[i, "Unit price(VND)"]) <= 0:
                                    q.at[i, "Unit price(VND)"] = sd[0]; q.at[i, "AP price(VND)"] = sd[3] if 0 < sd[3] <= sd[0] else sd[0]
                                    ws.append(f"📜 Giá đã bán {fmt_dmy(sd[1])} ({sd[2]})")
                                n_ok += 1
                            else: ws.append("🆕 Hàng mới (không phải hàng trong kho)")
                            q.at[i, "Cảnh báo"] = " | ".join(ws)
                        pn_done.update(lk for _, lk, *_ in lines)
                        for _, lk, *_ in lines: pn_map.pop(lk, None)
                        pn_slot.empty()
                        st.session_state.quote_df = recalculate_quote_logic(q, params)
                        bump_editor(); st.toast(f"Đã lấy data kho cho {n_ok}/{len({i for i, *_ in lines})} mặt hàng", icon="✔️"); st.rerun()
                if bp.button("✖ Không đồng ý – coi là hàng mới",key="btn_pnconf_no"):
                    for i,lk,*_ in pn_rows:
                        pn_done.add(lk);pn_map.pop(lk,None)
                        st.session_state.get("_q_buyopt",{}).pop(lk,None)
                        q=st.session_state.quote_df
                        if "__stock_ref" in q:q.at[i,"__stock_ref"]=None
                        q.at[i,"Cảnh báo"]="🆕 Hàng mới – bỏ qua data kho theo xác nhận"
                    pn_slot.empty();bump_editor();st.rerun()

        # Hàng mới GIỐNG hàng trong kho >= 95% (không khớp tuyệt đối) -> người bán xác nhận đúng item thì lấy giá mua / NCC / leadtime của kho
        sim_map = st.session_state.get("_q_sim") or {}
        sim_done = st.session_state.setdefault("_simkho_decided", set())
        sim_offers = []
        for i, r in enumerate(st.session_state.quote_df.to_dict("records")):
            if local_parse_money(r.get("Buying price(VND)")) > 0 or local_parse_money(r.get("Buying price(RMB)")) > 0: continue
            lk = sim_line_key(r.get("Item code"), r.get("Item name"), r.get("Specs"))
            for c in sim_map.get(lk, []):
                dk = (lk, safe_str(c["row"].get("id")) or kho_sig(c["row"]))
                if dk not in sim_done: sim_offers.append((i, dk, c, r))
        if sim_offers:
            today = datetime.now().date()
            with st.container(key="card_simkho"):
                st.markdown(f"🔎 **{len({i for i, *_ in sim_offers})} mặt hàng CÓ THỂ ĐÃ CÓ TRONG KHO** (giống ≥ {SIMILAR_KHO_MIN * 100:.0f}% nhưng không khớp tuyệt đối). "
                            "Kiểm tra mã / tên / specs – đúng item thì tick để lấy giá mua, NCC, leadtime của kho.")
                def _desc(x, code_f, name_f, specs_f): return " · ".join(v for v in (safe_str(x.get(code_f)), safe_str(x.get(name_f)), safe_str(x.get(specs_f))) if v)
                def _age(c):
                    if not c["date"]: return "? (không rõ ngày)"
                    d = (today - c["date"]).days
                    return f"{d} ngày" + (" 🕰️ quá lâu – hỏi lại giá NCC" if d > SIMILAR_KHO_STALE_DAYS else "")
                def _buy(x):
                    rmb, rate = to_float(x.get("buying_price_rmb")), to_float(x.get("exchange_rate"))
                    return rmb * rate if rmb > 0 and rate > 0 else to_float(x.get("buying_price_vnd"))
                history_orders = fetch_all_rows("db_customer_orders") + load_data("crm_purchases").to_dict("records")   # đọc 1 lần, không lặp theo từng dòng
                history_aliases = fetch_all_rows("crm_item_aliases")
                df_sim = pd.DataFrame([{"Đúng item này": False, "No": safe_str(r.get("No")), "Hàng báo giá": _desc(r, "Item code", "Item name", "Specs"),
                                        "Hàng trong kho": _desc(c["row"], "item_code", "item_name", "specs"), "Giống": f"{c['score'] * 100:.1f}%",
                                        "Ngày giá kho": fmt_dmy(c["date"].isoformat()) if c["date"] else "", "Cách đây": _age(c),
                                        "NCC": safe_str(c["row"].get("supplier_name")),
                                        "Khách nguồn": safe_str(c["row"].get("customer")),
                                        "Chứng từ nguồn": safe_str(c["row"].get("po_no")),
                                        "ID kho": safe_str(c["row"].get("id")),
                                        "Lịch sử khách hàng / PO":quote_sales_history_text(dict(r,__stock_ref=quote_stock_reference(r,c["row"])),history_orders,history_aliases),
                                        "Giá mua (VND)": local_fmt_vnd(_buy(c["row"])) if _buy(c["row"]) > 0 else "chưa có giá"} for i, _, c, r in sim_offers])
                ed_sim = st.data_editor(df_sim, hide_index=True, width="stretch", disabled=[c for c in df_sim.columns if c != "Đúng item này"],
                                        key=f"simkho_ed_{st.session_state.get('editor_ver', 0)}")
                bs = st.container(horizontal=True, vertical_alignment="center", gap="small")
                if bs.button("✅ Dùng data kho cho dòng đã tick", key="btn_simkho_yes", type="primary"):
                    picked = {}
                    for (i, dk, c, r), use in zip(sim_offers, ed_sim["Đúng item này"].tolist()):
                        if is_true(use) and (i not in picked or c["score"] > picked[i][1]["score"]): picked[i] = (dk, c)
                    if not picked: st.warning("Chưa tick dòng nào.")
                    else:
                        for i, (dk, c) in picked.items():
                            k = c["row"]; q = st.session_state.quote_df
                            rmb, rate = to_float(k.get("buying_price_rmb")), to_float(k.get("exchange_rate"))
                            q.at[i, "Buying price(RMB)"] = rmb; q.at[i, "Exchange rate"] = rate; q.at[i, "Buying price(VND)"] = _buy(k)
                            quote_set_stock(q, i, k)
                            q.at[i, "Supplier"] = safe_str(k.get("supplier_name")); q.at[i, "Leadtime"] = safe_str(q.at[i, "Leadtime"]) or LEADTIME_DEFAULT
                            if not safe_str(q.at[i, "SKU"]) and safe_str(k.get("sku")): q.at[i, "SKU"] = safe_str(k.get("sku")).upper()
                            old_w = [w for w in safe_str(q.at[i, "Cảnh báo"]).split(" | ") if w and not w.startswith(("⚠️ Không tìm thấy", "🔎 Giống kho"))]
                            age = (today - c["date"]).days if c["date"] else None
                            q.at[i, "Cảnh báo"] = " | ".join(old_w + [
                                f"Giá tham khảo đã chọn {c['score'] * 100:.1f}% · Kho · PO {safe_str(k.get('po_no'))} · KH {safe_str(k.get('customer'))} · SPECS {safe_str(k.get('specs'))} · ID {safe_str(k.get('id'))} · xác nhận {CURRENT_USER['username']}"
                                + (f" · {age} ngày" if age is not None and age > SIMILAR_KHO_STALE_DAYS else "")])
                        sim_done.update(dk for i, dk, _, _ in sim_offers if i in picked)
                        st.session_state.quote_df = recalculate_quote_logic(st.session_state.quote_df, params)
                        bump_editor(); st.toast(f"Đã lấy data kho cho {len(picked)} dòng", icon="✔️"); st.rerun()
                if bs.button("✖ Không phải – giữ là hàng mới", key="btn_simkho_no"):
                    sim_done.update(dk for _, dk, _, _ in sim_offers)
                    for i in {i for i, *_ in sim_offers}:
                        q = st.session_state.quote_df
                        q.at[i, "Cảnh báo"] = " | ".join(w for w in safe_str(q.at[i, "Cảnh báo"]).split(" | ") if w and not w.startswith("🔎 Giống kho"))
                    bump_editor(); st.rerun()

        # Kho có NHIỀU GIÁ MUA khác nhau cho 1 hàng (NCC báo lại giá mới, nhiều NCC...) -> app tạm lấy giá mới nhất, người làm báo giá CHỌN giá dùng
        opt_map = st.session_state.get("_q_buyopt") or {}
        opt_done = st.session_state.setdefault("_buyopt_decided", set())
        opt_rows = []
        for i, r in enumerate(st.session_state.quote_df.to_dict("records")):
            lk = sim_line_key(r.get("Item code"), r.get("Item name"), r.get("Specs"))
            if lk in opt_map and lk not in opt_done: opt_rows.append((i, lk, r, opt_map[lk]))
        if opt_rows:
            today = datetime.now().date()
            with st.container(key="card_buyopt"):
                st.markdown(f"⚖️ **Chọn giá mua tham khảo cho {len(opt_rows)} mặt hàng**. "
                            "Đối chiếu độ tương đồng, SPECS, khách và chứng từ nguồn. Tick một giá cho mỗi dòng cần áp dụng, hoặc bỏ qua để giữ giá đang nhập.")
                history_orders = fetch_all_rows("db_customer_orders") + load_data("crm_purchases").to_dict("records")
                history_aliases = fetch_all_rows("crm_item_aliases")
                def _ph_hist_text(r, o, lk):   # PO khách theo mã; không có -> lịch sử PO/BG tìm theo số nhận dạng (tên khác nhau)
                    t = quote_sales_history_text(dict(r, SKU=r.get("SKU") or o.get("sku")), history_orders, history_aliases)
                    return (st.session_state.get("_q_phhist") or {}).get(lk) or t if t == "Chưa có lịch sử PO" else t
                lines = []
                for i, lk, r, opts in opt_rows:
                    cur = round(local_parse_money(r.get("Buying price(VND)")))
                    low = min(round(kho_buy_vnd(o)) for o in opts)
                    for j, o in enumerate(opts):
                        d = kho_row_date(o)
                        tag = " · ".join(t for t in ("🆕 mới nhất" if j == 0 else "", "💰 thấp nhất" if round(kho_buy_vnd(o)) == low else "") if t)
                        lines.append((i, lk, o, {"Chọn": False,
                                                 "No": safe_str(r.get("No")), "Hàng": safe_str(r.get("Item code")) or safe_str(r.get("Item name")),
                                                 **buy_option_cells(o, today),
                                                 "Nguồn": safe_str(o.get("_src")) or ("Kho " + safe_str(o.get("po_no"))).strip(),
                                                 "Tương đồng (%)": o.get("_similarity"), "Khách nguồn": safe_str(o.get("_source_customer") or o.get("customer")), "SPECS nguồn": safe_str(o.get("_source_specs") or o.get("specs")), "ID nguồn": safe_str(o.get("_source_id") or o.get("id")), "Chứng từ nguồn": safe_str(o.get("_source_ref") or o.get("po_no")), "Ghi chú nguồn": safe_str(o.get("_source_note") or o.get("note")),
                                                 "Lịch sử khách hàng / PO":_ph_hist_text(r, o, lk),
                                                 "Leadtime": safe_str(o.get("leadtime")), "Ghi chú": tag}))
                df_opt = pd.DataFrame([x[3] for x in lines])
                ed_opt = st.data_editor(df_opt, hide_index=True, width="stretch", disabled=[c for c in df_opt.columns if c != "Chọn"],
                                        key=f"buyopt_ed_{st.session_state.get('editor_ver', 0)}")
                bo = st.container(horizontal=True, vertical_alignment="center", gap="small")
                if bo.button("✅ Áp giá đã chọn", key="btn_buyopt_yes", type="primary"):
                    picks = {}
                    for (i, lk, o, _), use in zip(lines, ed_opt["Chọn"].tolist()):
                        if is_true(use): picks.setdefault((i, lk), []).append(o)
                    multi = sorted({safe_str(st.session_state.quote_df.at[i, "No"]) for (i, _), v in picks.items() if len(v) > 1})
                    if not picks: st.warning("Chưa tick giá nào.")
                    elif multi: st.error(f"Dòng {', '.join(multi)}: chỉ tick 1 giá cho mỗi dòng.")
                    else:
                        q = st.session_state.quote_df
                        for (i, lk), (o,) in picks.items():
                            rmb, rate = to_float(o.get("buying_price_rmb")), to_float(o.get("exchange_rate"))
                            q.at[i, "Buying price(RMB)"] = rmb
                            q.at[i, "Exchange rate"] = rate if rmb > 0 and rate > 0 else 0.0
                            q.at[i, "Buying price(VND)"] = float(kho_buy_vnd(o))
                            if "__formulas" in q and isinstance(q.at[i,"__formulas"],dict):
                                q.at[i,"__formulas"]={k:v for k,v in q.at[i,"__formulas"].items() if k not in ("Buying price(RMB)","Buying price(VND)","Exchange rate")}
                            if "_similarity" not in o:
                                quote_set_stock(q, i, o)
                            q.at[i, "Supplier"] = safe_str(o.get("supplier_name")); q.at[i, "Leadtime"] = safe_str(q.at[i, "Leadtime"]) or LEADTIME_DEFAULT
                            d = kho_row_date(o)
                            ws = [w for w in safe_str(q.at[i, "Cảnh báo"]).split(" | ") if w and not w.startswith(("⚖️", "ℹ️"))]
                            q.at[i, "Cảnh báo"] = " | ".join(ws + [f"✔️ Chọn giá {kho_buy_vnd(o):,.0f} – {safe_str(o.get('supplier_name')) or '?'}" + (f" {d:%d/%m/%Y}" if d else "")])
                            if "_similarity" in o:
                                q.at[i, "Cảnh báo"] += f" | Giá tham khảo đã chọn {o.get('_similarity')}% · {safe_str(o.get('_src'))} · Chứng từ {safe_str(o.get('_source_ref'))} · KH {safe_str(o.get('_source_customer'))} · SPECS {safe_str(o.get('_source_specs'))} · ID {safe_str(o.get('_source_id'))} · xác nhận {CURRENT_USER['username']}"
                            opt_done.add(lk)
                        st.session_state.quote_df = recalculate_quote_logic(q, params)
                        bump_editor(); st.toast(f"Đã áp giá cho {len(picks)} dòng", icon="⚖️"); st.rerun()
                if bo.button("Không lấy giá kho – giữ giá đang nhập", key="btn_buyopt_latest"):
                    q = st.session_state.quote_df
                    for i, lk, r, opts in opt_rows:
                        opt_done.add(lk)
                        q.at[i, "Cảnh báo"] = " | ".join(w for w in safe_str(q.at[i, "Cảnh báo"]).split(" | ") if w and not w.startswith("⚖️"))
                    bump_editor(); st.rerun()

        cols_vnd_fmt = ["Buying price(VND)", "Total buying price(VND)", "AP price(VND)", "AP total price(VND)",
                        "Unit price(VND)", NEGO_COL, "Total price(VND)", "GAP", "Profit(VND)", 
                        "End user(%)", "Buyer(%)", "Import tax(%)", "VAT", "Transportation", "Management fee(%)", "Payback(%)"]
        for c in cols_vnd_fmt:
            if c in df_display.columns: 
                df_display[c] = df_display.apply(lambda x: (local_fmt_vnd(x[c]) if safe_str(x[c]) else "") if x["No"] != "TOTAL" else x[c], axis=1)
            
        cols_rmb_fmt = ["Buying price(RMB)", "Total buying price(rmb)", "Exchange rate"]
        for c in cols_rmb_fmt:
            if c in df_display.columns: 
                df_display[c] = df_display.apply(lambda x: (local_fmt_rmb(x[c]) if safe_str(x[c]) else "") if x["No"] != "TOTAL" else x[c], axis=1)
        
        title, view = _q_src_cap, _q_src_full
        _vo = quote_vat_out(params)
        if _vo:   # Gồm VAT bật: 1 dòng tổng tại chỗ (không thêm hàng)
            _sub = st.session_state.quote_df["Total price(VND)"].apply(local_parse_money).sum() if "Total price(VND)" in st.session_state.quote_df else 0
            title.caption(f"{len(st.session_state.quote_df)} hạng mục · Tiền hàng {local_fmt_vnd(_sub)} + VAT {_vo:g}% {local_fmt_vnd(round(_sub * _vo / 100))} = "
                          f"**Tổng gồm VAT {local_fmt_vnd(_sub + round(_sub * _vo / 100))}** VND")
        else: title.caption(f"{len(st.session_state.quote_df)} hạng mục · Đơn vị: VND")   # 20/11 (duyệt): bỏ chữ công thức (đã có ở Cấu hình chi phí & Công thức giá)
        full_cols = bool(st.session_state.get("q_full_cols"))   # FOCUS: chọn ở nút Gọn / Chi phí / Đủ cột trên thanh trên
        compact = ["Select", "No", "Item code", "Item name", "Specs", ORG.COL, IMAGE_COL, CUSTOMS_EN_COL, VAT_NAME_COL, "Q'ty", "Buying price(RMB)", "Buying price(VND)", *target_columns,
                   "AP price(VND)", "Unit price(VND)", NEGO_COL, "Supplier", "Leadtime", CAT_COL, "Total price(VND)", REMARK_COL,
                   "End user(%)", "Buyer(%)", "Import tax(%)", "VAT", "Transportation", "Management fee(%)", "Payback(%)", "Profit(VND)","Profit(%)"]
        _show_line_costs = bool(st.session_state.get("q_line_costs"))   # FOCUS: chế độ "Chi phí" / "Đủ cột" = sửa chi phí từng dòng
        visible = [c for c in (["Select", *QUOTE_SHEET_LABELS, ORG.COL, "Cảnh báo"] if full_cols else compact) if c in df_display]
        if _show_line_costs:
            visible += [c for c in _line_cost_inputs.values() if c not in visible]
        if st.session_state.get("q_show_replacement"):
            visible.append(PO_REPLACEMENT_COL)
        quote_first = [c for c in ("Select", "No", "Item code", PO_REPLACEMENT_COL, "Item name", "Specs", ORG.COL) if c in visible]
        # 16/11 anh Alex: cột ĐIỀN TAY đứng ngay sau Item code/Tên/Specs (dễ điền, tránh nhầm dòng); cột tự tính để sau
        hand = [c for c in (IMAGE_COL, "Supplier", CUSTOMS_EN_COL, VAT_NAME_COL, "Q'ty", UNIT_COL, "Buying price(RMB)", "Exchange rate", "Buying price(VND)", *target_columns,
                            "AP price(VND)", "Unit price(VND)", NEGO_COL, "Leadtime", REMARK_COL, CAT_COL) if c in visible]
        visible = quote_first + hand + [c for c in visible if c not in quote_first and c not in hand]
        _off = {c for c, k in ((NEGO_COL, "nego"), (REMARK_COL, "remark"), (IMAGE_COL, "image")) if not params.get(k)}
        if not params.get("target_on"):
            _off.update(target_columns)
        visible = [c for c in visible if c not in _off]   # Nego/Remark/Image tắt: ẩn hẳn cột (lọc SAU khi xếp thứ tự, 'hand' không thêm lại)
        table_labels = dict(QUOTE_SHEET_LABELS)
        if not full_cols:
            table_labels.update({"Supplier": "Nhà cung cấp", "Buying price(RMB)": "Giá mua (RMB)", "Buying price(VND)": "Giá vốn (VND)", "AP price(VND)": "AP", "Unit price(VND)": "Giá bán", NEGO_COL: "Nego price",
                                 "Total price(VND)": "Thành tiền", "End user(%)": "End user", "Buyer(%)": "Buyer", "Import tax(%)": "Thuế NK",
                                 "VAT": "VAT", "Transportation": "Vận chuyển", "Management fee(%)": "Quản lý", "Payback(%)": "Payback", "Profit(VND)": "Lãi", "Profit(%)":"Lãi (%)"})
        widths, row_height = quote_table_geometry(
            df_display[visible], table_labels, compact=not full_cols, desktop=not IS_MOBILE,
        )
        for col in df_display:
            if col not in (CAT_COL, UNIT_COL, "Select", IMAGE_COL, *_line_cost_inputs.values()):
                df_display[col] = df_display[col].map(lambda v: "" if not safe_str(v) else v)
        if IMAGE_COL in df_display: df_display[IMAGE_COL] = df_display[IMAGE_COL].map(lambda v: drive_img_url(v, 200) or None)
        col_cfg = {c: st.column_config.TextColumn(table_labels.get(c, c), width=widths.get(c, 160),
                   disabled=c not in QUOTE_EDIT_FIELDS, help=QUOTE_SHEET_LABELS.get(c, c))
                   for c in df_display.columns}
        for _k, _col in _line_cost_inputs.items():
            if _col in df_display:
                df_display[_col] = pd.to_numeric(df_display[_col], errors="coerce")
                col_cfg[_col] = st.column_config.NumberColumn(_col, format="localized", disabled=False)
        col_cfg["Select"] = st.column_config.CheckboxColumn("✓", width=48)
        if "TNDN(VND)" in df_display: col_cfg["TNDN(VND)"] = st.column_config.NumberColumn("Thuế thu nhập doanh nghiệp", disabled=True)
        col_cfg[IMAGE_COL] = st.column_config.ImageColumn("Image", width=64, help="Ảnh SP gửi khách – tự lấy từ Kho; tick dòng → 📷 Ảnh để upload / lấy lại / bỏ ảnh")
        # Streamlit moves pinned columns ahead of all others: pin the entire
        # requested leading group so selection stays at the far left.
        for c in quote_first:
            col_cfg[c]["pinned"] = True
        col_cfg["__row_id"] = None
        # Use the existing single selection toolbar for delete/copy; suppress the
        # global dynamic-editor wrapper's additional delete checkbox column.
        df_display[DEL_COL] = False
        col_cfg[DEL_COL] = None
        # 17/11 anh Alex: cột chọn DÁN ĐƯỢC cả cột từ Excel (100 item không phải chọn từng dòng) – paste_pick tự khớp tên đúng
        _sup_opts = supplier_options(st.session_state.quote_df.get("Supplier", ()))
        _pick = {"Supplier": supplier_options(), CAT_COL: PRODUCT_CATS, UNIT_COL: UNIT_OPTS}
        col_cfg[CAT_COL] = pick_col(QUOTE_SHEET_LABELS[CAT_COL], PRODUCT_CATS, width=widths.get(CAT_COL, 140))
        _pick[ORG.COL] = ORG.OPTIONS
        col_cfg[ORG.COL] = pick_col(ORG.COL, ORG.OPTIONS, help="Hàng chính hãng hay hàng copy: khác nhãn thì không dùng chung giá. Chỉ nội bộ, không in cho khách", width=120)
        col_cfg[UNIT_COL] = pick_col(QUOTE_SHEET_LABELS[UNIT_COL], UNIT_OPTS, width=widths.get(UNIT_COL, 90))
        if target_columns and params.get("target_on"):
            col_cfg[TARGET_TYPE_COL] = pick_col(TARGET_TYPE_COL, TARGET_PRICE_TYPES, width=150)
            df_display[TARGET_PRICE_COL] = df_display[TARGET_PRICE_COL].map(lambda v: parse_number(v, None)).astype(float)
            col_cfg[TARGET_PRICE_COL] = st.column_config.NumberColumn(TARGET_PRICE_COL, width=150, min_value=0, step=0.01, format="dollar")
        col_cfg["Supplier"] = pick_col(table_labels.get("Supplier", "Supplier"), _sup_opts, width=widths.get("Supplier", 160),
                                       help="Tên Excel khác hoa thường / NCC mới: nút 📋 Dán cả cột. Gán nhiều dòng: tick dòng → ô 'NCC cho dòng đã chọn'")
        # All editable numeric cells are text-capable to accept Excel-like formulas.
        for c in QUOTE_PRICE_VARS:
            if c in df_display: df_display[c] = df_display[c].map(lambda v: "" if not safe_str(v) else (f"{parse_number(v, 0):.12g}" if c == "Q'ty" else str(v)))
        if "No" in df_display: df_display["No"] = df_display["No"].map(lambda v: str(int(parse_number(v, 0))) if safe_str(v) else "")
        if manual_source:
            def request_match(): st.session_state["_q_pending_match"] = True
            _slot_q.button("🔗 Matching", key="btn_q_man_add", help="Matching & tính giá tại bảng này (khớp kho cho các dòng đang nhập)", on_click=request_match)
        if target_columns and not params.get("target_on"):
            df_display = df_display.drop(columns=list(target_columns))
        import crm_hang_g as HG
        hang_g_cols = bool(st.session_state.get("q_hang_g_on")) and can("see_cost")
        if hang_g_cols:   # 04/12 Hàng G: 3 cột ở CUỐI bảng, giá trị lấy từ khoá ẩn của đúng dòng (sửa được khi có quyền sửa chi phí)
            HG.add_display(df_display, st.session_state.quote_df, hang_g_parse)
            col_cfg.update(HG.column_config(st, True))
            visible = [c for c in visible if c not in HG.COLS] + list(HG.COLS)
        # Streamlit hashes the input frame into the native widget identity.
        # Keep one ordered baseline per render and consume native deltas in the
        # callback, including when a toolbar click causes a full rerun.
        grid_widget = f"main_editor_{uuid4().hex}"
        grid_base = df_display.copy()
        canonical_base = st.session_state.quote_df.copy()
        grid_config = dict(col_cfg)
        grid_columns = list(visible)
        grid_params = dict(params)
        grid_picks = dict(_pick)
        grid_dynamic = manual_source
        grid_customer_code, grid_category = customer_code, cat_default
        grid_line_costs = _show_line_costs
        grid_access = {"Select", ORG.COL, *QUOTE_EDIT_FIELDS}
        if hang_g_cols:   # quyền kiểm ở server: không có quyền -> ô Hàng G không bao giờ được áp
            grid_access.update(HG.COLS)
        if grid_line_costs:
            grid_access.update(_line_cost_inputs.values())
        grid_height = min(690, max(190, 45 + row_height * (len(grid_base) + 1)))
        grid_row_height = row_height
        grid_draft_key = draft_key()
        grid_unknown = {}
        needs_page_refresh = False

        def commit_grid_delta(delta, base, writer, widget):
            nonlocal grid_unknown
            edited = apply_grid_edits(base, delta, grid_access, grid_dynamic)
            edited = quote_rescue_paste(edited, base)
            edited, grid_unknown = paste_pick(edited, grid_picks)
            for position, row in enumerate(edited.to_dict("records")):
                if not safe_str(row.get("__row_id")) and quote_row_active(row):
                    edited.at[edited.index[position], "__row_id"] = sha256(f"{widget}:{position}".encode()).hexdigest()[:32]
            updated = quote_sync_editor(edited, canonical_base, grid_params, grid_customer_code, grid_category)
            if grid_line_costs:
                updated = _merge_line_costs(updated, edited, grid_params)
            if hang_g_cols:   # chỉ dòng có ô Hàng G vừa đổi; dòng khác giữ nguyên cờ + số
                updated = HG.merge(updated, edited, grid_params, quote_calculate, hang_g_parse, quote_row_active,
                                   can("see_cost"), CURRENT_USER.get("username", ""), st.session_state)
            if entity == "NEXGA":
                previous = {safe_str(r.get("__row_id")): r for r in canonical_base.to_dict("records")}
                edited_by_id = {safe_str(r.get("__row_id")): r for r in edited.to_dict("records")}
                for idx, row in updated.iterrows():
                    rid = safe_str(row.get("__row_id"))
                    old = previous.get(rid, {})
                    raw = edited_by_id.get(rid, {})
                    name = safe_str(row.get("Item name"))
                    explicit = safe_str(raw.get(CAT_COL)) != safe_str(old.get(CAT_COL)) and bool(safe_str(raw.get(CAT_COL)))
                    if not explicit and name != safe_str(old.get("Item name")):
                        inferred = infer_nexga_category(name)
                        if inferred and inferred != safe_str(row.get(CAT_COL)):
                            updated.at[idx, CAT_COL] = inferred
                            st.session_state["_quote_grid_refresh"] = True
            if grid_params.get("remark") and not updated.empty:
                updated, filled = ORG.remark_frame(updated, st.session_state)   # vừa chọn nhãn Original / Copy -> hiện ngay ở Remark
                if filled: st.session_state["_quote_grid_refresh"] = True
            st.session_state.quote_df = updated
            marker = {"writer": writer, "edit": edit_digest(widget, delta)}
            st.session_state[f"_quote_draft_grid_{grid_draft_key}"] = marker
            st.session_state[f"_quote_draft_ack_{grid_draft_key}"] = {
                "scope": draft_scope, "writer": writer, "draft": grid_draft_key, "widget": widget, "delta": delta,
            }
            save_quote_draft()

        recovery = st.session_state.pop(recovery_key, None)
        if recovery:
            try:
                recovery_grid = pd.DataFrame(**recovery["grid"])
                commit_grid_delta(recovery["delta"], recovery_grid, recovery["writer"], recovery["widget"])
            except (KeyError, ValueError, TypeError):
                st.warning("Không đọc được thay đổi đã lưu trên trình duyệt.")
            else:
                st.rerun()

        def on_grid_change():
            nonlocal needs_page_refresh
            # 27/11 (=ap ra 0): ghi ô vừa gõ NGAY (chỉ vào session, chưa ghi DB). Trước đây quá 60s đăng nhập thì hoãn qua
            # 2 lần chạy lại toàn trang -> bảng đổi key giữa chừng, ô gõ ngay sau đó bị mất (AP mất -> =ap ra 0).
            # Kiểm đăng nhập vẫn giữ: cần kiểm thì chạy lại cả trang (app tự kiểm trước khi vẽ / đồng bộ nháp lên DB).
            auth_due = time.monotonic() - st.session_state.get("_auth_checked_at", 0) >= 60
            old_rows = st.session_state.quote_df
            commit_grid_delta(st.session_state[grid_widget], grid_base, draft_writer, grid_widget)
            new_rows = st.session_state.quote_df
            def n_items(rows):   # số dòng có hàng thật (dòng trống mẫu không tính)
                return sum(quote_row_active(r) for r in rows.to_dict("records")) if not rows.empty else 0
            def selected_ids(rows):
                return set(rows.loc[rows["Select"].map(is_true), "__row_id"]) if {"Select", "__row_id"} <= set(rows) else set()
            # Selection changes expose different row actions. The first / last
            # line or a validation change affects the available quote actions.
            # Đang mở REVIEW: bảng review nằm ngoài fragment -> phải vẽ lại cả trang mới thấy giá vừa gõ.
            needs_page_refresh = (auth_due or st.session_state.get("show_review", False)
                                  or old_rows.empty != new_rows.empty or n_items(new_rows) < n_items(old_rows)   # 28/11: dòng vừa xoá hết dữ liệu -> vẽ lại, không còn số cũ (Thành tiền/Lãi)
                                  or selected_ids(old_rows) != selected_ids(new_rows)
                                  or quote_has_input_errors(old_rows) != quote_has_input_errors(new_rows))
            # Callback có thể thuộc lượt vẽ trước (bấm REVIEW khi ô còn đang gõ) -> biến nonlocal không tới fragment hiện tại; đánh dấu qua session.
            if needs_page_refresh: st.session_state["_quote_grid_refresh"] = True

        if st.__version__ == "1.52.1":
            browser(scope=draft_scope, editor={
                "widget": grid_widget, "writer": draft_writer, "draft": grid_draft_key,
                "revision": draft_queue.revisions.get(grid_draft_key), "payload": quote_draft_payload(),
                "grid": json.loads(grid_base.to_json(orient="split", index=False)),
            }, key="quote_browser_editor")

        # SPEED-UI: lưới Focus (crm_speed_grid) thay st.data_editor – CHỈ đổi lớp hiển thị. Lưới gửi đúng delta kiểu data_editor
        # (cộng dồn so với grid_base) -> vẫn chạy nguyên on_grid_change / commit_grid_delta. Khoá component cố định = không vẽ lại
        # khung mỗi lượt (gõ liên tục như Excel); grid_widget (đổi mỗi lượt) vẫn dùng cho mã dòng mới & nháp như cũ.
        speed_key = "quote_speed_grid"

        def on_speed_change():
            value = st.session_state.get(speed_key) or {}
            if value.get("widget") != grid_widget or not isinstance(value.get("delta"), dict):
                return   # thay đổi của lượt vẽ cũ: lưới tự gửi lại trên bảng mới (theo ack), không áp 2 lần
            st.session_state[grid_widget] = value["delta"]
            try:
                on_grid_change()
            finally:
                st.session_state.pop(grid_widget, None)
                st.session_state["_quote_speed_ack"] = value.get("seq")
            # mã dòng vừa cấp cho dòng trống / dòng mới (sha của grid_widget + vị trí, đúng như commit_grid_delta) ->
            # lưới đặt lại được ô gõ dở vào đúng dòng nếu trang vẽ lại cả bảng ngay sau đó.
            n_add = len(value["delta"].get("added_rows") or [])
            blank = [i for i, rid in enumerate(grid_base["__row_id"].tolist()) if not safe_str(rid)] if "__row_id" in grid_base else []
            have = set(st.session_state.quote_df["__row_id"].astype(str)) if "__row_id" in st.session_state.quote_df else set()
            ids = {str(p): sha256(f"{grid_widget}:{p}".encode()).hexdigest()[:32] for p in [*blank, *range(len(grid_base), len(grid_base) + n_add)]}
            st.session_state["_quote_speed_prev"] = {"widget": grid_widget, "ids": {p: rid for p, rid in ids.items() if rid in have}}
            mode = value.get("quote_view")
            if isinstance(mode, str) and mode in _q_view_modes and mode != st.session_state.get("q_view_mode"):
                # Apply delta using the old grid before rebuilding visible columns.
                st.session_state["q_full_cols"], st.session_state["q_line_costs"] = _q_view_modes[mode]
                st.session_state["_quote_grid_refresh"] = True

        def speed_live():
            """Ô tự tính (Thành tiền, Lãi, GAP...) mới nhất từ quote_df, định dạng y như df_display – để lưới hiện ngay sau mỗi lần gõ."""
            q = st.session_state.quote_df
            calc = [c for c in grid_columns if c not in grid_access and c in q.columns and c not in (IMAGE_COL, "Select", "__row_id")]
            if "__row_id" not in q.columns:
                return {}, {}, {}
            vnd, rmb = set(cols_vnd_fmt), set(cols_rmb_fmt)
            def shown(c, v):
                if c in vnd: return local_fmt_vnd(v) if safe_str(v) else ""
                if c in rmb: return local_fmt_rmb(v) if safe_str(v) else ""
                if c == "No": return str(int(parse_number(v, 0))) if safe_str(v) else ""
                return v if safe_str(v) else ""
            records = q.to_dict("records")
            live = {safe_str(r.get("__row_id")): {c: shown(c, r.get(c)) for c in calc} for r in records}
            # công thức của ô (=AP/0.8 ...) chỉ để HIỆN ở thanh fx / bảng chi tiết – ô sửa vẫn nhận đúng giá trị như data_editor
            fx = {safe_str(r.get("__row_id")): {c: f for c, f in r["__formulas"].items() if c in grid_columns}
                  for r in records if isinstance(r.get("__formulas"), dict) and r["__formulas"]}
            current = st.session_state.get(speed_key) or {}
            n_add = len((current.get("delta") or {}).get("added_rows") or []) if current.get("widget") == grid_widget else 0
            blank = [i for i, rid in enumerate(grid_base["__row_id"].tolist()) if not safe_str(rid)] if "__row_id" in grid_base else []
            ids = {str(p): sha256(f"{grid_widget}:{p}".encode()).hexdigest()[:32] for p in [*blank, *range(len(grid_base), len(grid_base) + n_add)]}
            return live, {p: rid for p, rid in ids.items() if rid in live}, fx

        speed_draft_grid = json.loads(grid_base.to_json(orient="split", index=False))

        def quote_fin_panel(qdf, cfg, gparams, finance):
            """FOCUS 2: nội dung nút Tài chính / Chi phí trong lưới: từng dòng (theo __row_id) + cả báo giá.
            Chỉ cộng các cột đã tính sẵn + gọi estimate_after_tax có sẵn (y như popover Tài chính cũ). Không quyền xem chi phí -> chỉ doanh số / tổng."""
            if qdf is None or qdf.empty or "__row_id" not in qdf:
                return {}
            see = can("see_cost") and can("see_price")
            rows, costs, _ = cost_overview_data(qdf, cfg)
            recs = [r for r in rows.to_dict("records") if quote_row_active(r)]
            if not recs:
                return {}
            num = lambda r, c: parse_number(r.get(c), 0)
            vat = quote_vat_out(gparams)
            money = lambda v: local_fmt_vnd(v)
            pct = lambda a, b: f"{(a / b * 100) if b else 0:.2f}%"
            def fin(rs, whole):
                sales = sum(num(r, "Total price(VND)") for r in rs)
                out = [["Doanh số", money(sales), ""]]
                if see and "Profit(VND)" in qdf:
                    tax = estimate_after_tax(rs, finance.get("cit", CIT_DEFAULT), finance.get("nondeduct", NONDEDUCT_DEFAULT),
                                             finance.get("cit_on_sales", False), finance.get("cit_on_profit", False))
                    good = lambda v: "bad" if v < 0 else "good"
                    out += [["Giá vốn", money(HG.cost_total(rs, hang_g_state, lambda v: parse_number(v, 0))), ""],   # Hàng G: tiền mua đã chọn
                            ["GAP", money(sum(num(r, "GAP") for r in rs)), ""],
                            ["Lãi trước thuế", money(tax["pre"]), good(tax["pre"])],
                            ["Lãi trước thuế (%)", pct(tax["pre"], sales), good(tax["pre"])],
                            ["Thuế TNDN ước tính", money(tax["cit"]), ""],
                            ["Lãi sau thuế", money(tax["after"]), good(tax["after"])],
                            ["Lãi sau thuế (%)", pct(tax["after"], sales), good(tax["after"])]]
                if whole:
                    if vat:
                        out += [[f"VAT {vat:g}%", money(round(sales * vat / 100)), ""]]
                    out += [["Tổng gồm VAT" if vat else "Tổng báo giá", money(sales + round(sales * vat / 100)), "main"]]
                return out
            def cost(rs):
                return [[COST_OVERVIEW[c], money(sum(num(r, c) for r in rs))] for c in costs] if see else []
            per = {}
            for r in recs:
                rid = safe_str(r.get("__row_id"))
                if rid:
                    per[rid] = {"name": " · ".join(v for v in (safe_str(r.get("Item code")), safe_str(r.get("Item name"))) if v)[:60],
                                "no": safe_str(r.get("No")), "fin": fin([r], False), "cost": cost([r])}
            return {"rows": per, "all": {"name": f"Cả báo giá · {len(recs)} hạng mục", "fin": fin(recs, True), "cost": cost(recs)},
                    "cost_label": f"Chi phí · {len(costs)} khoản" if see and costs else ""}

        @st.fragment
        def render_quote_grid():
            if st.session_state.pop("_quote_grid_refresh", False) or needs_page_refresh:
                st.rerun()
            from crm_speed_grid import speed_editor
            live, live_ids, live_fx = speed_live()
            # FOCUS 2: "N khoản chi phí" + "Tài chính" cũ chuyển vào lưới (theo dòng đang chọn). Khung cũ vẫn vẽ nhưng ẩn hẳn (giữ nguyên hàm cũ).
            _legacy = st.container(key="q_cost_legacy")
            _foot_cost, _foot_fin = _legacy.empty(), _legacy.empty()
            _finance = {"cit": grid_params.get("cit", CIT_DEFAULT), "nondeduct": draft_fields["nondeduct"],
                        "cit_on_sales": grid_params.get("cit_on_sales", False), "cit_on_profit": grid_params.get("cit_on_profit", False)}
            speed = _typed_editor(_wrap_rows(speed_editor(
                speed_key, grid_widget, on_speed_change, ack=st.session_state.get("_quote_speed_ack"), live=live, pos_ids=live_ids, fx=live_fx, prev=st.session_state.get("_quote_speed_prev"), quote_view=st.session_state["q_view_mode"],
                fin=quote_fin_panel(st.session_state.quote_df, grid_config, grid_params, _finance),
                scope=draft_scope, editor={"widget": grid_widget, "writer": draft_writer, "draft": grid_draft_key,
                                           "revision": draft_queue.revisions.get(grid_draft_key), "payload": quote_draft_payload(),
                                           "grid": speed_draft_grid})))
            speed(grid_base, column_config=grid_config, column_order=grid_columns,
                  _crm_finance=_finance,
                  _crm_live_costs=st.session_state.quote_df,
                  _crm_cost_slots=(_foot_cost, _foot_fin),
                  num_rows="dynamic" if grid_dynamic else "fixed", width="stretch",
                  row_height=grid_row_height, height=grid_height, key=speed_key,
                  hide_index=True, on_change=on_speed_change)
            paste_pick_note(grid_unknown, {"Supplier": "NCC", CAT_COL: QUOTE_SHEET_LABELS[CAT_COL], UNIT_COL: QUOTE_SHEET_LABELS[UNIT_COL]},
                            strict=(CAT_COL,), opts=grid_picks)
            sync_quote_drafts()
            if not is_service and can("see_cost") and can("see_price"):
                from erp_quote_internal_profit import render as render_internal_quote_profit
                render_internal_quote_profit(st, lambda: st.session_state.quote_df.to_dict("records"), grid_params,
                                             allowed=True, is_active=quote_row_active, hang_g_state=hang_g_state)

        save_quote_draft()
        if not needs_page_refresh: st.session_state.pop("_quote_grid_refresh", None)   # lượt vẽ cả trang: đã mới, khỏi chạy lại
        render_quote_grid()
        if manual_source and st.session_state.pop("_q_pending_match", False):
            match_working_quote()

        sel = st.session_state.quote_df["Select"].apply(is_true) if "Select" in st.session_state.quote_df.columns else pd.Series(dtype=bool)
        def _q_del():
            _q_before = st.session_state.quote_df.copy()   # 05/12 anh Alex: giữ bản trước khi xoá để ↩ Hoàn tác nếu xoá nhầm
            q = st.session_state.quote_df[~sel].reset_index(drop=True)
            q["No"] = range(1, len(q) + 1)
            st.session_state.quote_df = q
            st.session_state["_q_undo_del"] = {"before": _q_before, "after": q.copy(), "n": int(sel.sum())}
            bump_editor(); rerun_local(st)
        def _q_copy():
            dup = st.session_state.quote_df[sel].copy(); dup["Select"] = False
            import uuid as _uuid, crm_hang_g as _HG
            dup = _HG.reset_copies(dup, lambda: _uuid.uuid4().hex)   # dòng sao chép = dòng mới: mã dòng mới, Hàng G tắt
            q = pd.concat([st.session_state.quote_df.assign(Select=False), dup], ignore_index=True)
            q["No"] = range(1, len(q) + 1)
            st.session_state.quote_df = q
            bump_editor(); rerun_local(st)
        def _q_move(step=0, to=None):   # 28/11 đổi thứ tự item
            st.session_state.quote_df = move_rows(st.session_state.quote_df, sel.values, step, to)
            bump_editor(); rerun_local(st)
        def _q_sup():   # gán / gõ NCC mới cho các dòng đã tick
            def _set():
                v = safe_str(st.session_state.get("q_sup_pick")).strip()
                if v: st.session_state.quote_df.loc[sel.values, "Supplier"] = v; bump_editor(); st.toast(f"Đã gán NCC {v} cho {int(sel.sum())} dòng", icon="🏭")
                st.session_state.pop("q_sup_pick", None)
            st.selectbox("NCC cho dòng đã chọn", _sup_opts, index=None, key="q_sup_pick", placeholder="🏭 NCC cho dòng đã chọn (gõ để tìm / thêm mới)",
                         accept_new_options=True, on_change=_set, label_visibility="collapsed", width=300)
        def _q_img():   # 18/11 anh Alex: nút 🖼 Thêm ảnh luôn hiện – tick dòng → upload; dòng đã có ảnh (báo giá / Kho) thì HỎI ghi đè
            q = st.session_state.quote_df; idx = list(q.index[sel.values]) if len(sel) == len(q) else []
            with st.popover("🖼 Thêm ảnh", help="Tick dòng trong bảng → upload ảnh (lưu Google Drive + Kho). Ảnh cũ chỉ bị thay khi bạn bấm Ghi đè."):
                if not idx: st.caption("Tick dòng cần gắn ảnh trong bảng trước."); return
                rows = [q.loc[i].to_dict() for i in idx]
                cur = next((safe_str(r.get(IMAGE_COL)) for r in rows if safe_str(r.get(IMAGE_COL))), "")
                if cur: st.image(drive_img_url(cur, 400), width=160, caption="Ảnh hiện tại")
                uk = f"q_img_up_{st.session_state.get('editor_ver', 0)}_{st.session_state.get('_q_img_up_ver', 0)}"
                f = st.file_uploader("Upload ảnh (png / jpg)", type=["png", "jpg", "jpeg", "webp"], key=uk)
                def _save(over):
                    link, n_kho = quote_image_upload(f.getvalue(), rows, overwrite=over)
                    if not link: st.error("☁️ Chưa lưu được lên Google Drive – kiểm tra kết nối Drive."); return
                    q.loc[idx, IMAGE_COL] = link; q.loc[idx, "__img_try"] = True; bump_editor()
                    if not params.get("image"): st.session_state["_q_image_turn_on"] = True   # chưa bật Image -> tự bật để thấy cột ảnh
                    st.toast(f"Đã lưu ảnh cho {len(idx)} dòng" + (f" · Kho {n_kho} dòng" if n_kho else ""), icon="🖼"); rerun_local(st)
                if f:
                    n_q = sum(1 for r in rows if safe_str(r.get(IMAGE_COL)))
                    n_k = sum(1 for k in quote_image_kho_rows(rows) if safe_str(k.get("image_path")).lower().startswith("http"))
                    if n_q or n_k:
                        _has = ", ".join(t for t in ((f"{n_q} dòng báo giá" if n_q else ""), (f"{n_k} dòng Kho cùng item" if n_k else "")) if t)
                        st.warning(f"⚠️ Đã có ảnh ({_has}). Ghi đè bằng ảnh mới?")
                        _c = st.container(horizontal=True, gap="small")
                        if _c.button("✅ Ghi đè", key="btn_q_img_over", type="primary"): _save(True)
                        if _c.button("Không", key="btn_q_img_keep"):
                            st.session_state["_q_img_up_ver"] = st.session_state.get("_q_img_up_ver", 0) + 1; st.toast("Giữ ảnh cũ", icon="↩"); rerun_local(st)
                    elif st.button(f"💾 Lưu ảnh cho {len(idx)} dòng", key="btn_q_img_save", type="primary"): _save(False)
                _b = st.container(horizontal=True, gap="small")
                if _b.button("📦 Lấy từ Kho", key="btn_q_img_kho", help="Lấy lại ảnh Kho theo mã / tên + specs của item"):
                    q2, n = quote_fill_images(q, idx, overwrite=True); q2.loc[idx, "__img_try"] = True
                    st.session_state.quote_df = q2; bump_editor()
                    st.toast(f"Kho có ảnh cho {n}/{len(idx)} dòng", icon="📦"); rerun_local(st)
                if cur and _b.button("🗑 Bỏ ảnh", key="btn_q_img_del", help="Bỏ ảnh khỏi báo giá này (ảnh trong Kho giữ nguyên)"):
                    q.loc[idx, IMAGE_COL] = ""; q.loc[idx, "__img_try"] = True; bump_editor(); rerun_local(st)
        _clear_ticks = set_ticks("editor_ver", before=lambda on: st.session_state.quote_df.__setitem__("Select", on))
        _selected_count = int(sel.sum())
        _row_count = len(st.session_state.quote_df)
        with view:
            drag_sort_box(lambda: st.session_state.quote_df, lambda d: (st.session_state.__setitem__("quote_df", d), bump_editor(), rerun_local(st)), "q_drag")
            paste_col_box(lambda: st.session_state.quote_df, lambda d: (st.session_state.__setitem__("quote_df", d), bump_editor()),
                          _pick, "q_paste", {"Supplier": "Nhà cung cấp", CAT_COL: QUOTE_SHEET_LABELS[CAT_COL], UNIT_COL: QUOTE_SHEET_LABELS[UNIT_COL]}, tick="Select")
            if not _selected_count and _row_count:
                st.button("☑ Tất cả", key="sel_q_all", on_click=_clear_ticks, args=(True,))
        _q_undo = st.session_state.get("_q_undo_del")
        if _q_undo and not st.session_state.quote_df.equals(_q_undo["after"]):
            st.session_state.pop("_q_undo_del", None); _q_undo = None   # đã sửa bảng sau khi xoá -> không hoàn tác nữa (tránh mất chỗ vừa sửa)
        if _q_undo and not _selected_count:
            def _q_undo_do():
                u = st.session_state.pop("_q_undo_del", None)
                if u is not None:
                    st.session_state.quote_df = u["before"].assign(Select=False) if "Select" in u["before"].columns else u["before"]
                    bump_editor(); st.toast(f"Đã khôi phục {u['n']} dòng vừa xoá", icon="↩")
            with _q_sel_slot, st.container(horizontal=True, vertical_alignment="center", gap="small", key="q_undo_bar"):
                st.markdown(f'<span class="crm-selcount">Đã xoá <b>{_q_undo["n"]}</b> dòng</span>', unsafe_allow_html=True, width="content")
                st.button("↩ Hoàn tác", key="q_undo_btn", type="primary", on_click=_q_undo_do, shortcut="Ctrl+Z", help="Khôi phục các dòng vừa xoá (Ctrl+Z)")
                st.button("✕", key="q_undo_x", help="Ẩn", on_click=lambda: st.session_state.pop("_q_undo_del", None))
        if _selected_count:
            selection_bar(_selected_count, "sel_q", on_delete=_q_del, on_copy=_q_copy, what="dòng", need_pw=False, slot=_q_sel_slot,
                          extra=_q_sup, total=_row_count, tools=_q_img, on_clear=_clear_ticks, on_move=_q_move)
    if view_mode == "editor" and _q_edit_cm is not None:
        _q_edit_cm.__exit__(None, None, None)   # FOCUS 2: hết vùng SOẠN; Review / kết quả xuất / lưu hiện ở dưới
    # 6. TOOLBAR & SAVING
    CUSTOMER_COLS = (["No", "Item code", "Item name", VAT_NAME_COL, UNIT_COL, "Specs"] + ([IMAGE_COL] if params.get("image") else []) + ["Q'ty", "Unit price(VND)"] + ([NEGO_COL] if params.get("nego") else [])
                     + ["Total price(VND)", "Leadtime"] + ([REMARK_COL] if params.get("remark") else []))
    vat_out = quote_vat_out(params)
    _img_on = bool(params.get("image"))
    q_imgs = lambda qdf: quote_line_images(qdf, st.session_state.setdefault("_q_img_cache", {})) if _img_on else {}   # ảnh đã tải giữ lại cho lần xuất sau

    from crm_quote_overwrite_drive import QuoteDriveWriter, confirm_overwrite_export

    def _q_existing_drive_writer(path):
        service = get_drive_service()
        if not service:
            raise ValueError("Chưa kết nối Google Drive.")
        def children(parent, name):
            page = service.files().list(
                q=f"'{drive_q(parent)}' in parents and name='{drive_q(name)}' "
                  "and mimeType='application/vnd.google-apps.folder' and trashed=false",
                fields="nextPageToken,files(id)", pageSize=2,
            ).execute()
            return [] if page.get("nextPageToken") else [f["id"] for f in page.get("files", [])]
        folder = unique_quote_folder(ROOT_FOLDER_ID, path, children)
        return QuoteDriveWriter(service, folder, escape_query=drive_q,
                                make_media=lambda data, mime: MediaIoBaseUpload(io.BytesIO(data), mimetype=mime, resumable=True))

    def build_quote_workbook(qdf, export_number, export_day):
        """File báo giá cho khách: CHỈ thông tin cơ bản (không hoa hồng/phí/lợi nhuận).
        Đã chọn pháp nhân + có form QUOTE-<PN> -> điền form của pháp nhân (theo nhãn / tên cột).
        Chưa chọn pháp nhân: template 'AAA-QUOTATION' nếu có; không có thì tự tạo form chuẩn."""
        qdf = qdf.drop(columns=list(target_columns), errors="ignore")
        tmpl_id = None
        df_tmpl = load_data("crm_templates")
        if entity:
            ent_id = ""
            if not df_tmpl.empty and {"template_name", "file_id"}.issubset(df_tmpl.columns):
                m = df_tmpl[df_tmpl["template_name"].astype(str).str.strip().str.upper() == f"QUOTE-{entity}"]
                if not m.empty: ent_id = safe_str(m.iloc[-1]["file_id"])
            fh_e = download_from_drive(ent_id) if ent_id else None
            if fh_e:
                crow = next((c for c in cust_db.to_dict("records") if safe_str(c.get("short_name")) == cust_name), {}) if not cust_db.empty else {}
                lts = [safe_str(x) for x in qdf.get("Leadtime", pd.Series(dtype=str)).tolist() if safe_str(x)]
                imgs = q_imgs(qdf)
                lines = [{"name": r.get("Item name"), "code": r.get("Item code"), "specs": r.get("Specs"), "qty": local_parse_money(r.get("Q'ty")),
                          "unit": safe_str(r.get(UNIT_COL)) or "EA", "price": local_parse_money(r.get("Unit price(VND)")), "nego": local_parse_money(r.get(NEGO_COL)),
                          "note": safe_str(r.get(REMARK_COL)) if params.get("remark") else "",
                          "vat_name": safe_str(r.get(VAT_NAME_COL)),
                          "leadtime": safe_str(r.get("Leadtime")) or LEADTIME_DEFAULT, "category": safe_str(r.get(CAT_COL)), "image": imgs.get(i)}
                         for i, r in enumerate(qdf.to_dict("records"))]
                info = {"quote_no": export_number, "date": export_day, "vat_out": vat_out, "include_vat_name": True, "nego": bool(params.get("nego")), "remark": bool(params.get("remark")), "leadtime": max(lts, key=leadtime_days) if lts else "", "quote_leadtime_format": True, "warranty": warranty,
                        "prepared_by": CURRENT_USER.get("full_name") or CURRENT_USER.get("username", ""),
                        "known_shorts": cust_db["short_name"].astype(str).tolist() if not cust_db.empty and "short_name" in cust_db.columns else [],
                        "customer": {"short": cust_name, "name": safe_str(crow.get("eng_name")) or safe_str(crow.get("vn_name")) or cust_name,
                                     "name_vn": safe_str(crow.get("vn_name")), "address": safe_str(crow.get("address_1")) or safe_str(crow.get("address_2")),
                                     "address2": safe_str(crow.get("address_2")) if safe_str(crow.get("address_1")) else "", "contact": safe_str(crow.get("contact_person")),
                                     "phone": safe_str(crow.get("phone")), "is_epe": safe_str(crow.get("is_epe"))}}
                _lack = [t for k, t in (("address", "địa chỉ"), ("contact", "người liên hệ"), ("phone", "số điện thoại")) if not info["customer"][k]]
                if _lack: st.warning(f"⚠️ Khách {cust_name} chưa có {', '.join(_lack)} trong Master data – ô đó trên báo giá để trống. Bổ sung rồi xuất lại nếu cần.")
                return load_workbook(io.BytesIO(fill_entity_quote(fh_e.getvalue(), entity, info, lines,
                                                                   add_images=_img_on))), f"form pháp nhân {entity}"
            st.warning(f"⚠️ Chưa có form báo giá của pháp nhân {entity} (Master data › Template, tên QUOTE-{entity}) "
                       + ("hoặc không tải được từ Drive" if ent_id else "") + " – đang xuất form mặc định.")
        qdf = customer_item_rows(qdf)
        if not df_tmpl.empty and {"template_name", "file_id"}.issubset(df_tmpl.columns):
            m = df_tmpl[df_tmpl['template_name'].astype(str).str.contains("AAA-QUOTATION", case=False, na=False)]
            if not m.empty: tmpl_id = safe_str(m.iloc[-1]['file_id'])
        fh = download_from_drive(tmpl_id) if tmpl_id else None
        if fh:
            from copy import copy as _copy
            wb = load_workbook(fh); ws = wb.active
            # Leadtime chung = leadtime DÀI NHẤT trong báo giá (trước đây lấy dòng đầu tiên)
            lts = [safe_str(x) for x in qdf.get("Leadtime", pd.Series(dtype=str)).tolist() if safe_str(x)]
            ws['H8'] = max(lts, key=leadtime_days) if lts else ""
            # Tìm dòng TOTAL của template: nếu số dòng hàng nhiều hơn chỗ trống -> chèn thêm dòng, không ghi đè phần cuối
            n, start, total_r = len(qdf), 11, None
            for rr in range(start, ws.max_row + 1):
                if any(norm_key(ws.cell(rr, cc).value).startswith(("total", "tongcong", "grandtotal")) for cc in range(1, 11)):
                    total_r = rr; break
            if total_r and n > total_r - start:
                extra = n - (total_r - start)
                below = [mr for mr in list(ws.merged_cells.ranges) if mr.min_row >= total_r]
                for mr in below: ws.unmerge_cells(str(mr))
                ws.insert_rows(total_r, extra)
                for mr in below: mr.shift(row_shift=extra); ws.merge_cells(str(mr))
                for rr in range(total_r, total_r + extra):        # chép định dạng của dòng hàng đầu tiên
                    for cc in range(1, 11):
                        src = ws.cell(start, cc)
                        if src.has_style: ws.cell(rr, cc)._style = _copy(src._style)
                total_r += extra
            _ng = bool(params.get("nego")); tc = 9 if _ng else 8          # Nego bật: chèn cột H "Nego price", thành tiền sang I
            if _ng: xl_insert_col(ws, 8, 7, start - 1); ws.cell(start - 1, 8).value = "Nego price"
            _sub = qdf["Total price(VND)"].apply(local_parse_money).sum()
            if total_r:
                ws.cell(total_r, tc).value = _sub
                if vat_out:                                         # Gồm VAT: thêm VAT x% + TOTAL (INCL. VAT) dưới dòng tổng
                    xl_insert_rows(ws, total_r + 1, 2, style_row=total_r)
                    _lc = next((c for c in range(1, tc) if safe_str(ws.cell(total_r, c).value)), tc - 1)
                    ws.cell(total_r + 1, _lc).value = f"VAT {vat_out:g}%"; ws.cell(total_r + 2, _lc).value = "TOTAL (INCL. VAT)"
                    ws.cell(total_r + 1, tc).value = round(_sub * vat_out / 100); ws.cell(total_r + 2, tc).value = _sub + round(_sub * vat_out / 100)
            for i, row in enumerate(qdf.to_dict('records')):
                r = start + i
                ws[f'A{r}'] = row.get('No'); ws[f'C{r}'] = row.get('Item code'); ws[f'D{r}'] = row.get('Item name')
                ws[f'E{r}'] = row.get('Specs'); ws[f'F{r}'] = local_parse_money(row.get("Q'ty"))
                ws[f'G{r}'] = local_parse_money(row.get("Unit price(VND)")); ws.cell(r, tc).value = local_parse_money(row.get("Total price(VND)"))
                if _ng: ws[f'H{r}'] = local_parse_money(row.get(NEGO_COL)) or local_parse_money(row.get("Unit price(VND)"))
            if params.get("remark"):                                # Remark bật: thêm cột Remark sau cột thành tiền
                xl_insert_col(ws, tc + 1, tc, start - 1); ws.cell(start - 1, tc + 1).value = "Remark"
                for i, row in enumerate(qdf.to_dict('records')): ws.cell(start + i, tc + 1).value = safe_str(row.get(REMARK_COL)) or None
                tc += 1
            if _img_on:                                             # Image bật: thêm cột Image cuối bảng, ảnh thu nhỏ từng dòng
                xl_insert_col(ws, tc + 1, tc, start - 1); ws.cell(start - 1, tc + 1).value = "Image"
                for i, b in q_imgs(qdf).items(): xl_put_image(ws, start + i, tc + 1, b)
                tc += 1
            from openpyxl.utils import get_column_letter
            vat_col = next((h.column for h in ws[start - 1] if norm_key(h.value) in QUOTE_VAT_NAME_HEADERS), None)
            if vat_col is None:
                vat_col = tc + 1
                xl_insert_col(ws, vat_col, tc, start - 1)
            ws.cell(start - 1, vat_col).value = VAT_NAME_COL
            ws.column_dimensions[get_column_letter(vat_col)].width = 24
            for i, value in enumerate(qdf.reindex(columns=[VAT_NAME_COL])[VAT_NAME_COL]):
                cell = ws.cell(start + i, vat_col)
                cell.value = safe_str(value) or None
                if cell.value is not None:
                    cell.data_type = "s"
            # Keep the configured print range, extending it to cover the new customer column.
            if ws.print_area:
                areas = list(ws._print_area.ranges)
                for area in areas:
                    area.max_col = max(area.max_col, vat_col)
                    area.max_row = max(area.max_row, ws.max_row)
                ws.print_area = [area.coord for area in areas]
            tc = max(tc, vat_col)
            put_warranty(ws, warranty, skip=(start, start + n - 1))
            quote_autofit_sheet(ws, start - 1, start + n - 1, tc)
            put_document_number(ws, export_number, header_row=start - 1)
            put_quote_business_date(ws, export_day, header_row=start - 1)
            excel_print_setup(ws, header_row=start - 1)
            quote_keep_seal_whole(ws, start + n + 1, header_row=start - 1)
            return wb, "template AAA-QUOTATION"
        wb = Workbook(); ws = wb.active; ws.title = "QUOTATION"
        bold = Font(bold=True)
        ws.append(["QUOTATION / BẢNG BÁO GIÁ"]); ws["A1"].font = Font(bold=True, size=16)
        # Metadata labels would otherwise print inside the narrow No column,
        # where the adjacent value blocks Excel/LibreOffice text overflow.
        ws.append(["Khách hàng:", None, cust_name]); ws.append(["Số báo giá:", None, export_number])
        ws.cell(ws.max_row, 3).data_type = "s"
        ws.append(["Ngày:", None, export_day.strftime("%d/%m/%Y")]); ws.append(["Loại:", None, "Sửa chữa & Dịch vụ" if is_service else "Hàng mới"])
        ws.append([])
        lbls = st.session_state.get("quote_code_labels") or []
        has2 = False   # trống -> không in cột
        # Mã hiện trên báo giá = mã của KHÁCH (HEV CODE / IMV CODE...), không bao giờ in SKU nội bộ hay NCC
        hdr = ["No", lbls[0] if lbls else "Item code"] + ([lbls[1] if len(lbls) > 1 else "Customer code"] if has2 else []) + \
              ["Item name", "Specs"] + (["Image"] if _img_on else []) + ["Q'ty", "Unit price (VND)"] + (["Nego price (VND)"] if params.get("nego") else []) + ["Amount (VND)", "Leadtime"] + (["Remark"] if params.get("remark") else []) + [VAT_NAME_COL]
        ws.append(hdr)
        for c in ws[ws.max_row]: c.font = bold
        for row in qdf.to_dict('records'):
            ws.append([row.get("No"), row.get("Item code")] + ([safe_str(row.get("Item code 2"))] if has2 else []) +
                      [row.get("Item name"), row.get("Specs")] + ([""] if _img_on else []) + [local_parse_money(row.get("Q'ty")),
                       local_parse_money(row.get("Unit price(VND)"))]
                      + ([local_parse_money(row.get(NEGO_COL)) or local_parse_money(row.get("Unit price(VND)"))] if params.get("nego") else [])
                      + [local_parse_money(row.get("Total price(VND)")), safe_str(row.get("Leadtime"))]
                       + ([safe_str(row.get(REMARK_COL))] if params.get("remark") else [])
                      + [safe_str(row.get(VAT_NAME_COL)) or None])
            vat_cell = ws.cell(ws.max_row, len(hdr))
            if vat_cell.value is not None:
                vat_cell.data_type = "s"
        _pad = [""] * (1 if params.get("nego") else 0)
        _sub = qdf["Total price(VND)"].apply(local_parse_money).sum()
        _ip = [""] if _img_on else []                           # Image bật: cột ảnh sau Specs
        ws.append(["TOTAL", ""] + ([""] if has2 else []) + ["", ""] + _ip + [qdf["Q'ty"].apply(local_parse_money).sum(), ""] + _pad + [_sub, ""])
        for c in ws[ws.max_row]: c.font = bold
        _n_tot = 1
        if vat_out:
            _v = round(_sub * vat_out / 100)
            ws.append([f"VAT {vat_out:g}%", ""] + ([""] if has2 else []) + ["", "", "", ""] + _ip + _pad + [_v, ""])
            ws.append(["TOTAL (INCL. VAT)", ""] + ([""] if has2 else []) + ["", "", "", ""] + _ip + _pad + [_sub + _v, ""])
            for c in ws[ws.max_row]: c.font = bold
            _n_tot = 3
        ws.append([]); ws.append(["Ghi chú: Tổng cộng đã gồm thuế GTGT (VAT). / Total includes VAT."
                                  if vat_out else "Ghi chú: Đơn giá chưa bao gồm thuế GTGT (VAT). / Prices exclude VAT."])
        _wn = re.sub(r"\D", "", warranty)
        ws.append([f"Bảo hành / Warranty: {warranty} ({_wn} months)"])
        from openpyxl.utils import get_column_letter as _gcl
        _W = {"No": 6, "Item name": 30 if not has2 else 18, "Specs": 30, "Q'ty": 8, "Unit price (VND)": 16, "Nego price (VND)": 16, "Amount (VND)": 18, "Leadtime": 12, "Remark": 26, "Image": 17, VAT_NAME_COL: 24}
        for i, h in enumerate(hdr):
            ws.column_dimensions[_gcl(i + 1)].width = _W.get(h, 18)
        # In / PDF rõ ràng: chữ 11, viền bảng, số có dấu phẩy, tiêu đề bảng nền xám + lặp lại mỗi trang
        from openpyxl.styles import PatternFill, Side, Border, Alignment
        thin = Side(style="thin", color="999999"); box = Border(left=thin, right=thin, top=thin, bottom=thin)
        h_row = 7; n_cols = len(hdr)
        for row in ws.iter_rows(min_row=2):
            for c in row:
                if c.font.sz is None or c.font.sz < 11: c.font = Font(bold=c.font.b, size=11)
        for r in range(h_row, h_row + len(qdf) + 1 + _n_tot):
            for cc in range(1, n_cols + 1):
                cell = ws.cell(r, cc); cell.border = box
                cell.alignment = Alignment(vertical="center", wrap_text=True)
                if r == h_row: cell.fill = PatternFill("solid", fgColor="E8ECEF"); cell.font = Font(bold=True, size=11)
                elif isinstance(cell.value, (int, float)): cell.number_format = "#,##0.##" if cc == hdr.index("Q'ty") + 1 else "#,##0"
        for meta_row in range(2, 6):
            ws.merge_cells(start_row=meta_row, start_column=1, end_row=meta_row, end_column=2)
            ws.merge_cells(start_row=meta_row, start_column=3, end_row=meta_row, end_column=n_cols)
            ws.row_dimensions[meta_row].height = 19
            for meta_col in (1, 3):
                ws.cell(meta_row, meta_col).alignment = Alignment(vertical="center", wrap_text=True)
        quote_autofit_sheet(ws, 2, 5, n_cols, grow=False)
        quote_autofit_sheet(ws, h_row, h_row + len(qdf), n_cols)
        if _img_on:
            for i, b in q_imgs(qdf).items(): xl_put_image(ws, h_row + 1 + i, hdr.index("Image") + 1, b)
        _qc = hdr.index("Q'ty")                                  # chữ TOTAL / VAT x% / TOTAL (INCL. VAT) gộp ô trái -> không bị gãy chữ ở cột No
        for r in range(h_row + len(qdf) + 1, h_row + len(qdf) + 1 + _n_tot):
            if _qc > 1: ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=_qc)
            ws.cell(r, 1).alignment = Alignment(horizontal="right", vertical="center")
        excel_print_setup(ws, header_row=h_row, last_col=n_cols)
        return wb, ("form mặc định – ⚠️ KHÔNG tải được template AAA-QUOTATION từ Drive" if tmpl_id else "form mặc định (chưa có template AAA-QUOTATION)")

    if not st.session_state.quote_df.empty:
        # FOCUS: REVIEW · XUẤT · LƯU lên thanh trên (cùng thứ tự chạy, chỉ đổi chỗ hiện); bản xem trước / kết quả xuất vẫn hiện dưới bảng
        c_rev = c_sv = _q_top_actions
        if c_rev.button("Review", key="q_btn_review", help="Xem bản khách hàng nhìn thấy"):
            state["_q_review_snapshot"] = (warranty, entity, tuple(CUSTOMER_COLS), vat_out, quote_day)
            state.show_review = True
            rerun_local(st)
        c_exp = c_rev

        if st.session_state.get("_q_ap_warn"):   # giữ nhắc AP qua rerun sau khi lưu
            st.warning(st.session_state.pop("_q_ap_warn"))
        # 16/11 anh Alex: báo giá Torex có file trên Drive (đã XUẤT) nhưng không có trong Lịch sử vì chưa bấm 💾 LƯU.
        # XUẤT đi qua cùng luồng lưu; khi số đã tồn tại, phải chọn cách lưu trước khi xuất.
        quote_input_errors = quote_has_input_errors(st.session_state.quote_df)
        # FOCUS 2: nút bị khoá thì nói rõ dòng nào chặn (cùng điều kiện quote_has_input_errors, chỉ để hiện)
        _q_rows_chk = st.session_state.quote_df.to_dict("records") if quote_input_errors else []
        _q_bad_f = [safe_str(r.get("No")) or "?" for r in _q_rows_chk if is_true(r.get("__formula_error"))]
        _q_bad_q = [safe_str(r.get("No")) or "?" for r in _q_rows_chk if to_float(r.get("Q'ty")) <= 0]
        _q_short = lambda xs: ", ".join(xs[:6]) + ("…" if len(xs) > 6 else "")
        _q_bad_g = [safe_str(r.get("No")) or "?" for r in _q_rows_chk if is_true(r.get(HANG_G_ON)) and hang_g_state(r)[2]]
        _q_block_parts = ([f"SL = 0: dòng {_q_short(_q_bad_q)}"] if _q_bad_q else []) + \
                         ([f"công thức lỗi: dòng {_q_short(_q_bad_f)}"] if _q_bad_f else []) + \
                         ([f"Hàng G thiếu/sai tiền mua hoặc lý do: dòng {_q_short(_q_bad_g)}"] if _q_bad_g else [])
        _q_warn1 = next((safe_str(r.get("Cảnh báo")) for r in _q_rows_chk
                         if is_true(r.get("__formula_error")) and safe_str(r.get("Cảnh báo"))), "")
        _q_block_msg = ("Chưa lưu / xuất được – " + " · ".join(_q_block_parts)
                        + (f" (vd: {_q_warn1})" if _q_warn1 else "")) if _q_block_parts else ""
        if _q_block_msg:
            _q_margin_slot.caption("⛔ " + " · ".join(_q_block_parts), help=_q_block_msg)
        if c_exp.button("⬇ Xuất Excel", key="q_btn_export", type="primary", help=_q_block_msg or "Tự lưu Lịch sử báo giá trước rồi mới xuất file + lưu Google Drive",
                        disabled=quote_input_errors) and not quote_input_errors:
            st.session_state.update(_q_autosave=True, _q_export_next=True)
        export_number = st.session_state.pop("_q_export_go", "")
        _q_export_day_value = st.session_state.pop("_q_export_date", None)
        _q_export_snapshot = st.session_state.pop("_q_export_snapshot", None)
        if export_number:
            _q_export_df = pd.DataFrame(_q_export_snapshot["rows"]) if _q_export_snapshot else st.session_state.quote_df
            _apm = quote_ap_missing(_q_export_df.to_dict("records"))
            if _apm: st.session_state["_q_ap_warn"] = f"Dòng {', '.join(map(str, _apm))} chưa có AP – GAP chưa tính được (vẫn lưu / xuất)."; st.warning(st.session_state["_q_ap_warn"])
            _qa_rows = _q_export_df.to_dict("records"); _qa = qa_cfg()
            if _q_export_snapshot and (_q_export_snapshot["customer"], _q_export_snapshot["entity"],
                                       _q_export_snapshot["warranty"], _q_export_snapshot["params"]) != (cust_name, entity, warranty, params):
                st.error("Thông tin báo giá đã đổi sau khi lưu. Mở lại đúng bản trong Lịch sử để xuất.")
            elif not cust_name: st.error("Chưa chọn khách hàng!")
            elif not quote_no.strip(): st.error("Nhập Số Báo Giá trước khi xuất file!")
            elif not QA.can_send(_qa_rows, _qa, qa_approvals(), cust_name, role=CURRENT_USER.get("role", "")): st.error(qa_block_msg(_qa_rows, _qa))
            else:
                try:
                    export_day = parse_quote_business_date(_q_export_day_value)
                    if export_day is None:
                        raise ValueError("Chưa xác nhận ngày của phiên bản lưu. Bấm Xuất báo giá lại.")
                    wb, how = build_quote_workbook(_q_export_df, export_number, export_day)
                    out = io.BytesIO(); wb.save(out); data_bytes = out.getvalue()
                    fname = quote_export_stem(cust_name, export_number) + ".xlsx"
                    pname = fname[:-5] + ".pdf"
                    path_list = quote_history_path(cust_name, safe_fname(export_number), export_day)
                    with st.spinner("Đang tạo PDF…"):
                        pdf = xlsx_to_pdf(data_bytes)
                    lnk, _q_drive_problem, _q_pdf_drive = "", "", False
                    if _q_export_snapshot:
                        # A different session may have overwritten the same quote
                        # during PDF generation. Never publish its older bytes.
                        with _quote_save_lock():
                            confirm_overwrite_export(quote_log_rows(export_number, exact=True), cust_name,
                                                     export_number, _q_export_snapshot["history_id"],
                                                     export_day.isoformat(), _q_export_snapshot["saved_at"])
                            try:
                                writer = _q_existing_drive_writer(path_list)
                                writer.publish_pair(fname, data_bytes, pname, pdf)
                                lnk = f"https://drive.google.com/drive/folders/{writer.folder_id}"
                                _q_pdf_drive = True
                            except Exception as err:
                                _q_drive_problem = str(err) if isinstance(err, ValueError) else "Lỗi kết nối hoặc ghi tệp Drive."
                    else:
                        lnk, _ = upload_to_drive_structured(io.BytesIO(data_bytes), path_list, fname)
                        if pdf:
                            try:
                                _q_pdf_link, _q_pdf_id = upload_to_drive_structured(io.BytesIO(pdf), path_list, pname)
                                _q_pdf_drive = bool(_q_pdf_link and _q_pdf_id)
                            except Exception: pass
                    st.session_state.pop("_qh_drive_current", None)
                    if lnk and _q_pdf_drive:
                        st.success(f"✅ Đã tạo Excel và PDF trên Google Drive: {export_number} (dùng {how})")
                    else:
                        st.warning(f"Chưa xác nhận đủ Excel/PDF trên Google Drive. {_q_drive_problem} Tải tệp vừa tạo bên dưới; không dùng bản cũ trong Lịch sử.")
                    _export_folder, _export_xlsx, _export_pdf = st.columns(3, gap="medium", vertical_alignment="center")
                    if lnk: _export_folder.link_button("📂 Mở Folder", lnk, width="stretch")
                    _export_xlsx.download_button("📥 Tải File", data=data_bytes, file_name=fname, mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
                    if pdf:
                        _export_pdf.download_button("📄 Tải PDF", data=pdf, file_name=pname, mime="application/pdf", key="dl_quote_pdf", type="primary", width="stretch")
                    else:
                        st.caption("Chưa tạo được PDF; có thể tải Excel vừa xuất và in từ Excel.")
                except Exception as e: st.error(f"Lỗi xuất Excel: {e}")

        # Giá mua mới (tự điền trong bảng, vd tìm được NCC rẻ hơn) -> THÊM 1 dòng giá vào kho (ngày hôm nay); giá cũ giữ nguyên làm lịch sử
        if st.session_state.get("_quote_saved_msg"): st.toast(st.session_state.pop("_quote_saved_msg"),icon="✅")
        # 16/11 anh Alex: bỏ nút riêng – LƯU báo giá tự lưu giá mua vào Kho; khung dưới chỉ mở khi còn dòng thiếu NCC
        if st.session_state.get("_q_newbuy_open"):
            with st.container(key="card_q_newbuy"):
                st.info("Bạn có muốn lưu giá mua mới này vào kho không? Chỉ các dòng đã tick mới được lưu; giá cũ giữ nguyên lịch sử.")
                if st.button("Không lưu giá mua vào kho",key="btn_q_newbuy_no"):
                    st.session_state["_q_newbuy_open"]=False;st.rerun()
                _nb_purchases = load_data("crm_purchases").to_dict("records")
                _nb_orders = fetch_all_rows("db_customer_orders") + [p for p in _nb_purchases
                    if safe_str(p.get("po_no")) and not safe_str(p.get("note")).startswith("Giá NCC mới")]
                _nb_aliases = fetch_all_rows("crm_item_aliases")
                def _bv(rmb, rate, vnd): return round(rmb * rate) if rmb > 0 and rate > 0 else round(vnd)
                nb = []
                for r in st.session_state.quote_df.to_dict("records"):
                    rmb,rate,buy=quote_buy_for_stock(r,params.get("rate",0))
                    buy=round(buy)
                    if buy <= 0: continue
                    code, name, specs = safe_str(r.get("Item code")), safe_str(r.get("Item name")), safe_str(r.get("Specs"))
                    m, old, already_stored = quote_buy_comparison(r, _nb_purchases)
                    if already_stored: continue
                    od = fmt_dmy(safe_str(m.get("po_date")) or safe_str(m.get("created_at"))) if m else ""
                    if old <= 0: why, dflt = "🆕 Chưa có giá mua trong kho", True
                    elif buy < old: why, dflt = f"⬇️ Rẻ hơn kho {(old - buy) / old * 100:.1f}% (kho {local_fmt_vnd(old)}{' · ' + od if od else ''})", True
                    else: why, dflt = f"⬆️ Đắt hơn kho {(buy - old) / old * 100:.1f}% (kho {local_fmt_vnd(old)}{' · ' + od if od else ''})", True   # NCC tăng giá
                    nb.append({"Lưu": dflt, "No": safe_str(r.get("No")), "Hàng": " · ".join(v for v in (code, name, specs) if v), "Giá mua mới (VND)": local_fmt_vnd(buy),
                               "Giá mua mới (RMB)":rmb,"Tỷ giá":rate,"So với kho": why, "NCC": safe_str(r.get("Supplier")), "_rec": {
                                   "item_code": code or name, "item_name": name, "specs": specs, "sku": safe_str(r.get("SKU")).upper(),
                                   "buying_price_rmb": rmb if rmb > 0 and rate > 0 else 0.0, "exchange_rate": rate if rmb > 0 and rate > 0 else 0.0,
                                   "buying_price_vnd": float(buy), "leadtime": safe_str(r.get("Leadtime")),
                                   **quote_purchase_context(r, cust_name, _nb_orders, _nb_aliases)}})
                if not nb:
                    st.session_state["_q_newbuy_open"] = False
                    st.toast("Giá mua đã có trong kho – không có giá mới để lưu.", icon="✅")   # không rerun: giữ thông báo _q_match_msg vừa hiện
                else:
                    st.markdown(f"💲 **{len(nb)} dòng có giá mua mới cần lưu** – tick dòng muốn lưu (thêm giá mới ngày {vn_now():%d/%m/%Y}, giá cũ giữ làm lịch sử). "
                                "Điền NCC nếu còn trống.")
                    df_nb = pd.DataFrame([{k: v for k, v in x.items() if k != "_rec"} for x in nb])
                    ed_nb = st.data_editor(df_nb, hide_index=True, width="stretch", disabled=[c for c in df_nb.columns if c not in ("Lưu", "NCC")],
                                           key=f"q_newbuy_ed_{st.session_state.get('editor_ver', 0)}")
                    if st.button("💾 Thêm giá mới vào kho", key="btn_q_newbuy_save", type="primary"):
                        pick = [(x, safe_str(e["NCC"])) for x, e in zip(nb, ed_nb.to_dict("records")) if is_true(e["Lưu"])]
                        if not pick: st.warning("Chưa tick dòng nào.")
                        elif any(not s for _, s in pick): st.error("Điền NCC cho các dòng đã tick (để biết giá này của nhà cung cấp nào).")
                        else:
                            note = f"Giá NCC mới {vn_now():%d/%m/%Y} – BG {quote_no.strip() or '(chưa số)'} ({CURRENT_USER['username']})"
                            payloads={}
                            fresh_purchases=_read_table("crm_purchases")
                            for x,s in pick:
                                record=dict(x["_rec"],supplier_name=s,note=note)
                                probe={"Item code":record["item_code"],"Item name":record["item_name"],"Specs":record["specs"],
                                       "SKU":record.get("sku"),"Buying price(RMB)":record["buying_price_rmb"],"Exchange rate":record["exchange_rate"],
                                       "Buying price(VND)":record["buying_price_vnd"],"Supplier":s}
                                if not quote_buy_comparison(probe,fresh_purchases)[2]:payloads[kho_sig(record)]=record
                            if payloads:db_insert("crm_purchases",list(payloads.values()))
                            st.session_state["_q_newbuy_open"] = False; clear_data_cache()
                            st.toast(f"Đã thêm {len(payloads)} giá mua mới vào kho", icon="💲"); st.rerun()

        # Nhiều người dùng: số BG đã dùng cho KHÁCH KHÁC -> chặn; số BG do NGƯỜI KHÁC lưu -> phải xác nhận ghi đè
        _me = CURRENT_USER["username"]
        _same_q = [h for h in fetch_all_rows("crm_quotations_log") if quote_no.strip() and h.get("quote_no") == quote_no
                   and not safe_str(h.get("history_id")).startswith("IMP-")]
        _q_other_cust = sorted({safe_str(h.get("customer")) for h in _same_q if safe_str(h.get("customer")) != cust_name})
        _q_other_user = sorted({safe_str(h.get("created_by")) for h in _same_q if safe_str(h.get("customer")) == cust_name
                                and safe_str(h.get("created_by")) not in ("", _me)})
        if _same_q and not _q_other_cust:
            st.caption(f"ℹ️ Báo giá {quote_no.strip()} đã lưu trước đó" + (f" (bởi {', '.join(_q_other_user)})" if _q_other_user else "") +
                       " – khi lưu có thể chọn ghi đè hoặc tạo phiên bản mới.")
        from quote_revision_choice import (bind_save_confirmation, check_save_confirmation,
                                           overwrite_rows, quote_revision_choice)
        _q_auto, _q_then_export = st.session_state.pop("_q_autosave", False), st.session_state.pop("_q_export_next", False)
        _q_pending = st.session_state.get("_q_confirm_save")
        _q_save_choice = None
        if _q_pending:
            with st.container(key="card_q_overwrite", border=True):
                st.warning(f"Báo giá **{_q_pending.decision.quote_no}** đã tồn tại. Anh muốn lưu thế nào?")
                _q_old_day = parse_quote_business_date(_q_pending.decision.business_date)
                _q_changed_day = not _q_old_day or _q_old_day != quote_day
                if _q_changed_day:
                    st.info("Không ghi đè nếu đổi ngày báo giá. Giữ ngày cũ để ghi đè, hoặc chọn Tạo phiên bản mới để lưu theo ngày đã chọn.")
                _q_buttons = st.container(horizontal=True, gap="small")
                if _q_buttons.button("Ghi đè bản này", key="btn_q_overwrite_yes", type="primary", disabled=quote_input_errors or _q_changed_day):
                    _q_save_choice = "overwrite"
                if _q_buttons.button("Tạo phiên bản mới", key="btn_q_overwrite_version", disabled=quote_input_errors):
                    _q_save_choice = "version"
                if _q_buttons.button("Hủy", key="btn_q_overwrite_no"):
                    _q_save_choice = "cancel"
                if _q_save_choice:
                    st.session_state.pop("_q_confirm_save", None)
                if _q_save_choice == "cancel":
                    rerun_local(st)

        class _QuoteSaveNeedsDecision(Exception):
            def __init__(self, pending):
                self.pending = pending
        def _q_save_stock(rows, qno):
            """16/11 anh Alex: LƯU báo giá = lưu luôn giá mua vào Kho (hàng mới / NCC mới / giá mới -> thêm dòng, giá cũ giữ lịch sử). -> (số dòng, No thiếu NCC)"""
            fresh = _read_table("crm_purchases")
            new, no_ncc = [], []
            customer_stock = [p for p in fresh if customer_match(cust_name, p.get("customer"))]
            for row in rows:
                referenced = "Giá tham khảo đã chọn " in safe_str(row.get("Cảnh báo"))
                stock = fresh
                if referenced:
                    specs = norm_key(row.get("Specs"))
                    name = norm_key(row.get("Item name"))
                    stock = [p for p in customer_stock if norm_key(p.get("specs")) == specs and norm_key(p.get("item_name")) == name]
                additions, missing, _ = quote_stock_plan([row], stock, params.get("rate", 0))
                new.extend(additions)
                no_ncc.extend(missing)
            if not new: return 0, no_ncc
            orders = fetch_all_rows("db_customer_orders") + [p for p in fresh if safe_str(p.get("po_no")) and not safe_str(p.get("note")).startswith("Giá NCC mới")]
            aliases = fetch_all_rows("crm_item_aliases")
            note = f"Giá NCC mới {vn_now():%d/%m/%Y} – BG {qno} ({_me})"
            payloads = {}
            for r, rmb, rate_, buy in new:
                code, name, specs = safe_str(r.get("Item code")), safe_str(r.get("Item name")), safe_str(r.get("Specs"))
                rec = {"item_code": code or name, "item_name": name, "specs": specs, "sku": safe_str(r.get("SKU")).upper(),
                       "buying_price_rmb": rmb if rmb > 0 and rate_ > 0 else 0.0, "exchange_rate": rate_ if rmb > 0 and rate_ > 0 else 0.0,
                       "buying_price_vnd": float(buy), "leadtime": safe_str(r.get("Leadtime")), "supplier_name": safe_str(r.get("Supplier")), "note": note,
                       **quote_purchase_context(r, cust_name, orders, aliases)}
                reference = next((w for w in safe_str(r.get("Cảnh báo")).split(" | ") if w.startswith("Giá tham khảo đã chọn ")), "")
                if reference: rec["note"] += " · " + reference
                payloads[kho_sig(rec)] = rec
            db_insert("crm_purchases", list(payloads.values())); _bump("crm_purchases"); clear_data_cache()
            audit("lưu giá mua từ báo giá", "crm_purchases", f"{cust_name} · {qno} · {len(payloads)} dòng")
            return len(payloads), no_ncc
        def _q_stock_msg(n, no_ncc):
            return ((f" 💲 Đã lưu {n} giá mua mới vào Kho." if n else "")
                    + (f" ⚠️ Dòng {', '.join(no_ncc)} chưa có NCC nên chưa lưu giá vào Kho – điền NCC ở khung bên dưới." if no_ncc else ""))
        if (c_sv.button("💾 Lưu", key="q_btn_save", help=_q_block_msg or "Lưu Lịch sử báo giá (quan trọng) · lưu luôn giá mua mới vào Kho", disabled=quote_input_errors)
                or _q_auto or _q_save_choice in {"overwrite", "version"}) and not quote_input_errors:
            if _q_auto: st.caption("📤 Xuất báo giá: đang lưu Lịch sử báo giá trước…")
            _apm = quote_ap_missing(st.session_state.quote_df.to_dict("records"))
            _target_invalid = []
            if target_columns and params.get("target_on"):
                for r in st.session_state.quote_df.to_dict("records"):
                    kind = safe_str(r.get(TARGET_TYPE_COL))
                    price = parse_number(r.get(TARGET_PRICE_COL), None)
                    if (kind or price is not None) and (kind not in TARGET_PRICE_TYPES or price is None or price <= 0):
                        _target_invalid.append(safe_str(r.get("No")))
            if _apm: st.session_state["_q_ap_warn"] = f"Dòng {', '.join(map(str, _apm))} chưa có AP – GAP chưa tính được (vẫn lưu / xuất)."; st.warning(st.session_state["_q_ap_warn"])
            if not cust_name: st.error("Chọn khách!")
            elif not customer_code: st.error("Khách chưa có mã nội bộ. Bổ sung cust_code tại Master Data trước khi lưu báo giá.")
            elif not quote_no.strip(): st.error("Nhập Số Báo Giá trước khi lưu!")
            elif not quote_day: st.error("Chọn ngày báo giá trước khi lưu!")
            elif _q_other_cust: st.error(f"Số báo giá {quote_no.strip()} đã dùng cho khách {', '.join(_q_other_cust)} – bấm 'Tạo Số Báo Giá tự động' để lấy số mới.")
            elif all(quote_line_junk(r) for r in st.session_state.quote_df.to_dict("records")): st.error("Báo giá chưa có dòng hàng nào!")
            elif _target_invalid: st.error(f"Dòng {', '.join(_target_invalid)}: chọn loại giá target và nhập giá VND lớn hơn 0.")
            else:
                clean_params = {k: (0.0 if isinstance(v, float) and (np.isnan(v) or np.isinf(v)) else v) for k, v in params.items()}
                full_data_list = []
                _q_rows = [r for r in st.session_state.quote_df.to_dict('records') if not quote_line_junk(r)]   # bỏ dòng Total / dòng trống từ file RFQ
                _q_rows = quote_nego_save(_q_rows, clean_params)   # bật Nego: Unit price lưu = giá thực (Nego) cho PO/lãi; giá trước giảm -> List price
                for r in _q_rows:
                    clean_row = {}
                    for k_row, v_row in r.items():
                        if target_columns and k_row == TARGET_PRICE_COL: clean_row[k_row] = parse_number(v_row, None)
                        elif isinstance(v_row, (pd.Timestamp, datetime)): clean_row[k_row] = str(v_row)
                        elif isinstance(v_row, (np.integer,)): clean_row[k_row] = int(v_row)
                        elif isinstance(v_row, (np.floating, float)): clean_row[k_row] = 0.0 if (np.isnan(v_row) or np.isinf(v_row)) else float(v_row)
                        elif isinstance(v_row, (np.bool_,)): clean_row[k_row] = bool(v_row)
                        else: clean_row[k_row] = v_row
                    full_data_list.append(clean_row)
                quote_type = "service" if is_service else "new"
                config_dict = {"params": clean_params, "quote_type": quote_type, "vat_mode": "buy", "entity": entity, "warranty": warranty,
                                          "code_labels": st.session_state.get("quote_code_labels") or [], "nondeduct": nondeduct,
                                          "input_source": q_input_source, "full_data": full_data_list,
                                          "stock_origin": st.session_state.get("_quote_kho_origin") if (st.session_state.get("_quote_kho_origin") or {}).get("customer") == cust_name else None}
                config_dict["quote_date"] = quote_day.isoformat()
                # 17/11: bảng full_data chỉ ghi ở DÒNG ĐẦU (trước: mọi dòng chép cả bảng -> 200 item = 200 x bảng -> DB timeout)
                config_json = json.dumps(config_dict, ensure_ascii=False)
                config_light = json.dumps({k: v for k, v in config_dict.items() if k != "full_data"}, ensure_ascii=False)
                import uuid
                history_id_gen = f"{cust_name}_{int(time.time())}_{uuid.uuid4().hex[:6]}"      # 2 người lưu cùng giây không chung history_id
                now_str = quote_day.isoformat()
                recs = []
                for r in _q_rows:
                    def get_num(key): return local_parse_money(r.get(key, 0))
                    recs.append({
                        "history_id": history_id_gen, "date": now_str, "quote_no": quote_no, "customer": cust_name,
                        "item_code": str(r.get("Item code", "")), "item_name": str(r.get("Item name", "")), "specs": str(r.get("Specs", "")),
                        "qty": clean_number_for_db(get_num("Q'ty")), "unit_price": get_num("Unit price(VND)"),
                        "total_price_vnd": get_num("Total price(VND)"), "profit_vnd": get_num("Profit(VND)"),
                        "buying_price_rmb": get_num("Buying price(RMB)"), "total_buying_price_rmb": get_num("Total buying price(rmb)"),
                        "exchange_rate": get_num("Exchange rate"), "buying_price_vnd": get_num("Buying price(VND)"),
                        "total_buying_price_vnd": get_num("Total buying price(VND)"), "ap_price_vnd": get_num("AP price(VND)"),
                        "ap_total_price_vnd": get_num("AP total price(VND)"), "gap": get_num("GAP"),
                        "end_user_pct": line_param(r, "end", clean_params), "buyer_pct": line_param(r, "buy", clean_params),
                        "import_tax_pct": get_num(TAX_PCT_COL), "vat_pct": get_num("VAT %"),
                        "vat_money": get_num("VAT"), "transportation": get_num("Transportation"),
                        "management_fee_pct": line_param(r, "mgmt", clean_params), "payback_pct": line_param(r, "pay", clean_params),
                        "profit_pct_display": str(r.get("Profit(%)", "")),
                        "total_cogs_vnd": get_num("Total price(VND)") - get_num("Profit(VND)"),
                        "supplier_name": str(r.get("Supplier", "") or ""), "leadtime": str(r.get("Leadtime", "") or ""),
                        "sku": safe_str(r.get("SKU")).upper(), "cust_item_code": safe_str(r.get("Item code 2")), "vat_in_pct": get_num("VAT %"),
                        "category": safe_str(r.get(CAT_COL)), "created_by": _me,
                        "config_data": config_light if recs else config_json
                    })
                _q_committed_no = ""
                try:
                    # Check old snapshot and all edited fields under the shared save lock.
                    _q_digest_rows = [{k:v for k,v in row.items() if k != "history_id"} for row in recs]
                    _q_token = None
                    if _q_save_choice:
                        _q_token, _q_then_export = check_save_confirmation(_q_pending, _q_digest_rows, _me, _q_save_choice)
                    with _quote_save_lock():
                        family = quote_base(quote_no)
                        _fresh = [h for h in quote_log_rows(family)
                                  if quote_base(h.get("quote_no")).casefold() == family.casefold()
                                  and not safe_str(h.get("history_id")).startswith("IMP-")]
                        _q_decision = quote_revision_choice(_fresh, cust_name, quote_no, _q_save_choice, _q_token)
                        if _q_decision.action == "confirm":
                            raise _QuoteSaveNeedsDecision(bind_save_confirmation(_q_decision, _q_digest_rows, _me, _q_then_export))
                        save_no = _q_decision.quote_no
                        _q_actual_saved_at = vn_now().isoformat()
                        for _q_accepted_row in recs:
                            _q_accepted_cfg = json.loads(_q_accepted_row["config_data"])
                            _q_accepted_cfg["quote_saved_at"] = _q_actual_saved_at
                            _q_accepted_row["config_data"] = json.dumps(_q_accepted_cfg, ensure_ascii=False)
                        _q_is_overwrite = _q_decision.action == "overwrite"
                        if _q_is_overwrite:
                            recs, _q_before = overwrite_rows(_q_decision, recs, _fresh, period_lock(), selected_day=quote_day)
                            history_id_gen = _q_decision.history_id
                            now_str = recs[0]["date"]
                            _q_response = _raw_supabase.rpc("crm_quote_overwrite_v1", dict(
                                p_history_id=history_id_gen, p_actor=_me, p_expected=_q_before, p_rows=recs,
                            )).execute().data
                            if not isinstance(_q_response, dict) or (_q_response.get("history_id"), _q_response.get("rows")) != (history_id_gen, len(recs)):
                                raise ValueError("Chưa xác minh kết quả ghi đè. Mở lại Lịch sử trước khi thử tiếp.")
                            _QUOTE_FULL.pop(history_id_gen, None)
                        else:
                            for rr in recs: rr["quote_no"] = save_no
                            for _i in range(0, len(recs), 100): db_insert("crm_quotations_log", recs[_i:_i + 100])
                    _q_committed_no = save_no
                    if _q_is_overwrite:
                        audit("ghi đè báo giá", "crm_quotations_log", f"{cust_name} · {save_no} · {_q_response.get('backup_id')}")
                    _bump("crm_quotations_log"); clear_data_cache()
                    if _q_is_overwrite:
                        st.session_state.pop("_q_confirm_save", None)
                    customs_save(_q_rows)   # tên khai HQ -> bảng gốc, PO / Kho / Invoice(HQ) dùng lại
                    _n_kho, _no_ncc = _q_save_stock(_q_rows, save_no)
                    _stock_origin = st.session_state.get("_quote_kho_origin")
                    if _stock_origin:
                        try:
                            _link_args = dict(p_customer=cust_name,p_po=_stock_origin["po"],p_quote=save_no,
                                p_history=history_id_gen,p_stock_ids=_stock_origin["stock_ids"],p_actor=_me)
                            st.session_state["_quote_kho_pending_saved"] = _link_args
                            _linked = _raw_supabase.rpc("crm_link_stock_to_quote", _link_args).execute().data
                            st.session_state.pop("_quote_kho_pending_saved", None)
                            st.session_state.pop("_quote_kho_origin",None)
                            st.toast(f"Đã liên kết báo giá {save_no} với PO kho {_stock_origin['po']}.")
                        except Exception as exc:
                            st.error(f"Báo giá đã lưu nhưng liên kết PO kho CHƯA thành công: {exc}. Không đánh dấu đã hoàn tất; cần xử lý liên kết trước khi tạo giao dịch tiếp.")
                            st.session_state["_quote_kho_link_error"] = str(exc)
                    _qp = st.session_state.pop("_quote_project", None)      # báo giá làm từ dự án -> gắn số BG + đánh dấu hạng mục đã báo giá
                    if _qp:
                        prj_link(_qp["project"], "quote_refs", save_no, "4. Báo giá", "Báo giá")
                        for _iid in _qp.get("items", []):
                            try: db_update("crm_project_items", {"status": "quoted", "quote_no": save_no}, "id", _iid)
                            except Exception: pass
                    n_learn = learn_aliases(cust_name, st.session_state.quote_df, st.session_state.get("quote_code_labels") or [])

                    df_save = st.session_state.quote_df.copy()
                    required_cols_order = ["Item code", "Item name", "Specs", "Q'ty", "Buying price(RMB)", "Total buying price(rmb)", "Exchange rate",
                                           "Buying price(VND)", "Total buying price(VND)", "AP price(VND)", "AP total price(VND)",
                                           "Unit price(VND)", "Total price(VND)", "GAP", "End user(%)", "Buyer(%)", "Import tax(%)", "VAT",
                                           "Transportation", "Management fee(%)", "Payback(%)", "Profit(VND)", "Profit(%)", "Supplier", "Leadtime"]
                    if is_service: required_cols_order.insert(required_cols_order.index("Profit(VND)"), "TNDN(VND)")
                    for c in required_cols_order:
                        if c not in df_save.columns: df_save[c] = ""
                    xlsx_buffer = io.BytesIO(); df_save[required_cols_order].to_excel(xlsx_buffer, index=False); xlsx_buffer.seek(0)
                    path_list_hist = quote_history_path(cust_name, safe_fname(save_no), now_str)
                    _q_hist_prefix = f"HIST_{safe_fname(save_no)}_{safe_fname(cust_name)}_"
                    _q_history_file = _q_hist_prefix + f"{int(time.time())}.xlsx"
                    lnk = ""
                    if not _q_is_overwrite:
                        lnk, _ = upload_to_drive_structured(xlsx_buffer, path_list_hist, _q_history_file)
                    else:
                        # A deleted HISTORY file is replaceable. An ambiguous
                        # folder or unrelated file is not a safe update target.
                        try:
                            with _quote_save_lock():
                                confirm_overwrite_export(quote_log_rows(save_no, exact=True), cust_name, save_no,
                                                         history_id_gen, now_str, _q_actual_saved_at)
                                writer = _q_existing_drive_writer(path_list_hist)
                                writer.restore_history(_q_hist_prefix, _q_history_file, xlsx_buffer.getvalue())
                                lnk = f"https://drive.google.com/drive/folders/{writer.folder_id}"
                        except Exception as err:
                            _q_drive_error = str(err) if isinstance(err, ValueError) else "Lỗi kết nối hoặc ghi tệp Drive."
                            st.session_state["_q_drive_overwrite_warn"] = f"Đã cập nhật lịch sử ERP {save_no}, nhưng chưa xác nhận tệp lịch sử trên Drive: {_q_drive_error}"
                    st.session_state.pop("_qh_drive_current", None)
                    st.session_state["_q_match_msg"] = (f"✅ Đã lưu Lịch sử báo giá {save_no} ({len(recs)} dòng)" + "!"
                               + (f" 🔗 Ghi nhớ {n_learn} mã của {cust_name} để lần sau tự khớp." if n_learn else "") + _q_stock_msg(_n_kho, _no_ncc)
                               + (f"  \n📂 [Folder Lịch Sử]({lnk})" if lnk else ""))
                    import crm_hang_g as _HG   # Hàng G: nhật ký từng dòng đã đổi (người, lúc, bật/tắt, trước/sau, lý do)
                    if can("see_cost"): _HG.flush_audit(audit, _q_rows, save_no, cust_name, st.session_state)
                    delete_draft(); st.session_state["_skip_draft_once"] = True   # đã lưu chính thức -> không tạo lại nháp
                    st.session_state["_q_newbuy_open"] = bool(_no_ncc)   # chỉ mở khung kho khi còn dòng thiếu NCC
                    st.session_state.pop("_q_confirm_save", None)
                    st.session_state["_quote_saved_msg"] = (f"Đã cập nhật dữ liệu ERP {save_no}. Đang tạo Excel/PDF mới."
                                                           if _q_is_overwrite else f"Đã lưu báo giá {save_no}.")
                    _qa = qa_cfg()
                    if QA.needs_approval(_q_rows, _qa):
                        st.session_state["_quote_saved_msg"] += f" 🟡 Lãi {QA.low_pct(_q_rows, _qa):.2f}% < {_qa['min_pct']:g}%: CHỜ GIÁM ĐỐC DUYỆT."
                        audit("Gửi duyệt báo giá", QA.APPROVAL_TABLE, f"{cust_name} · {save_no} · lãi {QA.low_pct(_q_rows, _qa):.2f}%")
                    if _q_then_export or _q_is_overwrite:
                        st.session_state.update(_q_export_go=save_no, _q_export_date=now_str)
                        if _q_is_overwrite:
                            from copy import deepcopy
                            st.session_state["_q_export_snapshot"] = dict(
                                customer=cust_name, entity=entity, warranty=warranty, params=deepcopy(params),
                                history_id=history_id_gen, saved_at=_q_actual_saved_at,
                                rows=deepcopy([r for r in df_save.to_dict("records") if not quote_line_junk(r)]),
                            )
                    if not _q_then_export:
                        # 27/11 anh Alex: lưu xong Ở LẠI màn soạn (thấy ngay nút XUẤT Excel), không nhảy sang Lịch sử; Lịch sử vẫn chọn sẵn bản vừa lưu.
                        st.session_state["qh_sel"] = f"{now_str} | {cust_name} | Quote: {save_no}"
                    rerun_local(st)
                except _QuoteSaveNeedsDecision as _q_need:
                    st.session_state["_q_confirm_save"] = _q_need.pending
                    rerun_local(st)
                except Exception as e:
                    if _q_committed_no:
                        st.error(f"Báo giá {_q_committed_no} đã lưu, nhưng bước tiếp theo bị lỗi: {e}. Không lưu lại trước khi kiểm tra Lịch sử.")
                    else:
                        st.error(f"Lỗi lưu DB: {e}")

        if st.session_state.get("_q_drive_overwrite_warn"):
            st.warning(st.session_state.pop("_q_drive_overwrite_warn"))

    if not _q_panel and not show_quote_grid:
        save_quote_draft()
        st.fragment(sync_quote_drafts)()

