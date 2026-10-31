# Vercel Python: Matching báo giá bằng đúng code app cũ (find_in_master / note_buy_options / note_similar / giá đã báo).
# POST {customer, quote_no, lines:[{code,name,specs,manual}]} -> {lines:[{warning, match, opts, pn, sims, old}]}
import hashlib, json, os, sys
from http.server import BaseHTTPRequestHandler
sys.path.insert(0, os.path.dirname(__file__))
import _qm_stub
from _qm import *

KEY = hashlib.sha256(os.environ.get("GOOGLE_CLIENT_SECRET", "").encode()).hexdigest()
F = ("id", "item_code", "item_name", "specs", "sku", "hev_code", "imv_code", "supplier_name", "customer", "buying_price_rmb", "exchange_rate", "buying_price_vnd",
     "po_no", "po_date", "created_at", "leadtime", "po_unit_price_vnd", "note")

def row(k):
    if not k: return None
    d = {f: k.get(f) for f in F}; dd = kho_row_date(k)
    d["buy"] = kho_buy_vnd(k); d["date"] = dd.isoformat() if dd else ""
    return json.loads(json.dumps(d, default=str))

def match(d):
    _qm_stub.reset()
    st.session_state.clear()
    cust = safe_str(d.get("customer"))
    index = build_master_index(fetch_all_rows("crm_purchases"))
    px = price_history_index(fetch_all_rows("crm_quotations_log"), cust, safe_str(d.get("quote_no"))) if cust else {}
    out = []
    for ln in d.get("lines") or []:
        code, name, specs = safe_str(ln.get("code")), safe_str(ln.get("name")), safe_str(ln.get("specs"))
        lk = sim_line_key(code, name, specs); res = {"match": None, "opts": [], "pn": [], "sims": [], "old": None}
        m, warning, sku = find_in_master(index, code, name, specs, None, cust)
        if m:
            warning = note_buy_options(index, code, name, specs, None, cust, warning)
            res["match"] = row(m); res["sku"] = sku
            res["opts"] = [row(o) for o in (st.session_state.get("_q_buyopt") or {}).get(lk, [])]
        elif ln.get("manual"): warning = "✍️ Giá mua nhập tay"
        else: warning = note_similar(index, code, name, specs, warning)
        pc = (st.session_state.get("_q_pnconf") or {}).get(lk)
        if pc:
            for o in pc["opts"]:
                k = pick_latest_buy(o["hits"]); v = sub_code_check(pc["texts"], k)
                res["pn"].append({"pn": o["pn"], "kind": o["kind"], "row": row(k), "sub": v[0]})
        res["sims"] = [{"score": c["score"], "row": row(c["row"])} for c in (st.session_state.get("_q_sim") or {}).get(lk, [])]
        if px:
            h = find_old_price(px, {"Item code": code, "Item name": name, "Specs": specs})[1]
            if h: res["old"] = {"price": h[0]["price"], "ap": h[0]["ap"], "date": str(h[0]["date"]), "quote_no": h[0]["quote_no"]}
        res["warning"] = warning
        out.append(res)
    return {"lines": out}

def _qrow(ln):   # dòng web -> dòng kiểu Streamlit
    return {"Item code": safe_str(ln.get("code")), "Item code 2": safe_str(ln.get("code2")), "Item name": safe_str(ln.get("name")), "Specs": safe_str(ln.get("specs")), "SKU": "",
            "Buying price(RMB)": ln.get("rmb") or 0, "Exchange rate": ln.get("rate") or 0, "Buying price(VND)": ln.get("buy") or 0, "Supplier": safe_str(ln.get("supplier")), "Leadtime": safe_str(ln.get("leadtime"))}

def newbuy(d):
    """💲 Lưu giá mua mới vào kho: so giá mua trong bảng với kho (đúng logic app cũ) -> các dòng hàng mới / rẻ hơn / đắt hơn."""
    _qm_stub.reset(); cust = safe_str(d.get("customer"))
    purchases = fetch_all_rows("crm_purchases")
    orders = fetch_all_rows("db_customer_orders") + [p for p in purchases if safe_str(p.get("po_no")) and not safe_str(p.get("note")).startswith("Giá NCC mới")]
    aliases = fetch_all_rows("crm_item_aliases"); out = []
    for i, ln in enumerate(d.get("lines") or []):
        r = _qrow(ln); rmb, rate, buy = quote_buy_for_stock(r, d.get("rate") or 0); buy = round(buy)
        if buy <= 0: continue
        m, old, stored = quote_buy_comparison(r, purchases)
        if stored: continue
        od = fmt_dmy(safe_str(m.get("po_date")) or safe_str(m.get("created_at"))) if m else ""
        if old <= 0: why = "🆕 Chưa có giá mua trong kho"
        elif buy < old: why = f"⬇️ Rẻ hơn kho {(old - buy) / old * 100:.1f}% (kho {local_fmt_vnd(old)}{' · ' + od if od else ''})"
        else: why = f"⬆️ Đắt hơn kho {(buy - old) / old * 100:.1f}% (kho {local_fmt_vnd(old)}{' · ' + od if od else ''})"
        code, name, specs = r["Item code"], r["Item name"], r["Specs"]
        out.append({"i": i, "why": why, "buy": buy, "rmb": rmb, "rate": rate, "supplier": r["Supplier"], "rec": json.loads(json.dumps({
            "item_code": code or name, "item_name": name, "specs": specs, "sku": "", "buying_price_rmb": rmb if rmb > 0 and rate > 0 else 0.0,
            "exchange_rate": rate if rmb > 0 and rate > 0 else 0.0, "buying_price_vnd": float(buy), "leadtime": r["Leadtime"],
            **quote_purchase_context(r, cust, orders, aliases)}, default=str))})
    return {"rows": out}

def newbuy_save(d):
    """Kiểm lại kho mới nhất, bỏ dòng đã có, chống trùng theo kho_sig -> danh sách dòng để web ghi vào crm_purchases."""
    _qm_stub.reset(); fresh = fetch_all_rows("crm_purchases"); payloads = {}
    for x in d.get("picks") or []:
        rec = dict(x["rec"], supplier_name=safe_str(x.get("supplier")), note=safe_str(d.get("note")))
        probe = {"Item code": rec["item_code"], "Item name": rec["item_name"], "Specs": rec["specs"], "SKU": rec.get("sku"), "Buying price(RMB)": rec["buying_price_rmb"],
                 "Exchange rate": rec["exchange_rate"], "Buying price(VND)": rec["buying_price_vnd"], "Supplier": rec["supplier_name"]}
        if not quote_buy_comparison(probe, fresh)[2]: payloads[json.dumps(kho_sig(rec), default=str)] = rec
    return {"rows": list(payloads.values())}

MODES = {"match": match, "newbuy": newbuy, "newbuy_save": newbuy_save}

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if not os.environ.get("GOOGLE_CLIENT_SECRET") or self.headers.get("x-key") != KEY:
            self.send_response(401); self.end_headers(); return
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))))
            out = json.dumps(MODES[d.get("mode") or "match"](d), ensure_ascii=False, default=str).encode()
            self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(out)
        except Exception as e:
            self.send_response(500); self.end_headers(); self.wfile.write(str(e)[:300].encode())
