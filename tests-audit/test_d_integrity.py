"""DI: toàn vẹn dữ liệu khi ghi (atomic, idempotent, retry) – dùng bộ giả Supabase có cài lỗi.
QS: số báo giá / bản sửa -R; QW: kết quả trúng/trượt."""
import pytest


# ---------- DI: tờ khai -----------------------------------------------------------------------
def _decl(no="123456789012"):
    h = {"decl_no": no, "kind": "IMP", "import_tax": 10, "vat": 5, "fx_rate": 1, "gross_kg": 2, "invoice_value": 100,
         "customs_value_vnd": 100, "currency": "USD", "reg_date": "2026-11-01"}
    lines = [{"line_no": 1, "hs_code": "8481", "description": "Valve", "qty": 1, "customs_value_vnd": 100, "import_tax": 10, "vat": 5,
              "est_kg": 2, "freight_vnd": 0, "import_tax_rate": 10, "vat_rate": 10}]
    return h, lines


def test_DI001_resave_declaration_keeps_one_copy(A, fakedb):
    h, l = _decl()
    A.save_declaration(h, l, [], 0); A.save_declaration(h, l, [], 0)
    assert len(fakedb.tables[A.DECL_TABLE]) == 1 and len(fakedb.tables[A.DECL_LINE_TABLE]) == 1


def test_DI002_failed_resave_must_not_lose_old_declaration(A, fakedb):
    h, l = _decl()
    A.save_declaration(h, l, [], 0)
    fakedb.fail[(A.DECL_LINE_TABLE, "insert")] = "before"
    with pytest.raises(Exception):
        A.save_declaration(h, l, [], 0)
    assert len(fakedb.tables[A.DECL_TABLE]) == 1, "header cũ bị xóa"
    assert len(fakedb.tables[A.DECL_LINE_TABLE]) == 1, "dòng tờ khai cũ bị xóa -> mất dữ liệu"


def test_DI003_failed_first_save_leaves_no_half_record(A, fakedb):
    h, l = _decl()
    fakedb.fail[(A.DECL_LINE_TABLE, "insert")] = "before"
    with pytest.raises(Exception):
        A.save_declaration(h, l, [], 0)
    assert not fakedb.tables.get(A.DECL_TABLE), "còn header không có dòng (nửa vời)"


def test_DI004_declaration_without_number_rejected(A, fakedb):
    h, l = _decl("")
    with pytest.raises(ValueError):
        A.save_declaration(h, l, [], 0)
    assert not fakedb.tables.get(A.DECL_TABLE)


# ---------- DI: ghi theo lô có retry --------------------------------------------------------------
def test_DI005_batch_insert_no_duplicates_when_server_committed(A, fakedb):
    """Mất mạng SAU KHI server đã ghi lô: không được ghi lại từng dòng thành bản trùng."""
    fakedb.fail[("crm_purchases", "insert")] = "after"
    rows = [{"item_code": f"C{i}", "price": i} for i in range(3)]
    A.db_insert_each("crm_purchases", rows)
    codes = [r["item_code"] for r in fakedb.tables["crm_purchases"]]
    assert len(codes) == len(set(codes)) == 3


def test_DI006_batch_insert_cleans_nul_and_nan(A, fakedb):
    bad = A.db_insert_each("crm_purchases", [{"item_code": "A\x00B", "price": float("nan")}])
    assert bad == [] and fakedb.tables["crm_purchases"][0] == {"id": 1, "item_code": "AB", "price": None}


def test_DI007_db_insert_fails_closed_on_missing_column(A, fakedb, monkeypatch):
    class E(Exception): pass
    def boom(*a, **k): raise E("Could not find the 'zzz' column of 'crm_x' in the schema cache")
    monkeypatch.setitem(A._ns, "_warn_missing", lambda *a: None)
    t = fakedb.table("crm_x"); monkeypatch.setattr(type(t), "execute", boom)
    with pytest.raises(RuntimeError):
        A.db_insert("crm_x", [{"zzz": 1}])


def test_DI008_db_insert_empty_noop(A, fakedb):
    assert A.db_insert("crm_x", []) is None and "crm_x" not in fakedb.tables


# ---------- QS: số báo giá / -R -------------------------------------------------------------------
def log(q, cust="ACME", code="A1", qty=1, price=100, hid="H1"):
    return {"quote_no": q, "customer": cust, "item_code": code, "item_name": "Valve", "specs": "", "qty": qty, "unit_price": price,
            "ap_price_vnd": 0, "buying_price_vnd": 0, "config_data": "", "history_id": hid}


def test_QS001_new_number(A): assert A.plan_quote_save("BG-1", "ACME", [log("BG-1")], []) == ("BG-1", "new")
def test_QS002_same_content_no_revision(A): assert A.plan_quote_save("BG-1", "ACME", [log("BG-1")], [log("BG-1")]) == (None, "BG-1")
def test_QS003_changed_content_R1(A): assert A.plan_quote_save("BG-1", "ACME", [log("BG-1", price=200)], [log("BG-1")]) == ("BG-1-R1", "BG-1")
def test_QS004_R_increments_from_latest(A):
    logs = [log("BG-1"), log("BG-1-R1", price=150), log("BG-1-R2", price=170)]
    assert A.plan_quote_save("BG-1", "ACME", [log("x", price=999)], logs)[0] == "BG-1-R3"
def test_QS005_R10_sorted_numerically(A):
    logs = [log(f"BG-1-R{i}", price=i) for i in range(1, 11)] + [log("BG-1")]
    assert A.plan_quote_save("BG-1-R10", "ACME", [log("x", price=5000)], logs)[0] == "BG-1-R11"
def test_QS006_other_customer_same_number_is_new(A): assert A.plan_quote_save("BG-1", "BETA", [log("BG-1")], [log("BG-1")]) == ("BG-1", "new")
def test_QS007_imported_history_ignored(A): assert A.plan_quote_save("BG-1", "ACME", [log("BG-1")], [log("BG-1", hid="IMP-1")]) == ("BG-1", "new")
def test_QS008_unchanged_against_latest_revision(A):
    logs = [log("BG-1"), log("BG-1-R1", price=150)]
    assert A.plan_quote_save("BG-1", "ACME", [log("x", price=150)], logs) == (None, "BG-1-R1")
def test_QS009_customer_name_case(A):
    """Cùng khách khác hoa/thường: kỳ vọng nhận là cùng khách (tránh 2 dãy số BG cho 1 khách)."""
    assert A.plan_quote_save("BG-1", "acme", [log("BG-1", price=999)], [log("BG-1", cust="ACME")])[0] == "BG-1-R1"
def test_QS010_item_order_irrelevant(A):
    old = [log("BG-1", code="A"), log("BG-1", code="B")]
    assert A.plan_quote_save("BG-1", "ACME", list(reversed(old)), old)[0] is None


# ---------- QW: trúng/trượt khi lưu PO ------------------------------------------------------------
def test_QW001_same_item_two_lines_one_outcome(A, fakedb):
    import pandas as pd
    fakedb.tables["crm_quotations_log"] = [log("BG-9", code="A1")]
    df = pd.DataFrame([{"_quote_no": "BG-9", "Item code": "A1", "Item name": "Valve", "SPECS": "", "Q'ty": 2},
                       {"_quote_no": "BG-9", "Item code": "A1", "Item name": "Valve", "SPECS": "", "Q'ty": 3}])
    A.record_quote_wins("ACME", "PO-1", df)
    won = [r for r in fakedb.tables["crm_quote_outcomes"] if r["status"] == "won"]
    assert len(won) == 1 and won[0]["qty"] == 5


def test_QW002_resave_same_po_idempotent(A, fakedb):
    import pandas as pd
    fakedb.tables["crm_quotations_log"] = [log("BG-9", code="A1")]
    df = pd.DataFrame([{"_quote_no": "BG-9", "Item code": "A1", "Item name": "Valve", "SPECS": "", "Q'ty": 2}])
    A.record_quote_wins("ACME", "PO-1", df); A.record_quote_wins("ACME", "PO-1", df)
    won = [r for r in fakedb.tables["crm_quote_outcomes"] if r["status"] == "won"]
    assert len(won) == 1 and won[0]["qty"] == 2 and won[0]["po_no"] == "PO-1"


def test_QW003_second_po_accumulates(A, fakedb):
    import pandas as pd
    fakedb.tables["crm_quotations_log"] = [log("BG-9", code="A1")]
    df = pd.DataFrame([{"_quote_no": "BG-9", "Item code": "A1", "Item name": "Valve", "SPECS": "", "Q'ty": 2}])
    A.record_quote_wins("ACME", "PO-1", df); A.record_quote_wins("ACME", "PO-2", df)
    won = fakedb.tables["crm_quote_outcomes"][0]
    assert won["qty"] == 4 and won["po_no"] == "PO-1, PO-2"


def test_QW004_missing_items_marked_lost_once(A, fakedb):
    import pandas as pd
    fakedb.tables["crm_quotations_log"] = [log("BG-9", code="A1"), log("BG-9", code="B2")]
    df = pd.DataFrame([{"_quote_no": "BG-9", "Item code": "A1", "Item name": "Valve", "SPECS": "", "Q'ty": 1}])
    A.record_quote_wins("ACME", "PO-1", df); A.record_quote_wins("ACME", "PO-1", df)
    lost = [r for r in fakedb.tables["crm_quote_outcomes"] if r["status"] == "lost"]
    assert len(lost) == 1 and lost[0]["item_code"] == "B2"
