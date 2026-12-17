"""Chức năng LƯU của Web Grid = khối lệnh lưu gốc của Streamlit, chạy trong cùng namespace hàm gốc (legacy_loader).

- Lưu báo giá   : streamlit_tab_quote.py dòng ~2948–3093 (nút "💾 LƯU LỊCH SỬ"). Khối này KHÔNG phải 1 hàm trong code cũ (viết thẳng trong
                  giao diện), nên được chép lại từng lệnh theo đúng thứ tự; mọi hàm con gọi đúng hàm gốc: quote_nego_save, quote_log_rows,
                  quote_content_sig, db_insert, customs_save, _q_save_stock (lồng trong tab, nạp nguyên văn), learn_aliases, qa_cfg/QA,
                  upload_to_drive_structured, audit… Chỉ thay lệnh giao diện (st.error/st.toast/rerun) bằng trả kết quả JSON.
- Ghi đè báo giá: streamlit_tab_quote.py dòng ~3101–3118 (nút "✅ Ghi đè" khi báo giá không đổi).
- Lưu chi phí PO: streamlit_tab_po.py `save_cost()` (hàm lồng, nạp NGUYÊN VĂN) + vỏ nút "💾 Lưu chi phí" dòng ~1547–1558.
Biến giao diện của tab gốc (cust_name, params, entity, now…) được đặt vào globals như tab gốc (tab khai báo `global`).
"""
import datetime as _dt

from legacy_loader import LOCK, legacy

APP_SAVE = ("db_insert", "db_replace_rows", "_read_table", "fetch_all_rows", "audit", "audit_flush", "quote_log_rows", "quote_content_sig",
            "_quote_save_lock", "_po_save_lock", "customs_save", "learn_aliases", "kho_sig", "quote_purchase_context", "_bump",
            "clear_data_cache", "vn_now", "safe_fname", "quote_nego_save", "quote_line_junk", "line_param", "qa_cfg", "QA",
            "quote_stock_plan", "quote_same_stock_rows", "customer_match", "customer_info", "_QuoteNoTaken", "_QuoteUnchanged",
            "upload_to_drive_structured", "CAT_COL", "TAX_PCT_COL", "supabase", "_raw_supabase")
TAB_QUOTE_SAVE = ("clean_number_for_db", "local_parse_money", "_q_save_stock", "_q_stock_msg")
TAB_PO_SAVE = ("save_cost", "_same_po", "_wb_from", "cols_cost")

# ---------------------------------------------------------------------------------------------------------------
_QUOTE_SAVE_SRC = r'''
def _webgrid_quote_save(_rows_in, skip_drive=False):
    """Chép theo khối nút LƯU LỊCH SỬ (streamlit_tab_quote.py). Trả dict kết quả thay cho st.error / st.toast."""
    import json, time, io, uuid
    import numpy as np, pandas as pd
    from datetime import datetime
    quote_df = pd.DataFrame(_rows_in)
    _me = CURRENT_USER["username"]
    _same_q = [h for h in fetch_all_rows("crm_quotations_log") if quote_no.strip() and h.get("quote_no") == quote_no
               and not safe_str(h.get("history_id")).startswith("IMP-")]
    _q_other_cust = sorted({safe_str(h.get("customer")) for h in _same_q if safe_str(h.get("customer")) != cust_name})
    warnings = []
    _apm = quote_ap_missing(quote_df.to_dict("records"))
    if _apm: warnings.append(f"Dòng {', '.join(map(str, _apm))} chưa có AP – GAP chưa tính được (vẫn lưu / xuất).")
    if not cust_name: return {"ok": False, "error": "Chọn khách!"}
    elif not customer_code: return {"ok": False, "error": "Khách chưa có mã nội bộ. Bổ sung cust_code tại Master Data trước khi lưu báo giá."}
    elif not quote_no.strip(): return {"ok": False, "error": "Nhập Số Báo Giá trước khi lưu!"}
    elif _q_other_cust: return {"ok": False, "error": f"Số báo giá {quote_no.strip()} đã dùng cho khách {', '.join(_q_other_cust)} – bấm 'Tạo Số Báo Giá tự động' để lấy số mới."}
    elif all(quote_line_junk(r) for r in quote_df.to_dict("records")): return {"ok": False, "error": "Báo giá chưa có dòng hàng nào!"}
    clean_params = {k: (0.0 if isinstance(v, float) and (np.isnan(v) or np.isinf(v)) else v) for k, v in params.items()}
    full_data_list = []
    _q_rows = [r for r in quote_df.to_dict('records') if not quote_line_junk(r)]
    _q_rows = quote_nego_save(_q_rows, clean_params)
    for r in _q_rows:
        clean_row = {}
        for k_row, v_row in r.items():
            if isinstance(v_row, (pd.Timestamp, datetime)): clean_row[k_row] = str(v_row)
            elif isinstance(v_row, (np.integer,)): clean_row[k_row] = int(v_row)
            elif isinstance(v_row, (np.floating, float)): clean_row[k_row] = 0.0 if (np.isnan(v_row) or np.isinf(v_row)) else float(v_row)
            elif isinstance(v_row, (np.bool_,)): clean_row[k_row] = bool(v_row)
            else: clean_row[k_row] = v_row
        full_data_list.append(clean_row)
    quote_type = "service" if is_service else "new"
    config_dict = {"params": clean_params, "quote_type": quote_type, "vat_mode": "buy", "entity": entity, "warranty": warranty,
                   "code_labels": [], "nondeduct": nondeduct,
                   "input_source": q_input_source, "full_data": full_data_list,
                   "stock_origin": None}
    config_json = json.dumps(config_dict, ensure_ascii=False)
    config_light = json.dumps({k: v for k, v in config_dict.items() if k != "full_data"}, ensure_ascii=False)
    history_id_gen = f"{cust_name}_{int(time.time())}_{uuid.uuid4().hex[:6]}"
    now_str = vn_now().strftime("%Y-%m-%d")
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
    try:
        with _quote_save_lock():
            _fresh = quote_log_rows(quote_no, exact=True)
            _taken = sorted({safe_str(h.get("customer")) for h in _fresh if h.get("quote_no") == quote_no
                             and safe_str(h.get("customer")).strip().lower() != safe_str(cust_name).strip().lower() and not safe_str(h.get("history_id")).startswith("IMP-")})
            if _taken: raise _QuoteNoTaken(", ".join(_taken))
            save_no = quote_no
            same_number = [h for h in _fresh if h.get("quote_no") == quote_no
                           and not safe_str(h.get("history_id")).startswith("IMP-")]
            if same_number:
                if quote_content_sig(same_number) == quote_content_sig(recs):
                    raise _QuoteUnchanged(quote_no)
                raise ValueError(f"Số báo giá {quote_no} đã tồn tại. Nhập số riêng cho bản sửa đổi.")
            for rr in recs: rr["quote_no"] = save_no
            for _i in range(0, len(recs), 100): db_insert("crm_quotations_log", recs[_i:_i + 100])
        customs_save(_q_rows)
        _n_kho, _no_ncc = _q_save_stock(_q_rows, save_no)
        n_learn = learn_aliases(cust_name, quote_df, [])
        lnk = ""
        if not skip_drive:
            df_save = quote_df.copy()
            required_cols_order = ["Item code", "Item name", "Specs", "Q'ty", "Buying price(RMB)", "Total buying price(rmb)", "Exchange rate",
                                   "Buying price(VND)", "Total buying price(VND)", "AP price(VND)", "AP total price(VND)",
                                   "Unit price(VND)", "Total price(VND)", "GAP", "End user(%)", "Buyer(%)", "Import tax(%)", "VAT",
                                   "Transportation", "Management fee(%)", "Payback(%)", "Profit(VND)", "Profit(%)", "Supplier", "Leadtime"]
            if is_service: required_cols_order.insert(required_cols_order.index("Profit(VND)"), "TNDN(VND)")
            for c in required_cols_order:
                if c not in df_save.columns: df_save[c] = ""
            xlsx_buffer = io.BytesIO(); df_save[required_cols_order].to_excel(xlsx_buffer, index=False); xlsx_buffer.seek(0)
            path_list_hist = ["QUOTATION_HISTORY", cust_name, datetime.now().strftime("%Y"), datetime.now().strftime("%b").upper()]
            lnk, _ = upload_to_drive_structured(xlsx_buffer, path_list_hist, f"HIST_{safe_fname(save_no)}_{safe_fname(cust_name)}_{int(time.time())}.xlsx")
        msg = (f"✅ Đã lưu Lịch sử báo giá {save_no} ({len(recs)} dòng)" + "!"
               + (f" 🔗 Ghi nhớ {n_learn} mã của {cust_name} để lần sau tự khớp." if n_learn else "") + _q_stock_msg(_n_kho, _no_ncc))
        _bump("crm_quotations_log"); clear_data_cache()
        _qa = qa_cfg()
        if QA.needs_approval(_q_rows, _qa):
            msg += f" 🟡 Lãi {QA.low_pct(_q_rows, _qa):.2f}% < {_qa['min_pct']:g}%: CHỜ GIÁM ĐỐC DUYỆT."
            audit("Gửi duyệt báo giá", QA.APPROVAL_TABLE, f"{cust_name} · {save_no} · lãi {QA.low_pct(_q_rows, _qa):.2f}%")
        audit_flush()
        return {"ok": True, "status": "saved", "quote_no": save_no, "history_id": history_id_gen, "rows": len(recs),
                "message": msg, "drive_folder": lnk, "warnings": warnings, "kho_added": _n_kho, "kho_missing_supplier": _no_ncc}
    except _QuoteUnchanged as e:
        _n_kho, _no_ncc = _q_save_stock(_q_rows, str(e))
        if _n_kho or _no_ncc:
            return {"ok": True, "status": "unchanged", "quote_no": str(e), "message": f"ℹ️ Lịch sử báo giá không đổi (bản {e})." + _q_stock_msg(_n_kho, _no_ncc)}
        return {"ok": True, "status": "ask_overwrite", "quote_no": str(e),
                "message": f"⚠️ Báo giá {e} và giá mua / NCC trong Kho đã tồn tại, không có gì khác biệt. Có cần ghi đè không?"}
    except _QuoteNoTaken as e:
        return {"ok": False, "error": f"Số báo giá {quote_no.strip()} vừa được người khác lưu cho khách {e} – bấm '🔢 Số tự động' để lấy số mới rồi lưu lại."}
    except Exception as e:
        return {"ok": False, "error": f"Lỗi lưu DB: {e}"}


def _webgrid_quote_overwrite(_rows_in, prev):
    """Chép theo nút '✅ Ghi đè' (báo giá không đổi): cập nhật ngày lịch sử + ngày giá mua Kho."""
    import pandas as pd
    _me = CURRENT_USER["username"]
    _rows_ow = [r for r in pd.DataFrame(_rows_in).to_dict("records") if not quote_line_junk(r)]
    # 30/11: đồng bộ bản sửa lỗi ở streamlit_tab_quote.py – cột id RỖNG, khóa thật = winrate_row_id
    _hist = [h for h in _read_table("crm_quotations_log") if safe_str(h.get("quote_no")) == prev
             and (h.get("winrate_row_id") is not None or h.get("id") is not None)
             and safe_str(h.get("customer")).strip().lower() == cust_name.strip().lower() and not safe_str(h.get("history_id")).startswith("IMP-")]
    _kids = quote_same_stock_rows(_rows_ow, _read_table("crm_purchases"), params.get("rate", 0))
    _today, _now = vn_now().strftime("%Y-%m-%d"), vn_now().strftime("%Y-%m-%dT%H:%M:%S")
    try:
        _hkey = "winrate_row_id" if _hist and all(h.get("winrate_row_id") is not None for h in _hist) else "id"
        _hids = [h[_hkey] for h in _hist if h.get(_hkey) is not None]
        if not _hids: raise ValueError(f"không tìm thấy dòng lịch sử của báo giá {prev} để ghi đè")
        for a in range(0, len(_hids), 200):
            supabase.table("crm_quotations_log").update({"date": _today, "created_by": _me}).in_(_hkey, _hids[a:a + 200]).execute()
        for a in range(0, len(_kids), 200):
            supabase.table("crm_purchases").update({"created_at": _now, "note": f"Giá NCC mới {vn_now():%d/%m/%Y} – BG {prev} ({_me}) · ghi đè"}).in_("id", _kids[a:a + 200]).execute()
        _bump("crm_quotations_log"); _bump("crm_purchases"); clear_data_cache()
        audit("ghi đè báo giá không đổi", "crm_quotations_log", f"{cust_name} · {prev} · {len(_hids)} dòng lịch sử · {len(_kids)} giá kho",
              before={"date": sorted({safe_str(h.get("date")) for h in _hist}), "kho_ids": _kids}, after={"date": _today})
        audit_flush()
        return {"ok": True, "message": f"Đã ghi đè báo giá {prev} ({len(_hids)} dòng) + {len(_kids)} giá mua Kho: ngày {vn_now():%d/%m/%Y}."}
    except Exception as e:
        return {"ok": False, "error": f"Lỗi ghi đè: {e}"}


def _webgrid_po_save_cost(skip_drive=False):
    """Chép theo nút '💾 Lưu chi phí' (streamlit_tab_po.py): khoá PO -> save_cost() gốc -> nhật ký trước/sau."""
    _cur = st.session_state["po_no_input"]; _df = st.session_state.po_main_df
    if not _cur: return {"ok": False, "error": "Thiếu số PO Khách Hàng!"}
    if not cust_name: return {"ok": False, "error": "Chưa chọn Khách hàng!"}
    try:
        _old = sum(to_float(r.get("profit_vnd")) for r in _read_table("crm_shared_history") if _same_po(r, "quote_no"))
        _up = globals()["upload_to_drive_structured"]
        if skip_drive: globals()["upload_to_drive_structured"] = lambda *a, **k: ("", "")
        try:
            with _po_save_lock(): lnk = save_cost()
        finally:
            globals()["upload_to_drive_structured"] = _up
        _new = _df["Profit(VND)"].apply(to_float).sum()
        audit("Cập nhật chi phí PO", "crm_shared_history", f"{cust_name} · {_cur}", before={"profit_vnd": _old}, after={"profit_vnd": _new})
        audit_flush()
        return {"ok": True, "message": f"Đã cập nhật chi phí PO {_cur}: lãi {_old:,.0f} → {_new:,.0f} VND. Tab Chi phí, Dashboard đã dùng số mới.",
                "drive_link": lnk, "profit_before": _old, "profit_after": float(_new)}
    except Exception as e:
        return {"ok": False, "error": f"Lỗi lưu chi phí: {e}"}
'''

_ready = False


def ensure():
    global _ready
    with LOCK:
        if _ready: return legacy().ns
        lg = legacy()
        lg.load_app(*APP_SAVE)
        lg.load_app("quote_ap_missing", "safe_str", "to_float", "is_true")
        lg.load_tab("streamlit_tab_quote.py", *TAB_QUOTE_SAVE)
        lg.load_tab("streamlit_tab_po.py", *TAB_PO_SAVE)
        exec(compile(_QUOTE_SAVE_SRC, "legacy_save.py<webgrid>", "exec"), lg.ns)
        _ready = True
        return lg.ns


def _as_user(ns, user):
    user = (user or "").strip()
    if not user: raise ValueError("Thiếu tên người lưu (user) – Web Grid nhúng trong Streamlit tự gửi tài khoản đang đăng nhập.")
    rec = {"username": user, "role": ""}
    ns["st"].session_state["auth_user"] = rec
    ns["CURRENT_USER"] = rec
    ns["_me"] = user   # tab gốc: _me = CURRENT_USER["username"] (global, _q_save_stock đọc)


def quote_save(body):
    import pandas as pd
    ns = ensure()
    with LOCK:
        _as_user(ns, body.get("user"))
        cust = (body.get("customer") or "").strip()
        params = dict(body.get("params") or {})
        ns.update(cust_name=cust, quote_no=str(body.get("quote_no") or ""), params=params,
                  customer_code=ns["safe_str"](ns["customer_info"](cust).get("cust_code")) if cust else "",
                  is_service=body.get("quote_type") == "service", entity=body.get("entity", ""), warranty=body.get("warranty") or "N/A",
                  nondeduct=list(body.get("nondeduct") or []), q_input_source="✍️ Nhập tay")
        rows = [{k: v for k, v in r.items() if k != "_rid"} for r in body.get("rows") or []]
        if body.get("overwrite"):
            return ns["_webgrid_quote_overwrite"](rows, str(body.get("quote_no") or ""))
        return ns["_webgrid_quote_save"](rows, skip_drive=bool(body.get("skip_drive")))


def po_save_cost(body):
    import pandas as pd
    from datetime import datetime
    ns = ensure()
    with LOCK:
        _as_user(ns, body.get("user"))
        po_date = body.get("po_date") or ""
        d = None
        for f in ("%d/%m/%Y", "%Y-%m-%d"):
            try: d = datetime.strptime(str(po_date)[:10], f).date(); break
            except ValueError: pass
        d = d or datetime.now().date()
        now = datetime.combine(d, datetime.now().time())   # như tab gốc: ngày PO thật + giờ hiện tại
        rows = [{k: v for k, v in r.items() if k != "_rid"} for r in body.get("rows") or []]
        ns.update(cust_name=(body.get("customer") or "").strip(), now=now, curr_year=now.strftime("%Y"), curr_month=now.strftime("%m"))
        ss = ns["st"].session_state
        ss["po_no_input"] = str(body.get("po_no") or "")
        ss["po_main_df"] = pd.DataFrame(rows)
        return ns["_webgrid_po_save_cost"](skip_drive=bool(body.get("skip_drive")))
