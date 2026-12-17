"""Hải quan & thuế NK cho Web Grid – chỉ gọi hàm gốc:
- customs_fill (streamlit_app.py): English name for customs / Tên VAT ô trống -> bảng gốc crm_customs_names theo mã hàng
  (tab Báo giá dòng ~2019, tab PO dòng ~956) + Leadtime trống -> LEADTIME_DEFAULT (tab Báo giá dòng ~2020).
- Gợi ý mã HS: erp_hs_suggest.candidates(text, saved, crm_customs_lines, crm_import_data) như tab PO (dòng ~1025–1031).
- Lãi báo giá ↔ Lãi HQ của PO: erp_customs_profit.po_view (+ % đã lưu: _hq_rates/saved_rates, rate_for, tax_for) như erp_customs_valuation._profit_preview.
"""
from legacy_loader import LOCK, legacy

APP = ("customs_fill", "customs_names", "customs_key", "LEADTIME_DEFAULT", "fetch_all_rows", "_hq_rates", "_hq_hist", "safe_str")
_ready = False


def ensure():
    global _ready
    with LOCK:
        if not _ready:
            legacy().load_app(*APP)
            _ready = True
        return legacy().ns


def fill(rows, leadtime=True):
    import pandas as pd
    ns = ensure()
    with LOCK:
        df = pd.DataFrame(rows or [])
        if df.empty: return df
        ns["customs_fill"](df)
        if leadtime and "Leadtime" not in df.columns: df["Leadtime"] = ""   # bảng báo giá gốc luôn có cột Leadtime
        if leadtime and "Leadtime" in df.columns:   # như tab Báo giá gốc: ô trống -> mặc định 2-4WKS
            s = ns["safe_str"]
            df["Leadtime"] = df["Leadtime"].apply(lambda v: s(v) if s(v) not in ("", "None", "nan") else ns["LEADTIME_DEFAULT"])
        return df


def hs_suggest(text, code="", name=""):
    import erp_hs_suggest as HS
    ns = ensure()
    with LOCK:
        saved = ns["customs_names"]().get(ns["customs_key"](code, name)) if (code or name) else None
        return HS.candidates(text, saved, ns["fetch_all_rows"]("crm_customs_lines"), ns["fetch_all_rows"]("crm_import_data"))


def po_hq(customer, po):
    import erp_customs_profit as CP
    ns = ensure()
    with LOCK:
        hist = [h for h in ns["fetch_all_rows"]("crm_shared_history")
                if CP._k(h.get("customer")) == CP._k(customer) and CP._k(h.get("quote_no")) == CP._k(po)]
        rates = ns["_hq_rates"]()
        rate = CP.rate_for(rates, customer, po)   # None = M theo dòng / mặc định 5%
        items = CP.po_items(hist)
        taxes = {CP._k(i.get("Item code")): t for i in items if (t := CP.tax_for(rates, customer, po, i)) is not None}
        rows, tot = CP.po_view(hist, customer, po, rate=rate, taxes=taxes or None)
        theory = sum(float(CP._d(h.get("profit_vnd"))) for h in hist)
        net = sum(float(CP._d(h.get("profit_vnd"))) for h in ns["_hq_hist"](hist))   # Net Profit dùng chung mọi tab tổng hợp
        return {"rows": rows, "total": tot, "rate": float(rate) if rate is not None else None, "saved": rate is not None,
                "profit_theory": theory, "profit_hq": net}
