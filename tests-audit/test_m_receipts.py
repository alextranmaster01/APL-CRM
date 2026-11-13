"""T04 (MISA M09-02): thu nhiều lần, cấn trừ 1 phiếu nhiều HĐ, thu vượt -> trả trước, xóa phiếu mở lại công nợ."""
import datetime as dt
TODAY = dt.date(2026, 11, 13)
PAID = "Đã nhận thanh toán"

def pay(i, amt, inv="HD", due="01/11/2026", cus="HANSOL", po=None, st="Đợi thanh toán", pd=""):
    return {"id": i, "po_no": po or f"PO{i}", "partner": cus, "amount": amt, "invoice_no": f"{inv}{i}" if inv else "",
            "eta_payment": due, "payment_status": st, "payment_date": pd}

def plan(A, pays, rcp, amt, **k):
    k.setdefault("receipt_date", TODAY); k.setdefault("today", TODAY); k.setdefault("receipt_no", f"PT{len(rcp)}")
    return A.receipt_plan(pays, rcp, "HANSOL", amt, **k)

def post(A, pays, rcp, amt, **k):
    """Mô phỏng nút Ghi phiếu thu: thêm dòng + cập nhật crm_payments."""
    e, rows, ups = plan(A, pays, rcp, amt, **k); assert not e, e
    rcp += [dict(r, id=len(rcp) + i + 1) for i, r in enumerate(rows)]
    for p in pays:
        if p["id"] in ups: p.update(ups[p["id"]])
    return rows, ups

def left(A, pays, rcp, i):
    return A.payment_left(next(p for p in pays if p["id"] == i), A.receipt_sums(rcp))


def test_R01_two_receipts_full(A):
    pays, rcp = [pay(1, 10_000_000)], []
    _, ups = post(A, pays, rcp, 4_000_000, receipt_date=dt.date(2026, 11, 5))
    assert not ups and left(A, pays, rcp, 1) == 6_000_000 and not A.is_paid_row(pays[0])
    _, ups = post(A, pays, rcp, 6_000_000, receipt_date=dt.date(2026, 11, 10))
    assert ups == {1: {"payment_status": PAID, "payment_date": "10/11/2026"}} and A.is_paid_row(pays[0])


def test_R02_partial_aging_uses_remaining(A):
    pays, rcp = [pay(1, 10_000_000), pay(2, 5_000_000, cus="LG")], []
    post(A, pays, rcp, 3_000_000)
    ag = {r["Khách"]: r for r in A.receivable_aging(A.pays_net(pays, rcp), TODAY)}
    assert ag["HANSOL"]["Tổng nợ"] == 7_000_000 and ag["LG"]["Tổng nợ"] == 5_000_000
    # chưa có phiếu thu -> như cũ
    assert A.receivable_aging(A.pays_net(pays, []), TODAY) == A.receivable_aging(pays, TODAY)


def test_R03_overpay_prepay_then_offset(A):
    pays, rcp = [pay(1, 10_000_000)], []
    rows, _ = post(A, pays, rcp, 12_000_000)
    assert sum(r["amount_vnd"] for r in rows) == 12_000_000 and A.prepay_balance(rcp, "HANSOL") == 2_000_000
    pays.append(pay(2, 3_000_000, due="20/11/2026"))
    rows, ups = post(A, pays, rcp, 1_000_000, use_prepay=2_000_000)
    assert A.prepay_balance(rcp, "HANSOL") == 0 and 2 in ups and left(A, pays, rcp, 2) == 0
    assert sum(r["amount_vnd"] for r in rows if r["payment_id"]) == 3_000_000


def test_R04_overpay_block_mode(A):
    e, rows, _ = plan(A, [pay(1, 1_000)], [], 1_500, overpay="block")
    assert e and "vượt" in e[0] and not rows


def test_R05_manual_alloc_over_invoice_blocked(A):
    e, *_ = plan(A, [pay(1, 1_000)], [], 2_000, alloc={1: 2_000})
    assert e and "vượt 1,000" in e[0]


def test_R06_alloc_sum_mismatch(A):
    pays = [pay(1, 1_000), pay(2, 1_000)]
    e, *_ = plan(A, pays, [], 1_000, alloc={1: 800, 2: 700})
    assert e and "lệch 500" in e[0]


def test_R07_one_receipt_three_invoices_fifo(A):
    pays = [pay(1, 1_000_000, due="20/11/2026"), pay(2, 2_000_000, due="01/10/2026"), pay(3, 3_000_000, due="05/11/2026"),
            pay(4, 9_000_000, cus="LG")]
    rcp = []
    rows, ups = post(A, pays, rcp, 5_500_000)
    by = {r["payment_id"]: r["amount_vnd"] for r in rows}
    assert by == {2: 2_000_000, 3: 3_000_000, 1: 500_000} and sum(by.values()) == 5_500_000
    assert set(ups) == {2, 3} and all(r["partner"] == "HANSOL" for r in rows)


def test_R08_other_customer_invoice_blocked(A):
    e, *_ = plan(A, [pay(1, 1_000), pay(2, 1_000, cus="LG")], [], 1_000, alloc={2: 1_000})
    assert e and "không phải HĐ" in e[0]


def test_R09_delete_reopens(A):
    pays, rcp = [pay(1, 10_000_000)], []
    post(A, pays, rcp, 4_000_000, receipt_no="PT-A", receipt_date=dt.date(2026, 11, 5))
    post(A, pays, rcp, 6_000_000, receipt_no="PT-B", receipt_date=dt.date(2026, 11, 10))
    e, ids, ups = A.receipt_delete_plan(pays, rcp, "PT-B")
    assert not e and ids and ups == {1: {"payment_status": "Đợi thanh toán", "payment_date": ""}}
    e, ids, ups = A.receipt_delete_plan(pays, rcp, "PT-A")   # xóa phiếu đầu: vẫn đủ? không -> mở lại
    assert ups[1]["payment_status"] == "Đợi thanh toán"


def test_R10_delete_used_prepay_blocked(A):
    pays, rcp = [pay(1, 1_000)], []
    post(A, pays, rcp, 1_500, receipt_no="PT-A")
    pays.append(pay(2, 500))
    post(A, pays, rcp, 0, use_prepay=500, receipt_no="PT-B")
    e, ids, _ = A.receipt_delete_plan(pays, rcp, "PT-A")
    assert e and "cấn trừ" in e[0] and not ids
    e, ids, ups = A.receipt_delete_plan(pays, rcp, "PT-B")
    assert not e and len(ids) == 2 and 2 in ups


def test_R11_foreign_currency(A):
    pays, rcp = [pay(1, 10_000_000), pay(2, 20_000_000)], []
    rows, _ = post(A, pays, rcp, 1_000.01, currency="USD", rate=25_400.5)
    vnd = round(1_000.01 * 25_400.5)
    assert sum(r["amount_vnd"] for r in rows) == vnd and round(sum(r["amount"] for r in rows), 2) == 1_000.01
    assert all(r["currency"] == "USD" and r["rate"] == 25_400.5 for r in rows)
    e, *_ = plan(A, pays, rcp, 100, currency="USD", rate=0)
    assert e and "tỷ giá" in e[0]


def test_R12_edge_zero_negative_future_empty(A):
    pays = [pay(1, 1_000)]
    assert plan(A, pays, [], 0)[0] == ["Chưa có số tiền thu"]
    assert "âm" in plan(A, pays, [], -5)[0][0]
    assert "tương lai" in plan(A, pays, [], 100, receipt_date=TODAY + dt.timedelta(days=1))[0][0]
    assert "trả trước" in plan(A, pays, [], 0, use_prepay=10)[0][0].lower()
    e, rows, _ = plan(A, [], [], 1_000)          # không có HĐ nợ -> toàn bộ thành trả trước
    assert not e and rows[0]["payment_id"] is None and rows[0]["amount_vnd"] == 1_000


def test_R13_legacy_paid_untouched(A):
    p = pay(1, 1_000, st=PAID, pd="01/11/2026")
    assert A.receipt_open([p], [], "HANSOL") == [] and A.pays_net([p], []) == [p]
    e, rows, ups = plan(A, [p], [], 1_000, alloc={1: 1_000})
    assert e and not ups


def test_R14_guard_counts_receipts(A):
    pays, rcp = [pay(1, 10_000_000, po="PO-X")], []
    post(A, pays, rcp, 6_000_000)
    assert A.customer_po_pay_guard("HANSOL", "PO-X", 20_000_000, pays, receipts=rcp) == []
    pays[0]["invoice_no"] = ""          # bỏ HĐ để chỉ còn số đã thu
    e = A.customer_po_pay_guard("HANSOL", "PO-X", 5_000_000, pays, receipts=rcp)
    assert e and "đã thu 6,000,000" in e[0]
    assert A.customer_po_pay_guard("HANSOL", "PO-X", 5_000_000, pays) == []      # không truyền receipts -> như cũ


def test_R15_pandas_float_id(A):
    pays = [dict(pay(1, 1_000), id=1.0)]
    rows, ups = plan(A, pays, [], 1_000)[1:]
    assert rows[0]["payment_id"] == 1 and isinstance(rows[0]["payment_id"], int) and list(ups) == [1]
