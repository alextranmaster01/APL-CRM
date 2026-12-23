"""Một dữ liệu gốc (06/11): khóa dòng PO, đổi số PO NCC đồng bộ mọi bảng, dòng tờ khai ↔ dòng PO NCC, giá vốn từng item,
đối soát công nợ PO, kiểm tra mồ côi, nhật ký trước/sau bảng tiền."""
import pytest
from hypothesis import given, settings, strategies as stg


def so(po, cpo, code, total, qty=1, cust="ACME", name="", specs=""):
    return {"po_number": po, "customer_po": cpo, "customer": cust, "item_code": code, "item_name": name or code, "specs": specs,
            "qty": qty, "total_vnd": total}


# ---------- B2 khóa dòng
def test_LK01_key_ignores_qty_price_po(A):
    assert A.order_line_key("X1", "Van", "DN15") == A.order_line_key(" x1", "VAN", "dn15")
    assert A.order_line_key("X1", "Van", "DN15") != A.order_line_key("X1", "Van", "DN25")


def test_LK02_duplicate_lines_get_distinct_keys(A):
    recs = A.with_line_keys([{"item_code": "A"}, {"item_code": "A"}, {"item_code": "B"}])
    assert len({r["line_key"] for r in recs}) == 3
    assert A.line_keys_of(recs) == [r["line_key"] for r in recs]


def test_LK03_without_column_not_written(A, monkeypatch):
    monkeypatch.setitem(A._ns, "table_has_col", lambda t, c: False)
    assert "line_key" not in A.with_line_keys([{"item_code": "A"}], "db_supplier_orders")[0]


def test_LK04_rename_supplier_po_is_one_db_transaction(A, fakedb, monkeypatch):
    """Đổi số PO NCC đi 1 RPC (sql/20261223_doi_so_po_tam.sql, thử thật ở test_doi_so_po_tam_sql.py); app không tự sửa từng bảng."""
    calls = []
    class Rpc:
        def __init__(self, name, args): calls.append((name, args)); self.dry = args["p_dry_run"]
        def execute(self): return type("R", (), {"data": {"dry_run": self.dry, "rows": 1}})()
    monkeypatch.setitem(A._ns, "_raw_supabase", type("C", (), {"rpc": staticmethod(Rpc)}))
    monkeypatch.setitem(A._ns, "CURRENT_USER", {"username": "u", "role": "Sales"})
    allow = []
    monkeypatch.setitem(A._ns, "can_rename_supplier_po", lambda po: bool(allow))
    with pytest.raises(PermissionError): A.rename_supplier_po("S-1-2", "S-1-3")
    with pytest.raises(ValueError): A.rename_supplier_po("S-1-2", "s-1-2")
    assert not calls
    allow.append(1); A.rename_supplier_po(" S-1-2 ", "S-1-3")
    assert calls == [("crm_rename_supplier_po_v1", {"p_old": "S-1-2", "p_new": "S-1-3", "p_actor": "u", "p_dry_run": False, "p_approved_reason": None})]


# ---------- B3 dòng tờ khai ↔ dòng PO NCC
def test_DL01_suggest_by_code_and_qty(A):
    orders = [so("N1", "P1", "SMC-123", 100, 2), so("N1", "P1", "SMC-123", 50, 5), so("N1", "P1", "ABCD9", 10)]
    lines = [{"description": "Xi lanh SMC-123, mới 100%", "qty": 5}, {"description": "Cảm biến ABCD9", "qty": 1}, {"description": "Hàng khác", "qty": 1}]
    labels = A.suggest_decl_links(lines, orders, ["N1"])
    refs = A.supplier_lines_ref(orders, ["N1"])
    assert refs[lines[0]["supplier_ref"]]["qty"] == 5 and refs[lines[1]["supplier_ref"]]["item_code"] == "ABCD9" and lines[2]["supplier_ref"] == ""
    assert len(set(labels.values())) == len(labels)


def test_DL02_ambiguous_left_blank(A):
    orders = [so("N1", "P1", "SMC-123", 100, 2), so("N1", "P1", "SMC-123", 50, 2)]
    lines = [{"description": "SMC-123", "qty": 7}]
    A.suggest_decl_links(lines, orders, ["N1"])
    assert lines[0]["supplier_ref"] == ""


def _decl_case(A):
    """PO NCC N1 dùng chung 2 PO khách: dòng A (PO khách P1, 100) thuế 30; dòng B (P2, 100) thuế 0. Theo trị giá cũ: mỗi PO 15 -> SAI."""
    orders = [so("N1", "P1", "AAAA1", 100), so("N1", "P2", "BBBB2", 100, cust="BETA")]
    refs = list(A.supplier_lines_ref(orders))
    decl = [{"kind": "IMP", "decl_no": "1", "supplier_pos": "N1", "import_tax": 30, "freight_vnd": 20, "vat": 0}]
    lines = [{"decl_no": "1", "supplier_po": "N1", "supplier_line_key": refs[0].split("|")[1], "import_tax": 30, "freight_vnd": 4, "vat": 0},
             {"decl_no": "1", "supplier_po": "N1", "supplier_line_key": refs[1].split("|")[1], "import_tax": 0, "freight_vnd": 16, "vat": 0}]
    return orders, decl, lines


def test_DL03_line_level_allocation(A):
    orders, decl, lines = _decl_case(A)
    a = A.item_landed_cost("P1", "ACME", orders, [], decl, lines)
    b = A.item_landed_cost("P2", "BETA", orders, [], decl, lines)
    assert a[0]["Thuế NK"] == pytest.approx(30) and a[0]["Cước"] == pytest.approx(4) and a[0]["_by_line"]
    assert b[0]["Thuế NK"] == pytest.approx(0) and b[0]["Cước"] == pytest.approx(16)


def test_DL04_unlinked_falls_back_to_value_share(A):
    orders, decl, _ = _decl_case(A)
    a = A.item_landed_cost("P1", "ACME", orders, [], decl, [])
    assert a[0]["Thuế NK"] == pytest.approx(15) and not a[0]["_by_line"] and a[0]["_decl"]


def test_DL05_profit_uses_same_item_numbers(A):
    import json
    orders, decl, lines = _decl_case(A)
    hist = [{"quote_no": "P1", "customer": "ACME", "profit_vnd": 100,
             "config_data": json.dumps({"full_data": [{"Total buying price(VND)": 100, "Import tax(%)": 10, "Transportation": 10, "VAT": 0}]})}]
    r = A.po_profit_actual("P1", "ACME", hist, orders, [], decl, False, lines)
    assert r["real"] == pytest.approx(100 + (10 - 30) + (10 - 4)) and "theo dòng" in r["src"]


def test_DL06_zero_tax_declaration_counts_as_actual(A):
    import json
    orders = [so("N1", "P1", "AAAA1", 100)]
    decl = [{"kind": "IMP", "decl_no": "1", "supplier_pos": "N1", "import_tax": 0, "freight_vnd": 0, "vat": 0}]
    hist = [{"quote_no": "P1", "customer": "ACME", "profit_vnd": 50,
             "config_data": json.dumps({"full_data": [{"Total buying price(VND)": 100, "Import tax(%)": 10, "Transportation": 0, "VAT": 0}]})}]
    assert A.po_profit_actual("P1", "ACME", hist, orders, [], decl)["real"] == pytest.approx(60)


@settings(max_examples=60, deadline=None)
@given(stg.lists(stg.tuples(stg.integers(0, 3), stg.integers(1, 1000), stg.integers(0, 500), stg.booleans()), min_size=1, max_size=8),
       stg.integers(0, 2000))
def test_DL07_property_tax_conserved_across_customer_pos(A, items, freight):
    """Mọi cách nối dòng (một phần / toàn bộ / không): tổng thuế + cước chia cho các PO khách = đúng tổng tờ khai."""
    orders = [so("N1", f"P{c}", f"CODE{i:03d}", v) for i, (c, v, _, _) in enumerate(items)]
    refs = list(A.supplier_lines_ref(orders))
    lines = [{"decl_no": "1", "supplier_po": "N1", "supplier_line_key": refs[i].split("|")[1], "import_tax": t, "freight_vnd": 0, "vat": 0}
             for i, (_, _, t, link) in enumerate(items) if link]
    tax = sum(t for _, _, t, _ in items)
    decl = [{"kind": "IMP", "decl_no": "1", "supplier_pos": "N1", "import_tax": tax, "freight_vnd": freight, "vat": 0}]
    tot_t = tot_f = 0.0
    for c in {c for c, _, _, _ in items}:
        for i in A.item_landed_cost(f"P{c}", "", orders, [], decl, lines):
            tot_t += i["Thuế NK"]; tot_f += i["Cước"]
    assert tot_t == pytest.approx(tax, abs=1e-6) and tot_f == pytest.approx(freight, abs=1e-6)


def test_DL08_buy_uses_order_value_for_po_without_pay_plan(A):
    """PO khách có 2 PO NCC, chỉ N1 có lịch trả: giá mua thực = trả N1 + giá trị N2 (trước: bỏ sót N2 -> lãi thực bị thổi phồng)."""
    orders = [so("N1", "P1", "AAAA1", 100), so("N2", "P1", "BBBB2", 300)]
    items = A.item_landed_cost("P1", "ACME", orders, [{"supplier_po": "N1", "status": "Đã trả", "amount_vnd_paid": 110}], [], [])
    assert sum(i["Giá mua"] for i in items) == pytest.approx(410)


# ---------- B5 đối soát công nợ PO
def test_RC01_flags(A):
    co = [{"po_number": "P1", "customer": "ACME", "total_price": 1000}]
    pays = [{"po_no": "P1", "partner": "ACME", "amount": 1500, "invoice_no": "", "payment_status": A.PAID_STATUS, "payment_date": "2026-11-01"}]
    sup = [so("N1", "P1", "A", 600)]
    sp = [{"supplier_po": "N1", "amount_vnd_est": 400, "status": "Chờ trả"}]
    r = A.po_reconcile(co, pays, sup, sp, tol=1)[0]
    assert "giao/HĐ vượt" in r["Cảnh báo"] and "chưa có số HĐ" in r["Cảnh báo"] and "lịch trả NCC ≠" in r["Cảnh báo"]
    assert r["Còn phải trả NCC"] == 400 and r["PO NCC"] == 600


def test_RC02_clean_po_no_flag(A):
    co = [{"po_number": "P1", "customer": "ACME", "total_price": 1000}]
    pays = [{"po_no": "p1", "partner": "ACME Co", "amount": 1000, "invoice_no": "H1", "payment_status": A.PAID_STATUS, "payment_date": "2026-11-01"}]
    sup = [so("N1", "P1", "A", 600)]
    sp = [{"supplier_po": "N1", "amount_vnd_est": 600, "amount_vnd_paid": 600, "status": "Đã trả"}]
    r = A.po_reconcile(co, pays, sup, sp)[0]
    assert r["Cảnh báo"] == "" and r["Còn phải thu"] == 0 and r["Đã trả NCC"] == 600


def test_RC03_shared_supplier_po_split(A):
    co = [{"po_number": "P1", "customer": "ACME", "total_price": 1}, {"po_number": "P2", "customer": "BETA", "total_price": 1}]
    sup = [so("N1", "P1", "A", 300), so("N1", "P2", "B", 700, cust="BETA")]
    sp = [{"supplier_po": "N1", "amount_vnd_est": 1000, "amount_vnd_paid": 1000, "status": "Đã trả"}]
    r = {x["PO"]: x for x in A.po_reconcile(co, [], sup, sp)}
    assert r["P1"]["Đã trả NCC"] == pytest.approx(300) and r["P2"]["Đã trả NCC"] == pytest.approx(700)


# ---------- B2 kiểm tra mồ côi
def test_OR01_orphans_detected(A):
    co = [{"po_number": "P1", "customer": "ACME"}]
    sup = [so("N1", "P1", "A", 1), so("N2", "PX", "B", 1)]
    out = A.data_orphans(co, sup, [{"supplier_po": "N9"}], [{"po_no": "PZ", "partner": "Q"}],
                         [{"kind": "IMP", "decl_no": "1", "supplier_pos": "N1, N8"}],
                         [{"decl_no": "1", "line_no": 1, "supplier_po": "N1", "supplier_line_key": "deadbeef"}],
                         [{"source": "CRM", "po_no": "PY", "customer": "ACME"}], [{"order_type": "NCC", "po_no": "N7"}])
    kinds = {o["Loại"] for o in out}
    assert len(kinds) == 7, kinds


def test_OR02_clean_data_no_orphans(A):
    co = [{"po_number": "P1", "customer": "ACME"}]
    sup = [so("N1", "P1", "A", 1)]
    ref = list(A.supplier_lines_ref(sup))[0].split("|")
    assert A.data_orphans(co, sup, [{"supplier_po": "N1"}], [{"po_no": "P1"}], [{"kind": "IMP", "supplier_pos": "N1"}],
                          [{"supplier_po": ref[0], "supplier_line_key": ref[1]}], [{"source": "CRM", "po_no": "P1", "customer": "ACME"}],
                          [{"order_type": "NCC", "po_no": "N1"}]) == []


# ---------- B6 nhật ký trước/sau bảng tiền
def test_AU01_money_update_logs_before_after(A, fakedb, monkeypatch):
    fakedb.tables["crm_payments"] = [{"id": 1, "amount": 100, "invoice_no": "H1"}]
    logs = []
    monkeypatch.setitem(A._ns, "_raw_supabase", fakedb)
    monkeypatch.setitem(A._ns, "audit", lambda *a, **k: logs.append((a, k)))
    A._QueryProxy(fakedb.table("crm_payments"), table="crm_payments").update({"amount": 90}).eq("id", 1).execute()
    (a, k), = logs
    assert k["before"] == [{"id": 1, "amount": 100}] and k["after"] == {"amount": 90}


def test_AU02_money_delete_logs_full_rows(A, fakedb, monkeypatch):
    fakedb.tables["crm_supplier_payments"] = [{"id": 5, "supplier_po": "N1", "amount_vnd_paid": 7}]
    logs = []
    monkeypatch.setitem(A._ns, "_raw_supabase", fakedb)
    monkeypatch.setitem(A._ns, "audit", lambda *a, **k: logs.append(k))
    A._QueryProxy(fakedb.table("crm_supplier_payments"), table="crm_supplier_payments").delete().in_("id", [5]).execute()
    assert logs[0]["before"][0]["amount_vnd_paid"] == 7 and fakedb.tables["crm_supplier_payments"] == []


def test_AU03_non_money_table_unchanged(A, fakedb, monkeypatch):
    fakedb.tables["crm_items"] = [{"id": 1, "x": 1}]
    logs = []
    monkeypatch.setitem(A._ns, "_raw_supabase", fakedb)
    monkeypatch.setitem(A._ns, "audit", lambda *a, **k: logs.append(k))
    A._QueryProxy(fakedb.table("crm_items"), table="crm_items").update({"x": 2}).eq("id", 1).execute()
    assert logs == [{}]


def test_AU04_fallback_detail_when_no_columns(A, monkeypatch):
    import json
    q = []
    monkeypatch.setitem(A._ns, "_audit_has_diff_cols", lambda: False)
    monkeypatch.setitem(A._ns, "_shared", lambda: {"audit_q": type("Q", (), {"put": lambda s, r: q.append(r)})(), "lock": __import__("threading").Lock(),
                                                   "audit_thread": type("T", (), {"is_alive": lambda s: True})()})
    A.audit("update", "crm_payments", "sửa amount", before=[{"id": 1, "amount": 100}], after={"amount": 90})
    assert "trước:" in q[0]["detail"] and '"amount": 90' in q[0]["detail"] and "before_data" not in q[0]

def test_supplier_po_ref_requires_exact_tracking_and_parent_ownership(A, monkeypatch):
    reference = "2026110120-03KAMI-1/2-25/11/26"
    parent = "2026110120/MRO/HEV"
    tracking = [{"po_no": reference, "order_type": "NCC", "partner": "KAMI", "status": "Ordered"}]

    assert A.pn_find(f"Bill for ({reference})") == [reference]
    assert A.bill_candidates([reference], "", tracking) == [reference]
    assert A.bill_candidates(["2026110121-03KAMI-1/2-25/11/26"], "KAMI", tracking) == []
    assert not A.is_ncc_of("2026110120", reference, {reference: (parent, "HANSOL")})
    assert A.is_ncc_of(parent, reference, {reference: (parent, "HANSOL")})

    sources = {"db_supplier_orders": [{"po_number": reference, "customer_po": parent, "customer": "HANSOL"}]}
    groups = [{"number": parent, "customer": "OTHER"}, {"number": parent, "customer": "HANSOL"}]
    monkeypatch.setitem(A._ns, "fetch_all_rows", lambda table: sources.get(table, []))
    monkeypatch.setitem(A._ns, "cached_po_groups", lambda: groups)
    assert A.ncc_parent_po(reference) == ("HANSOL", parent)
    sources.clear()
    groups.append({"number": "2026110120", "customer": "OTHER"})
    assert A.ncc_parent_po(reference) is None
