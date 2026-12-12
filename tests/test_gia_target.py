"""01/12 anh Alex: Master data › GIÁ TARGET (bảng crm_target_prices) + Báo giá RFQ nhiều item tự khớp giá target."""
import ast, json, re
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "streamlit_app.py").read_text(encoding="utf-8")
NAMES = ("safe_str", "norm_key", "to_float", "parse_number", "lead_codes", "is_spec_value", "price_history_index", "find_old_price",
         "price_history_records", "target_price_records", "target_price_index", "fill_target_prices")


def _env(rows):
    tree = ast.parse(APP)
    consts = {"_UNIT", "_SPEC_RE", "_NULL_STR", "_NORM_KEY_MEMO", "PN_STRONG"}
    src = [ast.get_source_segment(APP, n) for n in tree.body
           if (isinstance(n, ast.FunctionDef) and n.name in NAMES)
           or (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in consts for t in n.targets))]
    g = {"re": re, "json": json, "pd": pd, "np": np, "_app_memo": lambda k: {}, "TARGET_PRICE_COL": "Giá target (USD)", "TARGET_TABLE": "crm_target_prices",
         "fetch_all_rows": lambda t: [dict(r) for r in rows] if t == "crm_target_prices" else []}
    exec("\n\n".join(src), g)
    return g


def test_records_target_giu_dong_khong_khach():
    g = _env([])
    sheets = [{"sheet": "S", "rows": [{"customer": "AN", "date": "", "quote_no": "", "code": "A1", "name": "", "specs": "", "qty": 1, "unit_price": 100},
                                      {"customer": "LA", "date": "", "quote_no": "", "code": "B2", "name": "", "specs": "", "qty": 2, "unit_price": 50}]}]
    recs, dup, nocust = g["target_price_records"](sheets, {"AN": "AN", "LA": ""}, [], "TGT-1")
    assert len(recs) == 2 and nocust == 0 and recs[1]["customer"] == "" and recs[0]["quote_no"] == "GIÁ TARGET"
    old, _, nocust = g["price_history_records"](sheets, {"AN": "AN", "LA": ""}, [], "IMP-1")   # giá cũ giữ nguyên hành vi
    assert len(old) == 1 and nocust == 1 and old[0]["quote_no"] == "GIÁ CŨ"
    again, dup, _ = g["target_price_records"](sheets, {"AN": "AN", "LA": ""}, recs, "TGT-2")
    assert again == [] and dup == 2


def test_rfq_nhieu_item_tu_khop_gia_target():
    rows = [{"customer": "AN", "item_code": "6ES7-214", "item_name": "PLC", "specs": "", "unit_price": 900, "date": "2026-12-01", "quote_no": "x"},
            {"customer": "", "item_code": "6ES7-214", "item_name": "PLC", "specs": "", "unit_price": 1000, "date": "2026-12-02", "quote_no": "x"},
            {"customer": "", "item_code": "", "item_name": "Van điện từ", "specs": "SY5120", "unit_price": 300, "date": "2026-12-01", "quote_no": "x"},
            {"customer": "KHAC", "item_code": "ZZ9", "item_name": "", "specs": "", "unit_price": 5, "date": "2026-12-01", "quote_no": "x"}]
    g = _env(rows)
    df = pd.DataFrame([{"Item code": "6ES7214", "Item name": "PLC", "Specs": ""},          # mã viết khác dấu vẫn khớp, giá của khách trước giá chung
                       {"Item code": "", "Item name": "Van điện từ", "Specs": "SY5120"},   # khớp tên + quy cách, giá chung
                       {"Item code": "ZZ9", "Item name": "", "Specs": ""},                 # giá của khách khác -> không khớp
                       {"Item code": "Q1", "Item name": "Đã có", "Specs": "", "Giá target (USD)": 7}])
    done = set()
    assert g["fill_target_prices"](df, "AN", done) == 2
    assert list(df["Giá target (USD)"].iloc[:2]) == [900, 300] and pd.isna(df["Giá target (USD)"].iloc[2]) and df["Giá target (USD)"].iloc[3] == 7
    df.at[0, "Giá target (USD)"] = None                     # người dùng xoá tay -> không tự điền lại
    assert g["fill_target_prices"](df, "AN", done) == 0


def test_tab_master_va_reset():
    master = (ROOT / "streamlit_tab_master.py").read_text(encoding="utf-8")
    import ast
    routes = [n for n in ast.walk(ast.parse(master)) if isinstance(n, ast.If)
              and ast.unparse(n.test) == "mode == 'targets'"]
    assert len(routes) == 1
    assert "render_price_history_import(target=True)" in ast.unparse(routes[0])
    assert "reset_box('md_tgt'," in ast.unparse(routes[0])
    from crm_recovery import ROOTS
    assert ROOTS["md_tgt"] == ("crm_target_prices",) and "crm_target_prices" in ROOTS["master"]
    assert "create table if not exists public.crm_target_prices" in (ROOT / "sql/20261201_gia_target.sql").read_text(encoding="utf-8")
