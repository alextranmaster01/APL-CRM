"""Tab Quản lý PO – nhập PO mới: 🚀 Tải PO & Load Lịch Sử + cấu hình chi phí mặc định theo khách.

Hai khối này viết thẳng trong giao diện gốc (streamlit_tab_po.py) nên được chạy NGUYÊN VĂN bằng legacy_blocks
(đọc đúng các dòng gốc, bọc thành hàm với cùng khai báo `global` của tab):
- "3.2 LOGIC TỰ ĐỘNG LOAD CẤU HÌNH TỪ LỊCH SỬ": d_tax … d_pay theo báo giá gần nhất của khách.
- Thân nút "🚀 Tải PO & Load Lịch Sử": đọc file PO (Excel/CSV/PDF/Word/ảnh-OCR), khớp báo giá / Kho / PO NCC, dựng bảng po_main_df.
"""
import base64

from legacy_blocks import compile_block, find_if_body, find_stmt_range
from legacy_loader import LOCK, legacy

TAB = "streamlit_tab_po.py"
APP = ("load_data", "is_epe_customer", "vat_opt", "read_po_file", "po_read_quote_history", "po_read_matching_rows", "po_customer_quote_history",
       "build_alias_index", "lookup_sku", "kho_row_date", "kho_buy_vnd", "parse_date", "to_float", "safe_str", "po_register_key", "order_line_key",
       "match_quote_line", "quote_item_key", "clean_po_items", "clear_po_outputs", "po_file_date", "PH", "fmt_num", "norm_key", "CAT_COL",
       "PRODUCT_CATS", "guess_category", "LOGO_COL", "DECL_COL", "TAX_PCT_COL", "PO_REPLACEMENT_COL", "po_stock_match", "fetch_all_rows", "vn_now")
TAB_FUNCS = ("bg_unit", "bg_total", "get_history_config", "get_deep_history_info", "po_history_stock_supplier", "kho_latest_buy",
             "po_ncc_buy_rows", "bump_po_editor", "local_parse_money")
_ready = False


def ensure():
    global _ready
    with LOCK:
        if not _ready:
            import legacy_po
            legacy_po.ensure()
            lg = legacy()
            lg.load_app(*APP)
            lg.load_tab(TAB, *TAB_FUNCS)
            _ready = True
        return legacy().ns


def _defaults_fn():
    s, e = find_stmt_range(TAB, "d_tax, d_end, d_buy, d_vat, d_mgmt, d_pay =", "df_hist_c = load_data")
    return compile_block(TAB, s, e, "_wg_po_defaults")


def _load_fn():
    s, e = find_if_body(TAB, "Tải PO & Load Lịch Sử")
    return compile_block(TAB, s, e, "_wg_po_load")


def defaults(customer):
    ns = ensure()
    with LOCK:
        ns["cust_name"] = (customer or "").strip()
        _defaults_fn()()
        return {k: float(ns[k]) for k in ("d_tax", "d_end", "d_buy", "d_vat", "d_mgmt", "d_pay")}


def load(body):
    """body: customer, po_no, po_date, files [{name, data(base64), type}], cfg {tax,end,buy,vat,mgmt,pay} (ô Cấu hình chi phí)."""
    from datetime import datetime
    import legacy_po
    ns = ensure()
    with LOCK:
        legacy_po._setup(ns, dict(body, rows=[]))   # người dùng, ngày PO, file upload, cust_db … như tab gốc
        ss = ns["st"].session_state
        cust_db = ns["cust_db"]
        cust_list = cust_db["short_name"].astype(str).tolist() if not cust_db.empty and "short_name" in cust_db.columns else []
        cfg = body.get("cfg") or {}
        d = defaults(body.get("customer")) if not cfg else {}
        g = {k: float(cfg.get(k, d.get("d_" + k, 0.0))) for k in ("tax", "end", "buy", "vat", "mgmt", "pay")}
        ns.update(cust_list=cust_list, _fq=None, g_tax=g["tax"], g_end=g["end"], g_buy=g["buy"], g_vat=g["vat"], g_mgmt=g["mgmt"], g_pay=g["pay"])
        for k in ("_pending_po_no", "_pending_po_date", "_pending_po_cust", "_po_load_msgs", "_po_load_batch", "_po_load_buy_choices"): ss.pop(k, None)
        ss["po_main_df"] = None
        import legacy_po as LP
        with LP._capture(ns) as msgs:
            _load_fn()()
        df = ss.get("po_main_df")
        out = {"ok": df is not None and not getattr(df, "empty", True), "messages": msgs + [{"kind": "info", "text": m} for m in ss.get("_po_load_msgs") or []],
               "po_no": ss.get("_pending_po_no") or body.get("po_no") or "", "customer": ss.get("_pending_po_cust") or body.get("customer") or "",
               "po_date": (ss.get("_pending_po_date").strftime("%d/%m/%Y") if hasattr(ss.get("_pending_po_date"), "strftime") else body.get("po_date")),
               "batch": ss.get("_po_load_batch") or None, "buy_choices": ss.get("_po_load_buy_choices") or [], "cfg": g}
        return df, out
