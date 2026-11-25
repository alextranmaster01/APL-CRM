import ast
import copy
import re
import unicodedata
from datetime import date
from pathlib import Path

from erp_price_history import reference_candidates

ROOT = Path(__file__).resolve().parents[1]
NAME = "Sửa chữa matching box"
TARGET = "iMat1330P-0605-S"
OTHER = "iMat1330L-0505-S"


def norm(v):
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in unicodedata.normalize("NFD", str(v or "").lower().replace("đ", "d")) if not unicodedata.combining(c)))


def matcher():
    tree = ast.parse((ROOT / "streamlit_tab_po.py").read_text(encoding="utf-8"))
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "kho_latest_buy")
    env = {"normalize_match_str": norm, "to_float": lambda x: float(x or 0), "buy_order": lambda r: r["id"]}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "<actual-po-matcher>", "exec"), env)
    return env["kho_latest_buy"]


def stock(specs=OTHER, code="N/A", name=NAME, price=6500, id=22008):
    return dict(id=id, item_code=code, item_name=name, specs=specs, buying_price_rmb=price, exchange_rate=4000, buying_price_vnd=price*4000)


def test_actual_po_matcher_rejects_incident():
    assert matcher()([stock()], "N/A", NAME, TARGET) is None


def test_actual_po_matcher_rejects_placeholders_and_conflicting_specs():
    for code in ["N/A", "NA", "None", "NULL", "", "UNKNOWN", "A123"]:
        assert matcher()([stock(code=code)], code, NAME, TARGET) is None


def test_actual_po_matcher_accepts_exact_positive_price():
    row = stock(specs=TARGET)
    assert matcher()([row, stock(specs=TARGET, price=0, id=99999)], "N/A", NAME, TARGET) == row


def test_actual_po_matcher_rejects_new_and_repair_mix():
    assert matcher()([stock(specs=TARGET, code="X123", name="Matching box")], "X123", NAME, TARGET) is None


def test_reference_preserves_source_and_never_changes_input():
    rows = [dict(src="BG", ref="BG-TEST-001", customer="OLD-CUSTOMER", id=22008, texts=["N/A", NAME, OTHER], buy_rmb=6500, rate=4000, buy_vnd=26000000, date=date(2026,11,24), supplier="NCC", order=1)]
    before = copy.deepcopy(rows)
    result = reference_candidates("N/A", NAME, TARGET, rows)
    assert len(result) == 1
    assert 75 <= result[0]["similarity"] < 100
    assert result[0]["source_specs"] == OTHER
    assert result[0]["customer"] == "OLD-CUSTOMER"
    assert result[0]["ref"] == "BG-TEST-001"
    assert rows == before


def test_reference_rejects_zero_and_other_service():
    base = dict(src="Kho", texts=["N/A", NAME, OTHER], buy_rmb=0, rate=4000, buy_vnd=0)
    assert reference_candidates("N/A", NAME, TARGET, [base]) == []
    base.update(buy_rmb=6500, buy_vnd=26000000, texts=["N/A", "Matching box", TARGET])
    assert reference_candidates("N/A", NAME, TARGET, [base]) == []


def test_source_syntax():
    for name in ["streamlit_tab_po.py", "streamlit_tab_quote.py", "erp_price_history.py"]:
        compile((ROOT / name).read_text(encoding="utf-8"), name, "exec")
