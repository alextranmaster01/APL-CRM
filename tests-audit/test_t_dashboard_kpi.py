"""T12 – Thẻ KPI Dashboard: số trên thẻ = tổng danh sách chi tiết; đổi kỳ; ca biên 0/âm/rỗng/ngày ngược/hủy; quyền giá vốn."""
from datetime import date
import types
import pytest
import erp_dashboard_kpi as K

NOV = (date(2026, 11, 1), date(2026, 11, 30))


@pytest.fixture
def H(A):
    return dict(pdate=A.parse_date, num=A.to_float, s=A.safe_str)


ORDERS = [{"po_number": "P1", "customer": "A", "order_date": "03/11/2026", "total_price": 200},
          {"po_number": "P1", "customer": "A", "order_date": "05/11/2026", "total_price": 50},
          {"po_number": "P2", "customer": "B", "order_date": "10/11/2026", "total_price": 0},
          {"po_number": "P0", "customer": "A", "order_date": "03/10/2026", "total_price": 999},
          {"po_number": "", "customer": "A", "order_date": "03/11/2026", "total_price": 7}]
HIST = [{"quote_no": "p1", "customer": "A", "profit_vnd": 80.4}, {"quote_no": "P1", "customer": "A", "profit_vnd": -10.6},
        {"quote_no": "P1", "customer": "Khác", "profit_vnd": 1000}, {"quote_no": "P0", "customer": "A", "profit_vnd": 500}]


def test_gross_profit_sum_matches_rows_and_period(A, H):
    r = K.gross_profit(ORDERS, HIST, *NOV, cmatch=A.customer_match, **H)
    assert r["value"] == sum(x["Lợi nhuận gộp"] for x in r["rows"]) == 70     # 80 + (-11): lỗ âm vẫn cộng, khách khác không vào
    assert [x["PO"] for x in r["rows"]] == ["P1", "P2"] and r["missing"] == 1
    assert r["rows"][0]["Doanh số"] == 250 and r["rows"][0]["Ngày PO"] == date(2026, 11, 3)
    oct_ = K.gross_profit(ORDERS, HIST, date(2026, 10, 1), date(2026, 10, 31), cmatch=A.customer_match, **H)
    assert oct_["value"] == 500                                                # đổi kỳ
    assert K.gross_profit(ORDERS, HIST, NOV[1], NOV[0], cmatch=A.customer_match, **H)["rows"] == []   # ngày ngược
    assert K.gross_profit([], [], *NOV, cmatch=A.customer_match, **H)["value"] == 0


def test_cash_flow_in_minus_out(A, H):
    paid = A.PAID_STATUS
    pays = [{"payment_status": paid, "payment_date": "05/11/2026", "amount": 1000, "partner": "A", "invoice_no": "HD1"},
            {"payment_status": paid, "payment_date": "05/12/2026", "amount": 5000},       # ngoài kỳ
            {"payment_status": "Chưa thu", "payment_date": "05/11/2026", "amount": 7000},  # chưa thu
            {"payment_status": paid, "payment_date": "", "amount": 9000}]                 # thiếu ngày -> chưa thu
    sp = [{"status": A.SUP_PAY_DONE, "paid_date": "06/11/2026", "amount_vnd_paid": 300.5, "amount_vnd_est": 999, "supplier": "S"},
          {"status": "Chờ trả", "paid_date": "06/11/2026", "amount_vnd_paid": 0, "amount_vnd_est": 400}]
    exp = [{"expense_date": "2026-11-07", "amount": "120", "customer": "Toàn công ty", "detail": "Taxi"},
           {"expense_date": "2026-10-07", "amount": "999"}]
    r = K.cash_flow(pays, sp, exp, *NOV, is_paid=A.is_paid_row, done_status=A.SUP_PAY_DONE, **H)
    assert r["value"] == sum(x["Số tiền"] for x in r["rows"]) == 1000 - 300 - 120
    assert (r["in"], r["out_sup"], r["out_exp"]) == (1000, 300, 120)
    assert K.cash_flow(pays, sp, exp, date(2026, 12, 1), date(2026, 12, 31), is_paid=A.is_paid_row, done_status=A.SUP_PAY_DONE, **H)["value"] == 5000
    neg = K.cash_flow([], sp, exp, *NOV, is_paid=A.is_paid_row, done_status=A.SUP_PAY_DONE, **H)
    assert neg["value"] == -420                                               # dòng tiền âm


def test_receivable_uses_aging_and_payable(A, H):
    today = date(2026, 11, 13)
    pays = [{"partner": "A", "invoice_no": "H1", "amount": 100, "eta_payment": "01/11/2026"},
            {"partner": "A", "invoice_no": "H2", "amount": 50, "eta_payment": "30/11/2026"},
            {"partner": "B", "invoice_no": "H3", "amount": 20},
            {"partner": "C", "invoice_no": "", "amount": 999}]
    rows = A.receivable_aging(pays, today)
    bk = [n for n, *_ in A.AGING_BUCKETS] + [A.AGING_NO_DUE]
    r = K.receivable(rows, bk)
    assert r["value"] == 170 == sum(r["buckets"].values()) and r["buckets"]["Quá 1–30 ngày"] == 100
    assert K.receivable([], bk)["value"] == 0
    sp = [{"status": A.SUP_PAY_DONE, "amount_vnd_est": 5}, {"status": "Chờ trả", "amount_vnd_est": 40, "due_date": "20/11/2026"},
          {"status": "Chờ trả", "amount_vnd_est": 60}]
    p = K.payable(sp, done_status=A.SUP_PAY_DONE, **H)
    assert p["value"] == sum(x["Còn phải trả (VND)"] for x in p["rows"]) == 100 and p["rows"][-1]["Hạn trả"] is None


def test_stock_latest_snapshot(H):
    snap = [{"as_of": "31/10/2026", "sku": "X", "qty": 1, "value": 10},
            {"as_of": "05/11/2026", "sku": "X", "qty": 2, "value": 20}, {"as_of": "05/11/2026", "sku": "Y", "qty": 0, "value": 0},
            {"as_of": "05/11/2026", "sku": "Z", "qty": 3, "value": 30.4}]
    r = K.stock(snap, **H)
    assert r["as_of"] == "05/11/2026" and r["n_sku"] == 2 and r["value"] == sum(x["Giá trị tồn"] for x in r["rows"]) == 50
    assert K.stock([], **H) == {"value": 0, "n_sku": 0, "as_of": "", "rows": []}


class _Col:
    def __init__(self, log): self.log = log
    def metric(self, label, value, *a, **k): self.log.append((label, value))
    def button(self, *a, **k): return False


def _run(A, perms):
    ns, log = A._ns, []
    st = types.SimpleNamespace(session_state={}, columns=lambda n, **k: [_Col(log) for _ in range(n if isinstance(n, int) else len(n))],
                               caption=lambda *a, **k: None, dataframe=lambda *a, **k: None, column_config=None)
    data = {"crm_payments": [], "db_customer_orders": ORDERS, "crm_shared_history": HIST,
            "crm_misa_stock": [{"as_of": "05/11/2026", "sku": "X", "qty": 2, "value": 20}]}
    patch = {"st": st, "can": lambda p, role=None: p in perms, "fetch_all_rows": lambda t: data.get(t, []),
             "supplier_pay_rows": lambda: [], "supabase": types.SimpleNamespace(rpc=lambda *a: (_ for _ in ()).throw(RuntimeError("off")))}
    old = {k: ns.get(k) for k in patch}
    ns.update(patch)
    try: ns["render_kpi_cards"]()
    finally: ns.update(old)
    return dict(log)


def test_role_without_cost_hides_cost(A):
    full = _run(A, {"see_price", "see_cost", "pay_supplier"})
    gp = next(v for k, v in full.items() if k.startswith("Lợi nhuận gộp"))
    assert gp != "🔒"
    sales = _run(A, {"see_price"})
    assert next(v for k, v in sales.items() if k.startswith("Lợi nhuận gộp")) == "🔒"
    assert next(v for k, v in sales.items() if k.startswith("Dòng tiền")) == "🔒"
    assert sales["Phải trả NCC (hôm nay)"] == "🔒" and sales["Phải thu (hôm nay)"] != "🔒"
