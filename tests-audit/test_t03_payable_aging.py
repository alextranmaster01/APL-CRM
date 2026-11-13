"""T03 – Tuổi nợ phải trả NCC (MISA M10-03): payable_aging dùng chung AGING_BUCKETS với phải thu."""
from datetime import date, timedelta
import pytest
from _load import app
A = app()
TODAY = date(2026, 11, 13)

def row(sup="NCC1", days_late=0, amt=1000, status="Chờ trả", cur="VND", fc=0, due=...):
    d = (TODAY - timedelta(days=days_late)).strftime("%d/%m/%Y") if due is ... else due
    return {"supplier": sup, "due_date": d, "amount_vnd_est": amt, "status": status, "currency": cur, "amount_fc": fc}

@pytest.mark.parametrize("late,bucket", [(-5, "Chưa đến hạn"), (0, "Chưa đến hạn"), (1, "Quá 1–30 ngày"), (30, "Quá 1–30 ngày"),
    (31, "Quá 31–60 ngày"), (60, "Quá 31–60 ngày"), (61, "Quá 61–90 ngày"), (90, "Quá 61–90 ngày"), (91, "Quá > 90 ngày")])
def test_buckets_bien(late, bucket):
    r, = A.payable_aging([row(days_late=late)], TODAY)
    assert r[bucket] == 1000 and r["Tổng nợ"] == 1000 and r["Quá hạn lâu nhất"] == max(late, 0)
    assert sum(r[n] for n, *_ in A.AGING_BUCKETS) == r["Tổng nợ"]

def test_dung_chung_buckets_phai_thu():
    for late in (-1, 0, 1, 30, 31, 60, 61, 90, 91):
        due = TODAY - timedelta(days=late)
        rec, = A.receivable_aging([{"partner": "K", "invoice_no": "H", "eta_payment": due.strftime("%d/%m/%Y"), "amount": 5}], TODAY)
        pay, = A.payable_aging([row(days_late=late, amt=5)], TODAY)
        assert [n for n, *_ in A.AGING_BUCKETS if rec[n]] == [n for n, *_ in A.AGING_BUCKETS if pay[n]]

def test_bo_da_tra_thieu_han_rong():
    assert A.payable_aging([], TODAY) == [] and A.payable_aging(None, TODAY) == []
    assert A.payable_aging([row(status=A.SUP_PAY_DONE), row(due=""), row(due=None)], TODAY) == []

def test_nhom_ncc_sap_xep_ngoai_te():
    rs = A.payable_aging([row("NCC A", 5, 100, cur="RMB", fc=10.5), row("ncc a ", 40, 200, cur="RMB", fc=20),
                          row("NCC A", -3, 50, cur="USD", fc=2), row("NCC B", 40, 900), row("NCC C", 0, 0)], TODAY)
    assert [r["NCC"] for r in rs] == ["NCC B", "NCC A", "NCC C"]   # trễ 40 = 40 -> tổng lớn trước
    a = rs[1]
    assert a["Tổng nợ"] == 350 and a["Số đợt"] == 3 and a["Quá 1–30 ngày"] == 100 and a["Quá 31–60 ngày"] == 200 and a["Chưa đến hạn"] == 50
    assert a["Ngoại tệ"] == "30.50 RMB · 2.00 USD" and rs[0]["Ngoại tệ"] == ""

def test_ngay_nguoc_va_so_am():
    r, = A.payable_aging([row(days_late=-400, amt=-100)], TODAY)
    assert r["Chưa đến hạn"] == -100 and r["Quá hạn lâu nhất"] == 0
