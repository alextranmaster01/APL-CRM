"""Tab Báo giá – các nút còn lại, chạy NGUYÊN VĂN khối gốc qua legacy_blocks (không chép tay):
- 🔍 Matching (3 Biến Tuyệt Đối) sau Upload RFQ (Excel / CSV / PDF / Ảnh).
- 🔢 Số tự động (suggest_quote_no – hàm lồng gốc).
- ＋ KH mới / 💾 Lưu khách hàng (thân `if save_customer:` gốc).
Bảng làm việc qua st.session_state.quote_df như tab gốc; thông báo st.* thu lại.
"""
import base64

from legacy_blocks import compile_block, find_if_body
from legacy_loader import LOCK, legacy

TAB = "streamlit_tab_quote.py"
TAB_FUNCS = ("make_quote_row", "line_vat_default", "build_master_index", "note_similar", "find_in_master", "note_buy_options", "link_quote_df",
             "recalculate_quote_logic", "suggest_quote_no", "sim_line_key", "local_parse_money", "bump_editor")
APP = ("load_data", "quote_read_file", "rfq_auto_header", "price_history_index", "find_old_price", "fmt_dmy", "fetch_all_rows", "pay_term_error",
       "db_insert", "customer_info", "safe_str", "to_float", "norm_key", "vn_now", "audit_flush")
_ready = False


def ensure():
    global _ready
    with LOCK:
        if not _ready:
            import legacy_match, legacy_save
            legacy_match.ensure(); legacy_save.ensure()
            lg = legacy()
            lg.load_app(*APP)
            lg.load_tab(TAB, *TAB_FUNCS)
            _ready = True
        return legacy().ns


def _setup(ns, body):
    """Biến của tab Báo giá như lúc người dùng đang soạn (cust_name, quote_no, entity, params, cust_db, cust_opts…)."""
    import legacy_match, legacy_save
    if body.get("user"): legacy_save._as_user(ns, body.get("user"))
    ss = legacy_match._setup(ns, body)
    cust_db = ns["cust_db"]
    ns.update(entity=body.get("entity", ""),
              cust_opts=[""] + (cust_db["short_name"].astype(str).tolist() if not cust_db.empty and "short_name" in cust_db.columns else []))
    return ss


def rfq_match(body):
    """body: file {name, data(base64)}, append (➕ Thêm vào bảng đang làm), rows (bảng đang làm), customer, quote_no, entity, params."""
    import legacy_match, legacy_po
    ns = ensure()
    with LOCK:
        ss = _setup(ns, body)
        f = body.get("file") or {}
        rfq = legacy_po._Upload(f.get("name", "rfq.xlsx"), base64.b64decode((f.get("data") or "").split(",", 1)[-1]), f.get("type", ""))
        for k in ("_q_buyopt", "_buyopt_decided", "_q_phhist", "_q_match_msg", "_pending_q_cust", "quote_msg", "_q_sim", "_simkho_decided", "_oldpx_decided"):
            ss.pop(k, None)
        ss["quote_df"] = legacy_match._frame(body.get("rows")) if body.get("append") else legacy_match._frame([])
        ns.update(rfq=rfq, rfq_append=bool(body.get("append")))
        s, e = find_if_body(TAB, "Matching (3 Biến")
        with legacy_match._capture(ns) as msgs:
            compile_block(TAB, s, e, "_wg_rfq_match")()
        df = ss["quote_df"]
        opt_map = ss.get("_q_buyopt") or {}
        options = {}
        for i, r in enumerate(df.to_dict("records")):
            lk = ns["sim_line_key"](r.get("Item code"), r.get("Item name"), r.get("Specs"))
            if lk in opt_map: options[str(i)] = {"lk": lk, "options": opt_map[lk]}
        for k in ("_q_match_msg", "quote_msg"):
            if ss.get(k): msgs.append({"kind": "success" if k == "_q_match_msg" else "warning", "text": ss[k]})
        return df, {"options": options, "messages": msgs, "customer": ss.get("_pending_q_cust") or "",
                    "code_labels": ss.get("quote_code_labels") or []}


def auto_number():
    ns = ensure()
    with LOCK:
        return ns["suggest_quote_no"]()


def new_customer(body):
    import legacy_match
    ns = ensure()
    with LOCK:
        ss = _setup(ns, dict(body, customer=""))
        ns.update(nk_short=str(body.get("short") or ""), nk_name=str(body.get("name") or ""), nk_term=str(body.get("term") or "30"))
        ss.pop("_pending_q_cust", None)
        s, e = find_if_body(TAB, "save_customer")
        with legacy_match._capture(ns) as msgs:
            compile_block(TAB, s, e, "_wg_new_customer")()
        ns["audit_flush"]()
        saved = ss.get("_pending_q_cust")
        return {"ok": bool(saved), "customer": saved or "", "messages": msgs}
