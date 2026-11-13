"""T11 – Ngân sách dự án vs thực tế."""
from decimal import Decimal
from erp_project_budget import budget_vs_actual, pct_text, level

P = {"project_code": "DA1", "po_refs": "PO-A, po-b", "budget_vnd": 1_000_000}
SUP = [{"po_number": "N1", "customer_po": "PO-A", "total_vnd": 500_000},
       {"po_number": "N2", "customer_po": " po-b ", "total_vnd": "200000.4"},
       {"po_number": "N3", "customer_po": "PO-X", "total_vnd": 9_999_999}]
EXP = [{"customer_po": "PO-A", "detail": "Taxi", "amount": 100_000, "scope": "Chi bổ sung"},
       {"customer_po": "PO-A", "detail": "Đã trong PO", "amount": 777, "scope": "Đã trong giá vốn PO"},
       {"customer_po": "", "detail": "Toàn công ty", "amount": 5_000, "scope": "Chi bổ sung"}]


def test_normal():
    r = budget_vs_actual(P, SUP, EXP)
    assert r["actual"] == Decimal(800_000) and r["diff"] == Decimal(200_000)
    assert pct_text(r["pct"]) == "80.0%" and r["level"] == "warn"
    assert {s[0] for s in r["sources"]} == {"PO NCC", "Chi phí công ty"} and len(r["sources"]) == 3


def test_no_budget():
    r = budget_vs_actual(dict(P, budget_vnd=None), SUP, EXP)
    assert r["pct"] is None and pct_text(r["pct"]) == "–" and r["level"] == "na"
    assert r["diff"] == -r["actual"]


def test_exact_100_and_over():
    assert budget_vs_actual(dict(P, budget_vnd=800_000), SUP, EXP)["level"] == "warn"   # đúng 100% chưa đỏ
    r = budget_vs_actual(dict(P, budget_vnd=799_999), SUP, EXP)
    assert r["level"] == "bad" and r["diff"] == Decimal(-1)


def test_deleted_and_empty():
    sup = [dict(SUP[0], deleted=True), SUP[1]]
    exp = [dict(EXP[0], deleted="true")]
    assert budget_vs_actual(P, sup, exp)["actual"] == Decimal(200_000)
    assert budget_vs_actual(dict(P, po_refs=""), SUP, EXP)["actual"] == 0
    assert budget_vs_actual({}, [], [])["pct"] is None


def test_bad_numbers_and_thresholds():
    r = budget_vs_actual(P, [{"customer_po": "PO-A", "total_vnd": "abc"}, {"customer_po": "PO-A", "total_vnd": "nan"}], None)
    assert r["actual"] == 0
    assert level(Decimal(79), 70, 90) == "warn" and level(Decimal(91), 70, 90) == "bad" and level(Decimal(10)) == "ok"
