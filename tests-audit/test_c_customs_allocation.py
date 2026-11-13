"""CA: phân bổ cước/phí hải quan theo dòng tờ khai; PP: lãi thực PO (phân bổ thuế/cước tờ khai sang PO)."""
import pytest
from hypothesis import given, settings, strategies as st, HealthCheck


def L(v, kg=0): return {"customs_value_vnd": v, "est_kg": kg}


def test_CA001_by_kg_exact(A):
    out = A.allocate_freight([L(100, 1), L(100, 3)], 1_000_000)
    assert [l["freight_vnd"] for l in out] == [250000, 750000]


def test_CA002_no_kg_uses_value_share(A):
    out = A.allocate_freight([L(300), L(100)], 400_000, gross_kg=8)
    assert [l["est_kg"] for l in out] == [6, 2] and [l["freight_vnd"] for l in out] == [300000, 100000]


def test_CA003_sum_equals_source_with_rounding(A):
    """Quy tắc 2: tổng phân bổ = tổng chi phí nguồn. 3 dòng bằng nhau, 1.000.000đ -> phải cộng lại đúng 1.000.000."""
    out = A.allocate_freight([L(1, 1), L(1, 1), L(1, 1)], 1_000_000)
    assert sum(l["freight_vnd"] for l in out) == 1_000_000


def test_CA004_zero_cost(A):
    assert [l["freight_vnd"] for l in A.allocate_freight([L(5, 1), L(5, 2)], 0)] == [0, 0]


def test_CA005_no_lines(A):
    assert A.allocate_freight([], 1000) == []


def test_CA006_reallocation_idempotent(A):
    lines = [L(1, 1), L(2, 0), L(3, 0)]
    a = [l["freight_vnd"] for l in A.allocate_freight(lines, 999_999, gross_kg=12)]
    b = [l["freight_vnd"] for l in A.allocate_freight(lines, 999_999, gross_kg=12)]
    assert a == b


@settings(max_examples=300, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(kgs=st.lists(st.integers(1, 5000), min_size=1, max_size=40), cost=st.integers(0, 2_000_000_000))
def test_CA007_property_sum_conserved(A, kgs, cost):
    out = A.allocate_freight([L(1, k) for k in kgs], cost)
    assert sum(l["freight_vnd"] for l in out) == cost
    assert all(l["freight_vnd"] >= 0 for l in out)


@settings(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(kgs=st.lists(st.integers(1, 5000), min_size=2, max_size=20), cost=st.integers(0, 10**9))
def test_CA008_property_heavier_line_never_cheaper(A, kgs, cost):
    out = A.allocate_freight([L(1, k) for k in kgs], cost)
    pairs = sorted(zip(kgs, [l["freight_vnd"] for l in out]))
    assert all(pairs[i][1] <= pairs[i + 1][1] for i in range(len(pairs) - 1))


# ---------- PP: lãi thực PO khách -------------------------------------------------------------
@pytest.mark.parametrize("method", ["kg", "qty", "value", "manual"])
def test_CA009_four_methods_conserve_odd_total(A, method):
    lines = [{**L(1, 1), "qty": 1} for _ in range(3)]
    kw = {"manual_values": [333333, 333334, 333334]} if method == "manual" else {}
    out = A.allocate_freight(lines, 1_000_001, method=method, **kw)
    assert sum(l["freight_vnd"] for l in out) == 1_000_001


@pytest.mark.parametrize("method,key", [("qty", "qty"), ("value", "customs_value_vnd")])
def test_CA010_positive_basis_only(A, method, key):
    lines = [{key: v} for v in [0, -1, 1, 3]]
    out = A.allocate_freight(lines, 100, method=method)
    assert [l["freight_vnd"] for l in out] == [0, 0, 25, 75]
    with pytest.raises(ValueError, match="lớn hơn 0"):
        A.allocate_freight([{key: 0}, {key: -1}], 100, method=method)
    with pytest.raises(ValueError, match="Không có dòng"):
        A.allocate_freight([], 100, method=method)


@pytest.mark.parametrize("percent", [99, 101])
def test_CA011_manual_percent_mismatch(A, percent):
    lines = [L(1), L(1)]
    with pytest.raises(ValueError, match=r"lệch [+-]1 %"):
        A.allocate_freight(lines, 1000, method="manual", manual_unit="percent", manual_values=[50, percent - 50])
    assert all("freight_vnd" not in l for l in lines)


def test_CA012_manual_decimal_percent_and_amount(A):
    out = A.allocate_freight([L(1), L(1), L(1)], 1_000_001, method="manual", manual_unit="percent", manual_values=["33.33", "33.33", "33.34"])
    assert sum(l["freight_vnd"] for l in out) == 1_000_001
    assert A.allocate_freight([L(1)], 0, method="manual", manual_values=[0])[0]["freight_vnd"] == 0
    with pytest.raises(ValueError, match=r"lệch -1 VND"):
        A.allocate_freight([L(1)], 1000, method="manual", manual_values=[999])


@pytest.mark.parametrize("kw", [
    {"total_cost": -1}, {"total_cost": float("nan")}, {"method": "unknown"},
    {"method": "manual", "manual_values": []},
    {"method": "manual", "manual_values": [-1]},
    {"method": "manual", "manual_values": [float("inf")]},
    {"method": "manual", "manual_values": [100], "manual_unit": "bad"},
])
def test_CA013_invalid_inputs_do_not_mutate(A, kw):
    lines = [L(1, 1)]
    args = {"total_cost": 100, **kw}
    with pytest.raises(ValueError): A.allocate_freight(lines, **args)
    assert lines == [L(1, 1)]


def test_CA014_value_uses_converted_vnd_not_foreign_amount(A):
    lines = [{"currency": "USD", "invoice_value": 1, "customs_value_vnd": 25000},
             {"currency": "CNY", "invoice_value": 1, "customs_value_vnd": 3500}]
    assert [l["freight_vnd"] for l in A.allocate_freight(lines, 285, method="value")] == [250, 35]
    with pytest.raises(ValueError): A.allocate_freight([{"invoice_value": 100}], 10, method="value")


def test_CA015_edit_and_cancel_do_not_keep_stale_allocations(A):
    lines = [{**L(100, 1), "qty": 1}, {**L(100, 1), "qty": 3}]
    A.allocate_freight(lines, 100, method="qty")
    assert [l["freight_vnd"] for l in lines] == [25, 75]
    A.allocate_freight(lines, 60, method="manual", manual_values=[50, 10])
    assert [l["freight_vnd"] for l in lines] == [50, 10]
    A.allocate_freight(lines, 0, method="qty")
    assert [l["freight_vnd"] for l in lines] == [0, 0]


def test_CA016_generated_python_matches_source(A):
    import importlib.util
    from pathlib import Path
    from copy import deepcopy
    path = Path(__file__).resolve().parents[1] / "web/api/_ecus.py"
    spec = importlib.util.spec_from_file_location("ecus_parity", path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    for method, kw in [("kg", {}), ("qty", {}), ("value", {}), ("manual", {"manual_values": ["33.33", "66.67"], "manual_unit": "percent"})]:
        lines = [{**L(1, 1), "qty": 1, "reg_date": "2026-11-13"}, {**L(2, 3), "qty": 2, "reg_date": "2026-01-01"}]
        assert A.allocate_freight(deepcopy(lines), 1000001, method=method, **kw) == module.allocate_freight(deepcopy(lines), 1000001, method=method, **kw)


@pytest.mark.parametrize("method", ["qty", "value"])
def test_CA017_remainder_goes_to_largest_and_blank_basis_is_zero(A, method):
    key = "qty" if method == "qty" else "customs_value_vnd"
    out = A.allocate_freight([{key: ""}, {key: 1}, {key: 1}, {key: 1}], 1000001, method=method)
    assert [l["freight_vnd"] for l in out] == [0, 333335, 333333, 333333]


def test_CA018_web_handler_validates_manual_and_preview_is_read_only(A, monkeypatch):
    import importlib.util, sys, io, json
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "web/api"
    monkeypatch.syspath_prepend(str(path))
    spec = importlib.util.spec_from_file_location("fn_ecus_test", path / "_fn_ecus.py")
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-only")
    monkeypatch.setattr(module, "parse_ecus_declaration", lambda _: ({"gross_kg": 0}, [{"qty": 1}, {"qty": 3}]))
    monkeypatch.setattr(module, "allocate_freight", A.allocate_freight)
    def request(**args):
        body = json.dumps({"file": "", **args}).encode()
        h = object.__new__(module.handler)
        h.headers = {"x-key": module.KEY, "content-length": str(len(body))}
        h.rfile, h.wfile = io.BytesIO(body), io.BytesIO()
        statuses = []
        h.send_response = statuses.append; h.send_header = lambda *a: None; h.end_headers = lambda: None
        h.do_POST()
        return statuses[0], h.wfile.getvalue()
    code, body = request(preview=True)
    assert code == 200 and all("freight_vnd" not in l for l in json.loads(body)["lines"])
    code, body = request(freight=100, method="qty")
    assert code == 200 and [l["freight_vnd"] for l in json.loads(body)["lines"]] == [25, 75]
    code, body = request(freight=100, method="manual", manual_unit="percent", manual_values=[50, 49])
    assert code == 422 and "lệch -1 %" in body.decode()


def hist(po, cust, buy, tax, ship, vat, profit):
    import json
    return {"quote_no": po, "customer": cust, "profit_vnd": profit,
            "config_data": json.dumps({"full_data": [{"Total buying price(VND)": buy, "Import tax(%)": tax, "Transportation": ship, "VAT": vat}]})}


def test_PP001_no_actuals_equals_expected(A):
    r = A.po_profit_actual("POA", "ACME", [hist("POA", "ACME", 100, 10, 5, 10, 50)], [], [], [])
    assert r["real"] == 50 and r["src"] == "chưa có dữ liệu thực"


def test_PP002_actual_tax_lower_raises_profit(A):
    so = [{"po_number": "N1", "customer_po": "POA", "total_vnd": 100}]
    d = [{"kind": "IMP", "supplier_pos": "N1", "import_tax": 4, "freight_vnd": 5, "vat": 10}]
    r = A.po_profit_actual("POA", "ACME", [hist("POA", "ACME", 100, 10, 5, 10, 50)], so, [], d)
    assert r["real"] == pytest.approx(56)


def test_PP003_shared_declaration_not_double_allocated(A):
    """1 tờ khai gắn 2 PO NCC thuộc 2 PO khách khác nhau: thuế 100 phải chia theo trị giá (60/40), KHÔNG tính 100 cho mỗi PO."""
    so = [{"po_number": "N1", "customer_po": "POA", "total_vnd": 600}, {"po_number": "N2", "customer_po": "POB", "total_vnd": 400}]
    d = [{"kind": "IMP", "supplier_pos": "N1, N2", "import_tax": 100, "freight_vnd": 0, "vat": 0}]
    ra = A.po_profit_actual("POA", "ACME", [hist("POA", "ACME", 600, 0, 0, 0, 0)], so, [], d)
    rb = A.po_profit_actual("POB", "BETA", [hist("POB", "BETA", 400, 0, 0, 0, 0)], so, [], d)
    assert ra["real"] == pytest.approx(-60) and rb["real"] == pytest.approx(-40)
    assert ra["real"] + rb["real"] == pytest.approx(-100)


def test_PP004_shared_supplier_po_cost_split(A):
    """1 PO NCC phục vụ 2 PO khách: tiền đã trả NCC chỉ được tính phần của PO khách này."""
    so = [{"po_number": "N1", "customer_po": "POA", "total_vnd": 300}, {"po_number": "N1", "customer_po": "POB", "total_vnd": 700}]
    pays = [{"supplier_po": "N1", "status": "Đã trả", "amount_vnd_paid": 1000}]
    r = A.po_profit_actual("POA", "ACME", [hist("POA", "ACME", 300, 0, 0, 0, 100)], so, pays, [])
    assert r["real"] == pytest.approx(100)


def test_PP005_other_customer_history_ignored(A):
    r = A.po_profit_actual("POA", "ACME", [hist("POA", "OTHER", 1, 1, 1, 1, 999)], [], [], [])
    assert r["exp"] == 0


# Review T02: tổng cước = 0 không được chặn lưu tờ khai (bản cũ cho lưu, mọi dòng 0).
@pytest.mark.parametrize("method", ["kg", "qty", "value"])
def test_zero_freight_never_blocks(method):
    import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web" / "api"))
    from _ecus import allocate_freight as web_alloc
    lines = [{"qty": 0, "customs_value_vnd": 0}, {"qty": 0}]
    assert [l["freight_vnd"] for l in web_alloc(lines, 0, 0, method)] == [0, 0]


def test_zero_freight_manual_never_blocks():
    import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web" / "api"))
    from _ecus import allocate_freight as web_alloc
    assert [l["freight_vnd"] for l in web_alloc([{}, {}], 0, 0, "manual", [0, 0], "percent")] == [0, 0]
