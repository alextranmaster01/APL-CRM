"""T13 quỹ ngoại tệ: tỷ giá xuất quỹ bình quân tức thời (MISA M03-03) / cuối kỳ tháng (M03-04). Số so tay."""
import pytest


def tx(i, d, dirn, fc, rate=0, cur="RMB", **k):
    return {"id": i, "doc_date": d, "direction": dirn, "amount_fc": fc, "rate": rate, "currency": cur, **k}


CHAIN = [tx(1, "01/10/2026", "in", 1000, 3500), tx(2, "05/10/2026", "in", 2000, 3600),
         tx(3, "10/10/2026", "out", 1500), tx(4, "15/10/2026", "in", 1000, 3700), tx(5, "20/10/2026", "out", 2500)]


def outs(calc): return [(r["rate"], r["amount_vnd"]) for r in calc if r["direction"] == "out"]


def test_M01_instant_hand_calc(A):
    calc, bal, errs = A.fx_ledger_replay(CHAIN, "instant")
    assert not errs
    # 3.500.000 + 7.200.000 = 10.700.000 / 3000 = 3566,6667 -> 1500 = 5.350.000; tồn 1500 / 5.350.000
    # + 3.700.000 -> 2500 / 9.050.000 = 3620 -> chi 2500 = 9.050.000; tồn 0
    assert outs(calc) == [(3566.6667, 5_350_000), (3620.0, 9_050_000)]
    assert bal["RMB"] == (0.0, 0)


def test_M02_period_month(A):
    calc, bal, errs = A.fx_ledger_replay(CHAIN, "period")
    # (0 + 14.400.000) / 4000 = 3600 cho cả 2 lần chi trong tháng 10
    assert not errs and outs(calc) == [(3600.0, 5_400_000), (3600.0, 9_000_000)] and bal["RMB"] == (0.0, 0)


def test_M03_period_opening_balance(A):
    rows = [tx(1, "01/10/2026", "in", 1000, 3500), tx(2, "20/10/2026", "out", 400),
            tx(3, "02/11/2026", "in", 400, 3800), tx(4, "10/11/2026", "out", 500)]
    calc, bal, _ = A.fx_ledger_replay(rows, "period")
    # T10: 3500 -> chi 400 = 1.400.000, tồn 600 / 2.100.000. T11: (2.100.000 + 1.520.000)/(600+400) = 3620 -> 500 = 1.810.000
    assert outs(calc) == [(3500.0, 1_400_000), (3620.0, 1_810_000)] and bal["RMB"] == (500.0, 1_810_000)


def test_M04_overspend_blocked(A):
    calc, bal, errs = A.fx_ledger_replay([tx(1, "01/10/2026", "in", 100, 3500), tx(2, "02/10/2026", "out", 100.01)])
    assert errs and "vượt" in errs[0] and bal["RMB"] == (100.0, 350_000)


def test_M05_out_before_in_same_day_by_id(A):
    # cùng ngày: theo thứ tự nhập liệu (id) -> chi trước khi nhập = vượt tồn
    assert A.fx_ledger_errors([tx(2, "01/10/2026", "in", 100, 3500), tx(1, "01/10/2026", "out", 50)])
    assert not A.fx_ledger_errors([tx(1, "01/10/2026", "in", 100, 3500), tx(2, "01/10/2026", "out", 50)])


def test_M06_edit_first_recalcs_later(A):
    edited = [dict(CHAIN[0], rate=3400)] + CHAIN[1:]
    calc = A.fx_ledger_replay(edited, "instant")[0]
    # 3.400.000 + 7.200.000 = 10.600.000/3000 -> 1500 = 5.300.000; còn 5.300.000 + 3.700.000 = 9.000.000 / 2500 = 3600
    assert outs(calc) == [(3533.3333, 5_300_000), (3600.0, 9_000_000)]
    stored = A.fx_ledger_replay(CHAIN, "instant")[0]
    ups = A.fx_out_updates(stored, calc)
    assert [u[0] for u in ups] == [3, 5] and ups[0][1] == {"rate": 3533.3333, "amount_vnd": 5_300_000}
    assert A.fx_out_updates(calc, calc) == []


def test_M07_delete_in_makes_later_overspend(A):
    rows = [dict(CHAIN[1], deleted=True) if r["id"] == 2 else r for r in CHAIN]
    assert A.fx_ledger_errors(rows)


def test_M08_rounding_remainder_zero_balance(A):
    rows = [tx(1, "01/10/2026", "in", 3, 3333.33), tx(2, "02/10/2026", "out", 1), tx(3, "03/10/2026", "out", 1), tx(4, "04/10/2026", "out", 1)]
    for m in ("instant", "period"):
        calc, bal, _ = A.fx_ledger_replay(rows, m)
        assert sum(v for _, v in outs(calc)) == 10_000 and bal["RMB"] == (0.0, 0)


def test_M09_multi_currency_and_cny_alias(A):
    rows = [tx(1, "01/10/2026", "in", 100, 25000, "USD"), tx(2, "01/10/2026", "in", 100, 3500, "CNY"),
            tx(3, "02/10/2026", "out", 50, cur="rmb")]
    _, bal, errs = A.fx_ledger_replay(rows)
    assert not errs and bal == {"USD": (100.0, 2_500_000), "RMB": (50.0, 175_000)}


def test_M10_zero_negative_empty(A):
    assert A.fx_ledger_replay([]) == ([], {}, [])
    assert A.fx_ledger_errors([tx(1, "01/10/2026", "in", 0, 3500)])
    assert A.fx_ledger_errors([tx(1, "01/10/2026", "in", -5, 3500)])
    assert A.fx_ledger_errors([tx(1, "01/10/2026", "in", 5, 0)])
    assert A.fx_ledger_errors([tx(1, "01/10/2026", "out", 5)])


def test_M11_rate_diff_vs_supplier_est(A):
    calc = A.fx_ledger_replay([tx(1, "01/10/2026", "in", 1000, 3600), tx(2, "05/10/2026", "out", 1000, ref="77")])[0]
    d = A.fx_rate_diff(calc, [{"id": 77, "supplier_po": "NCC-1", "stage": "Cọc", "amount_vnd_est": 3_500_000}])
    assert d == [{"id": 2, "ref": "77", "supplier_po": "NCC-1", "stage": "Cọc", "amount_vnd": 3_600_000, "amount_vnd_est": 3_500_000, "diff": 100_000}]


def test_M12_reversed_dates_sorted(A):
    shuffled = list(reversed(CHAIN))
    assert outs(A.fx_ledger_replay(shuffled)[0]) == outs(A.fx_ledger_replay(CHAIN)[0])


@pytest.mark.parametrize("m", ["instant", "period"])
def test_M13_method_default_unknown(A, m):
    assert m in A.FX_METHODS and A.fx_cur("cny") == "RMB"
