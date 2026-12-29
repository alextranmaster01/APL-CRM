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
    from supplier_po_reference import SUPPLIER_PO_REF, supplier_po_intro, supplier_po_refs, parse_supplier_po_ref
    global HS, IMPC, PO_PCT, _, _ap, _apply_ch, _bc, _blocked
    global _bo, _c, _create_supplier_pos, _cur, _df, _df_bc, _ec, _ed_bc
    global _fb, _fm, _fn, _fq, _hist_hs, _hmemo, _ich_err, _k
    global _lab, _lines, _miss, _miss_ld, _mn, _multi, _new, _o
    global _ok_ncc, _old, _opts, _other_po_customers, _pick, _picks, _po
    global _po_bl, _po_br, _po_copy, _po_del, _po_fixed, _po_sel, _q, _raw_po
    global _same_po, _save_setting, _set_all, _setting, _slot_po, _source_quote_no, _strict, _today
    global _tr, _tx, _unk, _vc, _w, _wb_from, alias_hits, alias_idx
    global ap_vnd, b_all, b_cost, b_ncc, b_sales, bad_ap, bg_price, bg_total
    global bg_unit, bump_po_editor, buy_choices, buy_rmb, buy_vnd, c, c_in1, c_in2
    global c_in3, c_inD, candidates, cfg, cfg_h, cfg_json, cg1, cg2
    global cg3, cg4, cg5, cg6, check_ready, col, col_cfg, cols_cost
    global cols_fmt_rmb, cols_fmt_vnd, cols_kh, cols_ncc, cols_show, create_supplier_pos, curr_ap_total, curr_buy_total
    global curr_gap, curr_month, curr_sell_total, curr_year, cust_db, cust_list, cust_name, d
    global d_buy, d_end, d_mgmt, d_pay, d_tax, d_vat, df_cust_hist, df_hist_c
    global df_new, df_po, df_show, e, edited_po, eff_cust, ex_rate, f
    global f1, f2, f3, file_cust, file_date, file_po, fv, g_buy
    global g_end, g_mgmt, g_pay, g_tax, g_vat, get_deep_history_info, get_history_config, get_history_line
    global get_history_payload, h, h_old_qty, has_change, has_price, hidden_cfg, hist_recs, hits
    global i, it, k, k_suffix, key, keyname, kho_latest_buy, known_codes
    global lab, last_rec, lb, leadtime, lnk, local_fmt_rmb, local_fmt_vnd, local_parse_money
    global lt, m, m_buy, m_end, m_mgmt, m_pay, m_tax, m_trans
    global m_vat, master_recs, match_hist, match_master, match_status, match_triple_then_code, msg, msgs
    global n0, n_ap, n_bad_f, n_buy, n_qty, n_rate, n_rmb, n_unit
    global nd, no, normalize_match_str, now, numeric_sums, o, o_ap
    global o_buy, o_qty, o_rmb, o_unit, ordered_recs, overwrite, p_buy_, p_cat
    global p_code, p_end_, p_mgmt_, p_name, p_pay_, p_qty, p_specs, p_tax_
    global p_vat_, parsed_cfg, pkey, po_already_saved, po_apply_pct, po_cost_pct_bar, po_customers_for_number, po_date
    global po_history_stock_supplier, po_line_calc, po_missing_suppliers, po_no_input, po_price, po_quote_check, po_quote_rows
    global po_row_pct, po_save_menu, po_stock_rows, po_tax, prio, psku, q_forms, q_opt
    global r, ratio, recalculate_po_logic_final, repeat, res_po, row_n, row_o, save_cost
    global save_customer_po, saved_before, sc, sort_cols, sum_cols, supplier, supps, t_pct
    global t_prof, t_rev, today_s, total_po_val, total_row, tpct, unit_price, uploaded_files
    global use, v, val, val_n, val_o, vpct, warning
    global x
    # --- 1. CÁC HÀM HỖ TRỢ (HELPER FUNCTIONS) ---
    def local_parse_money(val):
        """Chuyển chuỗi có dấu phẩy/text về số (hiểu cả cách gõ VN: 500.000, 12,5, 500k...)"""
        return parse_number(val, 0.0)

    def local_fmt_vnd(val):
        try:
            if val is None or val == "" or pd.isna(val): return "0"
            return "{:,.0f}".format(round(float(val)))
        except: return str(val)

    def local_fmt_rmb(val):
        try:
            if val is None or val == "" or pd.isna(val): return "0.00"
            return "{:,.2f}".format(float(val))
        except: return str(val)

    def normalize_match_str(val):
        return norm_key(val)

    def get_history_payload(record):
        raw = record.get("config_data")
        try:
            cfg = raw if isinstance(raw, dict) else json.loads(raw or "{}")
            cfg = cfg if isinstance(cfg, dict) else {}
        except (TypeError, ValueError):
            cfg = {}
        if not cfg.get("full_data") and record.get("history_id"):   # bản lưu từ 17/11: full_data chỉ ở dòng đầu
            full = quote_full_payload(record.get("history_id")).get("full_data")
            if full: cfg = dict(cfg, full_data=full)
        return cfg

    def get_history_config(record):
        params = get_history_payload(record).get("params", {})
        return params if isinstance(params, dict) else {}

    def get_history_line(record, target_code):
        """Only restore per-line percentages/formulas from the matching saved line."""
        rows = get_history_payload(record).get("full_data", [])
        if not isinstance(rows, list): return {}
        item, status = match_quote_line(
            rows, target_code, record.get("item_name"), record.get("specs"),
            code_field="Item code", name_field="Item name", specs_field="Specs",
            price=bg_unit(record), unit_price=lambda r: to_float(r.get("Unit price(VND)")),
        )
        return item or {}

    def get_deep_history_info(record, target_code):
        item = get_history_line(record, target_code)
        return (safe_str(record.get("supplier_name")) or safe_str(item.get("Supplier")),
                safe_str(record.get("leadtime")) or safe_str(item.get("Leadtime")))

    def po_history_stock_supplier(record, rows, code, name, specs, aliases, customer):
        # Only recover an unambiguous supplier at the quoted buying price.
        price = kho_buy_vnd(record)
        hits = [r for r in rows if safe_str(r.get("supplier_name")) and price > 0
                and abs(kho_buy_vnd(r) - price) < 0.5
                and po_stock_match([r], code, name, specs, aliases, customer)]
        suppliers = {norm_key(r.get("supplier_name")) for r in hits}
        return safe_str(hits[0].get("supplier_name")) if len(suppliers) == 1 else ""

    def po_missing_suppliers(df):
        return [str(r.get("No", i + 1)) + " (" + safe_str(r.get("Item code")) + ")"
                for i, r in enumerate(df.to_dict("records"))
                if safe_str(r.get("Supplier")).strip().upper() in ("", "UNKNOWN", "NAN", "NONE")]

    def kho_latest_buy(rows, code, name, specs, codes=(), conflicts=None):
        """Only positive prices with compatible identity; placeholder codes never identify an item."""
        invalid = {"", "na", "none", "null", "nan", "unknown", "notavailable", "0"}
        def key(v):
            k = normalize_match_str(v)
            return "" if k in invalid else k
        def service(v):
            k = normalize_match_str(v)
            return ("warranty" if any(t in k for t in ("warranty", "baohanh")) else
                    "repair" if any(t in k for t in ("repair", "suachua")) else "other")
        keys = {key(c) for c in [code, *codes]} - {""}
        nn, ns = key(name), key(specs)
        cand = []
        for r in rows:
            if not (to_float(r.get("buying_price_rmb")) > 0 or to_float(r.get("buying_price_vnd")) > 0): continue
            rn, rs = key(r.get("item_name")), key(r.get("specs"))
            if service(name) != service(r.get("item_name")): continue
            if ns != rs: continue
            rk = {key(r.get(f)) for f in ("item_code", "hev_code", "imv_code")} - {""}
            if (keys & rk) or (nn and ns and nn == rn and ns == rs): cand.append(r)
        def price(r):
            rmb, rate, vnd = (to_float(r.get(k)) for k in ("buying_price_rmb", "exchange_rate", "buying_price_vnd"))
            return (rmb, rate, rmb * rate) if rmb > 0 and rate > 0 else (0, 0, vnd)

        cand = [r for r in cand if price(r)[2] > 0]
        if len({price(r) for r in cand}) > 1:
            if conflicts is not None:
                conflicts.extend(sorted(cand, key=buy_order, reverse=True))
            return None
        return max(cand, key=buy_order) if cand else None

    def buy_source_label(row):
        source = safe_str(row.get("_src")) or "Kho"
        return " · ".join(filter(None, (source, "ID " + safe_str(row.get("id")) if row.get("id") else "",
            safe_str(row.get("specs")), safe_str(row.get("supplier_name")),
            safe_str(row.get("po_date")) or safe_str(row.get("created_at"))[:10])))

    def buy_candidate_label(row):
        cost = to_float(row.get("buying_price_rmb"))
        rate = to_float(row.get("exchange_rate"))
        amount = f"{fmt_num(cost)} RMB × {fmt_num(rate)}" if cost > 0 and rate > 0 else f"{fmt_num(to_float(row.get('buying_price_vnd')))} VND"
        return amount + " – " + buy_source_label(row)

    def buy_date(r):
        """Ngày giá mua: po_date (dd/mm/yyyy, yyyy-mm-dd, 'PO HY 04-Jan-2025') rồi ngày tạo. So chuỗi thô làm dòng import cũ thắng giá mới (20/11)."""
        raw = safe_str(r.get("po_date"))
        d = parse_date(raw) if re.match(r"\d", raw) else None
        if not d:
            m = re.search(r"(\d{1,2})[\s/-]+([A-Za-z]{3})[A-Za-z]*[\s/,-]+(\d{4})", raw)
            try: d = datetime.strptime(f"{m[1]} {m[2]} {m[3]}", "%d %b %Y").date() if m else None
            except ValueError: d = None
        return d or parse_date(safe_str(r.get("created_at"))[:10]) or datetime.min.date()

    buy_order = lambda r: (buy_date(r), safe_str(r.get("created_at")), to_float(r.get("id")))

    def po_ncc_buy_rows():
        """Lịch sử PO: giá mua thật trên PO NCC đã đặt (db_supplier_orders) dạng dòng Kho, để Tải PO tra cùng Kho (20/11)."""
        return [{"item_code": r.get("item_code"), "item_name": r.get("item_name"), "specs": r.get("specs"),
                 "buying_price_rmb": r.get("buying_price_rmb"), "exchange_rate": r.get("exchange_rate"), "buying_price_vnd": r.get("buying_price_vnd"),
                 "supplier_name": r.get("supplier"), "leadtime": r.get("leadtime"), "po_date": r.get("order_date"), "created_at": r.get("created_at"),
                 "id": to_float(r.get("id")), "_src": "PO NCC " + safe_str(r.get("po_number"))}
                for r in _read_table("db_supplier_orders") if to_float(r.get("buying_price_vnd")) > 0 or to_float(r.get("buying_price_rmb")) > 0]

    def bg_total(h):   # Total selling price của dòng báo giá (Total price(VND) lúc lưu)
        return to_float(h.get("total_price_vnd")) or to_float(h.get("total_price"))

    def bg_unit(h, by_total=False):   # đơn giá báo giá; by_total: Total báo giá / SL báo giá
        q, t = to_float(h.get("qty")), bg_total(h)
        return (t / q if q > 0 and t > 0 else 0.0) if by_total else (to_float(h.get("unit_price")) or (t / q if q > 0 and t > 0 else 0.0))

    def match_triple_then_code(recs, code, name, specs, code_f, name_f, specs_f, ok=lambda r: True):
        # Same read-only resolver as web/api/_po.py, including blank Item code.
        match, _ = match_quote_line(recs, code, name, specs, code_field=code_f,
                                    name_field=name_f, specs_field=specs_f, eligible=ok)
        return match

    # --- 2. LOGIC TÍNH TOÁN (CORE) ---
    def recalculate_po_logic_final(df):
        if df.empty: return df
        if PO_CHECK_COL not in df.columns: df[PO_CHECK_COL] = ""
        for idx, row in df.iterrows():
            try:
                if str(row.get("No")) == "TOTAL": continue
                if safe_str(row.get("_hidden_cfg")):
                    for k, v in po_line_calc(row.to_dict()).items(): df.at[idx, k] = v
                    continue
                qty = local_parse_money(row.get("Q'ty", 0))
                buy_vnd = local_parse_money(row.get("Buying price(VND)", 0))
                buy_rmb = local_parse_money(row.get("Buying price(RMB)", 0))
                ex_rate = local_parse_money(row.get("Exchange rate", 0))
                if buy_vnd == 0 and buy_rmb > 0 and ex_rate > 0:
                    buy_vnd = round(buy_rmb * ex_rate, 0)
                total_buy_vnd = round(buy_vnd * qty, 0)
                total_buy_rmb = round(buy_rmb * qty, 2)
                ap_vnd = local_parse_money(row.get("AP price(VND)", 0))
                ap_total = round(ap_vnd * qty, 0)
                unit_price = local_parse_money(row.get("Unit price(VND)", 0))
                total_sell = round(unit_price * qty, 0)
                if safe_str(row.get("Báo giá nguồn")) and local_parse_money(row.get("Giá báo giá(VND)")) > 0:
                    df.at[idx, "Chênh PO-BG(VND)"] = unit_price - local_parse_money(row.get("Giá báo giá(VND)"))
                gap = total_sell - ap_total
                val_imp_tax = local_parse_money(row.get("Import tax(%)", 0))
                val_end = local_parse_money(row.get("End user(%)", 0))
                val_buyer = local_parse_money(row.get("Buyer(%)", 0))
                val_vat = local_parse_money(row.get("VAT", 0))
                val_mgmt = local_parse_money(row.get("Management fee(%)", 0))
                val_trans = local_parse_money(row.get("Transportation", 0))
                val_payback = local_parse_money(row.get("Payback(%)", 0))
                if gap <= 0: val_payback = 0.0
                sum_deductions = (total_buy_vnd + gap + val_end + val_buyer + val_imp_tax + val_vat + val_trans + val_mgmt)
                val_profit = round(total_sell - sum_deductions + val_payback, 0)
                pct_profit = (val_profit / total_sell) * 100 if total_sell != 0 else 0.0
                df.at[idx, "Buying price(VND)"] = buy_vnd
                df.at[idx, "Total buying price(rmb)"] = total_buy_rmb
                df.at[idx, "Total buying price(VND)"] = total_buy_vnd
                df.at[idx, "AP total price(VND)"] = ap_total
                df.at[idx, "Total price(VND)"] = total_sell
                df.at[idx, "GAP"] = gap
                df.at[idx, "Payback(%)"] = val_payback
                df.at[idx, "Profit(VND)"] = val_profit
                df.at[idx, "Profit(%)"] = f"{pct_profit:.2f}%"
            except Exception: continue
        return df

    def po_line_calc(row):
        """1 dòng PO tính ĐÚNG công thức Báo giá (quote_calculate): công thức AP/Unit của dòng báo giá (__formulas),
        % End user/Buyer/Quản lý/Payback, Thuế NK %, VAT % -> AP/Unit/Total/chi phí/lãi; rồi đối chiếu lịch sử báo giá."""
        cfg = json.loads(safe_str(row.get("_hidden_cfg")) or "{}") or {}
        forms = json.loads(safe_str(row.get("__formulas")) or "{}") or {}
        manual = set(json.loads(safe_str(row.get("_manual")) or "[]") or [])
        params = {k: to_float(cfg.get(k)) for k in ("end", "buy", "mgmt", "pay", "tax", "vat", "round_step")}
        params.update(trans=0.0, rate=0.0, **{k: to_float(cfg.get(k, d)) for k, d in HQ_PCT_DEFAULT.items()})
        q = {"Q'ty": local_parse_money(row.get("Q'ty")), "Buying price(RMB)": local_parse_money(row.get("Buying price(RMB)")),
             "Exchange rate": local_parse_money(row.get("Exchange rate")), "Buying price(VND)": local_parse_money(row.get("Buying price(VND)")),
             "AP price(VND)": local_parse_money(row.get("AP price(VND)")), "Unit price(VND)": local_parse_money(row.get("Unit price(VND)")),
             LINE_PARAM_COLS["trans"]: local_parse_money(row.get("Transportation")),
             TAX_PCT_COL: row.get(TAX_PCT_COL, ""), "VAT %": row.get("VAT %", ""), HQ_M_COL: row.get(HQ_M_COL, ""), HQ_R_COL: row.get(HQ_R_COL, ""),
             "__formulas": forms, "__explicit_unit_formula": True}
        _b, _r, _x = q["Buying price(VND)"], q["Buying price(RMB)"], q["Exchange rate"]
        if _b > 0 and not forms.get("Buying price(VND)") and abs(_b - _r * _x) > 0.5:
            q["__formulas"] = dict(forms, **{"Buying price(VND)": f"={round(_b, 2)!r}"})   # giá mua VND gõ tay / từ báo giá: giữ nguyên như PO cũ
        r = quote_calculate(pd.DataFrame([q]), params).iloc[0]
        out = {c: float(r[c]) for c in ["Buying price(VND)", "AP price(VND)", "Unit price(VND)", "Total buying price(rmb)", "Total buying price(VND)",
                                        "AP total price(VND)", "Total price(VND)", "GAP"]}
        for c in ["End user(%)", "Buyer(%)", "Import tax(%)", "VAT", "Management fee(%)", "Payback(%)"]:
            out[c] = local_parse_money(row.get(c)) if c in manual else float(r[c])
        out["Transportation"] = float(r["Transportation"])
        cost = out["Total buying price(VND)"] + out["GAP"] + sum(out[c] for c in ["End user(%)", "Buyer(%)", "Import tax(%)", "VAT", "Management fee(%)", "Transportation"])
        out["Profit(VND)"] = out["Total price(VND)"] - cost + out["Payback(%)"]
        out["Profit(%)"] = f"{out['Profit(VND)'] / out['Total price(VND)'] * 100 if out['Total price(VND)'] else 0:.2f}%"
        if safe_str(row.get("Báo giá nguồn")) and local_parse_money(row.get("Giá báo giá(VND)")) > 0:
            out["Chênh PO-BG(VND)"] = out["Unit price(VND)"] - local_parse_money(row.get("Giá báo giá(VND)"))
        out[PO_CHECK_COL] = po_quote_check(row, out)
        return out

    def po_quote_check(row, v):
        """So dòng PO (đã tính) với dòng lịch sử báo giá: khớp hết -> ✅; lệch -> số lệch cụ thể từng cột."""
        if not safe_str(row.get("Báo giá nguồn")): return ""
        bg_u, bg_ap, bg_q = (local_parse_money(row.get(k)) for k in ("Giá báo giá(VND)", "_bg_ap", "_bg_qty"))
        qty = local_parse_money(row.get("Q'ty"))
        sd = lambda x: f"{x:+,.0f}"
        diffs = []
        if bg_u > 0 and abs(v["Unit price(VND)"] - bg_u) > 0.5: diffs.append(f"Unit {sd(v['Unit price(VND)'] - bg_u)}")
        if bg_ap > 0 and abs(v["AP price(VND)"] - bg_ap) > 0.5: diffs.append(f"AP {sd(v['AP price(VND)'] - bg_ap)}")
        if bg_u > 0 and abs(v["Total price(VND)"] - bg_u * qty) > 0.5: diffs.append(f"Total {sd(v['Total price(VND)'] - bg_u * qty)}")
        if bg_q > 0 and abs(qty - bg_q) > 1e-6: diffs.append(f"SL PO {fmt_num(qty)} / BG {fmt_num(bg_q)}")
        return "✅ Khớp báo giá" if not diffs else "⚠️ Lệch " + ", ".join(diffs) + " – kiểm tra lại"

    def bump_po_editor():
        st.session_state.po_editor_ver = st.session_state.get("po_editor_ver", 0) + 1

    # % chi phí cả PO (ô trong thẻ CHI PHÍ): nhập % -> mọi dòng tính lại tiền bằng po_line_calc = quote_calculate (công thức Báo giá)
    PO_PCT = [("end", "End user (%)", "End user(%)"), ("buy", "Buyer (%)", "Buyer(%)"), ("tax", "Thuế NK (%)", "Import tax(%)"),
              ("vat", "VAT chi phí (%)", "VAT"), ("mgmt", "Quản lý (%)", "Management fee(%)"), ("pay", "Payback (%)", "Payback(%)")]

    def po_row_pct(row, k, default=0.0):
        """% đang dùng của 1 dòng: _hidden_cfg (Thuế/VAT: cột % của dòng); dòng cũ chưa có cấu hình -> suy từ số tiền như Báo giá."""
        if k == "tax" and safe_str(row.get(TAX_PCT_COL)) != "": return to_float(row.get(TAX_PCT_COL))
        if k == "vat" and safe_str(row.get("VAT %")) != "": return to_float(row.get("VAT %"))
        cfg = json.loads(safe_str(row.get("_hidden_cfg")) or "{}") or {}
        if k in cfg: return to_float(cfg[k])
        qty = local_parse_money(row.get("Q'ty"))
        base = {"end": local_parse_money(row.get("AP price(VND)")) * qty, "buy": local_parse_money(row.get("Unit price(VND)")) * qty,
                "mgmt": local_parse_money(row.get("Unit price(VND)")) * qty, "tax": local_parse_money(row.get("Buying price(VND)")) * qty,
                "vat": local_parse_money(row.get("Buying price(VND)")) * qty,
                "pay": (local_parse_money(row.get("Unit price(VND)")) - local_parse_money(row.get("AP price(VND)"))) * qty}[k]
        money = local_parse_money(row.get(dict((a, c) for a, _, c in PO_PCT)[k]))
        return round(money / base * 100, 4) if base > 0 and money else default

    def po_apply_pct(k, v):
        df = st.session_state.po_main_df
        for c in ("_hidden_cfg", "_manual", TAX_PCT_COL, "VAT %"):
            if c not in df.columns: df[c] = ""
        money_col = dict((a, c) for a, _, c in PO_PCT)[k]
        for i in range(len(df)):
            row = df.iloc[i].to_dict()
            cfg = json.loads(safe_str(row.get("_hidden_cfg")) or "{}") or {a: po_row_pct(row, a) for a, _, _ in PO_PCT}
            cfg[k] = float(v)
            df.at[i, "_hidden_cfg"] = json.dumps(cfg)
            if k == "tax": df.at[i, TAX_PCT_COL] = float(v)
            if k == "vat": df.at[i, "VAT %"] = float(v)
            manual = set(json.loads(safe_str(row.get("_manual")) or "[]") or []) - {money_col}   # % mới thay số gõ tay cột đó
            df.at[i, "_manual"] = json.dumps(sorted(manual))
        st.session_state.po_main_df = recalculate_po_logic_final(df)
        bump_po_editor()

    def po_cost_pct_bar(defaults):
        df = st.session_state.po_main_df
        if df is None or df.empty: return
        ver = st.session_state.get("po_editor_ver", 0)
        ihint(st, "Nhập % cho cả PO → tiền từng dòng tự tính lại (giống Báo giá). Sửa riêng 1 dòng: gõ số tiền trong bảng. "
                   "PO đã lưu: xong bấm 💾 Lưu chi phí (cuối trang) để tab Chi phí, Dashboard dùng số mới.")
        cols = st.columns(len(PO_PCT))
        for col, (k, label, _) in zip(cols, PO_PCT):
            vals = {round(po_row_pct(r, k, d), 4) for r, d in ((r, defaults[[a for a, _, _ in PO_PCT].index(k)]) for r in df.to_dict("records"))}
            cur = sorted(vals)[0] if len(vals) == 1 else None
            key = f"po_pct_{k}_{ver}"
            col.number_input(label, min_value=0.0, value=cur, step=0.5, format="%g", key=key, placeholder="khác nhau",
                             help=None if cur is not None else "Các dòng đang khác nhau – nhập 1 số để áp cho cả PO",
                             on_change=lambda k=k, key=key: st.session_state.get(key) is not None and po_apply_pct(k, st.session_state[key]))

    # --- 3. ĐẦU TRANG: tiêu đề + thanh công cụ (☰ thông tin PO · tra cứu PO · làm mới) ---
    pending_header = any(st.session_state.get(key) for key in ("_pending_po_no", "_pending_po_cust", "_pending_po_date"))
    if st.session_state.get("_pending_po_no"): st.session_state["po_no_input_val"] = st.session_state.pop("_pending_po_no")
    if st.session_state.get("_pending_po_cust"): st.session_state["po_cust_sel"] = st.session_state.pop("_pending_po_cust")
    if st.session_state.get("_pending_po_date"): st.session_state["po_date_val"] = st.session_state.pop("_pending_po_date")
    po_state = st.session_state
    register_keys = (
        "po_register_mode", "po_search_kw", "po_f_cust", "po_f_year", "po_f_mon",
        "po_reg_sources", "po_reg_sales", "po_reg_stages", "po_reg_alerts",
        "po_reg_ncc_states", "po_reg_only_stage",
    )
    def keep_widget_values(keys):
        # Keep editor and filter values when their widgets are out of view.
        for widget_key in keys:
            if widget_key in po_state:
                po_state[widget_key] = po_state[widget_key]

    def po_exit_snapshot():
        """Only discard a fully saved/unchanged workspace; keep edits to headers and files."""
        headers = tuple(po_state.get(key) for key in
                        ("po_no_input_val", "po_cust_sel", "po_date_val", "_po_load_entity_sel"))
        upload_key = f"po_upload_{po_state.get('po_upload_ver', 0)}"
        uploads = tuple((f.file_id, f.name) for f in
                        (po_state.get(upload_key) or po_state.get("_po_load_nav_uploads") or ()))
        return (po_editor_sig(po_state.get("po_main_df")), headers, uploads)

    def po_has_draft():
        draft = po_state.get("po_main_df")
        saved = po_state.get("_po_load_nav_snapshot") or {}
        return (bool(po_state.get("po_no_input_val") or po_state.get("po_cust_sel")
                     or saved.get("po_no_input_val") or saved.get("po_cust_sel")
                     or saved.get("_po_load_entity_sel") or po_state.get("_po_load_nav_uploads"))
                or ("_po_manual_date_upload_ver" in po_state
                    and po_state.get("_po_manual_date_upload_ver") == po_state.get("po_upload_ver", 0))
                or (draft is not None and not draft.empty))

    def clear_po_editor_from_button():
        # Callback runs before Streamlit reconstructs the editor. Explicit
        # defaults prevent old front-end input state from reviving a cleared PO.
        reset_po_workspace()
        bump_po_editor()
        po_state.update(po_no_input="", po_no_input_val="", po_cust_sel="",
                        po_date_val=vn_now().date(), _po_load_entity_sel="",
                        _po_load_entity_keep="", po_overwrite=False)

    def open_po_view(view):
        if view == "hub" and po_state.get("po_view_mode") == "create":
            baseline = po_state.get("_po_load_saved_exit_snapshot")
            feedback = po_state.get("_po_save_feedback") or (None, None)
            if baseline is not None and baseline == po_exit_snapshot() and feedback[1] != "error":
                reset_po_workspace()
                bump_po_editor()
            else:
                # Plain keys survive widget destruction/recreation in the real browser.
                keys = ("po_no_input_val", "po_cust_sel", "po_date_val", "_po_load_entity_sel",
                        "po_overwrite", "po_all_logo", "po_all_decl", "po_paste_c", "po_paste_t",
                        f"po_independent_files_{po_state.get('po_upload_ver', 0)}")
                snapshot = {key: po_state[key] for key in keys if key in po_state}
                if "po_no_input_val" not in snapshot and po_state.get("po_no_input"):
                    snapshot["po_no_input_val"] = po_state["po_no_input"]
                po_state["_po_load_nav_snapshot"] = snapshot
                upload_key = f"po_upload_{po_state.get('po_upload_ver', 0)}"
                po_state["_po_load_nav_uploads"] = tuple(
                    po_state.get(upload_key) or po_state.get("_po_load_nav_uploads") or ())
        po_state.po_view_mode = po_state["_po_hub_seen"] = view
        hub_go("po", None if view == "hub" else view)
        for key in ("_po_reg_selected", "_po_tools_identity", "_po_editor_rename_target", "_po_load_rename_success"):
            po_state.pop(key, None)
        po_state["_po_action_panel"] = ""
        po_state["_po_reg_version"] = po_state.get("_po_reg_version", 0) + 1

    # 05/12 T1 (anh duyệt demo tab-po bản 2): 1 thanh mỏng · nút ← 32px · tiêu đề nhãn mono + tên 16px. CSS chỉ scope .st-key-po_*.
    st.markdown("""<style>
    [class*="st-key-po_ttl"] {flex:0 0 auto!important;width:auto!important;}
    [class*="st-key-po_ttl"] p {margin:0!important;}
    .st-key-po_save_notice [data-testid="stAlert"] [data-testid="stMarkdownContainer"] {margin-bottom:0!important;}
    [class*="st-key-po_ttl"] [data-testid="stMarkdownContainer"], [class*="st-key-po_ttl"] [data-testid="stMarkdown"] {margin:0!important;}
    .po-ttl {display:flex;align-items:center;height:32px;gap:8px;white-space:nowrap;margin:0 4px;}
    .po-ttl small {font:500 10.5px Consolas,"IBM Plex Mono",monospace;color:#8FA6C1;letter-spacing:.6px;text-transform:uppercase;}
    .po-ttl b {font-size:16px;font-weight:600;color:#EAF2FB;}
    .po-ttl span {color:#8FA6C1;font-size:12.5px;} .po-ttl span em {font-style:normal;color:#EAF2FB;font-weight:600;}
    [class*="st-key-po_back_"] button, [class*="st-key-po_bk_"] button {width:32px!important;min-width:32px!important;height:32px!important;min-height:32px!important;padding:0!important;border-radius:8px!important;}
    .st-key-po_seg {background:#101E30;border:1px solid #1E3352;border-radius:9px;padding:2px!important;gap:2px!important;width:auto!important;flex:0 0 auto!important;}
    .st-key-po_seg button {height:28px!important;min-height:28px!important;border:0!important;background:transparent!important;color:#8FA6C1!important;padding:0 12px!important;font-size:13px!important;}
    .st-key-po_seg button p {font-size:13px!important;}
    .st-key-po_seg [class*="st-key-po_seg_on"] button {background:#152740!important;color:#EAF2FB!important;box-shadow:0 0 0 1px #284466 inset;}
    .st-key-po_stage_chips button {height:28px!important;min-height:28px!important;border-radius:14px!important;border:1px solid #1E3352!important;background:transparent!important;color:#8FA6C1!important;}
    .st-key-po_stage_chips button p {font-size:12.5px!important;white-space:nowrap!important;}
    </style>""", unsafe_allow_html=True)

    def po_title(box, title, sub="", key="po_ttl"):
        """Tiêu đề trong thanh mỏng: nhãn PO (mono) + tên + số tóm tắt."""
        box.container(key=key, width="content").markdown(f'<div class="po-ttl"><small>PO</small><b>{_esc(title)}</b>'
                     + (f'<span>{sub}</span>' if sub else "") + '</div>', unsafe_allow_html=True)

    def po_seg(box, current):
        """Tab con PO khách | PO NCC | Hoàn tất & lưu trữ (đổi chế độ không qua lối vào)."""
        seg = box.container(key="po_seg", horizontal=True, vertical_alignment="center", gap=None)
        for view, label in (("list_customer", "PO khách"), ("list_supplier", "PO NCC"), ("archive", "Hoàn tất & lưu trữ")):
            on = view == current
            seg.button(label, key=("po_seg_on_" if on else "po_seg_") + view, disabled=False,
                       on_click=None if on else open_po_view, args=() if on else (view,))

    po_state.setdefault("po_view_mode", "hub")
    register_mode = po_state.pop("_po_mode_next", None)
    if po_state.get("_po_from_quote") or pending_header:
        if po_state.po_view_mode != "create":
            open_po_view("create")
    elif register_mode or po_state.get("_po_focus_select") or "_po_kw_next" in po_state:
        supplier_focus = register_mode == "PO NCC" or po_state.get("_po_focus_panel") == "supplier"
        if register_mode in (PO_DONE, PO_DELETED):
            po_state["po_register_mode"] = register_mode
            open_po_view("archive")
        else:
            open_po_view("list_supplier" if supplier_focus else "list_customer")

    previous_view = po_state.po_view_mode
    if previous_view != po_state.get("_po_hub_seen", "hub"):
        po_state["_po_hub_seen"] = previous_view
        hub_go("po", None if previous_view == "hub" else previous_view)
    elif previous_view != "hub" and not po_state.get("hub_po"):
        open_po_view("hub")
    view_mode = po_state.po_view_mode
    keep_widget_values(register_keys)
    if view_mode != "create":
        keep_widget_values(
            key for key in list(po_state)
            if key in ("po_no_input_val", "po_cust_sel", "po_date_val", "po_overwrite", "po_all_logo", "po_all_decl", "po_paste_c", "po_paste_t")
            or key.startswith(("gtax_", "gend_", "gbuy_", "gvat_", "gmgmt_", "gpay_", "po_pct_"))
        )

    if view_mode == "hub":
        flow = po_flow_data()
        _all_groups = cached_po_groups()
        _open = [g for g in _all_groups if g["source"] == "PO đã lưu" and not po_register_is_done(g, flow)]
        open_count = len(_open)
        open_value = sum(to_float(g.get("value")) for g in _open)
        done = [g for g in _all_groups if po_register_is_done(g, flow)]
        done_count = len(done)
        ncc_count = len({safe_str(r.get("po_number")) for r in fetch_all_rows("db_supplier_orders") if safe_str(r.get("po_number"))})
        draft = po_state.get("po_main_df")
        has_draft = po_has_draft()
        def open_recent(customer, number):
            open_po_view("list_customer")
            po_state.update(_po_hub_identity=po_register_key(customer, number), _po_kw_next=number, _po_filters_reset_next=True)

        def completion_day(group):
            closed = PF.closed_info(flow, group["customer"], group["number"]) or {}
            if day := parse_date(closed.get("at")):
                return day
            dates = [
                parse_date(row.get(field))
                for rows, field in (("payments", "payment_date"), ("follows", "delivered_date"),
                                    ("tracking", "delivered_on"), ("suppliers", "received_on"))
                for row in group[rows]
            ]
            return max((day for day in dates if day), default=group["date"] or datetime.min.date())

        recent = [
            dict(label=safe_str(group.get("number")), sub=safe_str(group.get("customer")),
                 value=f"{local_fmt_vnd(group.get('value'))} đ", on_click=open_recent,
                 args=(group.get("customer"), group.get("number")))
            for group in sorted(done, key=completion_day, reverse=True)[:5]
        ]
        target = entry_hub(
            "po", "ĐƠN HÀNG", "Quản lý PO", sub=f"{open_count} PO đang xử lý · {local_fmt_vnd(open_value)} đ",
            new=dict(label="Tiếp tục PO đang sửa" if has_draft else "Nhập PO mới", on_click=open_po_view, args=("create",)),
            tiles=[
                dict(id="list_customer", icon="📋", label="PO khách đang xử lý", hint="Đặt NCC, giao hàng và thu tiền", count=open_count),
                dict(id="list_supplier", icon="🏭", label="PO NCC", hint="Đặt hàng, xác nhận và nhận hàng", count=ncc_count),
                dict(id="archive", icon="📁", label="Hoàn tất & lưu trữ", hint="PO đã xong và bản lưu có thể khôi phục", count=done_count),
                dict(id="recent", icon="🕒", label="Gần đây", hint="Các PO hoàn thành mới nhất", count=len(recent)),
            ],
        )
        if target == "recent":
            _, actions = page_head("ĐƠN HÀNG", "Gần đây", key="po_recent", back="po", both=True)
            actions.button("Xem tất cả PO hoàn thành", on_click=open_po_view, args=("archive",))
            if not recent:
                st.caption("Chưa có PO hoàn thành.")
                return
            for i, record in enumerate(recent):
                number, customer, value = st.columns([2, 3, 2], vertical_alignment="center")
                number.button(record["label"], key=f"po_recent_{i}", on_click=record["on_click"], args=record["args"])
                customer.write(record["sub"])
                value.write(record["value"])
            return
        if target is not None:
            open_po_view(target)
            st.rerun()
        return

    if view_mode != "create":
        titles = {"list_customer": "Quản lý PO khách", "list_supplier": "Quản lý PO NCC",
                  "archive": "PO Hoàn tất & Lưu trữ"}

        # The filter form, list header and master/detail selection are one UI.
        # Do not rerun a nested fragment independently: a stale grid can otherwise
        # select the wrong row before the new filter results have rendered.
        def _render_po_list():
            if po_state.po_view_mode != view_mode or po_state.get("hub_po") != view_mode:
                st.rerun()
            if view_mode == "list_customer":
                _detail_open = bool(po_state.get("_po_reg_selected"))
                if _detail_open:
                    with st.container(key="po_detail_bar", horizontal=True, vertical_alignment="center", gap="small"):
                        # chi tiết PO: nút "← Quay lại danh sách (Esc)" của pick_view (dùng chung) đã có → không thêm ← thứ 2
                        po_title(st, "Chi tiết PO", key="po_ttl_detail")
                st.markdown("""<style>
                .st-key-po_customer_header {background:var(--crm-glass-solid)!important;padding:6px 8px!important;gap:4px!important;}
                .st-key-po_customer_header [data-testid="stHorizontalBlock"] {flex-wrap:nowrap!important;gap:4px!important;}
                .st-key-po_customer_header [data-testid="stColumn"] {min-width:0!important;}
                .st-key-po_customer_header [data-testid="stLayoutWrapper"]:has(> .st-key-po_seg) {flex:0 0 auto!important;width:max-content!important;max-width:100%;}
                .st-key-po_customer_header .st-key-po_seg {width:max-content!important;max-width:100%;}
                .st-key-po_customer_header button {padding-inline:4px!important;}
                .st-key-po_customer_header button p,.st-key-po_customer_header [data-testid="stToggle"] p {white-space:nowrap!important;overflow:visible!important;text-overflow:clip!important;font-size:clamp(10px, .85vw, 14px)!important;}
                .st-key-po_customer_header [data-testid="stMarkdownContainer"] p {margin:0!important;}
                .st-key-po_customer_header h3 {margin:0!important;padding:0!important;white-space:nowrap!important;}
                .st-key-po_customer_header [data-testid="stCaptionContainer"] {white-space:nowrap!important;}
                </style>""", unsafe_allow_html=True)
                if _detail_open:
                    st.markdown("<style>.st-key-po_customer_header{display:none!important}</style>", unsafe_allow_html=True)
                # 05/12 T1: 1 thanh mỏng (← · tiêu đề · tab con · Lọc · tổng … ＋ Nhập PO mới) + dải chip giai đoạn; công tắc "Chưa đặt đủ NCC" vào ⏷ Lọc
                with st.container(key="po_customer_header", gap="small"):
                    left, _create = page_head("QUẢN LÝ PO", "PO khách", key="po", back="po", both=True)
                    po_seg(left, view_mode)
                    _filter = left.container(width=110)
                    _total_slot = left.empty()
                    with st.container(key="po_stage_chips", horizontal=True, vertical_alignment="center", gap="small"):
                        _pill_cols = [st.container(key=f"po_chip_{_i}", width="content") for _i in range(1, 8)]
                    if not _detail_open:
                        draft = po_state.get("po_main_df")
                        has_draft = po_has_draft()
                        _create.button("Tiếp tục PO đang sửa" if has_draft else "＋ Nhập PO mới", key="po_open_editor",
                                       type="primary", on_click=open_po_view, args=("create",))
                render_po_register(bar=_filter, workspace=view_mode, customer_header=(_total_slot, None, _pill_cols))
                return
            if po_state.get("_po_reg_selected"):
                with st.container(key="po_detail_bar", horizontal=True, vertical_alignment="center", gap="small"):
                    # chi tiết PO: nút "← Quay lại danh sách (Esc)" của pick_view (dùng chung) đã có → không thêm ← thứ 2
                    po_title(st, "Chi tiết PO", key="po_ttl_detail")
                # Preserve filters while the saved PO detail is open.
                st.markdown("<style>.st-key-po_bl_hidden{display:none!important}</style>", unsafe_allow_html=True)
                left = st.container(key="po_bl_hidden")
            else:
                # 05/12 T1: ← · tiêu đề · tab con nằm đầu nhóm TRÁI của thanh hành động (bỏ "← Quay lại" + tiêu đề to)
                left, right = page_head("QUẢN LÝ PO", titles[view_mode], key="po", back="po", both=True)
                po_seg(left, view_mode)
                if view_mode == "list_customer":
                    draft = po_state.get("po_main_df")
                    has_draft = po_has_draft()
                    right.button("Tiếp tục PO đang sửa" if has_draft else "＋ Nhập PO mới", key="po_open_editor",
                                 type="primary", on_click=open_po_view, args=("create",))
            render_po_register(bar=left, workspace=view_mode)

        _render_po_list()
        return

    _saved_identity = po_state.get("_po_edit_identity")
    _po_head_no = safe_str((_saved_identity or ("", ""))[1])
    _rename_keys = ("po_final_number", "po_rename_password", "po_rename_confirm",
                    "po_rename_reason", "_po_rename_review")

    _header_keys = ("po_date_val", "po_overwrite", "po_all_logo", "po_all_decl",
                    "po_paste_c", "po_paste_t", "_po_load_entity_sel")

    def close_editor_rename(restore=False):
        target = po_state.pop("_po_editor_rename_target", None)
        snapshot = po_state.pop("_po_load_rename_editor_snapshot", None)
        if restore and snapshot is not None and target == tuple(_saved_identity or ()):
            po_state["_po_load_rename_editor_restore"] = (target, snapshot)
        close_done(*_rename_keys)

    def open_editor_rename():
        close_editor_rename()
        po_state.pop("_po_load_rename_success", None)
        po_state["_po_editor_rename_target"] = tuple(_saved_identity)
        # Native Streamlit can discard widget values when its previous view is removed.
        # Keep a plain session snapshot, independent of the hidden editor widgets.
        snapshot = {key: po_state[key] for key in _header_keys if key in po_state}
        if "_po_load_entity_sel" not in snapshot and "_po_load_entity_keep" in po_state:
            snapshot["_po_load_entity_sel"] = po_state["_po_load_entity_keep"]
        po_state["_po_load_rename_editor_snapshot"] = snapshot

    if po_state.get("_po_editor_rename_target"):
        if _saved_identity and tuple(_saved_identity) == po_state["_po_editor_rename_target"]:
            # Keep the PO draft while the single-purpose rename screen is open.
            keep_widget_values(
                key for key in list(po_state)
                if key in ("po_no_input_val", "po_cust_sel", "po_date_val", "po_overwrite",
                           "po_all_logo", "po_all_decl", "po_paste_c", "po_paste_t", "_po_load_entity_sel")
                or key.startswith(("gtax_", "gend_", "gbuy_", "gvat_", "gmgmt_", "gpay_", "po_pct_"))
            )
            actions = page_head("QUẢN LÝ PO", "Cập nhật số PO khách", key="po_editor_change_number")
            actions.button("← Quay lại bảng PO", key="po_editor_rename_back", on_click=close_editor_rename, args=(True,))
            render_po_workflow_actions(customer_rename_only=tuple(_saved_identity))
            return
        close_editor_rename()
    _restore = po_state.pop("_po_load_rename_editor_restore", None)
    _restore_header = dict(po_state.pop("_po_load_nav_snapshot", None) or {})
    if _restore and _saved_identity and _restore[0] == tuple(_saved_identity):
        _restore_header.update(_restore[1])
    for _hk, _hv in _restore_header.items():
        po_state[_hk] = _hv
    draft = po_state.get("po_main_df")
    new_po_form = not _po_head_no and (draft is None or draft.empty)
    if new_po_form:
        st.html("""<style>
        .st-key-crm_bar_po:has(.st-key-po_load_slot), .st-key-po_create_form {
            max-width: 1160px;
            margin-inline: auto;
        }
        .st-key-po_create_form { margin-top: 8px; }
        .st-key-po_create_form :is(.st-key-po_create_fields, .st-key-po_create_files) {
            box-sizing: border-box;
            min-height: 0;
            height: auto;
            align-self: start;
            padding: 14px 16px;
            background: #192234;
            border: 1px solid #354860;
            border-radius: 14px;
        }
        html body .stApp .st-key-po_create_form h3 {
            margin: -14px -16px 6px !important;
            padding: 12px 16px !important;
            background: #1F2A40;
            border-bottom: 1px solid #354860;
            border-radius: 13px 13px 0 0;
            color: #EFF5FC;
            font-size: 15px;
        }
        html body .stApp .st-key-po_create_files [data-testid="stFileUploaderDropzone"] {
            min-height: 64px !important;
            padding-block: 8px !important;
            max-height: none !important;
            background: #142031 !important;
            border: 1px dashed #6683A0 !important;
            border-radius: 10px;
        }
        .st-key-po_create_form button:focus-visible {
            outline: 2px solid #79BDFF;
            outline-offset: 2px;
        }
        </style>""")
    # 05/12 T1: ← · tên PO trên thanh mỏng; phải = 🏭 Đặt hàng NCC · ⋯ · 💾 Lưu PO (nút lưu được vẽ vào các ô này khi đã có bảng PO)
    _po_bl, _po_br = page_head("QUẢN LÝ PO", f"{_po_head_no} · Chi tiết PO" if _po_head_no else "Tạo PO mới",
                               key="po", back="po", both=True)
    _po_notice = st.container(key="po_save_notice").empty()   # 23/12 anh Alex: lưu được hay chưa phải thấy ngay đầu trang, không nằm dưới bảng
    _rename_success = po_state.get("_po_load_rename_success")
    if _rename_success:
        _old_number, _new_number, _source_lines, _linked_rows = _rename_success
        _details = f" · {_source_lines} dòng hàng" if _source_lines is not None else ""
        if _linked_rows is not None: _details += f" · {_linked_rows} tham chiếu"
        st.success(f"Đã đổi số PO khách {_old_number} → {_new_number}{_details}. Dữ liệu đã được ghi trong giao dịch.")
    with _po_br:
        _po_side_slot = st.container(horizontal=True, vertical_alignment="center", gap="small", width="content")
        if _saved_identity:
            st.button("🔢 Cập nhật số PO khách", key="po_editor_rename", on_click=open_editor_rename,
                      help="Đổi số PO tạm hoặc sửa số PO đã lưu, đồng bộ các liên kết; không tạo PO mới.")
        po_import = more_menu(st, help="Lưu kiểu khác · Cấu hình chi phí · Xoá bảng đang làm")
        _po_save_slot = st.container(horizontal=True, vertical_alignment="center", gap="small", width="content", key="po_save_slot")
        if new_po_form:
            load_slot = st.container(width="content", key="po_load_slot")
        # Thứ tự trong ⋯: lưu kiểu khác → cấu hình chi phí → xoá (việc mất dữ liệu để cuối)
        _po_more_save, _po_more_cfg, _po_more_del = po_import.container(), po_import.container(), po_import.container()
        _po_more_del.button("🗑 Xoá bảng đang làm", key="btn_reset_po_t4", help="Xóa bảng PO đang làm",
                            on_click=clear_po_editor_from_button)

    if 'po_main_df' not in st.session_state: st.session_state.po_main_df = pd.DataFrame()

    if new_po_form:
        with st.container(key="po_create_form"):
            info_column, file_column = st.columns(2)
            c_in2 = info_column.container(key="po_create_fields")
            c_in2.markdown("### Thông tin PO")
            with c_in2:
                c_in1, c_inD = st.columns(2, gap="small")
            c_in3 = file_column.container(key="po_create_files")
            c_in3.markdown("### Tệp PO")
    else:
        c_in1, c_in2, c_inD = st.columns([1.2, 1.2, 1])
        c_in3 = st.expander("📎 Tải file PO", expanded=draft is None or draft.empty)
        load_slot = c_in3
    if _saved_identity:
        # The persisted pair is authoritative; editing these fields never renames a PO.
        po_state["po_no_input_val"] = _saved_identity[1]
        po_state["po_cust_sel"] = _saved_identity[0]
    po_no_input = c_in1.text_input("Số PO", key="po_no_input_val", disabled=bool(_saved_identity),
                                   value=safe_str(_restore_header.get("po_no_input_val")),
                                   help="PO đã lưu: dùng nút Cập nhật số PO khách ở thanh trên." if _saved_identity else None)
    customer_slot = c_in2.container() if new_po_form else c_in2
    temporary_slot = c_in2.container() if new_po_form else c_in1
    if not _saved_identity and temporary_slot.button("Tạo số PO tạm" if new_po_form else "Chưa có PO final · tạo số tạm", key="po_make_temporary"):
        st.session_state["_pending_po_no"] = new_temp_po_no()
        st.rerun()
    st.session_state["po_no_input"] = po_no_input.strip()
    cust_db = load_data("crm_customers")
    cust_list = cust_db["short_name"].astype(str).tolist() if not cust_db.empty and "short_name" in cust_db.columns else []
    _cur = safe_str(st.session_state.get("po_cust_sel"))
    if _cur and _cur not in cust_list: cust_list = cust_list + [_cur]   # khách trên PO cũ chưa có trong danh mục: vẫn giữ, không lỗi
    _customer_options = [""] + cust_list
    _restored_customer = _restore_header.get("po_cust_sel")
    cust_name = customer_slot.selectbox("Khách hàng" if new_po_form else "Khách Hàng", _customer_options,
                                        key="po_cust_sel", disabled=bool(_saved_identity),
                                        index=_customer_options.index(_restored_customer) if _restored_customer in _customer_options else 0)
    entity_ready = table_has_col("db_customer_orders", "entity")
    if entity_ready:
        import erp_po_entity
        _ent_for = st.session_state.get("_po_edit_identity")
        if _ent_for != st.session_state.get("_po_load_entity_for"):   # mở PO đã lưu -> lấy pháp nhân PO đó; rời PO đang sửa -> bỏ, không mang sang PO khác
            _saved = [r for r in fetch_all_rows("db_customer_orders") if _ent_for and
                      po_register_key(r.get("customer"), r.get("po_number")) == po_register_key(*_ent_for)]
            st.session_state["_po_load_entity_keep"] = st.session_state["_po_load_entity_sel"] = po_entity(_ent_for[1], _saved) if _ent_for else ""
            st.session_state["_po_load_entity_for"] = _ent_for
            st.session_state.pop("_po_load_entity_auto", None)
        _ent_auto, _ent_clash = erp_po_entity.decide(
            erp_po_entity.from_quotes([r.get("_quote_no") for r in draft.to_dict("records")], ENTITIES) if draft is not None and not draft.empty else [],
            st.session_state.get("_po_load_entities"), erp_po_entity.from_customer(cust_name, ENTITIES))
        if st.session_state.get("_po_load_entity_sel") not in ENTITIES: st.session_state["_po_load_entity_sel"] = st.session_state.get("_po_load_entity_keep") or ""
        _ent_prev = st.session_state.get("_po_load_entity_auto", "")
        if _ent_auto != _ent_prev:   # kết quả nhận diện đổi -> điền lại; đã chọn tay (hoặc PO cũ đã lưu pháp nhân) thì giữ
            st.session_state["_po_load_entity_auto"] = _ent_auto
            if st.session_state["_po_load_entity_sel"] in ("", _ent_prev): st.session_state["_po_load_entity_sel"] = _ent_auto
        # Restore after inference, at the widget boundary, including its default index.
        # This prevents a re-created browser widget from reverting to the empty option.
        _entity_options = [""] + ENTITIES
        _restored_entity = _restore_header.get("_po_load_entity_sel")
        if _restored_entity in _entity_options:
            po_state["_po_load_entity_sel"] = po_state["_po_load_entity_keep"] = _restored_entity
        _ent = st.session_state["_po_load_entity_keep"] = customer_slot.selectbox(
            "Pháp nhân *", _entity_options, key="_po_load_entity_sel",
            index=_entity_options.index(_restored_entity) if _restored_entity in _entity_options else 0,
            help="Công ty mình nhận PO này. App tự nhận theo số báo giá, tên công ty trong file PO và tên khách; không nhận ra thì chọn tay.")
        if _ent and _ent == _ent_auto: customer_slot.caption(f"✓ Tự nhận: {_ent}")
        elif _ent and _ent_auto: customer_slot.warning(f"Báo giá / file PO ghi {_ent_auto}, đang chọn {_ent}. Kiểm tra lại.")
        elif _ent_clash and not _ent: customer_slot.warning(f"Báo giá và file PO chỉ ra nhiều pháp nhân ({', '.join(_ent_clash)}). Chọn đúng pháp nhân.")
    # Multiple customers must not silently share one PO identifier: notify user before save.
    if po_no_input.strip() and cust_name:
        from erp_workflow import po_customers_for_number
        _other_po_customers = po_customers_for_number(fetch_all_rows("db_customer_orders"), po_no_input, cust_name)
        if _other_po_customers:
            st.warning("⚠️ Số PO này đã tồn tại ở KHÁCH HÀNG KHÁC: " + ", ".join(_other_po_customers)
                       + ". Hãy kiểm tra trước khi lưu; hệ thống vẫn sử dụng khóa (Khách hàng, PO).")
    def remember_po_date_choice():
        # Reset/open a different PO advances po_upload_ver; do not carry a manual choice across drafts.
        st.session_state["_po_manual_date_upload_ver"] = st.session_state.get("po_upload_ver", 0)

    po_date = c_inD.date_input("Ngày PO", value=_restore_header.get("po_date_val") or vn_now().date(), format="DD/MM/YYYY", key="po_date_val",
                               on_change=remember_po_date_choice,
                               help="Ngày PO dùng cho doanh số và thư mục Drive. Nếu chưa đổi ngày, app lấy ngày hợp lệ từ tệp PO.")
    uploaded_files = c_in3.file_uploader("Upload PO (Excel, CSV, PDF, Word, Ảnh / file đính kèm)",
                                         type=None, accept_multiple_files=True, key=f"po_upload_{st.session_state.get('po_upload_ver',0)}")
    if uploaded_files:
        po_state.pop("_po_load_nav_uploads", None)   # newly selected files replace the restored set
    elif po_state.get("_po_load_nav_uploads"):
        if c_in3.button("Bỏ tệp đã giữ từ nháp", key="po_resume_clear_uploads"):
            po_state.pop("_po_load_nav_uploads", None)
            st.rerun()
        uploaded_files = list(po_state["_po_load_nav_uploads"])
        c_in3.caption("Tệp đã giữ từ nháp: " + " · ".join(f.name for f in uploaded_files))
    if new_po_form:
        c_in3.caption("Excel, CSV, PDF, Word hoặc ảnh. Khi nhập nhiều PO từ Excel hoặc CSV, điền số PO trên từng dòng hàng.")
    else:
        c_in3.caption("Multi PO (Excel/CSV): điền Số PO trên mỗi dòng hàng. Các dòng cùng khách hàng và số PO sẽ vào cùng một đơn.")

    # Do not interpret attachments or alternate scans as additional orders.
    tabular_ext = (".xlsx", ".xls", ".csv")
    multi_spreadsheets = bool(new_po_form and uploaded_files and len(uploaded_files) >= 2
                              and all(file.name.lower().endswith(tabular_ext) for file in uploaded_files))
    read_separate_pos = multi_spreadsheets and c_in3.checkbox(
        "Mỗi tệp Excel/CSV là một PO riêng",
        key=f"po_independent_files_{st.session_state.get('po_upload_ver', 0)}",
        value=bool(_restore_header.get(f"po_independent_files_{st.session_state.get('po_upload_ver', 0)}")),
        help="Bật để xem trước và lưu nhiều PO mới vào doanh số. Cần cột Số PO trong từng tệp. "
             "Không lưu tệp đính kèm theo chế độ này; tắt nếu các tệp thuộc cùng một PO.",
    )
    if multi_spreadsheets and not read_separate_pos:
        c_in3.caption("Đang nhập một PO: chỉ đọc dữ liệu từ tệp đọc được đầu tiên. Bật tùy chọn trên để nhập nhiều PO.")

    independent_input = (tuple(file.file_id for file in uploaded_files), cust_name, po_date.isoformat()) if read_separate_pos else None
    prior_independent_input = st.session_state.get("_po_independent_input")
    if prior_independent_input is not None and prior_independent_input != independent_input:
        st.session_state.pop("_po_load_batch", None)
        st.session_state.pop("_po_independent_input", None)

    # --- 3.2 LOGIC TỰ ĐỘNG LOAD CẤU HÌNH TỪ LỊCH SỬ ---
    # VAT ở đây = VAT tính CHI PHÍ trên giá mua (khách chế xuất: VAT đầu vào không lấy lại được). Khách thường mặc định 0%.
    d_tax, d_end, d_buy, d_vat, d_mgmt, d_pay = 0.0, 0.0, 0.0, (10.0 if cust_name and is_epe_customer(cust_name) else 0.0), 0.0, 0.0
    if cust_name:
        try:
            df_hist_c = load_data("crm_quotations_log")
            if not df_hist_c.empty:
                df_cust_hist = df_hist_c[df_hist_c['customer'].astype(str).str.lower() == str(cust_name).lower()]
                if not df_cust_hist.empty:
                    sort_cols = [c for c in ["date", "history_id"] if c in df_cust_hist.columns]
                    df_cust_hist = df_cust_hist.sort_values(by=sort_cols, ascending=False)
                    for _, last_rec in df_cust_hist.iterrows():
                        cfg_json = last_rec.get('config_data', '{}')
                        if cfg_json and cfg_json != "{}":
                            parsed_cfg = json.loads(cfg_json).get('params', {})
                            if parsed_cfg:
                                d_tax = float(parsed_cfg.get('tax', 0)); d_end = float(parsed_cfg.get('end', 0))
                                d_buy = float(parsed_cfg.get('buy', 0))
                                if json.loads(cfg_json).get("vat_mode") == "buy": d_vat = float(vat_opt(parsed_cfg.get('vat', d_vat)))
                                d_mgmt = float(parsed_cfg.get('mgmt', 0)); d_pay = float(parsed_cfg.get('pay', 0))
                                break
        except Exception: pass

    k_suffix = f"_{cust_name}" if cust_name else "_def"
    cost_summary = " · ".join(
        f"{label} {po_state.get(f'{prefix}{k_suffix}', default):g}%"
        for label, prefix, default in (
            ("Thuế NK", "gtax", d_tax), ("End user", "gend", d_end), ("Buyer", "gbuy", d_buy),
            ("VAT", "gvat", d_vat), ("Quản lý", "gmgmt", d_mgmt), ("Payback", "gpay", d_pay),
        )
    )
    with _po_more_cfg.expander(f"Cấu hình chi phí · {cost_summary}", expanded=False):
        st.caption(f"Tự nạp theo khách: {cust_name or 'mặc định'}. Dòng đã báo giá dùng đúng cấu hình của báo giá đó.")
        cg1, cg2, cg3, cg4, cg5, cg6 = st.columns(6)
        g_tax = cg1.number_input("Thuế NK (%)", value=d_tax, step=1.0, key=f"gtax{k_suffix}")
        g_end = cg2.number_input("End User (%)", value=d_end, step=1.0, key=f"gend{k_suffix}")
        g_buy = cg3.number_input("Buyer (%)", value=d_buy, step=1.0, key=f"gbuy{k_suffix}")
        g_vat = cg4.number_input("VAT chi phí (%)", value=d_vat, step=1.0, key=f"gvat{k_suffix}", help="0 / 8 / 10%: VAT không lấy lại được, tính trên GIÁ MUA (khách chế xuất). Khách thường để 0.")
        g_mgmt = cg5.number_input("Mgmt Fee (%)", value=d_mgmt, step=1.0, key=f"gmgmt{k_suffix}")
        g_pay = cg6.number_input("Payback (%)", value=d_pay, step=1.0, key=f"gpay{k_suffix}")
    # --- ACTION: TẢI PO (từ file PO, hoặc từ item đã chọn trong 1 báo giá cũ – menu Báo giá › Lịch sử) ---
    _fq = st.session_state.pop("_po_from_quote", None)
    if load_slot.button("Tải PO và đối chiếu lịch sử" if new_po_form else "🚀 Tải PO & Load Lịch Sử",
                        key="btn_load_po_action", type="primary", width="content" if new_po_form else "stretch") or _fq:
        st.session_state.pop("_po_load_batch", None)
        st.session_state.pop("_po_load_batch_saved", None)
        st.session_state.pop("_po_independent_input", None)
        if not uploaded_files and not _fq:
            st.error("Chưa upload file PO!")
        else:
            try:
                df_po, msgs = pd.DataFrame(), []
                if _fq:
                    df_po = pd.DataFrame(_fq["lines"]); uploaded_files = []
                # One fresh quote snapshot for OCR and matching; no stale/deleted history.
                po_quote_rows = po_read_quote_history()
                po_stock_rows = po_read_matching_rows("crm_purchases")
                # Mã hàng đã biết (Kho + Lịch sử báo giá) -> giúp OCR sửa mã đọc sai
                known_codes = [(r.get("item_code"), None) for r in po_stock_rows] + \
                              [(r.get("item_code"), to_float(r.get("unit_price")) or None) for r in po_quote_rows]
                for f in uploaded_files or []:   # điện thoại (Android) hay gửi file không đuôi -> lấy đuôi từ MIME
                    if "." not in f.name.rsplit("/", 1)[-1]:
                        import mimetypes
                        f.name += {"image/jpg": ".jpg", "application/vnd.ms-excel": ".xls"}.get(f.type) or mimetypes.guess_extension(f.type or "") or ""
                separate_sources, file_entities = [], {}
                prio = lambda f: 0 if f.name.lower().endswith(('.xlsx', '.xls', '.csv')) else (1 if f.name.lower().endswith('.pdf') else 2)
                for f in sorted(uploaded_files or [], key=prio):   # Excel trước, rồi PDF, cuối cùng ảnh chụp (OCR)
                    if not f.name.lower().endswith(('.xlsx', '.xls', '.csv', '.pdf', '.png', '.jpg', '.jpeg','.webp','.bmp','.tif','.tiff','.docx','.doc','.odt','.rtf')): continue
                    with st.spinner(f"Đang đọc {f.name}{' (OCR có thể mất 10-40 giây)...' if f.name.lower().endswith(('.pdf', '.png', '.jpg', '.jpeg')) else '...'}"):
                        d, msg = read_po_file(f, known_codes)
                        from erp_po_entity import file_text, from_text
                        file_entities[f.name] = from_text(d.attrs.get("po_text") or file_text(f.name, f.getvalue()), ENTITIES, cust_name)
                    if msg: msgs.append(msg)
                    if read_separate_pos:
                        separate_sources.append((f.name, d.to_dict("records")))
                    elif not d.empty:
                        df_po = d
                        break
                for m in msgs: (st.info if m.startswith("🔎") else st.warning)(m)
                batch = []
                if separate_sources:
                    from web.api._po_batch import group_po_batch_files
                    batch = group_po_batch_files(separate_sources, cust_list, cust_name, po_file_date, po_date.isoformat())
                elif not _fq and not df_po.empty and f.name.lower().endswith(tabular_ext):
                    from web.api._po_batch import group_po_batch
                    batch = group_po_batch(df_po.to_dict("records"), cust_list, cust_name, po_file_date, po_date.isoformat())

                # Khách hàng: chọn tay, hoặc tự nhận từ cột Customer trong file
                eff_cust = (_fq or {}).get("customer") or cust_name
                if not eff_cust and not df_po.empty:
                    file_cust = next((c for c in df_po["customer"] if c), "")
                    eff_cust = next((c for c in cust_list if c.strip().lower() == file_cust.strip().lower()), "")
                    if not eff_cust and file_cust:   # vd OCR dòng 'Buyer: CÔNG TY TNHH HANSOL ELECTRONICS...' -> HANSOL
                        hits = [c for c in cust_list if len(c.strip()) >= 3 and re.search(rf"(?<!\w){re.escape(c.strip())}(?!\w)", file_cust, re.I)]
                        eff_cust = max(hits, key=len) if hits else ""
                st.session_state["_po_load_entities"] = sorted({e for v in file_entities.values() for e in v})
                st.session_state["_po_load_file_entities"] = file_entities
                if batch:
                    st.session_state["_po_load_batch"] = batch
                    if separate_sources:
                        st.session_state["_po_independent_input"] = independent_input
                elif df_po.empty:
                    if not msgs: st.warning("⚠️ Không tìm thấy file Excel/CSV/PDF dữ liệu trong các file đã upload.")
                elif not eff_cust:
                    st.error("Chưa chọn Khách hàng (và không nhận được từ file)!")
                else:
                    _source_quote_no = safe_str((_fq or {}).get("quote_no"))
                    hist_recs = po_customer_quote_history(po_quote_rows, eff_cust, _source_quote_no)
                    if _source_quote_no:
                        # Explicitly opened history: never silently restore a different revision.
                        hist_recs = [h for h in hist_recs if safe_str(h.get("quote_no")) == _source_quote_no]
                    master_recs = po_stock_rows + po_ncc_buy_rows()   # Kho + Lịch sử PO NCC (20/11)
                    ordered_recs = fetch_all_rows("db_customer_orders")
                    alias_idx = build_alias_index()
                    has_price = lambda h: any(to_float(h.get(k)) > 0 for k in ("unit_price", "ap_price_vnd", "buying_price_vnd", "buying_price_rmb"))
                    supplier_orders = fetch_all_rows("db_supplier_orders")
                    _po_ph_rows = PH.build_rows(po_stock_rows, supplier_orders, po_quote_rows,
                                                kho_date=kho_row_date, kho_vnd=kho_buy_vnd, parse_date=parse_date, num=to_float)

                    _po_sold_rows = PH.sold_rows(ordered_recs, parse_date=parse_date, num=to_float,
                                                 exclude_po=next((p for p in df_po["po_no"] if p), "") if "po_no" in df_po.columns else "", customer=eff_cust)
                    _po_ph_toks, _po_sold_toks = PH.row_tokens(_po_ph_rows), PH.row_tokens(_po_sold_rows)

                    reopening_saved = _fq is not None and "saved_full" in _fq
                    supplier_lines = {}
                    if reopening_saved and not _fq["saved_full"]:
                        po_identity = po_register_key(_fq["customer"], _fq["po_no"])
                        for supplier_row in supplier_orders:
                            if po_register_key(supplier_row.get("customer"), supplier_row.get("customer_po")) == po_identity:
                                line_key = order_line_key(supplier_row.get("item_code"), supplier_row.get("item_name"), supplier_row.get("specs"))
                                supplier_lines.setdefault(line_key, []).append(supplier_row)
                    saved_keys = collections.Counter(
                        order_line_key(r["code"], r["name"], r["specs"]) for r in _fq["lines"]
                    ) if supplier_lines else {}
                    res_po, buy_choices, price_refs = [], [], []
                    for i, r in enumerate(df_po.to_dict('records')):
                        p_code, p_name, p_specs = r["code"], r["name"], r["specs"]
                        p_qty = r["qty"] or 1.0
                        po_price = to_float(r.get("unit_price"))
                        keep_po_price = po_price > 0 or (
                            reopening_saved and r.get("unit_price") is not None
                        )
                        # Match identity first, then prefer same PO unit price *within the same identity*.
                        # Blank Item code is common in historical quotes; never match by blank code alone.
                        match_hist, match_status = match_quote_line(
                            hist_recs, p_code, p_name, p_specs, eligible=has_price,
                            price=po_price if po_price > 0 else None,
                            unit_price=lambda h: bg_unit(h) if abs(bg_unit(h) - po_price) <= 0.5
                                else bg_unit(h, True) if abs(bg_unit(h, True) - po_price) <= 0.5
                                else bg_unit(h),
                        )
                        if not match_hist and match_status != "ambiguous":
                            # Saved customer codes / SKU are exact aliases, never fuzzy substitutes.
                            pkey = norm_key(p_code)
                            psku = lookup_sku(alias_idx, [p_code], eff_cust)
                            alias_hits = [h for h in hist_recs if has_price(h) and not ORG.conflict(ORG.label(p_name, p_specs), ORG.label(h.get("item_name"), h.get("specs"))) and (
                                (pkey and pkey == norm_key(h.get("cust_item_code"))) or
                                (psku and safe_str(h.get("sku")).upper() == psku.upper()))]
                            if alias_hits:
                                # Even a SKU alias can represent multiple variants in one revision.
                                candidates = [h for h in alias_hits if h.get("history_id") == alias_hits[0].get("history_id")]
                                kinds = {ORG.label(h.get("item_name"), h.get("specs")) for h in alias_hits} - {""}
                                if len(candidates) == 1 and len(kinds) < 2: match_hist = alias_hits[0]
                                else: match_status = "ambiguous"
                        if match_hist and not reopening_saved and not ORG.label(p_name, p_specs):
                            p_specs = ORG.put(p_specs, ORG.label(match_hist.get("item_name"), match_hist.get("specs")))   # nhãn Original / Copy đi theo báo giá
                        price_conflicts = []
                        stock_price = None
                        if not reopening_saved and match_status != "ambiguous" and (not _source_quote_no or match_hist):
                            stock_price = kho_latest_buy(master_recs, p_code, p_name, p_specs,
                                                        list((r.get("codes") or {}).values()), price_conflicts)
                        match_master = stock_price if not match_hist else None

                        buy_rmb = ex_rate = buy_vnd = ap_vnd = unit_price = 0.0
                        m_tax = m_end = m_buy = m_vat = m_mgmt = m_trans = m_pay = 0.0
                        supplier, leadtime, warning, hidden_cfg = "", r.get("leadtime", ""), (
                            "⚠️ Nhiều dòng báo giá có thể trùng – cần kiểm tra thủ công" if match_status == "ambiguous"
                            else f"⚠️ Không tìm thấy item trong báo giá nguồn {_source_quote_no} – kiểm tra lại" if _source_quote_no
                            else "⚠️ New Item"), {}
                        repeat = po_stock_match([h for h in ordered_recs if safe_str(h.get("customer"))==eff_cust],p_code,p_name,p_specs,alias_idx,eff_cust)
                        if repeat: warning = "↻ Repeat order · " + safe_str(repeat.get("po_number"))
                        p_tax_, p_end_, p_buy_, p_vat_, p_mgmt_, p_pay_ = (g_tax / 100, g_end / 100, g_buy / 100, g_vat / 100, g_mgmt / 100, g_pay / 100)

                        if match_hist:
                            warning = "✓ Khớp báo giá " + safe_str(match_hist.get("quote_no"))
                            supplier, lt = get_deep_history_info(match_hist, match_hist.get('item_code', ''))
                            leadtime = leadtime or lt
                            if not supplier:
                                supplier = po_history_stock_supplier(match_hist, master_recs, p_code, p_name, p_specs, alias_idx, eff_cust)
                            buy_rmb = to_float(match_hist.get('buying_price_rmb', 0)); ex_rate = to_float(match_hist.get('exchange_rate', 0))
                            buy_vnd = to_float(match_hist.get('buying_price_vnd', 0))
                            if buy_vnd == 0 and buy_rmb > 0 and ex_rate > 0: buy_vnd = buy_rmb * ex_rate
                            ap_vnd = to_float(match_hist.get('ap_price_vnd', 0)); unit_price = bg_unit(match_hist)
                            if po_price > 0 and abs(unit_price - po_price) > 0.5 and abs(bg_unit(match_hist, True) - po_price) <= 0.5:
                                unit_price = bg_unit(match_hist, True)   # đơn giá lưu lệch, Total báo giá / SL = giá PO
                            if bg_total(match_hist) > 0 and abs(bg_unit(match_hist, True) - to_float(match_hist.get("unit_price"))) > 0.5:
                                warning += f" | ⚠️ Báo giá lệch: đơn giá {fmt_num(to_float(match_hist.get('unit_price')))} × SL ≠ Total {fmt_num(bg_total(match_hist))}"
                            if buy_rmb <= 0 and buy_vnd <= 0:
                                warning += " | ⚠️ Báo giá chưa có giá mua"
                            hidden_cfg = get_history_config(match_hist)
                            p_tax_ = to_float(hidden_cfg.get('tax', g_tax)) / 100.0; p_end_ = to_float(hidden_cfg.get('end', g_end)) / 100.0
                            p_buy_ = to_float(hidden_cfg.get('buy', g_buy)) / 100.0; p_vat_ = to_float(hidden_cfg.get('vat', g_vat)) / 100.0
                            p_mgmt_ = to_float(hidden_cfg.get('mgmt', g_mgmt)) / 100.0; p_pay_ = to_float(hidden_cfg.get('pay', g_pay)) / 100.0
                        elif not reopening_saved and not match_master and match_status != "ambiguous" and not _source_quote_no:
                            history = PH.price_history(p_code, p_name, p_specs, _po_ph_rows, eff_cust)
                            if history and history["sell"]:
                                sale = history["sell"]
                                unit_price = sale["sell"]
                                warning = f"💬 Đã báo {fmt_num(unit_price)} – {PH.source_label(sale)}"
                        elif match_master:
                            warning = "ℹ️ Chưa báo giá – giá mua lấy từ " + buy_source_label(match_master)
                            supplier = safe_str(match_master.get('supplier_name')); leadtime = leadtime or safe_str(match_master.get('leadtime'))
                            buy_rmb = to_float(match_master.get('buying_price_rmb')); ex_rate = to_float(match_master.get('exchange_rate'))
                            buy_vnd = to_float(match_master.get('buying_price_vnd'))
                            if buy_rmb > 0 and ex_rate > 0: buy_vnd = buy_rmb * ex_rate
                        if match_hist and not _fq and buy_rmb <= 0 and buy_vnd <= 0:
                            # BG cũ (vd import "GIÁ CŨ") không lưu giá mua -> lấy giá mua mới nhất của đúng item trong Kho (20/11)
                            lb = stock_price
                            if lb:
                                buy_rmb, ex_rate = to_float(lb.get("buying_price_rmb")), to_float(lb.get("exchange_rate"))
                                buy_vnd = buy_rmb * ex_rate if buy_rmb > 0 and ex_rate > 0 else to_float(lb.get("buying_price_vnd"))
                                supplier = supplier or safe_str(lb.get("supplier_name"))
                                leadtime = leadtime or safe_str(lb.get("leadtime"))
                                warning = warning.replace(" | ⚠️ Báo giá chưa có giá mua", "") + " | 💰 Báo giá cũ chưa có giá mua – lấy từ " + buy_source_label(lb)
                        if _fq and not reopening_saved:
                            lb = stock_price
                            if lb and match_status != "ambiguous":
                                # Opening a saved quotation is NOT a request to replace its
                                # historic buying cost/supplier with today's warehouse price.
                                # Use the warehouse only for missing values, without mixing
                                # a new exchange rate into a saved RMB/VND cost.
                                if buy_rmb <= 0 and buy_vnd <= 0:
                                    buy_rmb, ex_rate = to_float(lb.get("buying_price_rmb")), to_float(lb.get("exchange_rate"))
                                    buy_vnd = buy_rmb * ex_rate if buy_rmb > 0 and ex_rate > 0 else to_float(lb.get("buying_price_vnd"))
                                    warning = (warning + " | " if warning else "") + "💰 Báo giá thiếu giá mua – lấy từ " + buy_source_label(lb)
                                if not supplier:
                                    supplier = safe_str(lb.get("supplier_name")) or po_history_stock_supplier(lb, master_recs, p_code, p_name, p_specs, alias_idx, eff_cust)
                                leadtime = leadtime or safe_str(lb.get("leadtime"))
                                q_opt = quote_buy_option(match_hist, supplier) if match_hist else None
                                if q_opt and not (_fq or {}).get("saved_full") and po_buy_needs_choice(q_opt, lb):
                                    # Giá Kho mới nhất khác giá mua lúc báo giá -> người dùng chọn giá (khung ⚖️ phía dưới), tạm giữ giá báo giá
                                    buy_choices.append({"no": i + 1, "item": p_code or p_name, "quote": q_opt, "kho": dict(lb)})
                                    warning = (warning + " | " if warning else "") + "⚖️ Giá Kho mới nhất khác báo giá – chọn giá mua"
                            elif not match_hist and match_status != "ambiguous": warning = "⚠️ Chưa có giá mua trong Kho"
                        line_key = order_line_key(p_code, p_name, p_specs)
                        matches = supplier_lines.get(line_key, [])
                        if len(matches) == 1 and saved_keys.get(line_key) == 1 and to_float(matches[0].get("qty")) == to_float(r.get("qty")):
                            saved_supplier = matches[0]
                            supplier = safe_str(saved_supplier.get("supplier")) or supplier
                            leadtime = safe_str(saved_supplier.get("leadtime")) or leadtime
                            buy_rmb = to_float(saved_supplier.get("buying_price_rmb"))
                            ex_rate = to_float(saved_supplier.get("exchange_rate"))
                            buy_vnd = to_float(saved_supplier.get("buying_price_vnd"))
                        # Giá đã mua / đã báo / đã bán của cùng hàng: chỉ gợi ý (khung 💡 phía dưới), người dùng bấm mới ghi giá vốn
                        if not reopening_saved:
                            hits = PH.history(p_code, p_name, p_specs, _po_ph_rows, _po_ph_toks, loose=True)
                            ref = {"key": order_line_key(p_code, p_name, p_specs), "buys": PH.buy_options(hits),
                                   "quoted": (PH.price_history(p_code, p_name, p_specs, hits, eff_cust, loose=True) or {}).get("sell"),
                                   "sold": PH.last_sold(p_code, p_name, p_specs, _po_sold_rows, eff_cust, _po_sold_toks, loose=True)}
                            if ref["buys"] or ref["quoted"] or ref["sold"]: price_refs.append(ref)
                            if ref["sold"] and not match_hist:
                                warning += f" | 🧾 Đã bán {fmt_num(ref['sold']['sell'])} – {PH.source_label(ref['sold'])}"
                            if ref["buys"] and buy_rmb <= 0 and buy_vnd <= 0:
                                b = ref["buys"][0]
                                warning += f" | 💡 Giá mua tham khảo {fmt_num(b['buy_vnd'])} – " + " · ".join(filter(None, (b["supplier"], PH.source_label(b)))) + " (chưa áp dụng)"
                        if buy_rmb <= 0 and buy_vnd <= 0:
                            if price_conflicts:
                                choices = " | ".join(buy_candidate_label(candidate) for candidate in price_conflicts[:5])
                                warning += " | ⚠️ Có nhiều giá vốn, xác nhận và nhập giá thủ công: " + choices
                            else:
                                warning += " | ⚠️ Chưa có giá vốn phù hợp"
                            warning += " · Profit tạm tính"
                        if not supplier:
                            warning = (warning + " | " if warning else "") + "⚠️ Chưa xác định NCC – chọn Supplier trước khi đặt hàng"
                        if not hidden_cfg: hidden_cfg = {'tax': g_tax, 'end': g_end, 'buy': g_buy, 'vat': g_vat, 'mgmt': g_mgmt, 'pay': g_pay}
                        if repeat and "Repeat order" not in warning:
                            warning = "↻ Repeat order · " + safe_str(repeat.get("po_number")) + (" | " + warning if warning else "")

                        # Giá bán: ưu tiên giá trên PO của khách (doanh thu thật)
                        bg_price = unit_price if match_hist else None
                        if keep_po_price:
                            if unit_price > 0 and abs(po_price - unit_price) / unit_price > 0.005:
                                warning = (warning + " | " if warning else "") + f"⚠️ Giá PO {fmt_num(po_price)} ≠ báo giá {fmt_num(unit_price)}"
                            unit_price = po_price
                            ap_vnd = min(ap_vnd, po_price) if (match_hist and ap_vnd > 0) else po_price
                        if ap_vnd == 0: ap_vnd = unit_price
                        if is_true(r.get("ocr")): warning = "🔎 OCR – kiểm tra lại" + (" | " + warning if warning else "")

                        curr_buy_total, curr_ap_total, curr_sell_total = buy_vnd * p_qty, ap_vnd * p_qty, unit_price * p_qty
                        curr_gap = curr_sell_total - curr_ap_total
                        m_end = round(curr_ap_total * p_end_, 0); m_buy = round(curr_sell_total * p_buy_, 0)
                        m_mgmt = round(curr_sell_total * p_mgmt_, 0)
                        vpct, tpct, q_forms = None, None, {}
                        replacement = safe_str(r.get("replacement"))
                        p_cat = safe_str((match_hist or {}).get("category"))
                        if match_hist:   # lấy % VAT / % thuế NK / loại hàng của đúng dòng đó trong báo giá (sửa tay từng dòng)
                            try:
                                cfg_h = get_history_payload(match_hist)
                                it = get_history_line(match_hist, match_hist.get("item_code"))
                                if "replacement" not in r: replacement = safe_str(it.get(PO_REPLACEMENT_COL))
                                if cfg_h.get("vat_mode") == "buy" and safe_str(it.get("VAT %")) != "": vpct = to_float(it.get("VAT %"))
                                if safe_str(it.get(TAX_PCT_COL)) != "": tpct = to_float(it.get(TAX_PCT_COL))
                                p_cat = p_cat or safe_str(it.get(CAT_COL))
                                for _k in ("end", "buy", "mgmt", "pay"):   # % sửa riêng dòng trong báo giá
                                    if safe_str(it.get(LINE_PARAM_COLS[_k])) != "": hidden_cfg[_k] = to_float(it.get(LINE_PARAM_COLS[_k]))
                                if isinstance(it.get("__formulas"), dict): q_forms = dict(it["__formulas"])
                                hidden_cfg["round_step"] = to_float(cfg_h.get("params", {}).get("round_step"))
                            except Exception: pass
                        if vpct is None: vpct = float(p_vat_ * 100 if match_hist else g_vat)
                        if tpct is None: tpct = p_tax_ * 100
                        if keep_po_price: q_forms.pop("Unit price(VND)", None)   # giá bán đã lưu, kể cả 0
                        if match_hist and ap_vnd < to_float(match_hist.get("ap_price_vnd")): q_forms.pop("AP price(VND)", None)   # AP đã hạ theo giá PO
                        m_tax = round(curr_buy_total * tpct / 100.0, 0)
                        m_vat = round(curr_buy_total * vpct / 100.0, 0)
                        if match_hist:
                            h_old_qty = to_float(match_hist.get('qty', 1)) or 1
                            for keyname in ['transportation']:
                                if match_hist.get(keyname) not in [None, ""]:
                                    m_trans = round(to_float(match_hist[keyname]) / h_old_qty * p_qty, 0)
                        if curr_gap > 0: m_pay = round(curr_gap * p_pay_, 0)

                        res_po.append({
                            "✅": False, "No": i + 1, "Cảnh báo": warning,
                            "SKU": lookup_sku(alias_idx, [p_code] + list((r.get("codes") or {}).values()), eff_cust)
                                   or (safe_str((match_hist or match_master or {}).get("sku")).upper()),
                            "Item code": p_code, "Item name": p_name, "SPECS": p_specs, "Q'ty": float(p_qty),
                            PO_REPLACEMENT_COL: replacement,
                            "Báo giá nguồn": safe_str((match_hist or {}).get("quote_no")),
                            "Giá báo giá(VND)": bg_price,
                            "Total báo giá(VND)": bg_total(match_hist) if match_hist else None,
                            "Chênh PO-BG(VND)": float(unit_price) - bg_price if bg_price else None,
                            CAT_COL: p_cat if p_cat in PRODUCT_CATS else guess_category({"SKU": safe_str((match_hist or match_master or {}).get("sku"))}),
                            "Buying price(RMB)": float(buy_rmb), "Exchange rate": float(ex_rate), "Buying price(VND)": float(buy_vnd),
                            "AP price(VND)": float(ap_vnd), "Unit price(VND)": float(unit_price),
                            "Total buying price(rmb)": 0.0, "Total buying price(VND)": 0.0,
                            "AP total price(VND)": 0.0, "Total price(VND)": 0.0, "GAP": 0.0,
                            "Import tax(%)": float(m_tax), "End user(%)": float(m_end), "Buyer(%)": float(m_buy),
                            "VAT": float(m_vat), "VAT %": float(vpct), TAX_PCT_COL: float(tpct), "Management fee(%)": float(m_mgmt), "Transportation": float(m_trans),
                            "Payback(%)": float(m_pay), "Profit(VND)": 0.0, "Profit(%)": "",
                            "Supplier": supplier, "Leadtime": leadtime, "_hidden_cfg": json.dumps(hidden_cfg),
                            LOGO_COL: safe_str(r.get("logo")), DECL_COL: safe_str(r.get("customs")),
                            "__formulas": json.dumps(q_forms, ensure_ascii=False), "_manual": "[]",
                            "_bg_key": quote_item_key(match_hist.get("item_code"), match_hist.get("item_name"), match_hist.get("specs")) if match_hist else "",
                            "_bg_ap": to_float(match_hist.get("ap_price_vnd")) if match_hist else 0.0, "_bg_qty": to_float(match_hist.get("qty")) if match_hist else 0.0,
                            # báo giá nguồn của dòng (để đánh dấu item TRÚNG khi lưu PO khách)
                            "_quote_no": (_fq["quote_no"] if _fq else safe_str(match_hist.get("quote_no"))
                                          if match_hist and not safe_str(match_hist.get("history_id")).startswith("IMP-") else "")
                        })

                    clear_po_outputs()
                    st.session_state.pop("_po_edit_identity",None)
                    if _fq and _fq.get("po_no"): st.session_state["_po_edit_identity"]=(eff_cust,_fq["po_no"])
                    st.session_state.po_main_df = clean_po_items(pd.DataFrame((_fq or {}).get("saved_full") or res_po))
                    st.session_state["_po_load_buy_choices"] = buy_choices
                    st.session_state["_po_load_price_refs"] = price_refs
                    st.session_state["_po_load_msgs"] = msgs   # giữ thông báo (vd kết quả OCR) sau khi tải lại trang
                    file_po = next((p for p in df_po["po_no"] if p), "")
                    if file_po: st.session_state["_pending_po_no"] = file_po
                    file_date = po_file_date(df_po["po_date"]) if "po_date" in df_po.columns else None
                    if file_date and st.session_state.get("_po_manual_date_upload_ver") != st.session_state.get("po_upload_ver", 0):
                        st.session_state["_pending_po_date"] = file_date
                    elif file_date and file_date != po_date:
                        msgs.append(f"Đã giữ Ngày PO đã chọn {po_date:%d/%m/%Y}; ngày trong tệp là {file_date:%d/%m/%Y}.")
                    if eff_cust != cust_name: st.session_state["_pending_po_cust"] = eff_cust
                    if _fq:
                        st.session_state["_po_quote_ref"] = _fq["quote_no"]
                    if _fq and _fq["quote_no"]:
                        msgs.append(f"📋 Từ báo giá {_fq['quote_no']} ({eff_cust}): {len(res_po)} item – giữ giá mua, NCC, công thức và % phí đã lưu; chỉ tham khảo Kho khi thiếu dữ liệu. "
                                    + ("Nhập số PO rồi lưu." if not _fq.get("po_no") else "Kiểm tra trước khi lưu thay đổi."))
                        st.session_state["_po_load_msgs"] = msgs
                    bump_po_editor()
                    st.toast(f"Đã load PO: {len(res_po)} dòng hàng!", icon="🔥")
                    st.rerun()
            except Exception as e: st.error(f"Lỗi: {e}")

    if st.session_state.get("_po_load_batch_saved"):
        st.success(st.session_state["_po_load_batch_saved"])
    if batch := st.session_state.get("_po_load_batch"):
        from web.api._po_batch import po_batch_key
        st.subheader(f"Multi PO · {len(batch)} PO · {sum(len(g['items']) for g in batch)} dòng hàng")
        show_source = any(g.get("sourceFile") for g in batch)
        st.dataframe([{**({"Tệp nguồn": g.get("sourceFile", "")} if show_source else {}),
                       "Số PO": g["poNo"], "Khách hàng": g["customer"], "Ngày PO": g["poDate"],
                       "Mã hàng": r["code"], "Tên hàng": r["name"], "Số lượng": r["qty"], "Đơn giá": r["price"]}
                      for g in batch for r in g["items"]], hide_index=True, width="stretch")
        batch_entity = {}
        if entity_ready:
            _by_file = st.session_state.get("_po_load_file_entities") or {}
            _all_files = st.session_state.get("_po_load_entities")
            _manual_ent = _ent if _ent != _ent_auto else ""
            def _batch_auto(g):   # nhận theo file của chính PO đó + tên khách; không ra thì theo ô chọn tay phía trên
                return erp_po_entity.decide(_by_file.get(g.get("sourceFile"), _all_files),
                                            erp_po_entity.from_customer(g["customer"], ENTITIES))[0] or _manual_ent
            with st.container(key="card_po_batch_entity"):
                st.caption("**Pháp nhân của từng PO.** App tự điền PO nhận ra được, PO còn trống thì chọn tay.")
                _cols = st.columns(3)
                for i, g in enumerate(batch):
                    _auto = _batch_auto(g)
                    batch_entity[i] = _cols[i % 3].selectbox(f"{g['poNo']} · {g['customer']}", [""] + ENTITIES,
                                                             index=([""] + ENTITIES).index(_auto), key=f"po_batch_entity_{i}_{g['poNo']}_{_auto}")
        save_batch, cancel_batch = st.columns(2)
        if cancel_batch.button("Đóng bản xem trước Multi PO"):
            st.session_state.pop("_po_load_batch", None)
            st.rerun()
        if save_batch.button("Lưu PO mới vào doanh số", type="primary", help="Các PO đã tồn tại sẽ được bỏ qua."):
            try:
                with _po_save_lock():
                    existing = {po_batch_key(safe_str(r["customer"]), safe_str(r["po_number"]))
                                for r in _read_table("db_customer_orders")}
                    entity_of = {po_batch_key(g["customer"], g["poNo"]): batch_entity.get(i, "") for i, g in enumerate(batch)}
                    fresh = [g for g in batch if po_batch_key(g["customer"], g["poNo"]) not in existing]
                    no_entity = [g["poNo"] for g in fresh if entity_ready and not entity_of[po_batch_key(g["customer"], g["poNo"])]]
                    if no_entity: raise ValueError("Chưa lưu gì: chưa chọn Pháp nhân cho PO " + ", ".join(no_entity))
                    skipped = [f"{g['customer']} / {g['poNo']}" for g in batch
                               if po_batch_key(g["customer"], g["poNo"]) in existing]
                    today = vn_now().date()
                    periods = sales_periods(load_sales_assignments()[0])
                    records = []
                    for g in fresh:
                        order_date = datetime.fromisoformat(g["poDate"]).strftime("%d/%m/%Y")
                        owner = sales_of(periods, g["customer"], today)
                        records.extend(with_line_keys([
                            {"po_number": g["poNo"], "customer": g["customer"], "order_date": order_date,
                             "item_code": r["code"], "item_name": r["name"], "specs": r["specs"],
                             "qty": r["qty"], "unit_price": r["price"], "total_price": round(r["qty"] * r["price"]),
                             "created_by": CURRENT_USER["username"], "sales_owner": owner,
                             "eta": "", "category": "", "quote_ref": "",
                             **({"entity": entity_of[po_batch_key(g["customer"], g["poNo"])]} if entity_ready else {})}
                            for r in g["items"]], "db_customer_orders"))
                    if records:
                        db_insert("db_customer_orders", records)
                message = f"Đã lưu {len(fresh)} PO khách · {len(records)} dòng hàng."
                if skipped:
                    message += " PO đã tồn tại được bỏ qua: " + ", ".join(skipped)
                st.session_state["_po_load_batch_saved"] = message
                st.session_state.pop("_po_load_batch", None)
                st.rerun()
            except Exception as e:
                st.error(f"Lỗi lưu Multi PO: {e}")
    st.session_state.po_main_df = clean_po_items(st.session_state.po_main_df)
    # --- 4. HIỂN THỊ & EDIT ---
    if not st.session_state.get("_po_load_batch") and not st.session_state.po_main_df.empty:
        _source_notes = []
        for m in st.session_state.get("_po_load_msgs", []):
            if m.startswith("📋 Từ báo giá "):
                _source_notes.append(m)
            else:
                (st.info if m.startswith("🔎") else st.warning)(m)
        _po_import_advice = st.container()
        # Từ Lịch sử báo giá: giá Kho mới nhất khác giá mua lúc báo giá -> CHỌN giá mua (cùng khung ⚖️ như ở Báo giá). Giá bán / AP giữ như báo giá.
        _bc = st.session_state.get("_po_load_buy_choices") or []
        if _bc:
            _today = datetime.now().date()
            with st.container(key="card_po_buyopt"):
                st.markdown(f"⚖️ **Xác nhận giá mua cho {len(_bc)} mặt hàng**: giá Kho mới nhất khác giá mua trong báo giá "
                            "(NCC có thể đã tăng/giảm giá). Tick 1 giá cho mỗi dòng rồi bấm Áp giá. Giá bán và AP giữ như báo giá.")
                _lines = []
                for c in _bc:
                    for lab, o in (("Giá báo giá", c["quote"]), ("Kho mới nhất", c["kho"])):
                        _lines.append((c, o, {"Chọn": lab == "Giá báo giá", "No": safe_str(c["no"]), "Hàng": safe_str(c["item"]),
                                              "Nguồn giá": lab, **buy_option_cells(o, _today), "Leadtime": safe_str(o.get("leadtime"))}))
                _df_bc = pd.DataFrame([x[2] for x in _lines])
                _ed_bc = st.data_editor(_df_bc, hide_index=True, width="stretch", disabled=[c for c in _df_bc.columns if c != "Chọn"],
                                        key=f"po_buyopt_ed_{st.session_state.get('po_editor_ver', 0)}")
                _bo = st.container(horizontal=True, vertical_alignment="center", gap="small")
                if _bo.button("✅ Áp giá đã chọn", key="btn_po_buyopt_yes", type="primary"):
                    _picks = {}
                    for (c, o, _), use in zip(_lines, _ed_bc["Chọn"].tolist()):
                        if is_true(use): _picks.setdefault(safe_str(c["no"]), []).append(o)
                    _miss = sorted({safe_str(c["no"]) for c in _bc} - set(_picks), key=lambda x: to_float(x))
                    _multi = sorted((k for k, v in _picks.items() if len(v) > 1), key=lambda x: to_float(x))
                    if _multi: st.error(f"Dòng {', '.join(_multi)}: chỉ tick 1 giá cho mỗi dòng.")
                    elif _miss: st.error(f"Dòng {', '.join(_miss)}: chưa chọn giá.")
                    else:
                        _df = st.session_state.po_main_df
                        _q = {safe_str(c["no"]): c["quote"] for c in _bc}
                        for no, (o,) in _picks.items(): po_apply_buy_choice(_df, no, o, keep=o is _q.get(no))
                        st.session_state.po_main_df = recalculate_po_logic_final(_df)
                        st.session_state.pop("_po_load_buy_choices", None)
                        bump_po_editor(); st.toast(f"Đã áp giá mua cho {len(_picks)} dòng", icon="⚖️"); st.rerun()
                if _bo.button("Giữ giá báo giá cho tất cả", key="btn_po_buyopt_keep"):
                    _df = st.session_state.po_main_df
                    for c in _bc: po_apply_buy_choice(_df, c["no"], c["quote"], keep=True)
                    st.session_state.po_main_df = recalculate_po_logic_final(_df)
                    st.session_state.pop("_po_load_buy_choices", None)
                    bump_po_editor(); st.rerun()
        # Giá đã mua / đã báo / đã bán của từng dòng PO vừa tải. Nhận dòng theo mã + tên + specs (không theo No: No đổi khi xóa / sắp xếp dòng).
        _refs = st.session_state.get("_po_load_price_refs") or []
        if _refs and can("see_cost") and can("see_price"):
            _by_key = {}
            for r in st.session_state.po_main_df.to_dict("records"):
                _by_key.setdefault(order_line_key(r.get("Item code"), r.get("Item name"), r.get("SPECS")), []).append(r)
            _lines, _seen = [], set()
            for ref in _refs:
                if ref["key"] not in _by_key or ref["key"] in _seen: continue
                _seen.add(ref["key"])
                _rows, _q, _s = _by_key[ref["key"]], ref["quoted"], ref["sold"]
                _need = any(local_parse_money(r.get("Buying price(VND)")) <= 0 and local_parse_money(r.get("Buying price(RMB)")) <= 0 for r in _rows)
                for n, b in enumerate(ref["buys"] or [None]):
                    _lines.append((_rows, b, {
                        "Chọn": bool(b and _need and len(ref["buys"]) == 1),
                        "No": ", ".join(safe_str(r.get("No")) for r in _rows),
                        "Hàng": " · ".join(filter(None, (safe_str(_rows[0].get("Item code")), safe_str(_rows[0].get("Item name"))))),
                        "Đã mua (VND)": (fmt_num(b["buy_vnd"]) + (f" ({fmt_num(b['buy_rmb'])} RMB)" if b["buy_rmb"] > 0 else "")) if b else "",
                        "NCC": b["supplier"] if b else "", "Nguồn mua": PH.source_label(b) if b else "",
                        "Đã báo (VND)": " · ".join(filter(None, (fmt_num(_q["sell"]), _q["customer"], PH.source_label(_q)))) if _q and not n else "",
                        "Đã bán (VND)": " · ".join(filter(None, (fmt_num(_s["sell"]), _s["customer"], PH.source_label(_s)))) if _s and not n else ""}))
            if _lines:
                with st.container(key="card_po_priceref"):
                    st.caption(f"💡 **Giá đã mua · đã báo · đã bán của {len(_seen)} mặt hàng.** Tick giá mua đúng rồi bấm Áp giá mua. Giá bán và AP giữ nguyên.")
                    _df_ref = pd.DataFrame([x[2] for x in _lines])
                    _ed_ref = st.data_editor(_df_ref, hide_index=True, width="stretch", disabled=[c for c in _df_ref.columns if c != "Chọn"],
                                             key=f"po_priceref_ed_{st.session_state.get('po_editor_ver', 0)}")
                    if any(x[1] for x in _lines) and st.button("✅ Áp giá mua đã tick", key="btn_po_priceref_apply", type="primary"):
                        _picks = {}
                        for (_rows, b, x), use in zip(_lines, _ed_ref["Chọn"].tolist()):
                            if is_true(use) and b: _picks.setdefault(x["No"], []).append((_rows, b))
                        _multi = [k for k, v in _picks.items() if len(v) > 1]
                        if _multi: st.error(f"Dòng {'; '.join(_multi)}: chỉ tick 1 giá cho mỗi mặt hàng.")
                        elif not _picks: st.error("Chưa tick giá mua nào.")
                        else:
                            _df = st.session_state.po_main_df
                            for ((_rows, b),) in _picks.values():
                                _opt = {"buying_price_rmb": b["buy_rmb"], "exchange_rate": b["rate"], "buying_price_vnd": b["buy_vnd"],
                                        "supplier_name": b["supplier"], "po_date": b["date"].isoformat() if b.get("date") else ""}
                                for r in _rows: po_apply_buy_choice(_df, r.get("No"), _opt, source=f"{b['src']} {b['ref']}".strip())
                            st.session_state.po_main_df = recalculate_po_logic_final(_df)
                            bump_po_editor(); st.toast(f"Đã áp giá mua cho {len(_picks)} mặt hàng", icon="💡"); st.rerun()
        cols_show = ["✅", "No", "Cảnh báo", "Item code", "Item name", "SPECS", CAT_COL, LOGO_COL, DECL_COL,
                     "Q'ty", "Exchange rate", "Buying price(RMB)", "Total buying price(rmb)",
                     "Buying price(VND)", "Total buying price(VND)",
                     "AP price(VND)", "AP total price(VND)", "Unit price(VND)", "Báo giá nguồn", "Giá báo giá(VND)", "Total báo giá(VND)", "Chênh PO-BG(VND)", PO_CHECK_COL, "Total price(VND)", "GAP",
                     "End user(%)", "Buyer(%)", "Import tax(%)", "VAT", "Management fee(%)", "Transportation", "Payback(%)",
                     "Profit(VND)", "Profit(%)", "Supplier", "Leadtime"]
        cols_show[cols_show.index("SPECS") + 1:cols_show.index("SPECS") + 1] = [CUSTOMS_EN_COL, VAT_NAME_COL]
        cols_show.insert(cols_show.index("Item code") + 1, PO_REPLACEMENT_COL)
        for c in cols_show:
            if c not in st.session_state.po_main_df.columns: st.session_state.po_main_df[c] = ""
        customs_fill(st.session_state.po_main_df)

        st.session_state.po_main_df = recalculate_po_logic_final(st.session_state.po_main_df)
        if "_po_clean_sig" not in st.session_state and st.session_state.get("_po_edit_identity"):   # PO đã lưu vừa mở: mốc "chưa sửa"
            st.session_state["_po_clean_sig"] = po_editor_sig(st.session_state.po_main_df)
            po_state["_po_load_saved_exit_snapshot"] = po_exit_snapshot()
        df_show = st.session_state.po_main_df[cols_show].copy()

        cols_fmt_vnd = ["Giá báo giá(VND)", "Total báo giá(VND)", "Chênh PO-BG(VND)", "Buying price(VND)", "Total buying price(VND)",
                        "AP price(VND)", "AP total price(VND)", "Unit price(VND)",
                        "Total price(VND)", "GAP", "End user(%)", "Buyer(%)",
                        "Import tax(%)", "VAT", "Management fee(%)", "Transportation", "Payback(%)", "Profit(VND)"]
        cols_fmt_rmb = ["Exchange rate", "Buying price(RMB)", "Total buying price(rmb)"]
        df_show["Q'ty"] = df_show["Q'ty"].apply(fmt_num)
        for c in cols_fmt_vnd:
            df_show[c] = df_show[c].apply(lambda v: "" if c in ("Giá báo giá(VND)", "Total báo giá(VND)", "Chênh PO-BG(VND)") and (v is None or pd.isna(v) or v == "") else local_fmt_vnd(v))
        for c in cols_fmt_rmb: df_show[c] = df_show[c].apply(local_fmt_rmb)

        total_row = {"No": "TOTAL", "Item code": "", "Item name": ""}
        sum_cols = ["Q'ty", "Buying price(RMB)", "Total buying price(rmb)", "Buying price(VND)",
                    "Total buying price(VND)", "AP price(VND)", "AP total price(VND)", "Unit price(VND)",
                    "Total price(VND)", "Total báo giá(VND)", "GAP", "End user(%)", "Buyer(%)", "Import tax(%)", "VAT",
                    "Transportation", "Payback(%)", "Profit(VND)"]
        numeric_sums = {c: st.session_state.po_main_df[c].apply(local_parse_money).sum() for c in sum_cols}
        for c in sum_cols:
            if c in cols_fmt_rmb: total_row[c] = local_fmt_rmb(numeric_sums[c])
            elif c == "Q'ty": total_row[c] = fmt_num(numeric_sums[c])
            else: total_row[c] = local_fmt_vnd(numeric_sums[c])
        t_prof, t_rev = numeric_sums["Profit(VND)"], numeric_sums["Total price(VND)"]
        total_po_val = t_rev
        total_row["Profit(%)"] = f"{(t_prof/t_rev)*100:.1f}%" if t_rev > 0 else "0%"
        po_tax = estimate_after_tax(st.session_state.po_main_df.to_dict("records"))
        bad_ap = ap_over_rows(st.session_state.po_main_df)
        if bad_ap: st.error(f"🔴 Dòng {', '.join(bad_ap)}: AP price > Unit price (GAP âm) → lãi đang bị tính cao hơn thực tế. Kiểm tra lại AP.")
        df_show["No"] = df_show["No"].astype(str)
        df_show = pd.concat([df_show, pd.DataFrame([total_row])], ignore_index=True)

        col_cfg = {
            "✅": st.column_config.CheckboxColumn("✅", width="small"),
            "No": st.column_config.TextColumn("No", width="small", disabled=True),
            "Cảnh báo": st.column_config.TextColumn("Cảnh báo", width="medium", disabled=True),
            "Báo giá nguồn": st.column_config.TextColumn("Báo giá nguồn", disabled=True),
            "Giá báo giá(VND)": st.column_config.TextColumn("Giá báo giá(VND)", disabled=True),
            "Total báo giá(VND)": st.column_config.TextColumn("Total báo giá(VND)", disabled=True, help="Total selling price của dòng báo giá nguồn (SL báo giá × giá) – so với Total price(VND) của PO"),
            "Chênh PO-BG(VND)": st.column_config.TextColumn("Chênh PO-BG(VND)", disabled=True),
            PO_CHECK_COL: st.column_config.TextColumn(PO_CHECK_COL, width="medium", disabled=True,
                                                      help="Tự đối chiếu với lịch sử báo giá sau khi tính theo công thức Báo giá: ✅ khớp, hoặc số lệch Unit / AP / Total / SL"),
            "Supplier": pick_col("Supplier", supplier_options(st.session_state.po_main_df["Supplier"]), width="medium", help="Tên Excel khác hoa thường / NCC mới: nút 📋 Dán cả cột"),
            "Leadtime": st.column_config.TextColumn("Leadtime", width="small"),
            VAT_NAME_COL: st.column_config.TextColumn(VAT_NAME_COL, width="medium", help="Tên tiếng Việt xuất hoá đơn VAT – nhập 1 lần theo mã hàng, Hóa đơn / PO NCC / Kho dùng chung"),
            CUSTOMS_EN_COL: st.column_config.TextColumn(CUSTOMS_EN_COL, width="medium", help="Tên tiếng Anh chuẩn để khai hải quan – nhập 1 lần theo mã hàng, Báo giá / PO NCC / Kiện hàng / Invoice(HQ) dùng chung"),
            "Profit(%)": st.column_config.TextColumn("Profit(%)", disabled=True),
            "End user(%)": st.column_config.TextColumn("End User (Tiền)", width="small"),
            "Buyer(%)": st.column_config.TextColumn("Buyer (Tiền)", width="small"),
            "Management fee(%)": st.column_config.TextColumn("Quản lý (Tiền)", width="small"),
            "Transportation": st.column_config.TextColumn("Vận chuyển", width="small"),
            "Import tax(%)": st.column_config.TextColumn("Thuế NK", width="small"),
            "Q'ty": st.column_config.TextColumn("Q'ty", width="small"),
            CAT_COL: pick_col(CAT_COL, PRODUCT_CATS, width="small", help="Loại hàng – để xem doanh số theo loại ở Dashboard"),
            LOGO_COL: pick_col(LOGO_COL, LOGO_OPTS, width="small", help="Hàng có logo không – bắt buộc trước khi XÁC NHẬN PO / Đặt NCC"),
            DECL_COL: pick_col(DECL_COL, CUSTOMS_PROVIDERS, width="small", help="Khai báo hải quan bằng phương án nào – thành 'Đơn vị khai báo' mặc định ở Kiện hàng / Invoice(HQ)"),
        }
        for c in cols_fmt_vnd + cols_fmt_rmb:
            if c not in col_cfg:
                if c in ["Total buying price(VND)", "AP total price(VND)", "Total price(VND)", "GAP", "Profit(VND)", "Total buying price(rmb)"]:
                    col_cfg[c] = st.column_config.TextColumn(c, width="small", disabled=True)
                else: col_cfg[c] = st.column_config.TextColumn(c, width="small")

        # 17/11 anh Alex: tư vấn kênh nhập khẩu SH / OZ / DHL (erp_import_channel) – Đồng ý → điền cột Khai báo cả PO
        try:
            import erp_import_channel as IMPC, erp_hs_suggest as HS
            _hmemo = st.session_state.setdefault("_imp_hs_memo", {})
            def _hist_hs(text):
                vk = (text, table_versions(("crm_customs_lines", "crm_import_data")))
                if vk not in _hmemo:
                    c = [x for x in HS.candidates(text, None, fetch_all_rows("crm_customs_lines"), fetch_all_rows("crm_import_data")) if x["score"] >= 0.5]
                    _hmemo[vk] = (c[0]["hs_code"], c[0]["tax_pct"]) if c else ("", None)
                return _hmemo[vk]
            def _setting(k):
                r = next((x for x in fetch_all_rows("crm_settings") if x.get("key") == k), None)
                try: return json.loads((r or {}).get("value") or "{}")
                except (TypeError, ValueError): return {}
            def _save_setting(k, val, what):
                old = _setting(k)
                supabase.table("crm_settings").upsert({"key": k, "value": json.dumps(val, ensure_ascii=False),
                                                       "updated_by": safe_str(CURRENT_USER.get("username"))}).execute()
                _bump("crm_settings"); _RUN_CACHE.pop("crm_settings", None)
                audit("lưu " + what, "crm_settings", k, before=old, after=val)
            def _apply_ch(ch):
                st.session_state.po_main_df[DECL_COL] = ch; st.session_state["po_all_decl"] = ch; bump_po_editor()
            with _po_import_advice:
                IMPC.render(st, st.session_state.po_main_df, key_of=customs_key, names=customs_names, hist_hs=_hist_hs, settings=_setting,
                            save_setting=_save_setting, apply=_apply_ch, can_cfg=can("see_cost"), cols={"decl": DECL_COL},
                            source_notes=_source_notes,
                            save_hs=lambda k, c, n, hs, tx: HS.save(lambda rec: (supabase.table(CUSTOMS_TABLE).upsert(rec, on_conflict="item_key").execute(),
                                                                                 _bump(CUSTOMS_TABLE)), k, c, n, hs, tx or 0, "Tư vấn kênh NK", CURRENT_USER.get("username", "")))
        except Exception as _ich_err:
            with _po_import_advice:
                st.caption("⚠️ Chưa tính được gợi ý kênh nhập khẩu: " + str(_ich_err)[:160])
                if _source_notes:
                    with st.popover("ⓘ Nguồn báo giá"):
                        for m in _source_notes:
                            st.write(m)

        def po_column_summary(column):
            values = st.session_state.po_main_df[column].map(safe_str).unique()
            return (values[0] or "cần chọn") if len(values) == 1 else "theo từng dòng"

        # 20/11 UI (Gate 1 duyệt): khối "Khai báo PO" thu gọn, tiêu đề tóm tắt; chỉ tự mở khi còn dòng thiếu Logo / Khai báo
        _miss_ld = po_missing_logo_decl(st.session_state.po_main_df)
        _ap_summary = "Khai báo PO · " + " · ".join(f"{column}: {po_column_summary(column)}" for column in (LOGO_COL, DECL_COL))
        if _miss_ld: _ap_summary += f" · ⚠️ {len(_miss_ld)} dòng còn thiếu"
        with st.expander(_ap_summary, expanded=bool(_miss_ld)):
            _ap = st.container(horizontal=True, vertical_alignment="bottom")
        show_replacement = st.toggle(PO_REPLACEMENT_COL, key="po_show_replacement",
                                      help="Bật để nhập mã đặt NCC. Tắt để ẩn cột; mã đã nhập vẫn được dùng khi xuất PO NCC.")
        col_cfg[PO_REPLACEMENT_COL] = (st.column_config.TextColumn(PO_REPLACEMENT_COL, width="medium",
                                        help="Nhập part number thay thế cho dòng hàng này.") if show_replacement else None)
        for _c, _opts, _k in ((LOGO_COL, LOGO_OPTS, "po_all_logo"), (DECL_COL, CUSTOMS_PROVIDERS, "po_all_decl")):
            def _set_all(_c=_c, _k=_k):
                if st.session_state.get(_k): st.session_state.po_main_df[_c] = st.session_state[_k]; bump_po_editor()
            _ap.selectbox(f"{_c} – áp cho cả PO", _opts, index=None, placeholder="Chọn…", key=_k, on_change=_set_all, width=220)
        _slot_po = sel_slot("po")
        _ec = po_stage_colors().get(po_key((st.session_state.get("_po_edit_identity") or ("", ""))[1]))   # 17/11: PO đã lưu → khung bảng mang màu công đoạn
        if _ec: st.markdown(f"<style>.st-key-po_edit_tint [data-testid=stDataFrame]{{border-left:6px solid {_ec}!important;box-shadow:inset 0 0 0 1px {_ec}, 0 0 0 1px {_ec}99!important;border-radius:10px}}</style>", unsafe_allow_html=True)
        # An Enter event belongs to the previous grid. Streamlit hashes data and
        # layout into the widget ID, so read that event before building a new grid.
        from crm_quote_draft import apply_grid_edits
        _po_grid_key = f"po_editor_fix_string_fmt_{st.session_state.get('po_editor_ver', 0)}"
        _po_grid_context = (
            _po_grid_key, cust_name, st.session_state.get("po_no_input"),
            tuple(tuple(safe_str(v) for v in row)
                  for row in df_show[["No", "Item code", "Item name", "SPECS"]].itertuples(index=False, name=None)),
        )
        _po_grid_writable = {
            c for c in df_show if c not in col_cfg or
            (col_cfg[c] is not None and not col_cfg[c].get("disabled"))
        }
        def _capture_po_grid():
            delta = st.session_state.get(_po_grid_key)
            if isinstance(delta, dict) and delta.get("edited_rows"):
                st.session_state["_po_pending_grid_edit"] = (_po_grid_context, delta, _po_grid_writable)

        with st.container(key="po_edit_tint"):
          edited_po = st.data_editor(df_show, column_config=col_cfg, width="stretch", height=min(600, 35 * (len(df_show) + 1) + 40), hide_index=True,
                                     _crm_edit_costs=True, _crm_cost_pct=lambda: po_cost_pct_bar((g_end, g_buy, g_tax, g_vat, g_mgmt, g_pay)),
                                     key=_po_grid_key, on_change=_capture_po_grid)
        _po_pending_edit = st.session_state.pop("_po_pending_grid_edit", None)
        _po_grid_replayed = False
        if _po_pending_edit and _po_pending_edit[0] != _po_grid_context:
            # Reject an edit submitted against a different PO or row order,
            # even if Streamlit happens to reuse the native widget ID.
            edited_po = df_show
        elif _po_pending_edit:
            _po_grid_delta, _po_previous_writable = _po_pending_edit[1:]
            # On an unchanged widget the native result already includes the edit.
            if not (st.session_state.get(_po_grid_key) or {}).get("edited_rows"):
                edited_po = apply_grid_edits(edited_po, _po_grid_delta, _po_grid_writable & _po_previous_writable, False)
                _po_grid_replayed = True

        # Sync Logic – 17/11: cột chọn dán cả cột từ Excel → tự khớp tên (1 hàm chung paste_pick)
        _pick = {"Supplier": supplier_options(), CAT_COL: PRODUCT_CATS, LOGO_COL: LOGO_OPTS, DECL_COL: CUSTOMS_PROVIDERS}
        _strict = (CAT_COL, LOGO_COL, DECL_COL)
        _raw_po = edited_po
        edited_po, _unk = paste_pick(edited_po, _pick)
        _po_fixed = any((edited_po[c].map(safe_str) != _raw_po[c].map(safe_str)).any() for c in _pick if c in edited_po)   # đã đổi chữ dán → tên chuẩn
        paste_pick_note(_unk, {"Supplier": "NCC"}, strict=_strict, opts=_pick)
        df_new = edited_po[edited_po["No"] != "TOTAL"].reset_index(drop=True)
        if len(df_new) == len(st.session_state.po_main_df):      # công thức trong ô kiểu Excel (=BUY*1.2, kéo xuống) – tính theo từng dòng
            df_new = df_new.astype(object); n_bad_f = 0
            for i in range(len(df_new)):
                o = st.session_state.po_main_df.iloc[i]
                fv = {"BUY": local_parse_money(o.get("Buying price(VND)", 0)), "RMB": local_parse_money(o.get("Buying price(RMB)", 0)),
                      "RATE": local_parse_money(o.get("Exchange rate", 0)), "AP": local_parse_money(o.get("AP price(VND)", 0)),
                      "UNIT": local_parse_money(o.get("Unit price(VND)", 0)), "QTY": local_parse_money(o.get("Q'ty", 0))}
                for col, key, nd in [("Q'ty", "QTY", 3), ("Buying price(RMB)", "RMB", 2), ("Buying price(VND)", "BUY", 0), ("AP price(VND)", "AP", 0),
                                     ("Unit price(VND)", "UNIT", 0), ("Transportation", "_", 0)]:
                    if col in df_new.columns and is_cell_formula(df_new.at[i, col]):
                        val = eval_cell_formula(df_new.at[i, col], fv)
                        if val is None: df_new.at[i, col] = o.get(col, 0); n_bad_f += 1
                        else: df_new.at[i, col] = round(val, nd); fv[key] = round(val, nd)
            if n_bad_f: st.toast(f"{n_bad_f} ô có công thức không hiểu – giữ số cũ. Dùng: BUY, RMB, RATE, AP, UNIT, QTY", icon="⚠️")
        if len(df_new) == len(st.session_state.po_main_df):
            has_change = False
            if "✅" in df_new.columns:
                st.session_state.po_main_df["✅"] = [is_true(v) for v in df_new["✅"].tolist()]
            if CAT_COL in df_new.columns:   # loại hàng sửa tay (chữ, không cần tính lại)
                st.session_state.po_main_df[CAT_COL] = [safe_str(v) for v in df_new[CAT_COL].tolist()]
            for _c in (LOGO_COL, DECL_COL, CUSTOMS_EN_COL, VAT_NAME_COL, PO_REPLACEMENT_COL):
                if _c in df_new.columns: st.session_state.po_main_df[_c] = [safe_str(v) for v in df_new[_c].tolist()]
            for i, row_n in df_new.iterrows():
                row_o = st.session_state.po_main_df.iloc[i]
                n_qty, n_buy, n_unit = local_parse_money(row_n["Q'ty"]), local_parse_money(row_n["Buying price(VND)"]), local_parse_money(row_n["Unit price(VND)"])
                n_rmb, n_ap = local_parse_money(row_n["Buying price(RMB)"]), local_parse_money(row_n["AP price(VND)"])
                n_rate=local_parse_money(row_n.get("Exchange rate",row_o.get("Exchange rate",0)))
                if abs(n_rate-local_parse_money(row_o.get("Exchange rate",0)))>0.0001:
                    st.session_state.po_main_df.at[i,"Exchange rate"]=n_rate
                    if n_rmb>0:n_buy=round(n_rmb*n_rate,0)
                    has_change=True
                o_qty, o_buy, o_unit = local_parse_money(row_o["Q'ty"]), local_parse_money(row_o["Buying price(VND)"]), local_parse_money(row_o["Unit price(VND)"])
                o_rmb, o_ap = local_parse_money(row_o["Buying price(RMB)"]), local_parse_money(row_o["AP price(VND)"])
                if (abs(n_qty-o_qty)>0.001) or (abs(n_buy-o_buy)>10) or (abs(n_unit-o_unit)>10) or (abs(n_rmb-o_rmb)>0.1) or (abs(n_ap-o_ap)>10):
                    for col, v in [("Q'ty", n_qty), ("Buying price(VND)", n_buy), ("Unit price(VND)", n_unit), ("Buying price(RMB)", n_rmb), ("AP price(VND)", n_ap)]:
                        st.session_state.po_main_df.at[i, col] = v
                    _fm = json.loads(safe_str(row_o.get("__formulas")) or "{}") or {}
                    if abs(n_ap - o_ap) > 10: _fm.pop("AP price(VND)", None)        # gõ tay AP / Unit -> bỏ công thức cột đó
                    if abs(n_unit - o_unit) > 10: _fm.pop("Unit price(VND)", None)
                    if "__formulas" in st.session_state.po_main_df.columns: st.session_state.po_main_df.at[i, "__formulas"] = json.dumps(_fm, ensure_ascii=False)
                    try:
                        cfg = json.loads(row_o.get("_hidden_cfg", "{}") or "{}") or {'tax': g_tax, 'end': g_end, 'buy': g_buy, 'vat': g_vat, 'mgmt': g_mgmt, 'pay': g_pay}
                        if abs(n_qty-o_qty) > 0.001:
                            ratio = n_qty / o_qty if o_qty > 0 else 1
                            for sc in ["Transportation", "End user(%)", "Buyer(%)", "Management fee(%)"]:
                                st.session_state.po_main_df.at[i, sc] = round(local_parse_money(row_o.get(sc, 0)) * ratio, 0)
                        # 17/11: Thuế NK & VAT theo GIÁ KHAI HQ (từ giá bán) -> đổi SL hoặc giá bán đều phải tính lại
                        t_pct = row_o.get(TAX_PCT_COL)
                        t_pct = to_float(cfg.get('tax', g_tax)) if t_pct is None or safe_str(t_pct) == "" else to_float(t_pct)
                        _tx, _vc = quote_import_cost(n_unit * n_qty, {**row_o, TAX_PCT_COL: t_pct, "VAT %": row_o.get("VAT %", g_vat)})   # 17/11: theo giá khai HQ
                        st.session_state.po_main_df.at[i, "Import tax(%)"] = round(_tx, 0)
                        st.session_state.po_main_df.at[i, "VAT"] = round(_vc, 0)
                    except: pass
                    has_change = True
                for k in ["Transportation", "VAT", "Import tax(%)", "End user(%)", "Buyer(%)", "Payback(%)", "Management fee(%)"]:
                    val_n, val_o = local_parse_money(row_n[k]), local_parse_money(row_o.get(k, 0))
                    if abs(val_n - val_o) > 10:
                        st.session_state.po_main_df.at[i, k] = val_n; has_change = True
                        if "_manual" in st.session_state.po_main_df.columns:
                            _mn = set(json.loads(safe_str(row_o.get("_manual")) or "[]") or []) | {k}
                            st.session_state.po_main_df.at[i, "_manual"] = json.dumps(sorted(_mn))
                for k in ["Item code", "Item name", "SPECS", "Supplier", "Leadtime"]:
                    if safe_str(row_n[k]) != safe_str(row_o.get(k, "")):
                        st.session_state.po_main_df.at[i, k] = safe_str(row_n[k]); has_change = True
            if has_change:
                st.session_state.po_main_df = recalculate_po_logic_final(st.session_state.po_main_df)
                if _po_fixed: bump_po_editor()
                rerun_local(st)
            if _po_fixed or _po_grid_replayed: bump_po_editor(); rerun_local(st)   # bảng hiện ngay tên chuẩn (Có logo, DHL…) thay chữ vừa dán

        _po = st.session_state.po_main_df
        _po_sel = _po["✅"].apply(is_true) if "✅" in _po.columns else pd.Series(False, index=_po.index)
        def _po_del():
            q = _po[~_po_sel].reset_index(drop=True); q["No"] = range(1, len(q) + 1)
            st.session_state.po_main_df = q; bump_po_editor(); rerun_local(st)
        def _po_copy():
            dup = _po[_po_sel].copy(); dup["✅"] = False
            q = pd.concat([_po.assign(**{"✅": False}), dup], ignore_index=True); q["No"] = range(1, len(q) + 1)
            st.session_state.po_main_df = recalculate_po_logic_final(q); bump_po_editor(); rerun_local(st)
        def _po_move(step=0, to=None):   # 28/11 đổi thứ tự item
            st.session_state.po_main_df = move_rows(_po, _po_sel.values, step, to); bump_po_editor(); rerun_local(st)
        with _slot_po, st.container(horizontal=True, vertical_alignment="center", gap="small"):
            clear_ticks = set_ticks("po_editor_ver", before=lambda on: st.session_state.po_main_df.__setitem__("✅", on))
            all_selected = bool(_po_sel.all())
            st.button("☐ Bỏ tất cả" if all_selected else "☑ Tất cả", key="sel_po_all",
                      on_click=clear_ticks, args=(not all_selected,))
            drag_sort_box(lambda: st.session_state.po_main_df, lambda d: (st.session_state.__setitem__("po_main_df", d), bump_po_editor(), rerun_local(st)),
                          "po_drag", cols=("Item code", "Item name", "SPECS"))
            paste_col_box(lambda: st.session_state.po_main_df,
                          lambda d: (st.session_state.__setitem__("po_main_df", d), bump_po_editor()),
                          _pick, "po_paste", tick="✅")
            if _po_sel.any():
                selection_bar(int(_po_sel.sum()), "sel_po", on_delete=_po_del, on_copy=_po_copy,
                              what="dòng", need_pw=False, on_clear=clear_ticks, rows=len(_po), on_move=_po_move)
        total_box("Tổng cộng (VND)", local_fmt_vnd(total_po_val))

        # --- CÁC HÀM LƯU (dùng chung cho nút riêng lẻ & nút XÁC NHẬN PO) ---
        cols_ncc = ["No", "Item code", "Item name", "SPECS", "Q'ty", "Buying price(RMB)", "Total buying price(rmb)", "Exchange rate",
                    "Buying price(VND)", "Total buying price(VND)", "Supplier"]
        cols_kh = ["No", "Item code", "Item name", "SPECS", "Q'ty", "Unit price(VND)", "Total price(VND)", "Leadtime"]
        cols_cost = ["No", "Item code", "Item name", "SPECS", "Q'ty", "Buying price(RMB)", "Total buying price(rmb)", "Exchange rate",
                     "Buying price(VND)", "Total buying price(VND)", "GAP", "End user(%)", "Buyer(%)", "Import tax(%)", "VAT",
                     "Transportation", "Management fee(%)", "Profit(%)"]
        now = datetime.combine(po_date, datetime.now().time())   # ngày PO thật (doanh số / ETA / thư mục Drive theo ngày này)
        curr_year = now.strftime("%Y"); curr_month = now.strftime("%m"); today_s = now.strftime("%d/%m/%Y")

        def _same_po(r, field="po_number"):
            return safe_str(r.get(field)).upper() == st.session_state["po_no_input"].upper() and safe_str(r.get("customer")).lower() == str(cust_name).lower()

        def po_already_saved():
            return any(_same_po(r) for r in fetch_all_rows("db_customer_orders"))

        def _wb_from(df_part, cols, title, total_vals, head=()):
            wb = Workbook(); ws = wb.active; ws.title = title
            for h in head: ws.append(h)
            ws.append(cols)
            d = df_part.copy()
            for c in cols:
                if c not in d.columns: d[c] = ""
            for r in d[cols].to_dict('records'): ws.append(list(r.values()))
            ws.append(total_vals)
            out = io.BytesIO(); wb.save(out); out.seek(0); return out

        def save_customer_po(track=True):
            curr_po = st.session_state["po_no_input"]; df = st.session_state.po_main_df
            _old = [r for r in _read_table("db_customer_orders") if _same_po(r)]   # đọc thẳng DB trong khóa
            old_ids = [r["id"] for r in _old if r.get("id") is not None]
            _ent_col = {"entity": po_entity_to_save(df.to_dict("records"), st.session_state.get("_po_load_entity_sel"), _old)} if table_has_col("db_customer_orders", "entity") else {}
            db_recs = []
            _owner = sales_of(sales_periods(load_sales_assignments()[0]), cust_name, now.date())   # Sales phụ trách lúc đặt PO (ghi lại)
            for r in df.to_dict('records'):
                db_recs.append({"po_number": curr_po, "customer": cust_name, "order_date": today_s,
                                "item_code": r.get("Item code", ""), "item_name": r.get("Item name", ""), "specs": r.get("SPECS", ""),
                                "qty": to_float(r.get("Q'ty", 0)), "unit_price": to_float(r.get("Unit price(VND)", 0)),
                                "total_price": to_float(r.get("Total price(VND)", 0)), "eta": calc_eta(now, r.get("Leadtime", 0)),
                                "category": safe_str(r.get(CAT_COL)), "created_by": CURRENT_USER["username"],
                                "quote_ref": safe_str(r.get("_quote_no")), "sales_owner": _owner,
                                "has_logo": safe_str(r.get(LOGO_COL)), "customs_method": safe_str(r.get(DECL_COL)), **_ent_col})
            db_replace_rows("db_customer_orders", old_ids, with_line_keys(db_recs, "db_customer_orders"))   # ghi mới xong mới xóa bản cũ (không mất PO khi lỗi)
            customs_save(df.to_dict('records'))
            if db_recs:   # Telegram: KHÔNG ghi giá trị tiền (nhóm có thể có người không được xem giá bán)
                _etas = sorted(d for d in (parse_date(x["eta"]) for x in db_recs) if d)
                tg_event(f"po:{cust_name}:{curr_po}", f"{'✏️ Sửa' if old_ids else '🆕 PO mới'} <b>{tg_esc(curr_po)}</b> · {tg_esc(cust_name)} · "
                         f"{len(db_recs)} mặt hàng" + (f" · giao trước {_etas[0]:%d/%m}" if _etas else "")
                         + (f" · Sales {tg_esc(_owner)}" if _owner else ""), "po")
            try:       # PO từ báo giá của dự án -> dự án tự gắn số PO + chuyển giai đoạn 'Có PO'
                for _p in prj_projects_for_quotes(fetch_all_rows("crm_projects"), {x["quote_ref"] for x in db_recs}):
                    prj_link(_p.get("project_code"), "po_refs", curr_po, "5. Có PO", "PO")
            except Exception: pass
            try: record_quote_wins(cust_name, curr_po, df, CURRENT_USER["username"])   # item của báo giá -> TRÚNG (số PO, SL)
            except Exception: pass
            path_list = ["PO_KHACH_HANG", curr_year, str(cust_name), curr_month, safe_fname(curr_po)]
            # Form PO CHUẨN (user 24/10): mọi kiểu PO của khách (Excel / PDF / ảnh) -> 1 form cố định: khách, địa chỉ, số PO + bảng hàng
            crow = next((c for c in cust_db.to_dict("records") if safe_str(c.get("short_name")) == str(cust_name)), {}) if not cust_db.empty else {}
            std = build_po_standard_wb({"short": cust_name, "name": safe_str(crow.get("eng_name")) or safe_str(crow.get("vn_name")),
                                        "address": safe_str(crow.get("address_1"))}, curr_po, now.strftime("%d/%m/%Y"),
                                       [{"name": r.get("Item name"), "code": r.get("Item code"), "specs": r.get("SPECS"), "qty": r.get("Q'ty"),
                                         "price": r.get("Unit price(VND)"), "note": safe_str(r.get("Note"))} for r in df.to_dict("records")])
            lnk, _ = upload_to_drive_structured(io.BytesIO(std), path_list, f"PO_{safe_fname(curr_po)}_{safe_fname(cust_name)}.xlsx")
            st.session_state["_po_std_file"] = (f"PO_{safe_fname(curr_po)}_{safe_fname(cust_name)}.xlsx", std)
            for up_file in (uploaded_files or []):   # Lưu PDF/ảnh/Excel gốc của PO
                try: upload_to_drive_structured(io.BytesIO(up_file.getvalue()), path_list, up_file.name)
                except Exception: pass
            if uploaded_files:                        # file PO gốc của khách = chứng từ -> kho Hóa đơn & Chứng từ (gắn PO / khách / pháp nhân)
                try:
                    _ok, _err = doc_link_po([curr_po], uploaded_files, "PO khách hàng", cust_name, curr_po, now.date(),
                                            sum(to_float(r.get("Total price(VND)")) for r in df.to_dict("records")))
                    if _err: st.session_state["_po_doc_err"] = f"File PO gốc {_err}"
                except Exception as _e: st.session_state["_po_doc_err"] = f"File PO gốc chưa vào kho chứng từ: {str(_e)[:200]}"
            if track:   # 'Chỉ lưu doanh số' (PO không qua báo giá / PO cũ): bỏ tracking + đếm ngược
                upsert_tracking(curr_po, cust_name, "KH", "Waiting", max_eta(df["Leadtime"].tolist(), now))
                try: follow_from_crm_po(curr_po, cust_name, df, now.date())   # PO theo quy trình cũng vào bảng đếm ngược giao hàng
                except Exception as _e: st.session_state["_follow_err"] = str(_e)[:300]   # chưa chạy SQL -> không chặn lưu PO
            return lnk, bool(old_ids)

        def check_customer_payment():
            curr_po = st.session_state["po_no_input"]
            df = st.session_state.po_main_df
            total = df["Total price(VND)"].apply(to_float).sum() if "Total price(VND)" in df else 0
            errors = customer_po_pay_guard(cust_name, curr_po, total, fetch_all_rows("crm_payments"),
                                           receipts=receipt_rows())
            if errors:
                raise ValueError("⛔ Chưa lưu gì: " + "; ".join(errors) + ".")

        def prepare_supplier_pos():
            curr_po = st.session_state["po_no_input"]
            df = st.session_state.po_main_df.copy()
            df["Supplier"] = df["Supplier"].apply(lambda value: safe_str(value).strip().upper())
            groups = {name: group for name, group in df.groupby("Supplier", sort=True)}
            all_supp = _read_table("db_supplier_orders")
            files = _read_table("crm_po_files")

            def owned(row):
                return (safe_str(row.get("customer_po")).strip().upper() == curr_po.strip().upper()
                        and safe_str(row.get("customer")).strip().casefold() == str(cust_name).strip().casefold())

            olds = [row for row in all_supp if owned(row)]
            owned_files = [row for row in files if owned(row)]
            existing = {}
            for row in olds + owned_files:
                supplier = safe_str(row.get("supplier")).strip().upper()
                ref = safe_str(row.get("po_number") or row.get("supplier_po"))
                if not supplier or not ref or existing.get(supplier, ref) != ref:
                    raise ValueError("PO NCC đã lưu có dữ liệu không nhất quán. Cần đối soát trước khi xuất lại.")
                existing[supplier] = ref

            if any(row.get("id") is None for row in olds):
                raise ValueError("Dòng PO NCC đã lưu thiếu ID. Cần đối soát trước khi xuất lại.")
            if olds:
                period_guard("db_supplier_orders", "delete", ids=[row["id"] for row in olds])
            errors, warnings = supplier_po_pay_guard(olds, df.to_dict("records"), supplier_pay_rows() or [])
            if errors:
                raise ValueError("Chưa lưu PO NCC: " + "; ".join(errors) + ".")

            sups = {}
            for row in _read_table("crm_suppliers"):
                supplier = safe_str(row.get("short_name")).strip().upper()
                if supplier in groups and supplier in sups:
                    raise ValueError(f"NCC {supplier} có nhiều bản ghi trong Master Data. Cần đối soát trước khi xuất.")
                sups[supplier] = row
            # NCC đã có số giữ nguyên số (đã gửi NCC); NCC thêm sau được số tiếp theo, không đánh lại số cũ
            existing = {name: ref for name, ref in existing.items() if name in groups}
            added = [name for name in groups if name not in existing]
            refs = dict(existing)
            if added:
                used_idx = [int(m["index"]) for m in (SUPPLIER_PO_REF.fullmatch(r) for r in existing.values()) if m]
                first = max(used_idx + [len(existing)]) + 1
                cust_code = next((safe_str(c.get("cust_code")) for c in _read_table("crm_customers")
                                  if safe_str(c.get("short_name")).strip().casefold() == str(cust_name).strip().casefold()), "")
                fresh = supplier_po_refs(curr_po, {name: safe_str(sups.get(name, {}).get("supp_code")).strip() for name in added},
                                         vn_now().date(), start=first, total=first - 1 + len(added), customer_code=cust_code)
                refs.update(fresh)
            tracking = _read_table("crm_tracking")
            occupied = set()
            for row in all_supp + files:
                ref = safe_str(row.get("po_number") or row.get("supplier_po"))
                if not owned(row):
                    occupied.add(po_key(ref))
            tracking_by_ref = {}
            for row in tracking:
                tracking_by_ref.setdefault(po_key(row.get("po_no")), []).append(row)
            if len({po_key(ref) for ref in refs.values()}) != len(refs):
                raise ValueError("Các NCC đang dùng trùng số PO. Cần đối soát trước khi xuất.")
            plan = []
            for supplier, group in groups.items():
                ref = refs[supplier]
                matches = tracking_by_ref.get(po_key(ref), ())
                if po_key(ref) in occupied or len(matches) > 1 or any(
                    supplier not in existing or row.get("order_type") != "NCC"
                    or safe_str(row.get("partner")).strip().upper() != supplier for row in matches
                ):
                    used_by = next((safe_str(r.get("customer_po")) for r in all_supp + files if not owned(r)
                                    and po_key(r.get("po_number") or r.get("supplier_po")) == po_key(ref)), "")
                    raise ValueError(f"Số PO của NCC {supplier} trùng dữ liệu đã lưu: {ref}" + (f" đang thuộc PO {used_by}" if used_by else "")
                                     + ". Cần đối soát trước khi xuất, hoặc dùng số PO khách khác.")
                intro = supplier_po_intro(safe_str(value).strip().casefold() for value in group.get(CAT_COL, ()))
                previous_dates = {safe_str(row.get("order_date")) for row in olds
                                  if safe_str(row.get("supplier")).strip().upper() == supplier
                                  and safe_str(row.get("order_date"))}
                if len(previous_dates) > 1:
                    raise ValueError(f"PO NCC {supplier} có nhiều ngày đặt hàng đã lưu. Cần đối soát trước khi xuất.")
                order_date = next(iter(previous_dates), today_s)
                txt_ref = ref if parse_supplier_po_ref(ref) else f"{ref}-{order_date}"
                plan.append((supplier, group, sups.get(supplier, {}), ref, order_date, intro, txt_ref))

            return plan, olds, warnings

        def create_supplier_pos(plan, olds, pay_warnings):
            curr_po = st.session_state["po_no_input"]
            previous_refs = sorted({safe_str(r.get("po_number")) for r in olds} - {""})
            with cost_recalc_watch("sửa PO NCC " + (", ".join(previous_refs) or curr_po),
                                   sup_pos=previous_refs, cus_pos=[curr_po]):
                out = _create_supplier_pos(plan, olds, pay_warnings)
                save_cost()
                return out

        def _create_supplier_pos(plan, olds, _pwarn):
            curr_po = st.session_state["po_no_input"]
            old_ids = [r["id"] for r in olds if r.get("id") is not None]
            new_ids = []
            tmpl = template_bytes("QUOTE-APL")
            prepared = []
            for supp_name, group, srow, ncc_po, order_date, intro, txt_ref in plan:
                recs = [{"po_number": ncc_po, "customer_po": curr_po, "customer": cust_name, "supplier": supp_name, "order_date": order_date,
                         "item_code": r.get("Item code", ""), "item_name": r.get("Item name", ""), "specs": r.get("SPECS", ""),
                         "qty": to_float(r.get("Q'ty")), "buying_price_rmb": to_float(r.get("Buying price(RMB)")),
                         "total_rmb": to_float(r.get("Total buying price(rmb)")), "exchange_rate": to_float(r.get("Exchange rate")),
                         "buying_price_vnd": to_float(r.get("Buying price(VND)")), "total_vnd": to_float(r.get("Total buying price(VND)")),
                         "leadtime": safe_str(r.get("Leadtime")), "eta": calc_eta(now, r.get("Leadtime", 0)),
                         "has_logo": safe_str(r.get(LOGO_COL)), "customs_method": safe_str(r.get(DECL_COL))} for r in group.to_dict('records')]
                rmb = group["Buying price(RMB)"].apply(to_float).sum() > 0
                export_rows = [supplier_po_export_row(r) for r in group.to_dict("records")]
                data = None
                if tmpl:
                    try:
                        lts = [safe_str(x) for x in group["Leadtime"].tolist() if safe_str(x)] if "Leadtime" in group.columns else []
                        data = fill_supplier_po(tmpl, "APL", ncc_po,
                            {"short": supp_name, "name": safe_str(srow.get("eng_name")) or safe_str(srow.get("vn_name")) or supp_name,
                             "address": safe_str(srow.get("address_1")), "contact": safe_str(srow.get("contact_person")), "phone": safe_str(srow.get("phone"))},
                            [{"name": r.get("Item name"), "code": r.get("Item code"), "specs": r.get("SPECS"), "qty": to_float(r.get("Q'ty")), "unit": "EA",
                              "price": to_float(r.get("Buying price(RMB)" if rmb else "Buying price(VND)"))} for r in export_rows],
                            "CNY" if rmb else "VND", leadtime=max(lts, key=leadtime_days) if lts else "")
                    except Exception as e: st.session_state["_ncc_form_err"] = str(e)[:200]
                if data is None:                                                          # chưa có form QUOTE-APL -> file bảng đơn giản
                    data = _wb_from(pd.DataFrame(export_rows), cols_ncc, "PO NCC", ["TOTAL", "", "", "", group["Q'ty"].apply(to_float).sum(), "",
                                    group["Total buying price(rmb)"].apply(to_float).sum(), "", "", group["Total buying price(VND)"].apply(to_float).sum(), ""],
                                    head=[["PO No.", ncc_po, "", "Date", today_s], [PO_NCC_NOTE], []]).getvalue()
                fname = f"{safe_fname(ncc_po)}.xlsx"
                prepared.append((recs, max_eta(group["Leadtime"].tolist(), now), {
                    "supplier": supp_name, "po": ncc_po, "fname": fname, "data": data,
                    "text": supplier_po_text(export_rows, rmb, txt_ref, intro=intro),
                    "customer_po": curr_po, "customer": cust_name,
                }))

            try:
                for recs, _, _ in prepared:
                    new_ids += _inserted_ids(db_insert("db_supplier_orders", with_line_keys(recs, "db_supplier_orders")))
            except Exception:
                if new_ids:
                    supabase.table("db_supplier_orders").delete().in_("id", new_ids).execute()
                raise
            if old_ids: supabase.table("db_supplier_orders").delete().in_("id", old_ids).execute()
            # Keep the assigned references in the order table if Tracking or Drive needs a retry.
            for _, eta, out in prepared:
                upsert_tracking(out["po"], out["supplier"], "NCC", ORDER_WAIT, eta)

            created, outs = [], []
            for _, _, out in prepared:
                ncc_po, supp_name = out["po"], out["supplier"]
                try:
                    out["link"] = store_supplier_po_file(ncc_po, supp_name, curr_po, cust_name, out["fname"], out["data"])
                except Exception as e:
                    out["link"] = ""
                    st.session_state["_ncc_drive_err"] = str(e)[:200]
                out["folder"] = ""
                try:
                    folder, txt_id = upload_to_drive_structured(
                        io.BytesIO(out["text"].encode("utf-8")), supplier_po_path(supp_name, curr_po),
                        f"{safe_fname(ncc_po)}.txt", public=False,
                    )
                    if not txt_id:
                        raise RuntimeError("Không nhận được file ID")
                    out["folder"] = folder
                except Exception as e:
                    st.warning(f"TXT chưa lưu Drive, hãy tải về và thử lại: {str(e)[:150]}")
                created.append(f"{supp_name}: {ncc_po}")
                outs.append(out)
            close_ncc_placeholders(curr_po, {o["po"] for o in outs})
            if _pwarn:
                st.session_state["_ncc_pay_warn"] = _pwarn
                notify("Sửa PO NCC đã có lịch trả: " + "; ".join(_pwarn)[:400], level="warn", key=f"suppay_edit_{curr_po}")
            st.session_state["_ncc_out"] = outs          # link Drive + nút tải file cho từng NCC (hiện dưới các nút Lưu)
            return created

        def save_cost():
            curr_po = st.session_state["po_no_input"]; df = st.session_state.po_main_df
            old_ids = [r["id"] for r in _read_table("crm_shared_history") if _same_po(r, "quote_no") and r.get("id") is not None]
            ts = int(time.time())
            recs_hist = [{"history_id": f"PO_{curr_po}_{ts}_{i}", "date": now.strftime("%Y-%m-%d"), "quote_no": curr_po, "customer": cust_name,
                          "item_code": r.get("Item code", ""), "qty": to_float(r.get("Q'ty", 0)), "unit_price": to_float(r.get("Unit price(VND)", 0)),
                          "total_price_vnd": to_float(r.get("Total price(VND)", 0)), "profit_vnd": to_float(r.get("Profit(VND)", 0)), "config_data": (json.dumps({"full_data":json.loads(df.to_json(orient="records"))},ensure_ascii=False) if i==0 else "{}")}
                         for i, r in enumerate(df.to_dict('records'))]
            db_replace_rows("crm_shared_history", old_ids, recs_hist)
            tc = {c: df[c].apply(to_float).sum() for c in ["Q'ty", "Buying price(VND)", "Total buying price(VND)", "GAP", "End user(%)", "Buyer(%)",
                                                           "Import tax(%)", "VAT", "Transportation", "Management fee(%)"]}
            out = _wb_from(df, cols_cost, "COST", ["TOTAL", "", "", "", tc["Q'ty"], "", "", "", tc["Buying price(VND)"], tc["Total buying price(VND)"],
                                                    tc["GAP"], tc["End user(%)"], tc["Buyer(%)"], tc["Import tax(%)"], tc["VAT"], tc["Transportation"], tc["Management fee(%)"], ""])
            try: lnk, _ = upload_to_drive_structured(out, ["CHI PHI", curr_year, str(cust_name), curr_month, safe_fname(curr_po)], f"{safe_fname(curr_po)}.xlsx")
            except Exception: lnk = ""
            return lnk

        save_id = (cust_name, po_state["po_no_input"])
        repeat_of = po_state.pop("_po_load_repeat", None)
        repeat_now = bool(repeat_of and repeat_of[:2] == save_id)

        def _save_fail(message):
            if repeat_now: message = f"Chưa tạo PO {save_id[1]} từ PO {repeat_of[2]}. {message} Bảng hàng vẫn giữ nguyên: sửa xong bấm Lưu PO (đầy đủ)."
            po_state["_po_save_feedback"] = (save_id, "error", message)
            _po_notice.error(message)

        def check_ready(need_cust=True, need_supplier=False):
            if need_supplier:   # đặt NCC / XÁC NHẬN PO: bắt buộc Logo + Khai báo (Chỉ lưu doanh số – PO cũ – không bắt)
                invalid = [safe_str(r.get("No")) for r in st.session_state.po_main_df.to_dict("records")
                           if safe_str(r.get(PO_REPLACEMENT_COL)).startswith("=")]
                if invalid:
                    _save_fail(f"Tên quy đổi tại dòng {', '.join(invalid)} phải là mã hàng.")
                    return False
                _m = po_missing_logo_decl(st.session_state.po_main_df)
                if _m: _save_fail("Dòng " + ", ".join(_m) + " chưa ghi Logo / Khai báo. Chọn ở cột Logo, Khai báo hoặc ô 'áp cho cả PO'."); return False
            editing=st.session_state.get("_po_edit_identity")
            if editing and editing != (cust_name,st.session_state.get("po_no_input")):
                _save_fail("Đang sửa PO đã lưu. Bấm nút Cập nhật số PO khách ở thanh trên (mật khẩu + xác nhận) để đổi số đồng bộ; không tạo bản PO trùng."); return False
            if not st.session_state.get("po_no_input"): _save_fail("Thiếu số PO Khách Hàng!"); return False
            if need_cust and not cust_name: _save_fail("Chưa chọn Khách hàng!"); return False
            # Chỉ bắt với PO mới; PO cũ chưa có pháp nhân vẫn sửa được. Web Grid không có ô này nên không bắt.
            if need_cust and st.session_state.get("_po_load_entity_sel") == "" and not po_already_saved():
                _save_fail("Chưa chọn Pháp nhân!"); return False
            missing = po_missing_suppliers(st.session_state.po_main_df) if need_supplier else []
            if missing:
                _save_fail("Thiếu nhà cung cấp tại dòng " + ", ".join(missing) + ". Điền cột Supplier trước khi đặt hàng."); return False
            return True

        # --- 5. XÁC NHẬN PO (1 NÚT – ĐÚNG WORKFLOW) ---
        saved_before = bool(st.session_state.get("po_no_input")) and bool(cust_name) and po_already_saved()
        if cust_name and st.session_state.get("po_no_input"):   # 04/12 chống ghi đè: phiên bản PO lúc mở ("" = PO mới)
            po_base_note(cust_name, st.session_state["po_no_input"], version=None if saved_before else "")
        saved_group = next(
            (group for group in cached_po_groups()
             if group["key"] == po_register_key(cust_name, po_state["po_no_input"])),
            None,
        ) if saved_before else None
        supplier_pending = saved_before and (
            not saved_group or placing_level(saved_group["placing"]) != "done"
        )
        if saved_group and (saved_group["stage"] == "Closed"
                            or PF.closed_info(po_flow_data(), cust_name, po_state["po_no_input"])):
            supplier_pending = False
        # 05/12 T1 (anh duyệt demo): nút lưu lên thanh trên – Lưu PO = nút chính; Đặt hàng NCC = nút phụ; còn lại trong ⋯
        po_save_menu = _po_save_slot
        b_all = _po_save_slot
        b_cost = _po_more_save if saved_before else None
        po_save_options = _po_more_save
        overwrite = po_save_options.checkbox("Ghi đè nếu PO đã tồn tại", value=False, key="po_overwrite") if saved_before else False
        b_sales = _po_more_save
        b_ncc = _po_side_slot

        def _blocked():
            if saved_before and not overwrite: _save_fail("PO đã tồn tại – tick 'Ghi đè' nếu muốn lưu lại."); return True
            return False

        # Kết quả lần lưu gần nhất của PO này, giữ tới khi lưu lại hoặc sang PO khác
        saved_id, *note = po_state.get("_po_save_feedback") or (None,)
        if saved_id == save_id and note[0] == "error": _po_notice.error(note[1])
        elif saved_id == save_id and po_state.get("_po_clean_sig") == po_editor_sig(po_state.po_main_df):
            _, message, link, warning = note
            _saved = _po_notice.container()
            _saved.success(message)
            if warning: _saved.warning(warning)
            _links = _saved.container(horizontal=True, gap="small")
            if _links.button("Xem PO này trong danh sách", key="po_saved_open"):
                po_state.update(_po_mode_next="PO khách", _po_kw_next=save_id[1], _po_focus_select=save_id[1], _po_filters_reset_next=True)
                st.rerun()
            if link: _links.link_button("📂 Link File Drive", link)
        if po_state.get("_po_doc_err"):
            st.warning(f"⚠️ {po_state.pop('_po_doc_err')} – thêm tay ở Hóa đơn & Chứng từ.")

        # 05/12 T1: nút lưu nằm trên thanh trên còn cảnh báo đỏ vẫn hiện dưới bảng → thêm toast để thấy ngay (không đổi điều kiện lưu)
        _check_ready_base, _blocked_base = check_ready, _blocked
        def check_ready(*a, **k):
            po_state.pop("_po_save_feedback", None); _po_notice.empty()   # bấm lưu lần mới: bỏ kết quả lần trước
            ok = _check_ready_base(*a, **k)
            if not ok: st.toast("Chưa lưu được – xem cảnh báo đỏ đầu trang.", icon="⚠️")
            return ok
        def _blocked():
            b = _blocked_base()
            if b: st.toast("PO đã tồn tại – mở ⋯ tick 'Ghi đè nếu PO đã tồn tại' rồi bấm Lưu lại.", icon="⚠️")
            return b

        # 21/11 anh Alex: chức năng lấy main làm chuẩn -> luôn có Lưu PO (ghi đè được) và Đặt hàng NCC như main
        # ↻ Repeat order (23/12): bảng hàng dựng từ PO cũ -> lưu luôn bằng đúng nút này, chỉ 1 lần; thiếu gì thì bảng vẫn mở để sửa
        if b_all.button("💾 Lưu PO (đầy đủ)", type="primary", key="btn_confirm_po", width="stretch",
                        help="Lưu PO khách + tách PO NCC + chi phí + tracking") or repeat_now:
            if check_ready(need_supplier=True) and not _blocked():
                try:
                    with _po_save_lock():
                        po_guard(cust_name, po_state["po_no_input"])
                        check_customer_payment()
                        supplier_plan = prepare_supplier_pos()
                        lnk, _ = save_customer_po()
                        supps = create_supplier_pos(*supplier_plan)
                        po_base_note(cust_name, po_state["po_no_input"], version=po_doc_version(cust_name, po_state["po_no_input"], fresh=True), force=True)
                    st.session_state["_po_clean_sig"] = po_editor_sig(st.session_state.po_main_df)
                    po_state["_po_load_saved_exit_snapshot"] = po_exit_snapshot()
                    po_state["_po_standard_file_owner"] = (cust_name, po_state["po_no_input"])
                    if repeat_now:
                        audit("Repeat order", "db_customer_orders", f"{cust_name}: {repeat_of[2]} -> {po_state['po_no_input']} · {len(po_state.po_main_df)} dòng")
                        st.toast(f"Đã tạo PO {po_state['po_no_input']} từ PO {repeat_of[2]}.", icon="✅")
                    po_state["_po_save_feedback"] = (save_id, "ok",
                        f"✅ Đã {f'tạo PO {po_no_input.strip()} từ PO {repeat_of[2]}' if repeat_now else 'lưu PO ' + po_state['po_no_input']}: PO khách + {len(supps)} PO NCC ({', '.join(supps)}) + chi phí + tracking!",
                        lnk, "",
                    )
                    rerun_local(st)
                except Exception as e: _save_fail(f"Lỗi lưu PO: {e}")
        if b_sales.button("💰 Chỉ lưu doanh số (không đặt NCC)", key="btn_po_sales_only", width="stretch",
                          help="PO không qua báo giá / PO cũ: chỉ lưu PO khách vào doanh số theo Ngày PO. Không tạo PO NCC, chi phí, tracking."):
            if check_ready() and not _blocked():
                try:
                    _df = st.session_state.po_main_df
                    n0 = int((_df["Unit price(VND)"].apply(to_float) <= 0).sum())
                    with _po_save_lock(): po_guard(cust_name, po_state["po_no_input"]); check_customer_payment(); lnk, _ = save_customer_po(track=False); po_base_note(cust_name, po_state["po_no_input"], version=po_doc_version(cust_name, po_state["po_no_input"], fresh=True), force=True)
                    st.session_state["_po_clean_sig"] = po_editor_sig(st.session_state.po_main_df)
                    po_state["_po_load_saved_exit_snapshot"] = po_exit_snapshot()
                    po_state["_po_save_feedback"] = (save_id, "ok",
                        f"Đã lưu PO {po_state['po_no_input']} vào doanh số: {len(_df)} dòng · "
                        f"{_df['Total price(VND)'].apply(to_float).sum():,.0f} VND · ngày {today_s}.",
                        lnk, f"⚠️ {n0} dòng giá bán = 0 → chưa có doanh số. Sửa cột Unit price rồi lưu lại (ghi đè)." if n0 else "",
                    )
                    rerun_local(st)
                except Exception as e: _save_fail(f"Lỗi lưu PO: {e}")
        # PO đã lưu, báo giá quên/sai % chi phí: chỉ ghi lại chi phí chuẩn (crm_shared_history = nguồn Chi phí/Net Profit/Dashboard),
        # không đụng PO khách, PO NCC, lịch trả, tracking. Có nhật ký trước/sau.
        if b_cost and b_cost.button("💾 Lưu chi phí", key="btn_po_cost_only", width="stretch",
                                                help="PO đã lưu: chỉ cập nhật End user, Buyer, Thuế, VAT, Quản lý, Payback, lãi vào dữ liệu gốc "
                                                     "(tab Chi phí, Dashboard đọc lại). Không đổi PO NCC, lịch trả, tracking."):
            if check_ready():
                try:
                    _cur = st.session_state["po_no_input"]; _df = st.session_state.po_main_df
                    _old = sum(to_float(r.get("profit_vnd")) for r in _read_table("crm_shared_history") if _same_po(r, "quote_no"))
                    with _po_save_lock(): po_guard(cust_name, po_state["po_no_input"]); save_cost(); po_base_note(cust_name, po_state["po_no_input"], version=po_doc_version(cust_name, po_state["po_no_input"], fresh=True), force=True)
                    _new = _df["Profit(VND)"].apply(to_float).sum()
                    audit("Cập nhật chi phí PO", "crm_shared_history", f"{cust_name} · {_cur}", before={"profit_vnd": _old}, after={"profit_vnd": _new})
                    st.session_state["_po_clean_sig"] = po_editor_sig(_df)
                    st.toast(f"Đã cập nhật chi phí PO {_cur}: lãi {_old:,.0f} → {_new:,.0f} VND. Tab Chi phí, Dashboard đã dùng số mới.", icon="✅")
                except Exception as e: _save_fail(f"Lỗi lưu chi phí: {e}")
        if b_ncc.button("🏭 Đặt hàng NCC (link sang chi phí)", key="btn_po_ncc_only", width="stretch",
                        help="Chỉ tách & đặt PO cho từng NCC + lưu chi phí (Dashboard). Không lưu PO khách vào doanh số."):
            if check_ready(need_supplier=True):
                try:
                    with _po_save_lock():
                        po_guard(cust_name, po_state["po_no_input"])
                        supps = create_supplier_pos(*prepare_supplier_pos())
                        po_base_note(cust_name, po_state["po_no_input"], version=po_doc_version(cust_name, po_state["po_no_input"], fresh=True), force=True)
                    st.toast(f"Đã đặt {len(supps)} PO NCC ({', '.join(supps)}) + lưu chi phí.", icon="✅")
                except Exception as e: _save_fail(f"Lỗi đặt NCC: {e}")
        if po_state.get("_po_std_file") and po_state.get("_po_standard_file_owner") == (cust_name, po_state["po_no_input"]):
            _fn, _fb = po_state["_po_std_file"]
            po_save_options.download_button("📥 Tải form PO chuẩn", data=_fb, file_name=_fn, key="dl_po_std",
                                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        # File PO NCC vừa tạo: link Drive + tải về máy để gửi NCC
        for _w in st.session_state.pop("_ncc_pay_warn", None) or []: st.warning("⚠️ " + _w)
        show_cost_recalc_msg()
        if can("see_cost"):   # T09: giá vốn PO khách đổi do sửa chứng từ trước
            for _w in cost_change_warnings(cust_name, st.session_state.get("po_no_input")): st.warning("⚠️ " + _w)
        if st.session_state.get("_ncc_form_err"): st.warning(f"⚠️ Không điền được form QUOTE-APL ({st.session_state.pop('_ncc_form_err')}) – đã xuất bảng đơn giản.")
        for _o in st.session_state.get("_ncc_out", []):
            if (_o.get("customer_po"),_o.get("customer")) != (st.session_state.get("po_no_input"),cust_name): continue
            f1, f2, f3 = st.columns([3, 1.4, 1.2], vertical_alignment="center")
            f1.markdown(f"🏭 **{_esc(_o['supplier'])}** · PO NCC **{_o['po']}**")
            if _o.get("link"): f2.link_button("📂 Mở Google Drive", _o["link"], width="stretch")
            else: f2.caption("☁️ Chưa lưu được lên Drive")
            f3.download_button("📥 Tải file PO", data=_o["data"], file_name=_o["fname"], key=f"dl_ncc_{_o['po']}", width="stretch",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            st.download_button("📋 Tải nội dung TXT",data=_o.get("text",""),file_name=f"{safe_fname(_o['po'])}.txt",mime="text/plain",key=f"txt_ncc_{_o['po']}")
            st.code(_o.get("text", ""), language=None, wrap_lines=True)   # nút copy góc phải -> dán WeChat
            if _o.get("folder"): st.link_button("📁 Thư mục Excel + TXT",_o["folder"])
            st.caption(" / ".join(supplier_po_path(_o["supplier"],st.session_state.get("po_no_input",""))))
            if not _o.get("link") and st.button("☁️ Lưu lại PO NCC lên Drive",key=f"retry_ncc_{_o['po']}"):
                try:
                    _o["link"] = store_supplier_po_file(_o["po"],_o["supplier"],st.session_state["po_no_input"],cust_name,_o["fname"],_o["data"])
                    st.toast("Đã lưu PO NCC lên Drive."); rerun_local(st)
                except Exception as e: st.error(str(e))
            _tr = next((r for r in fetch_all_rows("crm_tracking") if r.get("po_no")==_o["po"] and r.get("order_type")=="NCC"),{})
            if not _tr.get("ordered_at"):
                _ok_ncc = st.checkbox(f"Đã gửi file PO {_o['po']} cho NCC và NCC đã xác nhận đơn", key=f"confirm_ncc_out_{_o['po']}_chk")
                if st.button("✅ Đã đặt hàng với NCC", key=f"confirm_ncc_out_{_o['po']}", disabled=not _ok_ncc):
                    try: confirm_supplier_order(_o["po"]); st.toast("Đã xác nhận đặt hàng."); rerun_local(st)
                    except Exception as e: st.error(str(e))
