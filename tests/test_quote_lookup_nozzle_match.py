"""11/12 anh Alex: Đối chiếu Báo giá "Vòi phun 3510" (cột mã = mã HS 84799090) phải tìm ra lịch sử P/N 213510."""
import ast, re, textwrap
from datetime import datetime
from pathlib import Path

import pandas as pd
import erp_price_history as PH

SRC = Path(__file__).resolve().parents[1] / "streamlit_tab_quote.py"


def lookup():
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "quote_lookup_results")
    code = textwrap.dedent(ast.get_source_segment(SRC.read_text(encoding="utf-8"), fn))
    num = lambda v: float(v or 0)
    env = dict(pd=pd, datetime=datetime, PH=PH, safe_str=lambda v: "" if v is None else str(v).strip(),
               norm_key=lambda v: re.sub(r"[^0-9a-z]", "", str(v or "").lower()), to_float=num,
               parse_date=lambda v: datetime.strptime(v, "%Y-%m-%d").date() if v else None,
               kho_buy_vnd=lambda r: num(r.get("buying_price_vnd")), kho_row_date=lambda r: r.get("date"),
               pick_latest_buy=lambda rows: rows[-1])
    exec(code, env)
    return env["quote_lookup_results"]


QUOTES = [{"item_code": "213510\n (Vòi phun 3510)", "item_name": "213510\n (Vòi phun 3510)", "specs": "Nozzle 2.0/4.5",
           "quote_no": "BG-1", "customer": "NEXGA", "date": "2026-11-01", "unit_price": 3500000}]
ORDERS = [{"item_code": "213510", "item_name": "Vòi phun 3510", "specs": "", "po_number": "PO-9", "customer": "NEXGA",
           "quote_ref": "BG-1", "unit_price": 3500000}]
KHO = [{"item_code": "213510", "item_name": "Vòi phun 3510 Nozzle", "specs": "", "buying_price_vnd": 1320000}]
LINES = [{"code": "84799090", "name": "Vòi phun 3510", "specs": "", "codes": {}, "sheet": "Sheet1", "excel_row": 4},
         {"code": "84799090", "name": "Vòi phun 6767", "specs": "", "codes": {}, "sheet": "Sheet1", "excel_row": 5}]


def test_hs_code_column_falls_back_to_shared_identity_rule():
    out = lookup()(LINES, QUOTES, ORDERS, KHO, True, True)
    hit = out[out["Dòng Excel"] == 4].iloc[0]
    assert hit["Trạng thái"] == "Đã báo giá · có PO" and hit["Số báo giá"] == "BG-1" and hit["Số PO khách"] == "PO-9"
    assert hit["Giá mua kho (VND)"] == 1320000
    miss = out[out["Dòng Excel"] == 5].iloc[0]
    assert miss["Trạng thái"] == "Chưa có lịch sử phù hợp"


def test_exact_code_match_still_wins():
    lines = [{"code": "213510", "name": "", "specs": "", "codes": {}, "sheet": "S", "excel_row": 2}]
    out = lookup()(lines, QUOTES, ORDERS, KHO, False, False)
    assert set(out["Trạng thái"]) == {"Có PO theo mã hàng"}


def test_real_rows_from_main_nozzle_3510_6767():
    """Dòng thật Supabase main (tests-audit/e2e_matching_nozzle): BG lưu '213510\\n (Vòi phun 3510)', Kho chỉ có 'Nozzle 2.0/4.5 (213510)'."""
    quotes = [{"item_code": f"{pn}\n (Vòi phun {s})", "item_name": f"{pn}\n (Vòi phun {s})", "specs": spec, "unit_price": 3500000,
               "quote_no": "NEXGA-BG261101-01-20261101-R1", "customer": "NEXGA-AJAX", "date": "2026-11-01", "buying_price_vnd": 1320000}
              for pn, s, spec in (("213510", "3510", "Nozzle 2.0/4.5"), ("296767", "6767", "Nozzle 2.4/5.0"))]
    kho = [{"item_code": "", "item_name": "Nozzle 2.0/4.5 (213510) Carbon steel material", "specs": "", "buying_price_vnd": 1320000}]
    lines = [{"code": "84799090", "name": f"Vòi phun {s}", "specs": "", "codes": {}, "sheet": "Sheet1", "excel_row": r}
             for r, s in ((4, "3510"), (5, "6767"), (6, "4609"))]
    out = lookup()(lines, quotes, [], kho, True, True).set_index("Dòng Excel")
    assert out.loc[4, "Trạng thái"] == out.loc[5, "Trạng thái"] == "Đã báo giá"
    assert out.loc[4, "Giá báo khách (VND)"] == 3500000 and "213510" in out.loc[4, "Mã hàng khớp"]
    assert "296767" in out.loc[5, "Mã hàng khớp"]
    assert out.loc[6, "Trạng thái"] == "Chưa có lịch sử phù hợp"
