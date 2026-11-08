"""PN: đọc số kiểu Việt; CF: công thức ô báo giá; CV: công thức định giá hải quan (an toàn, không eval tùy ý)."""
from decimal import Decimal
import pytest
from hypothesis import given, settings, strategies as st, HealthCheck
import erp_customs_valuation as cv

PN = [
    ("PN001", "500.000", 500000), ("PN002", "1.234.567", 1234567), ("PN003", "1.234.567,5", 1234567.5),
    ("PN004", "12,5", 12.5), ("PN005", "1,000", 1000), ("PN006", "500k", 500000), ("PN007", "1,5tr", 1500000),
    ("PN008", "2 tỷ", 2e9), ("PN009", "10 pcs", 10), ("PN010", "¥1,200", 1200), ("PN011", "(5,000)", -5000),
    ("PN012", "-3", -3), ("PN013", "", None), ("PN014", None, None), ("PN015", "nan", None), ("PN016", "n/a", None),
    ("PN017", "abc", None), ("PN018", "3.650", 3650), ("PN019", "3500,5", 3500.5), ("PN020", "0.5", 0.5),
    ("PN021", "1,234,567.89", 1234567.89), ("PN022", "1.5", 1.5), ("PN023", " 7 ", 7), ("PN024", float("nan"), None),
    ("PN025", float("inf"), None), ("PN026", 12, 12), ("PN027", True, 1), ("PN028", "1 234 567", 1234567),
]


@pytest.mark.parametrize("cid,raw,exp", PN, ids=[p[0] for p in PN])
def test_PN_parse_number(A, cid, raw, exp):
    got = A.parse_number(raw, None)
    assert (got is None) if exp is None else got == pytest.approx(exp)


def test_PN029_ambiguity_english_decimal_documented(A):
    """'12.500' theo kiểu Anh = 12,5; app đọc 12.500 (kiểu Việt). Ghi nhận rủi ro x1000 khi dán giá NCC kiểu Anh."""
    assert A.parse_number("12.500") == 12500


@settings(max_examples=300, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(n=st.integers(0, 10**12))
def test_PN030_property_vn_thousands_roundtrip(A, n):
    s = f"{n:,}".replace(",", ".")
    assert A.parse_number(s) == n


CF = [
    ("CF001", "=BUY*1.2", {"BUY": 100}, 120), ("CF002", "=AP/0.8", {"AP": 80}, 100), ("CF003", "=RMB*RATE", {"RMB": 2, "RATE": 3600}, 7200),
    ("CF004", "=AP+50.000", {"AP": 1}, 50001), ("CF005", "=1,5*BUY", {"BUY": 10}, 15), ("CF006", "=BUY*10%", {"BUY": 1000}, 100),
    ("CF007", "=1000+", {}, None), ("CF008", "=GIA*2", {}, None), ("CF009", "=__import__('os').system('id')", {}, None),
    ("CF010", "=BUY*", {"BUY": 1}, None), ("CF011", "BUY*2", {"BUY": 1}, None), ("CF012", "=(BUY+AP)/2", {"BUY": 10, "AP": 20}, 15),
    ("CF013", "=BUY/0", {"BUY": 10}, None), ("CF014", "=9**9**9", {}, None),
]


@pytest.mark.parametrize("cid,f,v,exp", CF, ids=[c[0] for c in CF])
def test_CF_eval_cell_formula(A, cid, f, v, exp):
    full = {"BUY": 0, "AP": 0, "UNIT": 0, "RMB": 0, "RATE": 0, "QTY": 0, "TAX": 0, "VAT": 0, **v}
    got = A.eval_cell_formula(f, full)
    assert (got is None) if exp is None else got == pytest.approx(exp)


CV = [
    ("CV001", "=BUY*QTY", {"BUY": 2, "QTY": 3}, Decimal(6)), ("CV002", "=BUY*(1+10%)", {"BUY": 100}, Decimal("110.0")),
    ("CV003", "=ROUND(BUY*RATE,0)", {"BUY": "1.5", "RATE": "3333"}, Decimal(5000)), ("CV004", "=MIN(BUY,SALE)", {"BUY": 5, "SALE": 3}, Decimal(3)),
    ("CV005", "=MAX(BUY,SALE)", {"BUY": 5, "SALE": 3}, Decimal(5)), ("CV006", "=-BUY", {"BUY": 4}, Decimal(-4)),
    ("CV007", "=(BUY+FREIGHT+INSURANCE)*FX", {"BUY": 10, "FREIGHT": 2, "INSURANCE": 1, "FX": 2}, Decimal(26)),
]


@pytest.mark.parametrize("cid,f,v,exp", CV, ids=[c[0] for c in CV])
def test_CV_calc_formula_ok(cid, f, v, exp):
    assert cv.calc_formula(f, v) == exp


CV_BAD = [("CV008", "BUY*2", {"BUY": 1}), ("CV009", "=BUY/0", {"BUY": 1}), ("CV010", "=__import__('os')", {}),
          ("CV011", "=BUY.real", {"BUY": 1}), ("CV012", "=SALE", {}), ("CV013", "=" + "1+" * 120 + "1", {}),
          ("CV014", "=ROUND(BUY,99)", {"BUY": 1}), ("CV015", "=BUY*1e20", {"BUY": 1}), ("CV016", "=open('x')", {}),
          ("CV017", "=BUY", {"BUY": "abc"}), ("CV018", "=BUY", {"BUY": "inf"})]


@pytest.mark.parametrize("cid,f,v", CV_BAD, ids=[c[0] for c in CV_BAD])
def test_CV_calc_formula_rejects(cid, f, v):
    with pytest.raises(ValueError):
        cv.calc_formula(f, v)


def test_CV019_excel_injection_neutralised():
    assert cv.clean_excel("=HYPERLINK(\"http://x\")").startswith("'") and cv.clean_excel("+1").startswith("'")
    assert cv.clean_excel("ABC") == "ABC" and cv.clean_excel(5) == 5


def test_CV020_missing_qty_not_silently_zero():
    """Quy tắc: không tự coi thiếu là 0. row_from_supplier đặt qty=0 khi thiếu -> phải ghi nhận rủi ro."""
    row = cv.row_from_supplier({"id": 1, "po_number": "P", "qty": None, "buying_price_rmb": 10})
    assert row["review_status"] == "UNVERIFIED"   # chỉ được chấp nhận vì dòng bắt buộc duyệt tay
