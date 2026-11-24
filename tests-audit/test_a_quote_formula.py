"""QF: công thức báo giá. Expected tính ĐỘC LẬP bằng Decimal theo định nghĩa nghiệp vụ (bảng Profit workbook),
không gọi lại quote_calculate để tính kỳ vọng."""
from decimal import Decimal as Dm
import math
import pandas as pd
import pytest
from hypothesis import given, settings, strategies as st, HealthCheck

P0 = {"end": 0, "buy": 0, "tax": 0, "vat": 0, "pay": 0, "mgmt": 0, "trans": 0, "rate": 0, "cit": 20, "round_step": 0}


def oracle(qty, buy, ap, unit, end=0, buyer=0, tax=0, vat=0, mgmt=0, ship=0, pay=0):
    q, b, a, u = map(Dm, map(str, (qty, buy, ap, unit)))
    bt, at, tt = b * q, a * q, u * q
    gap = tt - at
    # 17/11 anh Alex: thuế NK + VAT NK theo giá khai D = P(1−M)/(1+T), M 5%, R 0 (VAT không khấu trừ)
    T, V, M = Dm(str(tax)) / 100, Dm(str(vat)) / 100, Dm("0.05")
    D = tt * (1 - M) / (1 + T); duty = D * T; vatc = (D + duty) * V
    cost = bt + gap + at * Dm(str(end)) / 100 + tt * Dm(str(buyer)) / 100 + duty \
        + vatc + Dm(str(ship)) + tt * Dm(str(mgmt)) / 100
    profit = tt - cost + gap * Dm(str(pay)) / 100
    return {"total": tt, "btotal": bt, "aptotal": at, "gap": gap, "profit": profit}


def calc(A, rows, **params):
    p = dict(P0); p.update(params)
    return A.quote_calculate(pd.DataFrame(rows), p).to_dict("records")


def line(qty="1", rmb="", rate="", buy="", ap="", unit="", **pct):
    r = {"Item code": "X1", "Item name": "Valve", "Specs": "DN15", "Q'ty": qty, "Buying price(RMB)": rmb,
         "Exchange rate": rate, "Buying price(VND)": buy, "AP price(VND)": ap, "Unit price(VND)": unit}
    m = {"end": "End user %", "buyer": "Buyer %", "mgmt": "Quản lý %", "pay": "Payback %", "ship": "Ship/dòng", "tax": "Thuế NK %", "vat": "VAT %"}
    for k, v in pct.items(): r[m[k]] = v
    return r


# QF001–QF030: bảng ca tay, mỗi ca 1 mục đích riêng
CASES = [
    ("QF001 cơ bản không phí", dict(qty=2, buy=100000, ap=150000, unit=150000), {}),
    ("QF002 có GAP", dict(qty=1, buy=100000, ap=120000, unit=150000), {}),
    ("QF003 end user %", dict(qty=3, buy=100000, ap=150000, unit=180000), dict(end=5)),
    ("QF004 buyer %", dict(qty=1, buy=100000, ap=150000, unit=180000), dict(buyer=3)),
    ("QF005 thuế NK %", dict(qty=4, buy=250000, ap=400000, unit=400000), dict(tax=5)),
    ("QF006 VAT nhập %", dict(qty=1, buy=1000000, ap=1300000, unit=1300000), dict(vat=10)),
    ("QF007 phí quản lý", dict(qty=2, buy=100000, ap=150000, unit=160000), dict(mgmt=2)),
    ("QF008 ship/dòng không nhân SL", dict(qty=10, buy=10000, ap=15000, unit=15000), dict(ship=50000)),
    ("QF009 payback % trên GAP", dict(qty=1, buy=100000, ap=120000, unit=200000), dict(pay=30)),
    ("QF010 đủ mọi phí", dict(qty=7, buy=123456, ap=170000, unit=210000), dict(end=5, buyer=3, tax=5, vat=8, mgmt=2, ship=50000, pay=30)),
    ("QF011 số lẻ", dict(qty=3.5, buy=99999.5, ap=133333.33, unit=150000.75), dict(tax=2.5)),
    ("QF012 SL lớn", dict(qty=100000, buy=12.5, ap=20, unit=25), dict(vat=10)),
    ("QF013 giá rất lớn", dict(qty=1, buy=9.8e9, ap=1.2e10, unit=1.3e10), dict(mgmt=2)),
    ("QF014 lỗ", dict(qty=1, buy=200000, ap=150000, unit=150000), {}),
    ("QF015 lãi < 10%", dict(qty=1, buy=100000, ap=105000, unit=105000), {}),
    ("QF016 AP > giá bán", dict(qty=1, buy=100000, ap=200000, unit=150000), {}),
]


@pytest.mark.parametrize("name,v,pct", CASES, ids=[c[0][:5] for c in CASES])
def test_QF_hand_cases(A, name, v, pct):
    r = calc(A, [line(qty=str(v["qty"]), buy=v["buy"], ap=v["ap"], unit=v["unit"], **{k: str(x) for k, x in pct.items()})])[0]
    o = oracle(v["qty"], v["buy"], v["ap"], v["unit"], **pct)
    assert math.isclose(r["Total price(VND)"], float(o["total"]), rel_tol=1e-12, abs_tol=1e-6)
    assert math.isclose(r["GAP"], float(o["gap"]), rel_tol=1e-12, abs_tol=1e-6)
    assert math.isclose(r["Profit(VND)"], float(o["profit"]), rel_tol=1e-9, abs_tol=1e-3), name


@pytest.mark.parametrize("vat_out", [0, 8, 10])
def test_service_without_input_invoice_charges_tax_once_on_order_revenue(A, vat_out):
    rows = [line(qty="2", buy="100000", ap="160000", unit="200000", end="5", buyer="5"),
            line(qty="1", buy="400000", ap="300000", unit="300000")]
    results = calc(A, rows, cit=20, cit_on_sales=True, vat_out=vat_out)
    assert [r["TNDN(VND)"] for r in results] == [80000, 60000]
    assert [r["Profit(VND)"] for r in results] == [4000, -160000]
    summary = A.estimate_after_tax(results, 20, cit_on_sales=True)
    assert summary["taxable"] == 700000
    assert summary["pre"] == -16000
    assert summary["cit"] == 140000
    assert summary["after"] == -156000


def test_service_with_input_invoice_charges_tax_on_net_profit_after_costs(A):
    profitable = line(buy="200000", ap="400000", unit="400000", end="5", buyer="5")
    loss = line(buy="400000", ap="300000", unit="300000")
    results = calc(A, [profitable, loss], cit=20, cit_on_profit=True, vat_out=10)
    assert [r["TNDN(VND)"] for r in results] == pytest.approx([20000, 0])
    assert [r["Profit(VND)"] for r in results] == pytest.approx([140000, -100000])
    summary = A.estimate_after_tax(results, 20, cit_on_profit=True)
    assert summary["taxable"] == pytest.approx(100000)
    assert summary["after"] == pytest.approx(40000)
    assert calc(A, [loss], cit=20, cit_on_profit=True)[0]["TNDN(VND)"] == 0


@pytest.mark.parametrize("params,base", [({"cit_on_profit": True}, 4000000), ({"cit_on_sales": True}, 22000000)])
def test_service_uses_the_adjustable_income_tax_rate(A, params, base):
    rows = [line(qty="2", buy="9000000", ap="11000000", unit="11000000")]
    result = calc(A, rows, cit="17,5", **params)[0]
    assert result["TNDN(VND)"] == pytest.approx(base * .175)
    assert result["Profit(VND)"] == pytest.approx(4000000 - base * .175)


def test_service_with_invoice_excludes_input_vat_from_tax_base(A):
    rows = [line(buy="600000", ap="1000000", unit="1000000", vat="10")]
    result = calc(A, rows, cit=20, cit_on_profit=True, vat_out=10)
    assert result[0]["VAT"] == pytest.approx(95000)
    assert result[0]["TNDN(VND)"] == pytest.approx(80000)
    assert result[0]["Profit(VND)"] == pytest.approx(225000)
    assert A.estimate_after_tax(result, cit_on_profit=True)["taxable"] == pytest.approx(400000)


def test_service_with_invoice_adds_back_non_deductible_expenses(A):
    row = line(buy="600000", ap="900000", unit="1000000", end="10", buyer="5", ship="60000", pay="20")
    result = calc(A, [row], cit=20, cit_on_profit=True)
    assert result[0]["TNDN(VND)"] == pytest.approx(80000)
    assert result[0]["Profit(VND)"] == pytest.approx(40000)
    assert A.estimate_after_tax(result, cit_on_profit=True)["taxable"] == pytest.approx(400000)


def test_QF017_rmb_x_rate(A):
    r = calc(A, [line(qty="2", rmb="120", rate="3600", ap="600000", unit="600000")])[0]
    assert r["Buying price(VND)"] == 432000 and r["Total buying price(VND)"] == 864000


def test_QF018_missing_rate_is_flagged_not_silent_zero(A):
    r = calc(A, [line(qty="1", rmb="120", ap="600000", unit="600000")])[0]
    assert "Thiếu tỷ giá" in r["Cảnh báo"] and r["__formula_error"] is True


def test_QF019_global_rate_fills_blank_line_rate(A):
    r = calc(A, [line(qty="1", rmb="100", ap="500000", unit="500000")], rate=3650)[0]
    assert r["Buying price(VND)"] == 365000


def test_QF020_formula_ap(A):
    r = calc(A, [{**line(qty="1", buy="100000", unit="200000"), "__formulas": {"AP price(VND)": "=BUY*1.2"}}])[0]
    assert r["AP price(VND)"] == pytest.approx(120000)


def test_QF021_circular_formula_flagged_and_values_kept(A):
    r = calc(A, [{**line(qty="1", buy="100000", ap="150000", unit="200000"),
                  "__formulas": {"AP price(VND)": "=UNIT*0.9", "Unit price(VND)": "=AP*1.1"}}])[0]
    assert r["__formula_error"] is True and "vòng" in r["Cảnh báo"].lower()


def test_QF022_broken_formula_not_zero(A):
    r = calc(A, [{**line(qty="1", buy="100000", ap="150000", unit="200000"), "__formulas": {"Unit price(VND)": "=1000+"}}])[0]
    assert r["__formula_error"] is True and r["Unit price(VND)"] == 200000


def test_QF023_round_step_only_for_formula_price(A):
    typed = calc(A, [line(qty="1", buy="100000", ap="150000", unit="1234567")], round_step=10000)[0]
    assert typed["Unit price(VND)"] == 1234567
    f = calc(A, [{**line(qty="1", buy="100000", ap="1234567"), "__formulas": {"Unit price(VND)": "=AP"}, "__explicit_unit_formula": True}], round_step=10000)[0]
    assert f["Unit price(VND)"] == 1240000


def test_QF024_qty_zero_warns(A):
    r = calc(A, [line(qty="0", buy="1", ap="2", unit="2")])[0]
    assert "Số lượng phải lớn hơn 0" in r["Cảnh báo"]


def test_QF025_negative_qty_warns(A):
    r = calc(A, [line(qty="-3", buy="1", ap="2", unit="2")])[0]
    assert "Số lượng phải lớn hơn 0" in r["Cảnh báo"]


def test_QF026_no_price_warns(A):
    r = calc(A, [line(qty="1", buy="100")])[0]
    assert "Chưa có giá bán" in r["Cảnh báo"]


def test_QF027_ap_missing_tag(A):
    r = calc(A, [line(qty="1", buy="100", unit="300")])[0]
    assert A.AP_MISS_TAG in r["Cảnh báo"]


def test_QF028_old_warnings_not_accumulated(A):
    first = calc(A, [line(qty="1", buy="200000", ap="150000", unit="150000")])
    again = A.quote_calculate(pd.DataFrame(first), dict(P0)).to_dict("records")[0]
    assert again["Cảnh báo"].count("LỖ") == 1


def test_QF029_line_override_beats_global(A):
    r = calc(A, [line(qty="1", buy="100000", ap="200000", unit="200000", tax="0")], tax=10)[0]
    assert r["Import tax(%)"] == 0


def test_QF030_profit_pct_string(A):
    r = calc(A, [line(qty="1", buy="100000", ap="125000", unit="125000")])[0]
    assert r["Profit(%)"] == "20.00%"


# QF031–QF034: property-based (Hypothesis sinh dữ liệu)
money = st.integers(min_value=0, max_value=5_000_000_000)
pct = st.sampled_from([0, 2, 2.5, 3, 5, 8, 10, 30])


@settings(max_examples=300, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(q=st.integers(1, 100000), b=money, a=money, u=money, e=pct, by=pct, t=pct, v=pct, m=pct, p=pct, s=st.integers(0, 10_000_000))
def test_QF031_property_profit_matches_oracle(A, q, b, a, u, e, by, t, v, m, p, s):
    r = calc(A, [line(qty=str(q), buy=b, ap=a, unit=u, end=e, buyer=by, tax=t, vat=v, mgmt=m, pay=p, ship=s)])[0]
    o = oracle(q, b, a, u, e, by, t, v, m, s, p)
    assert math.isclose(r["Profit(VND)"], float(o["profit"]), rel_tol=1e-9, abs_tol=0.5)
    assert all(math.isfinite(r[c]) for c in ("Profit(VND)", "Total price(VND)", "GAP"))


@settings(max_examples=150, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(n=st.integers(1, 30), seed=st.integers(0, 10**6))
def test_QF032_property_rows_independent_and_order_preserved(A, n, seed):
    import random
    R = random.Random(seed)
    rows = [line(qty=str(R.randint(1, 50)), buy=R.randint(0, 10**6), ap=R.randint(0, 10**6), unit=R.randint(0, 10**6)) for _ in range(n)]
    for i, r in enumerate(rows): r["Item code"] = f"C{i}"
    together = calc(A, rows)
    alone = [calc(A, [r])[0] for r in rows]
    assert [x["Item code"] for x in together] == [f"C{i}" for i in range(n)]
    assert [x["Profit(VND)"] for x in together] == [x["Profit(VND)"] for x in alone]


@settings(max_examples=150, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(b=st.integers(1, 10**7), a=st.integers(1, 10**7), u=st.integers(1, 10**7))
def test_QF033_property_idempotent_recalc(A, b, a, u):
    once = calc(A, [line(qty="3", buy=b, ap=a, unit=u, vat="10")])
    twice = A.quote_calculate(pd.DataFrame(once), dict(P0)).to_dict("records")
    assert once[0]["Profit(VND)"] == twice[0]["Profit(VND)"] and once[0]["Cảnh báo"] == twice[0]["Cảnh báo"]


@settings(max_examples=150, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(b=st.integers(0, 10**7), a=st.integers(0, 10**7), u=st.integers(1, 10**7), q=st.integers(1, 1000))
def test_QF034_property_warning_consistent_with_numbers(A, b, a, u, q):
    r = calc(A, [line(qty=str(q), buy=b, ap=a, unit=u)])[0]
    if r["Profit(VND)"] < 0 and r["GAP"] >= 0: assert "LỖ" in r["Cảnh báo"]
    if r["GAP"] < 0: assert A.AP_OVER_TAG in r["Cảnh báo"]
