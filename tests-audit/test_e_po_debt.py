"""PS: trạng thái PO khách (tính từ PO NCC con); SP: lịch trả NCC; AR: tuổi nợ phải thu; DD: hạn thanh toán;
ID: ghép dòng PO ↔ báo giá; WF: chống gắn PO nhầm khách; GR: cảnh báo công nợ."""
from datetime import date, timedelta
import itertools
import pytest
import erp_workflow as wf
import erp_guardrails as gr
from po_quote_identity import match_quote_line

K = ["Arrived", "Delivered", "", "Waiting", "Chờ đặt hàng", "Ordered", "Shipping"]


def oracle_state(status, kids):
    if status == "Delivered": return "Đã giao"
    if not kids: return "Hàng đã về kho" if status == "Arrived" else "Chờ đặt hàng NCC"
    if all(k in ("Arrived", "Delivered") for k in kids): return "Hàng đã về kho"
    if any(k in ("", "Waiting", "Chờ đặt hàng") for k in kids): return "Chờ đặt hàng NCC"
    return "Đã đặt NCC – chờ hàng về"


COMBOS = [(s, ks) for s in ("", "Delivered", "Arrived") for n in (0, 1, 2) for ks in itertools.combinations_with_replacement(K, n)]


@pytest.mark.parametrize("status,kids", COMBOS, ids=[f"PS{i:03d}" for i in range(1, len(COMBOS) + 1)])
def test_PS_state_truth_table(A, status, kids):
    assert A.cust_po_state(status, [{"status": k} for k in kids]) == oracle_state(status, list(kids))


def test_PS_ncc_label_uses_tracking(A):
    assert A.po_state_vi("N1", "NCC", "Arrived", {}) == A.track_status_vi("Arrived", "NCC")


def test_PS_customer_kids_lookup_case_insensitive(A):
    assert A.po_state_vi("po-1", "KH", "", {"PO-1": [{"status": "Arrived"}]}) == "Hàng đã về kho"


D0 = date(2026, 11, 1)
SP = [
    ("SP01", "", None, [("Trả 100%", 100.0, D0)]),
    ("SP02", "100% in advance", None, [("Trả 100%", 100.0, D0)]),
    ("SP03", "30% cọc, 70% trước giao", "2026-11-20", [("Cọc 30%", 30.0, D0), ("Còn lại 70%", 70.0, date(2026, 11, 20))]),
    ("SP04", "NET 30", "2026-11-10", [("Trả 100%", 100.0, date(2026, 12, 10))]),
    ("SP05", "30 days", "2026-11-10", [("Trả 100%", 100.0, date(2026, 12, 10))]),
    ("SP06", "30%", "2026-11-10", [("Cọc 30%", 30.0, D0), ("Còn lại 70%", 70.0, date(2026, 11, 10))]),
    ("SP07", "50%,50%", None, [("Cọc 50%", 50.0, D0), ("Còn lại 50%", 50.0, D0)]),
    ("SP08", "30% deposit, 70% 15 ngày sau khi nhận", "2026-11-10", [("Cọc 30%", 30.0, D0), ("Còn lại 70%", 70.0, date(2026, 11, 25))]),
]


@pytest.mark.parametrize("cid,term,eta,exp", SP, ids=[s[0] for s in SP])
def test_SP_supplier_pay_plan(A, cid, term, eta, exp):
    assert A.supplier_pay_plan(term, D0, eta) == exp


def test_SP09_over_100pct_blocked(A):
    """Anh Alex 06/11: tổng >100% -> không tự lập lịch (không đổi thành trả 100% ngay), báo lỗi."""
    with pytest.raises(ValueError, match="110"):
        A.supplier_pay_plan("30% cọc, 70% trước giao, 10% bảo hành", D0, "2026-11-20")


@pytest.mark.parametrize("term,bad", [("30% cọc, 70% trước giao, 10% bảo hành", True), ("50%,60%", True), ("100,6%", True),
                                      ("30% cọc, 70% trước giao", False), ("NET 30", False), ("", False), ("100.4%", False), ("20%", False)])
def test_SP09b_pay_term_error(A, term, bad):
    assert bool(A.pay_term_error(term)) is bad


def test_SP09c_create_skips_bad_term_and_notifies(A, monkeypatch):
    rows = {"crm_supplier_payments": [], "crm_suppliers": [{"short_name": "S1", "payment_term": "30%, 80%"}, {"short_name": "S2", "payment_term": "30%, 70%"}],
            "db_supplier_orders": [{"po_number": "N1", "supplier": "S1", "total_vnd": 100, "order_date": "2026-11-01"},
                                   {"po_number": "N2", "supplier": "S2", "total_vnd": 100, "order_date": "2026-11-01"}]}
    ins, notes = [], []
    monkeypatch.setitem(A._ns, "supplier_pay_rows", lambda: [])
    monkeypatch.setitem(A._ns, "CURRENT_USER", {"username": "t"})
    monkeypatch.setitem(A._ns, "fetch_all_rows", lambda t, *a, **k: rows.get(t, []))
    monkeypatch.setitem(A._ns, "db_insert", lambda t, r: ins.extend(r))
    monkeypatch.setitem(A._ns, "_bump", lambda *a: None)
    monkeypatch.setitem(A._ns, "audit", lambda *a, **k: None)
    monkeypatch.setitem(A._ns, "notify", lambda text, level="warn", key=None: notes.append((text, level)))
    assert A.supplier_pay_create(["N1", "N2"]) == 1
    assert {r["supplier_po"] for r in ins} == {"N2"} and notes and "N1" in notes[0][0] and notes[0][1] == "bad"


def test_SP10_plan_percentages_always_sum_100(A):
    for term in ("", "20%", "20% 30%", "10% 20% 70%", "33.3% 33.3% 33.4%", "abc", "NET 60"):
        assert sum(p for _, p, _ in A.supplier_pay_plan(term, D0, "2026-12-01")) == pytest.approx(100, abs=0.01), term


TODAY = date(2026, 11, 6)
AR = [("AR01", -5, "Chưa đến hạn"), ("AR02", 0, "Chưa đến hạn"), ("AR03", 1, "Quá 1–30 ngày"), ("AR04", 30, "Quá 1–30 ngày"),
      ("AR05", 31, "Quá 31–60 ngày"), ("AR06", 60, "Quá 31–60 ngày"), ("AR07", 61, "Quá 61–90 ngày"), ("AR08", 90, "Quá 61–90 ngày"),
      ("AR09", 91, "Quá > 90 ngày"), ("AR10", 400, "Quá > 90 ngày")]


@pytest.mark.parametrize("cid,late,bucket", AR, ids=[a[0] for a in AR])
def test_AR_aging_buckets(A, cid, late, bucket):
    due = (TODAY - timedelta(days=late)).isoformat()
    rows = A.receivable_aging([{"partner": "ACME", "invoice_no": "HD1", "eta_payment": due, "amount": 1000}], TODAY)
    assert rows[0][bucket] == 1000 and rows[0]["Tổng nợ"] == 1000


def test_AR11_paid_and_uninvoiced_excluded(A):
    rows = A.receivable_aging([
        {"partner": "A", "invoice_no": "", "eta_payment": "2026-10-01", "amount": 5},
        {"partner": "A", "invoice_no": "H", "eta_payment": "2026-10-01", "amount": 7, "payment_status": A.PAID_STATUS, "payment_date": "2026-10-02"},
        {"partner": "A", "invoice_no": "H2", "eta_payment": "2026-10-01", "amount": 11}], TODAY)
    assert rows[0]["Tổng nợ"] == 11 and rows[0]["Số HĐ"] == 1


def test_AR12_missing_due_date_not_hidden(A):
    """HĐ đã xuất chưa có hạn thanh toán bị bỏ khỏi bảng tuổi nợ -> tổng nợ thấp hơn thực tế (nên hiện nhóm 'Chưa có hạn')."""
    rows = A.receivable_aging([{"partner": "A", "invoice_no": "H", "eta_payment": "", "amount": 9}], TODAY)
    assert rows and rows[0]["Tổng nợ"] == 9


@pytest.mark.parametrize("cid,term,inv,exp", [
    ("DD01", "45", date(2026, 1, 10), date(2026, 2, 24)), ("DD02", "NET 30", date(2026, 1, 31), date(2026, 3, 2)),
    ("DD03", "TT at 30th of next month", date(2026, 1, 15), date(2026, 2, 28)), ("DD04", "ngày 30 tháng sau", date(2026, 12, 5), date(2027, 1, 30)),
    ("DD05", "", date(2026, 1, 1), date(2026, 1, 31))], ids=lambda x: x if isinstance(x, str) and x.startswith("DD") else "")
def test_DD_payment_due_date(A, monkeypatch, cid, term, inv, exp):
    monkeypatch.setitem(A._ns, "fetch_all_rows", lambda t, *a, **k: [{"short_name": "ACME", "payment_term": term}])
    assert A.payment_due_date("acme", inv)[0] == exp


Q = lambda code, name, specs, hid="H1", qn="BG1": {"item_code": code, "item_name": name, "specs": specs, "history_id": hid, "quote_no": qn}


def test_ID01_exact_code(): assert match_quote_line([Q("SMC-123", "Cylinder", "")], "SMC-123", "Cylinder", "")[1] == "matched"
def test_ID02_different_codes_never_match(): assert match_quote_line([Q("SMC-123", "Cylinder", "")], "SMC-124", "Cylinder", "")[1] == "missing"
def test_ID03_similar_name_no_code_not_matched(): assert match_quote_line([Q("", "Cylinder 50mm", "")], "", "Cylinder 63mm", "")[1] == "missing"
def test_ID04_same_code_conflicting_dims(): assert match_quote_line([Q("ABC123", "Valve", "DN15")], "ABC123", "Valve", "DN25")[1] == "missing"
def test_ID05_ambiguous_same_snapshot(): assert match_quote_line([Q("", "Valve", "24V"), Q("", "Valve", "24V")], "", "Valve", "24V")[1] == "ambiguous"
def test_ID06_unicode_vietnamese(): assert match_quote_line([Q("", "Van điện từ", "Đồng")], "", "VAN DIEN TU", "dong")[1] == "matched"
def test_ID07_chinese_text(): assert match_quote_line([Q("", "电磁阀", "24V")], "", "电磁阀", "24V")[1] in ("matched", "missing")
def test_ID08_new_vs_used_same_code_must_not_match():
    """Cùng mã nhưng NEW vs USED là 2 hàng khác giá -> không được tự khôi phục giá báo cũ."""
    assert match_quote_line([Q("317115", "Motor NEW", "")], "317115", "Motor USED", "")[1] != "matched"
def test_ID09_original_vs_copy_same_code_must_not_match():
    assert match_quote_line([Q("PA-G3565", "Sensor ORIGINAL", "")], "PA-G3565", "COPY PART Sensor", "")[1] != "matched"
def test_ID10_empty_input(): assert match_quote_line([Q("A", "B", "")], "", "", "") == (None, "missing")


def test_WF01_cross_customer_conflict_detected():
    rows = [{"customer": "ACME", "po_number": "P1"}, {"customer": "BETA", "po_number": "p1 "}]
    assert len(wf.cross_customer_conflicts(rows)) == 1


def test_WF02_same_customer_multiple_lines_no_conflict():
    assert wf.cross_customer_conflicts([{"customer": "ACME", "po_number": "P1"}] * 5) == []


def test_WF03_po_customers_for_number_excludes_self():
    rows = [{"customer": "ACME", "po_number": "P1"}, {"customer": "BETA", "po_number": "P1"}]
    assert wf.po_customers_for_number(rows, "P1", "ACME") == ["BETA"]


def test_GR01_paid_without_unc_flagged():
    out = gr.supplier_payment_exceptions([{"supplier_po": "N1", "status": "Đã trả", "paid_date": "2026-11-01", "ref_no": ""}], [], [], TODAY)
    assert "supplier_paid_unverified" in out


def test_GR02_overdue_and_soon():
    sp = [{"supplier_po": "N1", "status": "Chưa trả", "due_date": "2026-11-01"}, {"supplier_po": "N2", "status": "Chưa trả", "due_date": "2026-11-08"}]
    out = gr.supplier_payment_exceptions(sp, [], [], TODAY)
    assert len(out["supplier_pay_overdue"]) == 1 and len(out["supplier_pay_soon"]) == 1


def test_GR03_customer_paid_without_date():
    out = gr.customer_payment_exceptions([{"po_no": "P", "payment_status": "Đã nhận thanh toán", "payment_date": ""}])
    assert "customer_paid_unverified" in out


def test_GR04_waiting_supplier_without_plan():
    out = gr.supplier_payment_exceptions([], [{"po_number": "N9", "supplier": "S"}], [{"po_no": "N9", "order_type": "NCC", "status": "Ordered"}], TODAY)
    assert len(out["supplier_plan_review"]) == 1


def test_AR13_no_due_not_counted_overdue(A):
    rows = A.receivable_aging([{"partner": "A", "invoice_no": "H", "eta_payment": "", "amount": 9},
                               {"partner": "A", "invoice_no": "H2", "eta_payment": "2026-10-01", "amount": 5}], TODAY)
    assert rows[0]["Tổng nợ"] == 14 and rows[0]["Quá 31–60 ngày"] == 5
    assert A.aging_digest(rows).count("5 (quá") == 1   # nhắc quá hạn chỉ 5, không cộng khoản chưa có hạn


def test_AR14_no_due_only_not_in_overdue_digest(A):
    assert A.aging_digest(A.receivable_aging([{"partner": "A", "invoice_no": "H", "eta_payment": "", "amount": 9}], TODAY)) == ""
