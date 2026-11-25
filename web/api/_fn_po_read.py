# Vercel Python: ☰ Nhập PO mới (Quản lý PO) bằng đúng code app cũ: read_po_file + vòng "🚀 Tải PO & Load Lịch Sử" (khớp báo giá / Kho / repeat order).
# POST {mode:"defaults", customer} -> {tax,end,buy,vat,mgmt,pay}
# POST {mode:"load", customer, cust_list, params, files:[{name,b64}]} -> {rows, msgs, po_no, po_date, customer}
import base64, hashlib, io, json, os, re, sys
from http.server import BaseHTTPRequestHandler
sys.path.insert(0, os.path.dirname(__file__))
import _qm_stub
from _po import *
from _po_batch import group_po_batch

KEY = hashlib.sha256(os.environ.get("GOOGLE_CLIENT_SECRET", "").encode()).hexdigest()
is_true = lambda v: safe_str(v).strip().lower() in ("true", "1", "yes", "y", "x")

def defaults(d):
    _qm_stub.reset()
    cust = safe_str(d.get("customer"))
    out = dict(tax=0.0, end=0.0, buy=0.0, vat=10.0 if cust and is_epe_customer(cust) else 0.0, mgmt=0.0, pay=0.0)
    if not cust: return out
    recs = sorted([r for r in fetch_all_rows("crm_quotations_log") if safe_str(r.get("customer")).lower() == cust.lower()],
                  key=lambda r: (safe_str(r.get("date")), safe_str(r.get("history_id"))), reverse=True)
    for r in recs:
        try:
            cfg = r.get("config_data") or "{}"; cfg = cfg if isinstance(cfg, dict) else json.loads(cfg)
            p = cfg.get("params", {})
            if p:
                out.update(tax=float(p.get("tax", 0)), end=float(p.get("end", 0)), buy=float(p.get("buy", 0)), mgmt=float(p.get("mgmt", 0)), pay=float(p.get("pay", 0)))
                if cfg.get("vat_mode") == "buy": out["vat"] = float(vat_opt(p.get("vat", out["vat"])))
                break
        except Exception: continue
    return out

def load(d):
    _qm_stub.reset()
    P = d.get("params") or {}
    g_tax, g_end, g_buy, g_vat, g_mgmt, g_pay = (to_float(P.get(k)) for k in ("tax", "end", "buy", "vat", "mgmt", "pay"))
    cust_name, cust_list = safe_str(d.get("customer")), [safe_str(c) for c in d.get("cust_list") or []]
    po_quote_rows = po_read_quote_history()
    known_codes = [(r.get("item_code"), None) for r in fetch_all_rows("crm_purchases")] + [(r.get("item_code"), to_float(r.get("unit_price")) or None) for r in po_quote_rows]
    files = []
    for f in d.get("files") or []:
        b = io.BytesIO(base64.b64decode(f["b64"])); b.name = f["name"]; files.append(b)
    prio = lambda f: 0 if f.name.lower().endswith(('.xlsx', '.xls', '.csv')) else (1 if f.name.lower().endswith('.pdf') else 2)
    df_po, msgs = pd.DataFrame(), []
    fq = bool(d.get("lines"))   # 📥 Mở sửa PO (po_open_saved): dòng PO đã lưu thay cho file
    if fq: df_po = pd.DataFrame([dict(code=safe_str(x.get("code")), name=safe_str(x.get("name")), specs=safe_str(x.get("specs")), qty=to_float(x.get("qty")),
                                      unit_price=to_float(x.get("unit_price")), leadtime="", po_no=safe_str(x.get("po_no")), po_date=x.get("po_date"), customer=cust_name) for x in d["lines"]])
    for f in ([] if fq else sorted(files, key=prio)):
        if not f.name.lower().endswith(('.xlsx', '.xls', '.csv', '.pdf', '.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tif', '.tiff', '.docx', '.doc', '.odt', '.rtf')): continue
        dd, msg = read_po_file(f, known_codes)
        if msg: msgs.append(msg)
        if not dd.empty:
            if f.name.lower().endswith((".xlsx", ".xls", ".csv")):
                batch = group_po_batch(dd.to_dict("records"), cust_list, cust_name, po_file_date, safe_str(d.get("poDate")))
                if batch: return dict(batch=batch, msgs=msgs)
            df_po = dd
            break
    eff_cust = cust_name
    if not eff_cust and not df_po.empty:
        file_cust = next((c for c in df_po["customer"] if c), "")
        eff_cust = next((c for c in cust_list if c.strip().lower() == file_cust.strip().lower()), "")
        if not eff_cust and file_cust:
            hits = [c for c in cust_list if len(c.strip()) >= 3 and re.search(rf"(?<!\w){re.escape(c.strip())}(?!\w)", file_cust, re.I)]
            eff_cust = max(hits, key=len) if hits else ""
    if df_po.empty:
        if not msgs: msgs.append("⚠️ Không tìm thấy file Excel/CSV/PDF dữ liệu trong các file đã upload.")
        return dict(rows=[], msgs=msgs, customer=eff_cust)
    if not eff_cust: raise ValueError("Chưa chọn Khách hàng (và không nhận được từ file)!")
    hist_recs = po_customer_quote_history(po_quote_rows, eff_cust, "")
    master_recs = fetch_all_rows("crm_purchases")
    ordered_recs = fetch_all_rows("db_customer_orders")
    alias_idx = build_alias_index()
    has_price = lambda h: any(to_float(h.get(k)) > 0 for k in ("unit_price", "ap_price_vnd", "buying_price_vnd", "buying_price_rmb"))
    res_po = []
    for i, r in enumerate(df_po.to_dict('records')):
        p_code, p_name, p_specs = r["code"], r["name"], r["specs"]
        p_qty = r["qty"] or 1.0
        # Identity first; price only breaks ties between equally strong matches.
        po_px = to_float(r.get("unit_price", 0.0))
        q_unit = lambda h: to_float(h.get("total_price_vnd")) / to_float(h.get("qty")) if to_float(h.get("qty")) > 0 and to_float(h.get("total_price_vnd")) > 0 else 0.0
        match_hist, match_status = match_quote_line(
            hist_recs, p_code, p_name, p_specs, eligible=has_price,
            price=po_px if po_px > 0 else None,
            unit_price=lambda h: to_float(h.get("unit_price")) if abs(to_float(h.get("unit_price")) - po_px) <= 0.5
                else q_unit(h) if abs(q_unit(h) - po_px) <= 0.5 else to_float(h.get("unit_price")),
        )
        if not match_hist and match_status != "ambiguous":
            pkey = norm_key(p_code); psku = lookup_sku(alias_idx, [p_code], eff_cust)
            alias_hits = [h for h in hist_recs if has_price(h) and ((pkey and pkey == norm_key(h.get("cust_item_code"))) or (psku and safe_str(h.get("sku")).upper() == psku.upper()))]
            if alias_hits:
                siblings = [h for h in alias_hits if h.get("history_id") == alias_hits[0].get("history_id")]
                if len(siblings) == 1: match_hist = alias_hits[0]
                else: match_status = "ambiguous"
        match_master = None if match_hist or match_status == "ambiguous" else po_stock_match(master_recs, p_code, p_name, p_specs, alias_idx, eff_cust)
        buy_rmb = ex_rate = buy_vnd = ap_vnd = unit_price = 0.0
        supplier, leadtime, warning, hidden_cfg = "", r.get("leadtime", ""), (
            "⚠️ Nhiều dòng báo giá có thể trùng – cần kiểm tra thủ công" if match_status == "ambiguous" else "⚠️ New Item"), {}
        repeat = po_stock_match([h for h in ordered_recs if safe_str(h.get("customer")) == eff_cust], p_code, p_name, p_specs, alias_idx, eff_cust)
        if repeat: warning = "↻ Repeat order · " + safe_str(repeat.get("po_number"))
        p_tax_, p_end_, p_buy_, p_mgmt_, p_pay_ = g_tax, g_end, g_buy, g_mgmt, g_pay
        if match_hist:
            warning = "✓ Khớp báo giá " + safe_str(match_hist.get("quote_no"))
            supplier, lt = get_deep_history_info(match_hist, match_hist.get('item_code', ''))
            leadtime = leadtime or lt
            if not supplier: supplier = po_history_stock_supplier(match_hist, master_recs, p_code, p_name, p_specs, alias_idx, eff_cust)
            buy_rmb = to_float(match_hist.get('buying_price_rmb', 0)); ex_rate = to_float(match_hist.get('exchange_rate', 0))
            buy_vnd = to_float(match_hist.get('buying_price_vnd', 0))
            if buy_vnd == 0 and buy_rmb > 0 and ex_rate > 0: buy_vnd = buy_rmb * ex_rate
            ap_vnd = to_float(match_hist.get('ap_price_vnd', 0)); unit_price = to_float(match_hist.get('unit_price', 0))
            qu, qt = q_unit(match_hist), to_float(match_hist.get("total_price_vnd"))
            if unit_price > 0 and qu > 0 and abs(unit_price - qu) > 0.5:
                warning += f" | ⚠️ Báo giá lệch: đơn giá {fmt_num(unit_price)} × SL ≠ Total {fmt_num(qt)}"
            if unit_price <= 0 or (qu > 0 and po_px > 0 and abs(unit_price - po_px) > 0.5 and abs(qu - po_px) <= 0.5): unit_price = qu or unit_price
            if buy_rmb <= 0 and buy_vnd <= 0: warning += " | ⚠️ Báo giá chưa có giá mua"
            hidden_cfg = get_history_config(match_hist)
            p_tax_ = to_float(hidden_cfg.get('tax', g_tax)); p_end_ = to_float(hidden_cfg.get('end', g_end)); p_buy_ = to_float(hidden_cfg.get('buy', g_buy))
            p_mgmt_ = to_float(hidden_cfg.get('mgmt', g_mgmt)); p_pay_ = to_float(hidden_cfg.get('pay', g_pay))
        elif match_master:
            warning = "ℹ️ Chưa báo giá – giá mua lấy từ Kho"
            supplier = safe_str(match_master.get('supplier_name')); leadtime = leadtime or safe_str(match_master.get('leadtime'))
            buy_rmb = to_float(match_master.get('buying_price_rmb')); ex_rate = to_float(match_master.get('exchange_rate'))
            buy_vnd = to_float(match_master.get('buying_price_vnd'))
            if buy_rmb > 0 and ex_rate > 0: buy_vnd = buy_rmb * ex_rate
        if fq:   # từ PO đã lưu: giá mua = giá GẦN NHẤT trong Kho
            lb = kho_latest_buy(master_recs, p_code, p_name, p_specs, list((r.get("codes") or {}).values()) if isinstance(r.get("codes"), dict) else []) or match_master
            if lb and match_status != "ambiguous":
                if buy_rmb <= 0 and buy_vnd <= 0:
                    buy_rmb, ex_rate = to_float(lb.get("buying_price_rmb")), to_float(lb.get("exchange_rate"))
                    buy_vnd = buy_rmb * ex_rate if buy_rmb > 0 and ex_rate > 0 else to_float(lb.get("buying_price_vnd"))
                    warning = (warning + " | " if warning else "") + "💰 Báo giá thiếu giá mua – lấy từ Kho"
                if not supplier: supplier = safe_str(lb.get("supplier_name")) or po_history_stock_supplier(lb, master_recs, p_code, p_name, p_specs, alias_idx, eff_cust)
                leadtime = leadtime or safe_str(lb.get("leadtime"))
            elif not match_hist and match_status != "ambiguous": warning = "⚠️ Chưa có giá mua trong Kho"
        if not supplier: warning = (warning + " | " if warning else "") + "⚠️ Chưa xác định NCC – chọn Supplier trước khi đặt hàng"
        if repeat and "Repeat order" not in warning: warning = "↻ Repeat order · " + safe_str(repeat.get("po_number")) + (" | " + warning if warning else "")
        po_price = to_float(r.get("unit_price", 0.0))
        if po_price > 0:
            if unit_price > 0 and abs(po_price - unit_price) / unit_price > 0.005:
                warning = (warning + " | " if warning else "") + f"⚠️ Giá PO {fmt_num(po_price)} ≠ báo giá {fmt_num(unit_price)}"
            unit_price = po_price
            ap_vnd = min(ap_vnd, po_price) if (match_hist and ap_vnd > 0) else po_price
        if ap_vnd == 0: ap_vnd = unit_price
        if is_true(r.get("ocr")): warning = "🔎 OCR – kiểm tra lại" + (" | " + warning if warning else "")
        vpct, tpct, p_cat, q_forms, step = None, None, safe_str((match_hist or {}).get("category")), {}, 0.0
        replacement = ""
        LP = {"end": "End user %", "buy": "Buyer %", "mgmt": "Quản lý %", "pay": "Payback %"}
        if match_hist:
            try:
                cfg_h = get_history_payload(match_hist); it = get_history_line(match_hist, match_hist.get("item_code"))
                replacement = safe_str(it.get("Tên quy đổi"))
                if cfg_h.get("vat_mode") == "buy" and safe_str(it.get("VAT %")) != "": vpct = to_float(it.get("VAT %"))
                if safe_str(it.get(TAX_PCT_COL)) != "": tpct = to_float(it.get(TAX_PCT_COL))
                p_cat = p_cat or safe_str(it.get(CAT_COL))
                # PR #138 Streamlit: % sửa riêng dòng trong báo giá + công thức AP/Unit (__formulas) + round_step -> tính PO đúng công thức Báo giá
                if safe_str(it.get(LP["end"])) != "": p_end_ = to_float(it.get(LP["end"]))
                if safe_str(it.get(LP["buy"])) != "": p_buy_ = to_float(it.get(LP["buy"]))
                if safe_str(it.get(LP["mgmt"])) != "": p_mgmt_ = to_float(it.get(LP["mgmt"]))
                if safe_str(it.get(LP["pay"])) != "": p_pay_ = to_float(it.get(LP["pay"]))
                if isinstance(it.get("__formulas"), dict): q_forms = {k: safe_str(v) for k, v in it["__formulas"].items() if safe_str(v)}
                step = to_float(cfg_h.get("params", {}).get("round_step"))
            except Exception: pass
        if po_price > 0: q_forms.pop("Unit price(VND)", None)   # giá bán = giá trên PO khách
        if match_hist and ap_vnd < to_float(match_hist.get("ap_price_vnd")): q_forms.pop("AP price(VND)", None)   # AP đã hạ theo giá PO
        if vpct is None: vpct = float(to_float(hidden_cfg.get("vat", g_vat)) if match_hist else g_vat)
        if tpct is None: tpct = p_tax_
        trans = 0.0
        if match_hist and match_hist.get("transportation") not in (None, ""):
            trans = round(to_float(match_hist["transportation"]) / (to_float(match_hist.get('qty', 1)) or 1) * p_qty, 0)
        res_po.append({"warn": warning, "code": safe_str(p_code), "name": safe_str(p_name), "specs": safe_str(p_specs), "qty": float(p_qty),
            "sku": lookup_sku(alias_idx, [p_code] + list((r.get("codes") or {}).values()), eff_cust) or safe_str((match_hist or match_master or {}).get("sku")).upper(),
            "replacement": replacement,
            "quote_no": safe_str((match_hist or {}).get("quote_no")), "quote_price": (to_float(match_hist.get("unit_price")) if to_float(match_hist.get("unit_price")) > 0 and not (q_unit(match_hist) > 0 and po_px > 0 and abs(to_float(match_hist.get("unit_price")) - po_px) > 0.5 and abs(q_unit(match_hist) - po_px) <= 0.5) else q_unit(match_hist)) if match_hist else None,
            "quote_total": to_float(match_hist.get("total_price_vnd")) if match_hist and safe_str(match_hist.get("total_price_vnd")) != "" else None,
            "category": p_cat if p_cat in PRODUCT_CATS else guess_category({"SKU": safe_str((match_hist or match_master or {}).get("sku"))}),
            "rmb": float(buy_rmb), "rate": float(ex_rate), "buy": float(buy_vnd), "ap": float(ap_vnd), "price": float(unit_price),
            "tax": float(tpct), "vat": float(vpct), "end": float(p_end_), "buyer": float(p_buy_), "mgmt": float(p_mgmt_), "pay": float(p_pay_), "trans": float(trans),
            "supplier": safe_str(supplier), "leadtime": safe_str(leadtime), "forms": q_forms, "round_step": step, "auto": True,
            "bg_ap": to_float(match_hist.get("ap_price_vnd")) if match_hist else 0.0, "bg_qty": to_float(match_hist.get("qty")) if match_hist else 0.0,
            "src_quote": safe_str(match_hist.get("quote_no")) if match_hist and not safe_str(match_hist.get("history_id")).startswith("IMP-") else ""})
    file_po = next((safe_str(p) for p in df_po["po_no"] if p), "") if "po_no" in df_po.columns else ""
    fd = po_file_date(df_po["po_date"]) if "po_date" in df_po.columns else None
    return dict(rows=res_po, msgs=msgs, po_no=file_po, po_date=fd.isoformat() if fd else "", customer=eff_cust)

MODES = {"defaults": defaults, "load": load}

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if not os.environ.get("GOOGLE_CLIENT_SECRET") or self.headers.get("x-key") != KEY:
            self.send_response(401); self.end_headers(); return
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))))
            out = json.dumps(MODES[d.get("mode") or "load"](d), ensure_ascii=False, default=str).encode()
            self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(out)
        except Exception as e:
            self.send_response(500); self.end_headers(); self.wfile.write(str(e)[:300].encode())
