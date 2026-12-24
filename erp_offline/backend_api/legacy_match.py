"""Khớp giá / lịch sử giá item của Tab Báo giá.

- Khớp: chạy NGUYÊN VĂN hàm lồng `match_working_quote()` của streamlit_tab_quote.py (Kho + erp_price_history: Kho / PO NCC / Lịch sử BG,
  giá đã báo cho khách, phương án giá mua cần xác nhận ⚖️). Bảng làm việc truyền qua st.session_state như tab gốc.
- Áp giá đã chọn / Không lấy giá kho: khối nút "✅ Áp giá đã chọn" / "Không lấy giá kho – giữ giá đang nhập" (streamlit_tab_quote.py ~2304–2336)
  viết thẳng trong giao diện -> chép từng lệnh, gọi đúng hàm gốc (kho_buy_vnd, quote_set_stock, kho_row_date, quote_calculate…).
Thông báo st.warning / st.toast của hàm gốc được thu lại trả cho Web Grid.
"""
import contextlib

from legacy_loader import LOCK, legacy

TAB = ("match_working_quote", "recalculate_quote_logic", "local_parse_money", "bump_editor", "sim_line_key")
APP = ("kho_buy_vnd", "kho_row_date", "quote_set_stock", "safe_str", "to_float", "is_true", "LEADTIME_DEFAULT",
       "customer_info", "supplier_options", "load_data")

_SRC = r'''
def _wg_apply_buyopt(q, picks, opt_done):
    """picks: [(i, lk, o)] – chép khối '✅ Áp giá đã chọn'."""
    for i, lk, o in picks:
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
            q.at[i, "Cảnh báo"] += f" | Giá tham khảo đã chọn {o.get('_similarity')}% · {safe_str(o.get('_src'))} · Chứng từ {safe_str(o.get('_source_ref'))} · KH {safe_str(o.get('_source_customer'))} · SPECS {safe_str(o.get('_source_specs'))}"
        opt_done.add(lk)
    return recalculate_quote_logic(q, params)


def _wg_skip_buyopt(q, rows_idx):
    """Khối 'Không lấy giá kho – giữ giá đang nhập'."""
    for i in rows_idx:
        q.at[i, "Cảnh báo"] = " | ".join(w for w in safe_str(q.at[i, "Cảnh báo"]).split(" | ") if w and not w.startswith("⚖️"))
    return q
'''

_ready = False


def ensure():
    global _ready
    with LOCK:
        if not _ready:
            lg = legacy()
            lg.load_app(*APP)
            lg.load_tab("streamlit_tab_quote.py", *TAB)
            exec(compile(_SRC, "legacy_match.py<webgrid>", "exec"), lg.ns)
            _ready = True
        return legacy().ns


@contextlib.contextmanager
def _capture(ns):
    """Thu st.warning / st.error / st.toast / st.success / st.info của hàm gốc thành danh sách thông báo."""
    st = ns["st"]; msgs = []; saved = {}
    for name in ("warning", "error", "toast", "success", "info"):
        saved[name] = getattr(st, name)
        setattr(st, name, (lambda kind: (lambda body="", *a, **k: msgs.append({"kind": kind, "text": str(body)})))(name))
    try: yield msgs
    finally:
        for name, f in saved.items(): setattr(st, name, f)


def _setup(ns, body):
    params = dict(body.get("params") or {})
    cust = (body.get("customer") or "").strip()
    ns.update(params=params, cust_name=cust, quote_no=str(body.get("quote_no") or ""),
              customer_code=ns["safe_str"](ns["customer_info"](cust).get("cust_code")) if cust else "",
              cust_db=ns["load_data"]("crm_customers"))   # như tab gốc dòng 1282: cust_db = load_data("crm_customers")
    ss = ns["st"].session_state
    ss["_q_costs_active"] = params
    return ss


BASE_COLS = ("No", "Item code", "Item name", "Specs", "Supplier", "Leadtime", "Cảnh báo")   # bảng báo giá gốc luôn có các cột này (make_quote_row)


def _frame(rows):
    import pandas as pd
    q = pd.DataFrame(rows or [])
    for c in BASE_COLS:
        if c not in q.columns: q[c] = ""
    return q


def match(body):
    import pandas as pd
    ns = ensure()
    with LOCK:
        ss = _setup(ns, body)
        for k in ("_q_buyopt", "_buyopt_decided", "_q_phhist", "_q_match_msg"): ss.pop(k, None)
        ss["quote_df"] = _frame(body.get("rows"))
        with _capture(ns) as msgs:
            ns["match_working_quote"]()
        df = ss["quote_df"]
        opt_map, done = ss.get("_q_buyopt") or {}, ss.get("_buyopt_decided") or set()
        options = {}
        for i, r in enumerate(df.to_dict("records")):
            lk = ns["sim_line_key"](r.get("Item code"), r.get("Item name"), r.get("Specs"))
            if lk in opt_map and lk not in done: options[str(i)] = {"lk": lk, "options": opt_map[lk]}
        if ss.get("_q_match_msg"): msgs.append({"kind": "success", "text": ss["_q_match_msg"]})
        return df, options, (ss.get("_q_phhist") or {}), msgs


def apply_options(body):
    """body: rows, picks [{row: i, option: {...}}], skip: [i] (giữ giá đang nhập)."""
    import pandas as pd
    ns = ensure()
    with LOCK:
        _setup(ns, body)
        q = _frame(body.get("rows"))
        done = set()
        if body.get("skip"):
            q = ns["_wg_skip_buyopt"](q, [int(i) for i in body["skip"]])
        picks = [(int(p["row"]), ns["sim_line_key"](q.at[int(p["row"]), "Item code"] if "Item code" in q else "",
                                                     q.at[int(p["row"]), "Item name"] if "Item name" in q else "",
                                                     q.at[int(p["row"]), "Specs"] if "Specs" in q else ""), p["option"]) for p in body.get("picks") or []]
        if picks:
            q = ns["_wg_apply_buyopt"](q, picks, done)
        return q, [f"Đã áp giá cho {len(picks)} dòng"] if picks else []


def suppliers(extra=()):
    ns = ensure()
    with LOCK:
        return ns["supplier_options"](extra)
