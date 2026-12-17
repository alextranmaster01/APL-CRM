"""APL-CRM/ERP – Backend API (Chặng 1).

FastAPI bọc NGUYÊN VĂN các hàm nghiệp vụ của mã Streamlit gốc (E:\\LOCAL SERVER\\frontend – chỉ đọc).
Mọi công thức (thuế TNDN có/không hoá đơn đầu vào, tỷ giá, chiết khấu/Nego, GAP, lợi nhuận, xuất Excel/PDF/Drive)
chạy đúng hàm Python gốc qua legacy_loader – file này chỉ chuyển JSON <-> tham số và trả kết quả.

Chạy:  E:\\LOCAL SERVER\\venv\\Scripts\\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000   (trong thư mục backend_api)
Tài liệu API tự sinh: http://127.0.0.1:8000/docs
"""
from __future__ import annotations

import base64
import datetime as _dt
import io
import json
import logging
import os
from pathlib import Path
from typing import Any, Optional

import pandas as pd
from fastapi import Body, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

logging.getLogger("streamlit").setLevel(logging.ERROR)
for _n in ("streamlit.runtime.scriptrunner_utils.script_run_context", "streamlit.runtime.caching.cache_data_api",
           "streamlit.runtime.state.session_state_proxy"):
    logging.getLogger(_n).setLevel(logging.ERROR)

from legacy_loader import FRONTEND, LOCK, legacy  # noqa: E402

# secrets.toml của app gốc (đọc, không sửa) – chỉ cần cho Google Drive / template từ Drive
SECRETS = FRONTEND / ".streamlit" / "secrets.toml"
try:
    from streamlit import config as _st_config
    if SECRETS.exists(): _st_config.set_option("secrets.files", [str(SECRETS)])
except Exception:
    pass

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
PDF = "application/pdf"

# ---------------------------------------------------------------------------------------------------------------
# Nhóm hàm gốc (nạp 1 lần lúc khởi động; Drive nạp khi cần vì phải kết nối Google/DB như app gốc)
# ---------------------------------------------------------------------------------------------------------------
APP_CALC = ("quote_calculate", "estimate_after_tax", "quote_cit_rate", "quote_service_tax_addback", "quote_sell_price",
            "quote_nego_save", "quote_nego_load", "quote_vat_out", "quote_import_cost", "quote_formula_values", "line_param",
            "eval_cell_formula", "parse_formula", "is_cell_formula", "quote_ap_missing", "ap_over_rows", "quote_low_margin_rows",
            "quote_buy_for_stock", "kho_buy_vnd", "quote_row_active", "parse_number", "to_float", "fmt_num", "calc_eta",
            "leadtime_days", "safe_math_eval", "vat_opt", "CIT_DEFAULT", "NONDEDUCT_OPTS", "NONDEDUCT_DEFAULT", "HQ_PCT_DEFAULT",
            "LINE_PARAM_COLS", "QUOTE_PRICE_VARS", "TAX_PCT_COL", "HQ_M_COL", "HQ_R_COL", "NEGO_COL", "LIST_COL")
APP_EXPORT = ("fill_entity_quote", "fill_supplier_po", "build_po_standard_wb", "xlsx_to_pdf", "xlsx_bytes", "find_soffice",
              "excel_print_setup", "po_profit_actual")
TAB_PO = ("recalculate_po_logic_final", "po_line_calc", "po_quote_check", "po_row_pct", "PO_PCT")
TAB_QUOTE = ("local_eval_formula",)
APP_DB = ("_cost_snapshot", "cost_lock_until")      # đọc DB bằng hàm gốc (fetch_all_rows...) – nạp khi cần
APP_DRIVE = ("template_bytes", "download_from_drive", "upload_to_drive_structured", "drive_health", "get_drive_service")

_drive_ready = False


def L():
    return legacy().ns


def _boot():
    lg = legacy()
    lg.load_app(*APP_CALC)
    lg.load_app(*APP_EXPORT)
    lg.load_tab("streamlit_tab_po.py", *TAB_PO)
    lg.load_tab("streamlit_tab_quote.py", *TAB_QUOTE)


_db_ready = False


def _db():
    global _db_ready
    with LOCK:
        if not _db_ready:
            legacy().load_app(*APP_DB)
            _db_ready = True
    return L()


def _drive():
    global _drive_ready
    with LOCK:
        if not _drive_ready:
            legacy().load_app(*APP_DRIVE)
            _drive_ready = True
    return L()


# ---------------------------------------------------------------------------------------------------------------
# Chuyển đổi dữ liệu (không đụng công thức)
# ---------------------------------------------------------------------------------------------------------------
def _jsonable(obj):
    """DataFrame/numpy/NaN -> JSON chuẩn (NaN/Inf -> null)."""
    if isinstance(obj, pd.DataFrame):
        return json.loads(obj.to_json(orient="records", date_format="iso", force_ascii=False, default_handler=str))
    return json.loads(json.dumps(obj, default=_default, ensure_ascii=False).replace("NaN", "null"))


def _default(o):
    try:
        import numpy as np
        if isinstance(o, np.generic): return o.item()
        if isinstance(o, np.ndarray): return o.tolist()
    except Exception:
        pass
    if isinstance(o, (_dt.date, _dt.datetime)): return o.isoformat()
    if isinstance(o, (set, tuple)): return list(o)
    if isinstance(o, bytes): return base64.b64encode(o).decode()
    return str(o)


def _df(rows):
    if rows is None: rows = []
    if not isinstance(rows, list): raise HTTPException(422, "rows phải là danh sách dòng (list[dict])")
    return pd.DataFrame(rows)


def _date(v):
    if isinstance(v, str) and v:
        try: return _dt.date.fromisoformat(v[:10])
        except ValueError: return v
    return v


def _b64(s: Optional[str]):
    if not s: return None
    if "," in s and s.strip().startswith("data:"): s = s.split(",", 1)[1]
    return base64.b64decode(s)


def _file(data: bytes, name: str, fmt: str = "xlsx"):
    if fmt == "pdf":
        with LOCK:
            pdf = L()["xlsx_to_pdf"](data)
        if not pdf:
            raise HTTPException(503, "Không đổi được sang PDF: máy chủ chưa cài LibreOffice (soffice). Hàm gốc xlsx_to_pdf trả None – "
                                     "cài LibreOffice vào C:\\Program Files\\LibreOffice rồi gọi lại, hoặc dùng format=xlsx.")
        return Response(pdf, media_type=PDF, headers={"Content-Disposition": f'attachment; filename="{Path(name).stem}.pdf"'})
    return Response(data, media_type=XLSX, headers={"Content-Disposition": f'attachment; filename="{Path(name).stem}.xlsx"'})


def _template(template_b64, template_name):
    data = _b64(template_b64)
    if data: return data
    if template_name:
        with LOCK:
            data = _drive()["template_bytes"](template_name)
        if data: return data
        raise HTTPException(404, f"Không tải được template '{template_name}' (Master data › Template / Google Drive)")
    raise HTTPException(422, "Cần template_b64 (file .xlsx mẫu, base64) hoặc template_name (vd QUOTE-APL)")


# ---------------------------------------------------------------------------------------------------------------
app = FastAPI(title="APL-CRM/ERP Backend API", version="1.0.0",
              description="Bọc nguyên văn hàm nghiệp vụ Python gốc của APL-CRM (Streamlit) thành REST API.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])
# 04/12: chạy nhiều tiến trình (uvicorn --workers N) – lệnh GHI vẫn lần lượt qua 1 cửa chung mọi tiến trình (webgrid_gate.py)
from webgrid_gate import WriteGateMiddleware  # noqa: E402
app.add_middleware(WriteGateMiddleware)


@app.on_event("startup")
def _startup():
    _boot()


@app.exception_handler(ValueError)
async def _value_error(_, exc: ValueError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


# 30/11 Chống ghi đè: người khác vừa lưu chứng từ / dòng này -> 409 Conflict (không ghi gì) – xem occ.py
import occ  # noqa: E402
from inventory_master_preview import router as inventory_master_preview_router

app.include_router(inventory_master_preview_router)
from master_sku_delta import router as master_sku_delta_router
app.include_router(master_sku_delta_router)
from inventory_master_delta import router as inventory_master_delta_router
app.include_router(inventory_master_delta_router)
from phase_one_batches import router as phase_one_batches_router
app.include_router(phase_one_batches_router)
from phase_one_grid import router as phase_one_grid_router
app.include_router(phase_one_grid_router)
from phase_two import router as phase_two_router
app.include_router(phase_two_router)


@app.exception_handler(occ.Conflict)
async def _conflict(_, exc: occ.Conflict):
    return JSONResponse(status_code=409, content=_jsonable(exc.payload()))


@app.post("/api/doc/version", tags=["Lưu dữ liệu"])
def doc_version(body: dict = Body(..., examples=[{"kind": "po", "customer": "4P", "number": "PO1"}])):
    """Phiên bản hiện tại (xmin của PostgreSQL) của 1 PO / báo giá + bảng chi tiết đã lưu (full_data) + phiên bản từng dòng.
    Web Grid đọc lúc mở chứng từ, gửi lại `base_version` (+ `changes` theo dòng) khi bấm Lưu."""
    kind = body.get("kind")
    if kind not in occ.DOC_TABLES: raise HTTPException(422, "kind phải là po / quote")
    with LOCK:
        return _jsonable(occ.public_state(kind, body.get("customer", ""), body.get("number", "")))


# ----- Hệ thống -----
@app.get("/api/health", tags=["Hệ thống"])
def health():
    lg = legacy()
    return {"ok": True, "frontend": str(FRONTEND), "legacy_functions": len(lg.sources), "drive_loaded": _drive_ready,
            "pdf_engine": L()["find_soffice"]() or None, "skipped_statements": len(lg.skipped)}


@app.get("/api/legacy/functions", tags=["Hệ thống"])
def legacy_functions():
    """Hàm / hằng số gốc đã nạp và vị trí trong file gốc (file:dòng)."""
    lg = legacy()
    return {"functions": dict(sorted(lg.sources.items())), "skipped": lg.skipped}


@app.get("/api/config/defaults", tags=["Hệ thống"])
def config_defaults():
    ns = L()
    return {"CIT_DEFAULT": ns["CIT_DEFAULT"], "NONDEDUCT_OPTS": ns["NONDEDUCT_OPTS"], "NONDEDUCT_DEFAULT": ns["NONDEDUCT_DEFAULT"],
            "HQ_PCT_DEFAULT": ns["HQ_PCT_DEFAULT"], "LINE_PARAM_COLS": ns["LINE_PARAM_COLS"], "QUOTE_PRICE_VARS": ns["QUOTE_PRICE_VARS"],
            "TAX_PCT_COL": ns["TAX_PCT_COL"], "HQ_M_COL": ns["HQ_M_COL"], "HQ_R_COL": ns["HQ_R_COL"], "NEGO_COL": ns["NEGO_COL"],
            "LIST_COL": ns["LIST_COL"], "PO_PCT": ns["PO_PCT"]}


# ----- Báo giá -----
@app.post("/api/quote/calculate", tags=["Báo giá"])
def quote_calculate(body: dict = Body(..., examples=[{
        "rows": [{"Item code": "X1", "Item name": "Valve", "Specs": "DN15", "Q'ty": "2", "Buying price(RMB)": "100",
                  "Exchange rate": "3600", "AP price(VND)": "500000", "Unit price(VND)": "550000"}],
        "params": {"end": 5, "buy": 3, "tax": 5, "vat": 10, "pay": 30, "mgmt": 2, "trans": 0, "rate": 0, "cit": 20,
                   "round_step": 0, "hqm": 5, "vatr": 0, "cit_on_sales": False, "cit_on_profit": False, "nego": False},
        "nondeduct": ["GAP", "End user", "Buyer"], "target_pct": 10}])):
    """Tính lại bảng báo giá bằng `quote_calculate` gốc + tổng hợp thuế TNDN `estimate_after_tax` + các kiểm tra liên động.

    TNDN: hàng mới -> `nondeduct` (chi không hoá đơn); dịch vụ: `params.cit_on_sales=true` (KHÔNG có hoá đơn đầu vào: TNDN trên doanh thu)
    hoặc `params.cit_on_profit=true` (CÓ hoá đơn đầu vào: TNDN trên lãi)."""
    ns = L(); params = dict(body.get("params") or {})
    nondeduct = body.get("nondeduct", ns["NONDEDUCT_DEFAULT"])
    with LOCK:
        out = ns["quote_calculate"](_df(body.get("rows")), params)
        records = out.to_dict("records") if out is not None and not out.empty else []
        summary = ns["estimate_after_tax"](records, params.get("cit", ns["CIT_DEFAULT"]), nondeduct,
                                           params.get("cit_on_sales", False), params.get("cit_on_profit", False))
        checks = {"ap_over_rows": ns["ap_over_rows"](out) if records else [],
                  "ap_missing_rows": ns["quote_ap_missing"](records),
                  "low_margin_rows": ns["quote_low_margin_rows"](out, float(body.get("target_pct", 10))) if records else []}
    revenue = sum(ns["parse_number"](r.get("Total price(VND)"), 0) for r in records)
    return {"rows": _jsonable(out if records else []), "summary": _jsonable(dict(summary, revenue=revenue)), "checks": _jsonable(checks)}


@app.post("/api/quote/after-tax", tags=["Báo giá"])
def quote_after_tax(body: dict = Body(..., examples=[{"rows": [], "cit_pct": 20, "nondeduct": ["GAP", "End user", "Buyer"],
                                                      "cit_on_sales": False, "cit_on_profit": False}])):
    """Lãi sau thuế TNDN (`estimate_after_tax` gốc) cho các dòng ĐÃ tính (báo giá hoặc PO)."""
    ns = L()
    with LOCK:
        r = ns["estimate_after_tax"](body.get("rows") or [], body.get("cit_pct", ns["CIT_DEFAULT"]),
                                     body.get("nondeduct", ns["NONDEDUCT_DEFAULT"]), body.get("cit_on_sales", False),
                                     body.get("cit_on_profit", False))
    return _jsonable(r)


@app.post("/api/quote/nego/save", tags=["Báo giá"])
def quote_nego_save(body: dict = Body(..., examples=[{"rows": [], "params": {"nego": True}}])):
    """Chiết khấu/Nego trước khi lưu (`quote_nego_save`): Unit price = giá Nego, giá trước giảm -> List price."""
    with LOCK:
        return {"rows": _jsonable(L()["quote_nego_save"](body.get("rows") or [], body.get("params") or {}))}


@app.post("/api/quote/nego/load", tags=["Báo giá"])
def quote_nego_load(body: dict = Body(..., examples=[{"rows": []}])):
    """Mở lại báo giá đã lưu có Nego (`quote_nego_load`)."""
    with LOCK:
        out = L()["quote_nego_load"](_df(body.get("rows")))
    return {"rows": _jsonable(out)}


@app.post("/api/quote/sell-price", tags=["Báo giá"])
def quote_sell_price(body: dict = Body(..., examples=[{"row": {"Unit price(VND)": 100000, "Nego price(VND)": 95000}, "params": {"nego": True}}])):
    """Giá bán thực 1 dòng (`quote_sell_price`) + % VAT ghi báo giá (`quote_vat_out`)."""
    ns = L(); p = body.get("params") or {}
    return {"sell_price": ns["quote_sell_price"](body.get("row") or {}, p), "vat_out": ns["quote_vat_out"](p)}


@app.post("/api/quote/checks", tags=["Báo giá"])
def quote_checks(body: dict = Body(..., examples=[{"rows": [], "target_pct": 10}])):
    """Kiểm tra liên động trên dòng ĐÃ tính: AP > giá bán, thiếu AP, lãi dưới mục tiêu, dòng có dữ liệu."""
    ns = L(); rows = body.get("rows") or []; df = _df(rows)
    with LOCK:
        return _jsonable({"ap_over_rows": ns["ap_over_rows"](df) if rows else [],
                          "ap_missing_rows": ns["quote_ap_missing"](rows),
                          "low_margin_rows": ns["quote_low_margin_rows"](df, float(body.get("target_pct", 10))) if rows else [],
                          "active_rows": [i + 1 for i, r in enumerate(rows) if ns["quote_row_active"](r)]})


# ----- Công thức ô / tiện ích số -----
@app.post("/api/formula/eval", tags=["Công thức"])
def formula_eval(body: dict = Body(..., examples=[{"formula": "=BUY*1.2", "vars": {"BUY": 100000}}])):
    """Công thức trong ô kiểu Excel (`eval_cell_formula`): None = không hợp lệ / thiếu biến."""
    return {"value": L()["eval_cell_formula"](body.get("formula"), body.get("vars") or {})}


@app.post("/api/formula/parse", tags=["Công thức"])
def formula_parse(body: dict = Body(..., examples=[{"formula": "=AP*0.9", "buying_price": 100000, "ap_price": 150000}])):
    """Bộ đọc công thức cũ (`parse_formula`)."""
    return {"value": L()["parse_formula"](body.get("formula"), body.get("buying_price", 0), body.get("ap_price", 0))}


@app.post("/api/formula/quote-tab", tags=["Công thức"])
def formula_quote_tab(body: dict = Body(..., examples=[{"formula": "=RMB*3650*1.3", "buy": 0, "ap": 0, "rmb": 100}])):
    """Bộ đọc công thức của Tab Báo giá (`local_eval_formula` trong streamlit_tab_quote.py): BUY / AP / RMB, x × : ÷ %."""
    with LOCK:
        return {"value": L()["local_eval_formula"](body.get("formula"), body.get("buy", 0), body.get("ap", 0), body.get("rmb", 0.0))}


@app.post("/api/utils/parse-number", tags=["Công thức"])
def parse_number(body: dict = Body(..., examples=[{"values": ["500.000", "1,5tr", "12,5", "(5,000)"]}])):
    """Đọc số kiểu Việt Nam (`parse_number`) + định dạng (`fmt_num`)."""
    ns = L()
    vals = body.get("values") if isinstance(body.get("values"), list) else [body.get("value")]
    nums = [ns["parse_number"](v, body.get("default", 0.0)) for v in vals]
    return {"values": nums, "formatted": [ns["fmt_num"](n) for n in nums]}


@app.post("/api/utils/eta", tags=["Công thức"])
def eta(body: dict = Body(..., examples=[{"order_date": "29/11/2026", "leadtime": "2-3 weeks"}])):
    """Ngày dự kiến (`calc_eta`) và số ngày leadtime (`leadtime_days`)."""
    ns = L()
    return _jsonable({"eta": ns["calc_eta"](body.get("order_date"), body.get("leadtime")),
                      "leadtime_days": ns["leadtime_days"](body.get("leadtime"))})


# ----- Tỷ giá / giá mua -----
@app.post("/api/fx/buy-price", tags=["Tỷ giá"])
def fx_buy_price(body: dict = Body(..., examples=[{"row": {"Buying price(RMB)": 100, "Exchange rate": 3600}, "configured_rate": 0}])):
    """Quy đổi giá mua RMB <-> VND theo tỷ giá (`quote_buy_for_stock`) và giá mua VND của dòng kho (`kho_buy_vnd`)."""
    ns = L(); row = body.get("row") or {}
    rmb, rate, vnd = ns["quote_buy_for_stock"](row, body.get("configured_rate", 0))
    kho = body.get("stock_row")
    return {"rmb": rmb, "rate": rate, "vnd": vnd, "stock_vnd": ns["kho_buy_vnd"](kho) if kho else None}


# ----- Quản lý PO -----
@app.post("/api/po/calculate", tags=["Quản lý PO"])
def po_calculate(body: dict = Body(..., examples=[{"rows": [{"No": 1, "Item code": "X1", "Q'ty": 2, "Buying price(VND)": 360000,
                                                             "AP price(VND)": 500000, "Unit price(VND)": 550000}],
                                                   "cit_pct": 20, "nondeduct": ["GAP", "End user", "Buyer"]}])):
    """Tính lại bảng PO bằng `recalculate_po_logic_final` gốc (Tab Quản lý PO; dòng có `_hidden_cfg` -> `po_line_calc` = công thức Báo giá)
    + TNDN `estimate_after_tax` + kiểm tra AP > giá bán."""
    ns = L()
    with LOCK:
        out = ns["recalculate_po_logic_final"](_df(body.get("rows")))
        recs = out.to_dict("records") if not out.empty else []
        recs_calc = [r for r in recs if str(r.get("No")) != "TOTAL"]
        tax = ns["estimate_after_tax"](recs_calc, body.get("cit_pct", ns["CIT_DEFAULT"]), body.get("nondeduct", ns["NONDEDUCT_DEFAULT"]))
        bad = ns["ap_over_rows"](out) if recs else []
    return {"rows": _jsonable(out), "summary": _jsonable(tax), "checks": {"ap_over_rows": bad}}


@app.post("/api/po/line-calc", tags=["Quản lý PO"])
def po_line_calc(body: dict = Body(..., examples=[{"row": {"Q'ty": 2, "Buying price(VND)": 360000, "AP price(VND)": 500000,
                                                           "Unit price(VND)": 550000, "_hidden_cfg": "{\"end\": 5, \"buy\": 3}"}}])):
    """1 dòng PO theo đúng công thức Báo giá (`po_line_calc`), kèm đối chiếu báo giá nguồn (`po_quote_check`)."""
    with LOCK:
        return _jsonable(L()["po_line_calc"](body.get("row") or {}))


@app.post("/api/po/quote-check", tags=["Quản lý PO"])
def po_quote_check(body: dict = Body(..., examples=[{"row": {"Báo giá nguồn": "Q1", "Giá báo giá(VND)": 550000, "Q'ty": 2},
                                                             "calculated": {"Unit price(VND)": 550000, "AP price(VND)": 500000, "Total price(VND)": 1100000}}])):
    """Đối chiếu dòng PO với lịch sử báo giá (`po_quote_check`)."""
    return {"result": L()["po_quote_check"](body.get("row") or {}, body.get("calculated") or {})}


@app.post("/api/po/row-pct", tags=["Quản lý PO"])
def po_row_pct(body: dict = Body(..., examples=[{"row": {}, "keys": ["end", "buy", "tax", "vat", "mgmt", "pay"]}])):
    """% chi phí đang dùng của 1 dòng PO (`po_row_pct`)."""
    ns = L(); row = body.get("row") or {}
    keys = body.get("keys") or [a for a, _, _ in ns["PO_PCT"]]
    with LOCK:
        return {k: ns["po_row_pct"](row, k, body.get("default", 0.0)) for k in keys}


# ----- Hải quan / Net profit (module gốc erp_customs_profit) -----
@app.post("/api/customs/import-cost", tags=["Hải quan"])
def customs_import_cost(body: dict = Body(..., examples=[{"total": 1100000, "row": {"Thuế NK %": 5, "VAT %": 10}}])):
    """Thuế NK & VAT NK chi phí 1 dòng (`quote_import_cost` -> `erp_customs_profit.import_cost`)."""
    duty, vat = L()["quote_import_cost"](body.get("total", 0), body.get("row") or {})
    return {"duty": duty, "vat_cost": vat}


@app.post("/api/customs/net-profit", tags=["Hải quan"])
def customs_net_profit(body: dict = Body(..., examples=[{"P": 1100000, "C": 720000, "T": 0.05, "M": 0.05, "V": 0.1, "R": 0, "E": 0}])):
    """Net Profit chốt 17/11 (`erp_customs_profit.net_profit`): D = P(1−M)/(1+T); Duty = D·T; VAT_Cost = (D+Duty)·V·(1−R)."""
    import erp_customs_profit as cp
    d = cp._d
    kw = {k: d(body[k]) for k in ("M", "K", "V", "R") if k in body}
    for k in ("E", "customer_cost", "D", "duty", "vat"):
        if body.get(k) is not None: kw[k] = d(body[k])
    return _jsonable({k: str(v) if hasattr(v, "as_tuple") else v
                      for k, v in _as_dict(cp.net_profit(d(body.get("P")), d(body.get("C")), d(body.get("T")), **kw)).items()})


def _as_dict(v):
    if isinstance(v, dict): return v
    if isinstance(v, (tuple, list)): return {f"v{i}": x for i, x in enumerate(v)}
    return {"value": v}


@app.post("/api/customs/item", tags=["Hải quan"])
def customs_item(body: dict = Body(..., examples=[{"item": {}, "rate": None, "t": None}])):
    """Chi tiết 1 dòng hàng theo giá khai HQ (`erp_customs_profit.item_detail`, `item_net`, `gap`, `hq_item`)."""
    import erp_customs_profit as cp
    it, rate, t = body.get("item") or {}, body.get("rate"), body.get("t")
    conv = lambda v: {k: (str(x) if hasattr(x, "as_tuple") else x) for k, x in v.items()} if isinstance(v, dict) else (str(v) if hasattr(v, "as_tuple") else v)
    return _jsonable({"detail": conv(cp.item_detail(it, rate, t)), "net": conv(cp.item_net(it, rate, t)),
                      "gap": conv(cp.gap(it, rate, t)), "hq": conv(cp.hq_item(it, rate, t))})


@app.post("/api/customs/saved-rates", tags=["Hải quan"])
def customs_saved_rates(body: dict = Body(..., examples=[{"lines": [{"customer": "ABC", "customer_po": "PO1", "item_code": "X1",
                                                                       "formula": "=SALE*(1-5%)/(1+3%)"}]}])):
    """% khai HQ đã lưu theo PO khách (`erp_customs_profit.saved_rates`). Khoá trả về dạng 'khách|PO[|mã hàng]'."""
    import erp_customs_profit as cp
    return _jsonable({"|".join(k): v for k, v in cp.saved_rates(body.get("lines") or []).items()})


@app.post("/api/customs/po-items", tags=["Hải quan"])
def customs_po_items(body: dict = Body(..., examples=[{"rows": []}])):
    """Dòng hàng (full_data) của các dòng crm_shared_history (`erp_customs_profit.po_items`)."""
    import erp_customs_profit as cp
    return {"items": _jsonable(cp.po_items(body.get("rows") or []))}


@app.post("/api/customs/with-hq", tags=["Hải quan"])
def customs_with_hq(body: dict = Body(..., examples=[{"hist": [], "rate": None, "lines": []}])):
    """Lãi theo HQ cho crm_shared_history (`erp_customs_profit.with_hq`); `lines` = crm_customs_valuation_lines để lấy % đã lưu."""
    import erp_customs_profit as cp
    rates = cp.saved_rates(body.get("lines") or []) if body.get("lines") else None
    return {"rows": _jsonable(cp.with_hq(body.get("hist") or [], body.get("rate"), rates))}


@app.post("/api/customs/po-view", tags=["Hải quan"])
def customs_po_view(body: dict = Body(..., examples=[{"hist": [], "customer": "ABC", "po": "PO1", "rate": None, "taxes": None}])):
    """Bảng item 1 PO khách: giá mua PO -> giá khai HQ + 2 mức lãi (`erp_customs_profit.po_view`)."""
    import erp_customs_profit as cp
    rows, tot = cp.po_view(body.get("hist") or [], body.get("customer", ""), body.get("po", ""), body.get("rate"), body.get("taxes"))
    return _jsonable({"rows": rows, "total": tot})


# ----- Lãi thực PO / Tính lại giá vốn (erp_cost_recalc) -----
@app.post("/api/po/profit-actual", tags=["Quản lý PO"])
def po_profit_actual(body: dict = Body(..., examples=[{"po": "PO1", "customer": "ABC", "hist": [], "sup_orders": [], "sup_pays": [],
                                                       "decls": [], "epe": False, "decl_lines": [], "expenses": []}])):
    """Lãi THỰC 1 PO khách (`po_profit_actual` gốc): giá vốn landed từng item, chi phí thực vs tạm tính."""
    with LOCK:
        r = L()["po_profit_actual"](body.get("po", ""), body.get("customer", ""), body.get("hist") or [], body.get("sup_orders") or [],
                                    body.get("sup_pays") or [], body.get("decls") or [], bool(body.get("epe")),
                                    body.get("decl_lines") or [], expenses=body.get("expenses") or [])
    return _jsonable(r)


def _keys(v):
    return {(str(k[0]), str(k[1])) for k in (v or [])}


def _pairs(d):
    return [{"customer": k[0], "po": k[1], **v} for k, v in d.items()]


@app.post("/api/cost-recalc/affected-pos", tags=["Tính lại giá vốn"])
def cr_affected(body: dict = Body(..., examples=[{"sup_orders": [], "supplier_pos": ["PO-NCC-1"], "customer_pos": []}])):
    """PO khách dùng giá vốn của các PO NCC vừa sửa (`erp_cost_recalc.affected_customer_pos`)."""
    import erp_cost_recalc as cr
    out = cr.affected_customer_pos(body.get("sup_orders") or [], body.get("supplier_pos") or (), body.get("customer_pos") or ())
    return {"keys": sorted([list(k) for k in out])}


@app.post("/api/cost-recalc/snapshot", tags=["Tính lại giá vốn"])
def cr_snapshot(body: dict = Body(..., examples=[{"keys": [["ABC", "PO1"]]}])):
    """Giá vốn / lãi thực / doanh số từng PO khách, đọc DB bằng hàm gốc `_cost_snapshot` (po_profit_actual + item_landed_cost)."""
    with LOCK:
        ns = _db()
        snap = ns["_cost_snapshot"](_keys(body.get("keys")))
    return {"snapshot": _jsonable(_pairs(snap))}


@app.post("/api/cost-recalc/diff", tags=["Tính lại giá vốn"])
def cr_diff(body: dict = Body(..., examples=[{"before": [{"customer": "ABC", "po": "PO1", "cost": 100, "profit": 50, "revenue": 200, "n": 1, "date": "2026-11-01"}],
                                              "after": [{"customer": "ABC", "po": "PO1", "cost": 120, "profit": 30, "revenue": 200, "n": 1, "date": "2026-11-01"}],
                                              "lock_until": "2026-10-31", "source": "sửa PO NCC PO-NCC-1"}])):
    """So giá vốn trước/sau (`erp_cost_recalc.diff`) + nội dung lịch sử (`log_detail`). `lock_until` qua `parse_lock`."""
    import erp_cost_recalc as cr
    conv = lambda rows: {(r["customer"], r["po"]): dict(r, date=cr.parse_lock(r.get("date"))) for r in rows or []}
    chs = cr.diff(conv(body.get("before")), conv(body.get("after")), cr.parse_lock(body.get("lock_until")))
    src = body.get("source", "")
    return _jsonable({"changes": chs, "log": [cr.log_detail(c, src) for c in chs]})


@app.post("/api/cost-recalc/warnings", tags=["Tính lại giá vốn"])
def cr_warnings(body: dict = Body(..., examples=[{"audit_rows": [], "customer": "ABC", "po": "PO1", "limit": 5}])):
    """Cảnh báo 'Giá vốn đổi từ X → Y…' trên PO khách từ crm_audit (`erp_cost_recalc.warnings_for`)."""
    import erp_cost_recalc as cr
    return {"warnings": cr.warnings_for(body.get("audit_rows") or [], body.get("customer", ""), body.get("po", ""), int(body.get("limit", 5)))}


@app.post("/api/cost-recalc/lock", tags=["Tính lại giá vốn"])
def cr_lock(body: dict = Body(..., examples=[{"lock_until": "31/10/2026", "order_date": "2026-10-15", "profit": 50, "revenue": 200}])):
    """Khoá kỳ (`parse_lock`, `is_locked`) và % lãi (`pct`) của erp_cost_recalc."""
    import erp_cost_recalc as cr
    lu, od = cr.parse_lock(body.get("lock_until")), cr.parse_lock(body.get("order_date"))
    return _jsonable({"lock_until": lu, "locked": cr.is_locked(od, lu),
                      "pct": cr.pct(float(body.get("profit") or 0), float(body.get("revenue") or 0))})


# ----- Xuất file -----
@app.post("/api/export/quote", tags=["Xuất file"])
def export_quote(body: dict = Body(..., examples=[{
        "entity": "APL", "template_name": "QUOTE-APL", "format": "xlsx", "add_images": False,
        "info": {"quote_no": "APL-0001", "date": "2026-11-29", "vat_out": 0, "nego": False, "remark": False, "leadtime": "2-3 weeks",
                 "prepared_by": "", "customer": {"short": "ABC", "name": "ABC Co., Ltd", "address": ""}},
        "lines": [{"name": "Valve", "code": "X1", "specs": "DN15", "qty": 2, "unit": "EA", "price": 550000, "leadtime": "2-3 weeks"}]}])):
    """File báo giá theo form pháp nhân (`fill_entity_quote`) -> .xlsx hoặc .pdf (`xlsx_to_pdf`).
    Template: `template_b64` (file .xlsx mẫu) hoặc `template_name` (Master data › Template trên Drive, vd QUOTE-APL)."""
    if body.get("check_rows") is not None:   # Web Grid gửi bảng đã tính -> chặn như nút XUẤT gốc khi báo giá lãi thấp chưa được duyệt
        import legacy_status
        qs = legacy_status.quote_status({"rows": body.get("check_rows"), "customer": (body.get("info") or {}).get("customer", {}).get("short", ""),
                                         "user": body.get("user")})
        if not qs["can_send"]: raise HTTPException(403, qs["message"])
    info = dict(body.get("info") or {}); info["date"] = _date(info.get("date")) or _dt.date.today()
    lts = [str(x).strip() for x in info.pop("leadtimes", None) or [] if str(x or "").strip()]
    if lts and not info.get("leadtime"):   # như build_quote_workbook gốc: leadtime chung = leadtime DÀI NHẤT
        info["leadtime"] = max(lts, key=L()["leadtime_days"])
    tmpl = _template(body.get("template_b64"), body.get("template_name"))
    lines = [dict(l, image=_b64(l["image"]) if isinstance(l.get("image"), str) else l.get("image")) for l in (body.get("lines") or [])]
    if body.get("add_images") and body.get("check_rows"):   # như q_imgs gốc: ảnh theo cột Image (link Drive) của từng dòng
        import pandas as pd
        with LOCK:
            legacy().load_app("quote_line_images")
            imgs = L()["quote_line_images"](pd.DataFrame(body["check_rows"]))
        for i, l in enumerate(lines): l["image"] = imgs.get(i) or l.get("image")
    with LOCK:
        data = L()["fill_entity_quote"](tmpl, body.get("entity", ""), info, lines, add_images=bool(body.get("add_images")),
                                        seal=_b64(body.get("seal_b64")))
    return _file(data, f"BAO_GIA_{info.get('quote_no') or 'quote'}", body.get("format", "xlsx"))


@app.post("/api/export/supplier-po", tags=["Xuất file"])
def export_supplier_po(body: dict = Body(..., examples=[{
        "entity": "APL", "template_name": "QUOTE-APL", "po_no": "PO-NCC-001", "supplier": "NCC A", "currency": "CNY",
        "ship_to": "", "leadtime": "", "format": "xlsx",
        "lines": [{"name": "Valve", "code": "X1", "specs": "DN15", "qty": 2, "unit": "EA", "price": 100}]}])):
    """PO đặt NCC theo form báo giá pháp nhân (`fill_supplier_po`) -> .xlsx / .pdf."""
    tmpl = _template(body.get("template_b64"), body.get("template_name"))
    with LOCK:
        data = L()["fill_supplier_po"](tmpl, body.get("entity", "APL"), body.get("po_no", ""), body.get("supplier", ""),
                                       body.get("lines") or [], body.get("currency", "CNY"), body.get("ship_to", ""), body.get("leadtime", ""))
    return _file(data, f"PO_NCC_{body.get('po_no') or 'po'}", body.get("format", "xlsx"))


@app.post("/api/export/po-standard", tags=["Xuất file"])
def export_po_standard(body: dict = Body(..., examples=[{
        "customer": {"short": "ABC", "name": "ABC Co., Ltd", "address": ""}, "po_no": "PO123", "po_date": "29/11/2026", "format": "xlsx",
        "lines": [{"name": "Valve", "code": "X1", "specs": "DN15", "qty": 2, "price": 550000, "note": ""}]}])):
    """File PO khách chuẩn (`build_po_standard_wb`) -> .xlsx / .pdf."""
    with LOCK:
        data = L()["build_po_standard_wb"](body.get("customer") or {}, body.get("po_no", ""), body.get("po_date", ""), body.get("lines") or [])
    return _file(data, f"PO_{body.get('po_no') or 'po'}", body.get("format", "xlsx"))


@app.post("/api/export/xlsx", tags=["Xuất file"])
def export_xlsx(body: dict = Body(..., examples=[{"file_name": "bang", "sheets": {"Sheet1": [{"A": 1, "B": 2}]}}])):
    """Xuất bảng dữ liệu ra Excel (`xlsx_bytes` gốc): {tên sheet: danh sách dòng}."""
    sheets = {k: pd.DataFrame(v or []) for k, v in (body.get("sheets") or {}).items()}
    if not sheets: raise HTTPException(422, "sheets trống")
    return _file(L()["xlsx_bytes"](sheets), body.get("file_name") or "export", body.get("format", "xlsx"))


@app.post("/api/export/xlsx-to-pdf", tags=["Xuất file"])
async def export_xlsx_to_pdf(file: UploadFile = File(...)):
    """Đổi file .xlsx sang .pdf (`xlsx_to_pdf` gốc – cần LibreOffice)."""
    return _file(await file.read(), file.filename or "file", "pdf")


# ----- Google Drive -----
@app.get("/api/drive/health", tags=["Google Drive"])
def drive_health():
    """'' = Drive OK (`drive_health` gốc)."""
    with LOCK:
        err = _drive()["drive_health"]()
    return {"ok": not err, "error": err}


@app.post("/api/drive/upload", tags=["Google Drive"])
async def drive_upload(file: UploadFile = File(...), path: str = Form(..., description="Thư mục, cách nhau bởi '/', vd: BAO GIA/ABC/2026"),
                       file_name: Optional[str] = Form(None), public: bool = Form(True)):
    """Tải file lên Google Drive theo cây thư mục (`upload_to_drive_structured` gốc). Trả link thư mục + file_id."""
    data = await file.read()
    parts = [p for p in path.replace("\\", "/").split("/") if p.strip()]
    with LOCK:
        folder_link, file_id = _drive()["upload_to_drive_structured"](io.BytesIO(data), parts, file_name or file.filename, public=public)
    if not file_id: raise HTTPException(502, "Upload Drive thất bại (xem /api/drive/health)")
    return {"folder_link": folder_link, "file_id": file_id}


@app.post("/api/export/quote/drive", tags=["Google Drive"])
def export_quote_drive(body: dict = Body(...)):
    """Tạo file báo giá (như /api/export/quote) rồi lưu lên Drive: body thêm `drive_path` (list hoặc chuỗi 'A/B/C')."""
    resp = export_quote(body)
    ext = "pdf" if body.get("format") == "pdf" else "xlsx"
    name = f"BAO_GIA_{(body.get('info') or {}).get('quote_no') or 'quote'}.{ext}"
    path = body.get("drive_path") or []
    parts = path if isinstance(path, list) else [p for p in str(path).split("/") if p.strip()]
    with LOCK:
        folder_link, file_id = _drive()["upload_to_drive_structured"](io.BytesIO(resp.body), parts, name)
    if not file_id: raise HTTPException(502, "Upload Drive thất bại (xem /api/drive/health)")
    return {"folder_link": folder_link, "file_id": file_id, "file_name": name}


@app.post("/api/quote/match", tags=["Báo giá"])
def quote_match(body: dict = Body(..., examples=[{"customer": "4P", "quote_no": "", "params": {}, "rows": []}])):
    """Khớp kho + lịch sử giá (match_working_quote gốc): điền NCC/giá đã báo, cảnh báo; trả phương án giá mua cần xác nhận ⚖️ theo dòng."""
    import legacy_match
    df, options, hist, msgs = legacy_match.match(body)
    return {"rows": _jsonable(df), "options": _jsonable(options), "history": _jsonable(hist), "messages": msgs}


@app.post("/api/quote/buy-options/apply", tags=["Báo giá"])
def quote_buy_options_apply(body: dict = Body(..., examples=[{"rows": [], "params": {}, "customer": "4P", "picks": [{"row": 0, "option": {}}], "skip": []}])):
    """Nút '✅ Áp giá đã chọn' / 'Không lấy giá kho – giữ giá đang nhập' của tab Báo giá gốc."""
    import legacy_match
    df, msgs = legacy_match.apply_options(body)
    return {"rows": _jsonable(df), "messages": msgs}


@app.get("/api/suppliers", tags=["Báo giá"])
def suppliers():
    """Danh sách NCC cho ô chọn (supplier_options gốc: Master data + NCC đã mua trong Kho)."""
    import legacy_match
    return {"suppliers": legacy_match.suppliers()}


@app.post("/api/quote/fill-images", tags=["Báo giá"])
def quote_fill_images(body: dict = Body(..., examples=[{"rows": [], "only": [0, 1]}])):
    """Bật Image: lấy ảnh Kho cho dòng chưa có ảnh (quote_fill_images gốc)."""
    import pandas as pd
    lg = legacy()
    with LOCK:
        lg.load_app("quote_fill_images", "IMAGE_COL")
        df = pd.DataFrame(body.get("rows") or [])
        only = body.get("only")
        df, n = L()["quote_fill_images"](df, [int(i) for i in only] if only is not None else None)
    return {"rows": _jsonable(df), "filled": n}


@app.post("/api/customs/fill", tags=["Hải quan"])
def customs_fill_ep(body: dict = Body(..., examples=[{"rows": [], "leadtime": True}])):
    """English name for customs / Tên VAT trống -> bảng gốc theo mã hàng (customs_fill gốc); Leadtime trống -> mặc định (tab Báo giá gốc)."""
    import legacy_customs
    return {"rows": _jsonable(legacy_customs.fill(body.get("rows"), body.get("leadtime", True)))}


@app.post("/api/customs/hs-suggest", tags=["Hải quan"])
def hs_suggest(body: dict = Body(..., examples=[{"text": "Valve DN15", "code": "", "name": ""}])):
    """Gợi ý mã HS + thuế NK % (erp_hs_suggest.candidates gốc: đã lưu theo mã > tờ khai thật > IMPORT DATA)."""
    import legacy_customs
    return {"candidates": _jsonable(legacy_customs.hs_suggest(body.get("text", ""), body.get("code", ""), body.get("name", "")))}


@app.post("/api/po/hq-profit", tags=["Quản lý PO"])
def po_hq_profit(body: dict = Body(..., examples=[{"customer": "4P", "po": "PO1"}])):
    """Lãi báo giá (lý thuyết) ↔ Lãi theo HQ (Net Profit) của 1 PO khách – erp_customs_profit.po_view + % khai HQ đã lưu."""
    import legacy_customs
    return _jsonable(legacy_customs.po_hq(body.get("customer", ""), body.get("po", "")))


@app.post("/api/quote/rfq-match", tags=["Báo giá"])
def quote_rfq_match(body: dict = Body(..., examples=[{"file": {"name": "rfq.xlsx", "data": "<base64>"}, "append": False, "rows": [],
                                                      "customer": "", "quote_no": "", "entity": "APL", "params": {}}])):
    """Upload RFQ + 🔍 Matching (3 Biến Tuyệt Đối) – thân nút gốc chạy nguyên văn (đọc file, khớp Kho, giá cũ đã báo, tính lại)."""
    import legacy_quote_extra
    df, out = legacy_quote_extra.rfq_match(body)
    out["rows"] = _jsonable(df)
    return _jsonable(out)


@app.get("/api/quote/auto-number", tags=["Báo giá"])
def quote_auto_number():
    """🔢 Số tự động: BGyymmdd-NN chưa dùng (suggest_quote_no gốc)."""
    import legacy_quote_extra
    return {"quote_no": legacy_quote_extra.auto_number()}


@app.post("/api/customers/new", tags=["Báo giá"])
def customer_new(body: dict = Body(..., examples=[{"user": "alex", "short": "ABC", "name": "ABC Co., Ltd", "term": "30"}])):
    """＋ KH mới / 💾 Lưu khách hàng (khối gốc tab Báo giá, chạy nguyên văn)."""
    import legacy_quote_extra
    legacy_quote_extra.ensure()
    with LOCK:
        master_lock = legacy().load_app("_master_lock")[0]()
    # 04/12: cùng khoá "master" (trên DB) với Master data / Báo giá bản Streamlit -> thêm CÙNG tên ở 2 nơi cùng lúc vẫn chỉ ra 1 dòng
    with master_lock:
        return legacy_quote_extra.new_customer(body)


@app.post("/api/quote/status", tags=["Báo giá"])
def quote_status(body: dict = Body(..., examples=[{"customer": "4P", "quote_no": "", "user": "alex", "rows": []}])):
    """Duyệt báo giá lãi thấp (quote_approval gốc): cần duyệt? trạng thái, được xuất/gửi khách không (như nút XUẤT gốc)."""
    import legacy_status
    return _jsonable(legacy_status.quote_status(body))


@app.post("/api/period-lock", tags=["Hệ thống"])
def period_lock_status(body: dict = Body(..., examples=[{"date": "27/11/2026"}])):
    """Khóa kỳ (erp_period_lock gốc): ngày khóa hiện tại và chứng từ ngày `date` có bị khóa không."""
    import legacy_status
    return legacy_status.period_status(body)


@app.post("/api/quote/price-formula", tags=["Báo giá"])
def quote_price_formula(body: dict = Body(..., examples=[{"action": "ap", "formula": "BUY*1.1", "target_pct": 15, "rows": [], "params": {}}])):
    """Công thức giá của tab Báo giá gốc: action='ap' (🧮 Apply AP), 'unit' (🧮 Apply Unit), 'target' (🎯 Theo % lãi).
    Trả bảng đã điền giá -> gọi /api/quote/calculate để tính lại như app cũ (st.rerun)."""
    import legacy_formula
    df, msgs = legacy_formula.apply(body)
    return {"rows": _jsonable(df), "messages": msgs}


@app.post("/api/quote/outcomes", tags=["Báo giá"])
def quote_outcomes(body: dict = Body(..., examples=[{"user": "alex", "customer": "4P", "quote_no": "APL-...", "date": ""}])):
    """Kết quả từng item của báo giá đã lưu (Trúng / Trượt / Chờ PO) + quyền ghi kết quả / bỏ trạng thái / xoá (màn Lịch sử gốc)."""
    import legacy_quote_history
    return _jsonable(legacy_quote_history.outcomes(body))


@app.post("/api/quote/outcome", tags=["Lưu dữ liệu"])
def quote_outcome(body: dict = Body(..., examples=[{"action": "lost", "user": "alex", "customer": "4P", "quote_no": "APL-...", "lines": [0],
                                                    "reason": "Giá cao", "note": "", "po_no": "", "qty": {}, "password": ""}])):
    """✅ Ghi TRÚNG (po_no) · ❌ Đánh dấu trượt (reason, note) · ↩️ Bỏ trạng thái (password) – thân nút gốc chạy nguyên văn."""
    import legacy_quote_history
    return legacy_quote_history.outcome(body)


@app.post("/api/quote/delete", tags=["Lưu dữ liệu"])
def quote_delete(body: dict = Body(..., examples=[{"user": "alex", "customer": "4P", "quote_no": "APL-...", "date": "", "password": ""}])):
    """🗑 Xoá báo giá (phiên bản này) bằng quick_delete gốc: plan_delete + RPC crm_recover_data, tự lưu bản chụp khôi phục được."""
    import legacy_quote_history
    return legacy_quote_history.delete(body)


# ----- LƯU (khối lưu gốc của Streamlit – xem legacy_save.py) -----
@app.post("/api/quote/save", tags=["Lưu dữ liệu"])
def quote_save(body: dict = Body(..., examples=[{"user": "alex", "customer": "4P", "quote_no": "APL-...", "quote_type": "new",
                                                "entity": "APL", "warranty": "N/A", "params": {}, "nondeduct": ["GAP", "End user", "Buyer"],
                                                "rows": [], "overwrite": False, "skip_drive": False}])):
    """Lưu Lịch sử báo giá (nút 💾 LƯU LỊCH SỬ gốc) – `rows` là bảng ĐÃ TÍNH bởi /api/quote/calculate.
    `overwrite=true`: nút '✅ Ghi đè' gốc khi báo giá không đổi (cập nhật ngày lịch sử + ngày giá Kho)."""
    return occ.quote_save(body)


@app.post("/api/po/save-cost", tags=["Lưu dữ liệu"])
def po_save_cost(body: dict = Body(..., examples=[{"user": "alex", "customer": "4P", "po_no": "PO1", "po_date": "27/11/2026",
                                                   "rows": [], "skip_drive": False}])):
    """Lưu chi phí PO (nút 💾 Lưu chi phí gốc: save_cost() nguyên văn) – `rows` là bảng ĐÃ TÍNH bởi /api/po/calculate."""
    return occ.po_save_cost(body)


@app.post("/api/po/save", tags=["Lưu dữ liệu"])
def po_save(body: dict = Body(..., examples=[{"mode": "full", "user": "alex", "customer": "4P", "po_no": "PO1", "po_date": "29/11/2026",
                                              "overwrite": False, "rows": [], "files": [{"name": "po.pdf", "data": "<base64>"}]}])):
    """Nút lưu tab PO gốc: mode=full (💾 Lưu PO đầy đủ: PO khách + tách PO NCC + chi phí + tracking), sales (💰 Chỉ lưu doanh số),
    ncc (🏭 Đặt hàng NCC). Chạy nguyên văn save_customer_po / prepare_supplier_pos / create_supplier_pos."""
    return occ.po_save(body)


@app.post("/api/po/confirm-ncc", tags=["Lưu dữ liệu"])
def po_confirm_ncc(body: dict = Body(..., examples=[{"po_no": "PO-NCC-1", "user": "alex"}])):
    """✅ Đã đặt hàng với NCC (confirm_supplier_order gốc)."""
    return occ.confirm_ncc(body.get("po_no", ""), body.get("user"))


@app.post("/api/po/apply-pct", tags=["Quản lý PO"])
def po_apply_pct(body: dict = Body(..., examples=[{"key": "end", "value": 5, "customer": "4P", "po_no": "PO1", "rows": []}])):
    """Ô % chi phí cả PO (po_apply_pct gốc): end / buy / tax / vat / mgmt / pay."""
    import legacy_po
    return {"rows": _jsonable(legacy_po.apply_pct(body))}


@app.post("/api/po/row-pcts", tags=["Quản lý PO"])
def po_row_pcts(body: dict = Body(...)):
    """% chi phí đang dùng (dòng đầu) để hiện trong các ô % cả PO (po_row_pct gốc)."""
    import legacy_po
    return legacy_po.row_pcts(body)


@app.post("/api/po/defaults", tags=["Quản lý PO"])
def po_defaults(body: dict = Body(..., examples=[{"customer": "4P"}])):
    """% chi phí mặc định cho PO mới theo báo giá gần nhất của khách (khối '3.2 LOGIC TỰ ĐỘNG LOAD CẤU HÌNH' gốc, chạy nguyên văn)."""
    import legacy_po_load
    return legacy_po_load.defaults(body.get("customer", ""))


@app.post("/api/po/load", tags=["Quản lý PO"])
def po_load(body: dict = Body(..., examples=[{"user": "alex", "customer": "4P", "po_no": "", "po_date": "29/11/2026", "cfg": {},
                                              "files": [{"name": "po.xlsx", "data": "<base64>", "type": ""}]}])):
    """🚀 Tải PO & Load Lịch Sử (thân nút gốc chạy nguyên văn): đọc file PO, khớp báo giá / Kho / PO NCC, dựng bảng PO."""
    import legacy_po_load
    df, out = legacy_po_load.load(body)
    out["rows"] = _jsonable(df) if df is not None else []
    return _jsonable(out)


@app.get("/api/po/register", tags=["Quản lý PO"])
def po_register():
    """Danh sách PO khách đã lưu (po_register_groups gốc) + công đoạn (po_where gốc) + lãi dự kiến (chi phí đã lưu)."""
    import legacy_po_register
    return _jsonable(legacy_po_register.register())


@app.post("/api/po/detail", tags=["Quản lý PO"])
def po_detail(body: dict = Body(..., examples=[{"customer": "4P HP", "number": "HP-APOLLO-2611-59"}])):
    """Hồ sơ 1 PO: hàng · chi phí & lãi · giao hàng & chứng từ · thông tin khác · lịch sử (đọc như 4 tab con gốc)."""
    import legacy_po_register
    return _jsonable(legacy_po_register.detail(body.get("customer", ""), body.get("number", "")))


@app.post("/api/po/delete", tags=["Lưu dữ liệu"])
def po_delete(body: dict = Body(..., examples=[{"customer": "4P", "number": "TEST-WEBGRID-990001", "user": "alex", "password": "***"}])):
    """🗑 Xoá PO (po_delete_btn -> quick_delete gốc): quyền Giám đốc/Admin + mật khẩu, xoá liên đới qua RPC crm_recover_data
    (tự lưu bản chụp, khôi phục ở Quản lý PO › 🗑 Đã xoá). Không có SQL DELETE thô."""
    import legacy_po_register
    with LOCK:
        occ.check_version("po", body.get("customer", ""), body.get("number", ""), body.get("base_version"))   # 30/11: PO vừa bị sửa -> 409
        return legacy_po_register.delete(body.get("customer", ""), body.get("number", ""), body.get("user", ""), body.get("password", ""))


@app.get("/api/po/ncc-register", tags=["Quản lý PO"])
def po_ncc_register():
    """Danh sách PO NCC (render_po_register gốc, mode "PO NCC": công đoạn, loại hàng, tiền mua VND/RMB, trạng thái nhận)."""
    import legacy_po_register
    return _jsonable(legacy_po_register.ncc_register())


@app.post("/api/po/ncc-detail", tags=["Quản lý PO"])
def po_ncc_detail(body: dict = Body(..., examples=[{"po": "P26-ABCDE-1"}])):
    """Khung 🏭 PO NCC gốc: ① nội dung đặt hàng ② file PO NCC ③ đã xác nhận đặt hàng chưa."""
    import legacy_po_register
    return _jsonable(legacy_po_register.ncc_detail(body.get("po", "")))


@app.post("/api/po/ncc-delete", tags=["Lưu dữ liệu"])
def po_ncc_delete(body: dict = Body(..., examples=[{"customer": "4P", "number": "P26-ABCDE-1", "supplier": "NCC A", "customer_po": "PO1",
                                                    "user": "alex", "password": "***"}])):
    """🗑 Xoá PO NCC (po_delete_btn(..., supplier, customer_po, key="regncc") gốc -> quick_delete: quyền + mật khẩu + RPC, có bản chụp)."""
    import legacy_po_register
    if not body.get("supplier"): raise HTTPException(400, "Thiếu NCC")
    with LOCK:
        return legacy_po_register.delete(body.get("customer", ""), body.get("number", ""), body.get("user", ""), body.get("password", ""),
                                         supplier=body.get("supplier", ""), customer_po=body.get("customer_po", ""))


@app.get("/api/po/deleted", tags=["Quản lý PO"])
def po_deleted():
    """Tab 🗑 Đã xoá (deleted_po_rows gốc)."""
    import legacy_po_register
    return _jsonable(legacy_po_register.deleted())


@app.post("/api/po/restore", tags=["Lưu dữ liệu"])
def po_restore(body: dict = Body(..., examples=[{"id": ["snap", "uuid"], "user": "alex", "password": "***"}])):
    """↩ Khôi phục PO (render_po_manager gốc): Giám đốc/Admin + mật khẩu -> RPC crm_recover_data / crm_restore_po."""
    import legacy_po_register
    pick = body.get("id") or []
    if len(pick) != 2: raise HTTPException(400, "id phải là [kind, id]")
    return legacy_po_register.restore(tuple(pick), body.get("user", ""), body.get("password", ""))


@app.post("/api/po/multi-save", tags=["Lưu dữ liệu"])
def po_multi_save(body: dict = Body(..., examples=[{"user": "alex", "batch": [{"poNo": "PO1", "customer": "4P", "poDate": "2026-11-30",
                                                                               "items": [{"code": "X", "name": "Y", "specs": "", "qty": 1, "price": 100}]}]}])):
    """Multi PO · 'Lưu PO mới vào doanh số' (thân nút gốc chạy nguyên văn): PO đã tồn tại bỏ qua."""
    import legacy_po_register
    return legacy_po_register.multi_save(body.get("batch") or [], body.get("user", ""))


@app.get("/api/po/options", tags=["Quản lý PO"])
def po_options():
    """Danh sách chọn Logo / Khai báo (LOGO_OPTS, CUSTOMS_PROVIDERS gốc)."""
    import legacy_po
    return legacy_po.options()


# ----- Đọc dữ liệu cho Web Grid: CHỈ GET, chỉ các bảng giao diện cần (chuyển tiếp PostgREST 127.0.0.1:3000) -----
# Máy khác trong LAN / qua Tailscale chỉ cần tới cổng 8000; PostgREST vẫn chỉ nghe 127.0.0.1 (không mở quyền ghi DB ra mạng).
POSTGREST = os.environ.get("APL_POSTGREST", "http://127.0.0.1:3000")
DB_READ_TABLES = {"crm_customers", "crm_templates", "crm_quotations_log", "db_customer_orders", "crm_shared_history"}


@app.get("/api/db/{table}", tags=["Dữ liệu (chỉ đọc)"])
def db_read(table: str, request: Request):
    """Đọc 1 bảng (tham số lọc kiểu PostgREST: select, order, limit, cột=eq.x…). Chỉ các bảng trong DB_READ_TABLES."""
    import httpx
    if table not in DB_READ_TABLES: raise HTTPException(404, "Bảng không được phép đọc qua API này")
    r = httpx.get(f"{POSTGREST}/{table}", params=list(request.query_params.multi_items()), timeout=60)
    return Response(r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))


# ----- Giao diện Web Grid (file tĩnh trong E:\LOCAL SERVER\web_grid) -----
WEB_GRID = Path(__file__).resolve().parent.parent / "web_grid"
if WEB_GRID.exists():
    app.mount("/grid", StaticFiles(directory=str(WEB_GRID), html=True), name="grid")

    # 01/12: trang HTML của Web Grid luôn hỏi lại máy chủ (304 nếu không đổi) -> trình duyệt/iframe trong 8501 không giữ index.html cũ
    # (index.html cũ = vẫn gọi app.js?v= cũ, sửa giao diện không có tác dụng). JS/CSS đã có ?v= nên vẫn cache bình thường.
    @app.middleware("http")
    async def _grid_html_no_cache(request, call_next):
        resp = await call_next(request)
        p = request.url.path
        if p.startswith("/grid") and (p.endswith("/") or p.endswith(".html") or p == "/grid"):
            resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.get("/", include_in_schema=False)
    def _root():
        return RedirectResponse("/grid/")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
