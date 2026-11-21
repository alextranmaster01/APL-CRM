"""21/11 anh Alex: Comm mặc định lấy số báo giá; ghi Comm gắn PO ở sổ chi phí = số thực tế THAY số báo giá, không trừ 2 lần."""
import json
from decimal import Decimal
import erp_expenses as E

K = ['Total price(VND)', 'Total buying price(VND)', 'GAP', 'End user(%)', 'Buyer(%)', 'Management fee(%)', 'Import tax(%)', 'VAT', 'Transportation', 'Payback(%)', 'Profit(VND)']
ITEM = dict(zip(K, (100, 60, 0, 4, 3, 2, 0, 0, 1, 0, 30)))
HIST = [{"customer": "KH", "quote_no": "P1", "date": "2026-11-01", "profit_vnd": 60, "config_data": json.dumps({"full_data": [ITEM, ITEM]})}]


def exp(cat, amt, po="P1", scope=E.ADDITIONAL, cus="KH"):
    return {"expense_date": "2026-11-10", "customer": cus, "customer_po": po, "category": cat, "cost_group": cat, "scope": scope, "amount": str(amt)}


def test_mac_dinh_lay_so_bao_gia():
    r = E.cost_report(HIST, [])
    assert r["net"] == 60 and r["comm_back"] == 0


def test_comm_thuc_te_thay_so_bao_gia_khong_tru_2_lan():
    r = E.cost_report(HIST, [exp("Comm", 10)])     # báo giá End user + Buyer = 14 -> thực tế 10: lãi tăng 4
    assert r["comm_back"] == 14 and r["net"] == 64 and r["comm_po"] == {("kh", "p1"): Decimal(14)}


def test_comm_khong_gan_po_va_khoan_khac_van_la_chi_bo_sung():
    r = E.cost_report(HIST, [exp("Comm", 10, po=""), exp("Taxi", 5)])
    assert r["comm_back"] == 0 and r["net"] == 45


def test_comm_cho_doi_soat_chua_thay():
    assert E.cost_report(HIST, [exp("Comm", 10, scope=E.PENDING)])["comm_back"] == 0


def test_comm_estimate_thieu_so():
    assert E.comm_estimate([{"End user(%)": 1}]) is None and E.comm_estimate([]) is None


def test_dashboard_profit_adjustment_cung_ham():
    # Dashboard: lãi + profit_adjustment = Chi phí Net Profit
    ex = [exp("Comm", 10)]
    assert 60 + E.profit_adjustment(ex, HIST) == E.cost_report(HIST, ex)["net"] == 64
