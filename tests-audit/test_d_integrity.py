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


def test_QW004_missing_items_stay_pending(A, fakedb):
    """d50 (06/11): item khách chưa đặt KHÔNG tự đánh trượt; PO đợt sau có item đó -> TRÚNG."""
    import pandas as pd
    fakedb.tables["crm_quotations_log"] = [log("BG-9", code="A1"), dict(log("BG-9", code="B2"), item_name="Sensor")]
    df = pd.DataFrame([{"_quote_no": "BG-9", "Item code": "A1", "Item name": "Valve", "SPECS": "", "Q'ty": 1}])
    A.record_quote_wins("ACME", "PO-1", df)
    assert not [r for r in fakedb.tables["crm_quote_outcomes"] if r["status"] == "lost"]
    A.record_quote_wins("ACME", "PO-2", pd.DataFrame([{"_quote_no": "BG-9", "Item code": "B2", "Item name": "Sensor", "SPECS": "", "Q'ty": 1}]))
    assert sorted(r["item_code"] for r in fakedb.tables["crm_quote_outcomes"] if r["status"] == "won") == ["A1", "B2"]


def test_QW005_old_auto_lost_and_expiry(A):
    import datetime as dt
    today = dt.date(2026, 11, 6)
    auto = {"status": "lost", "reason": "Khác", "note": "Không có trong PO PO-1 (tự động)"}
    manual = {"status": "lost", "reason": "Giá cao", "note": ""}
    assert A.outcome_state(auto, "2026-10-01", today) == "pending"          # dòng trượt tự động cũ = đang chờ
    assert A.outcome_state(manual, "2026-10-01", today) == "lost"
    assert A.outcome_state({"status": "won"}, "2020-01-01", today) == "won"
    assert A.outcome_state(None, "2026-08-08", today) == "pending"           # 90 ngày: còn chờ
    assert A.outcome_state(None, "2026-08-07", today) == "expired"           # 91 ngày: hết hạn -> tính trượt
    assert A.outcome_state(auto, "2026-01-01", today) == "expired"
    assert A.outcome_label(None, "2026-10-01", today, batch=True) == "⏳ Chờ đợt sau"
    assert A.outcome_label(None, "2026-10-01", today) == "⏳ Chưa có PO"
    assert A.outcome_label(None, "2026-01-01", today).startswith("⌛ Trượt (hết hạn")


def test_QW006_winrate_counts_only_results(A):
    import datetime as dt
    today = dt.date(2026, 11, 6)
    logs = [dict(log("BG-9", code=c), date=d, total_price_vnd=100) for c, d in (("A1", "2026-10-01"), ("B2", "2026-10-01"))] \
        + [dict(log("BG-1", code="Z9"), date="2026-01-01", total_price_vnd=100)]
    outs = [{"customer": "ACME", "quote_no": "BG-9", "item_key": A.quote_item_key("A1"), "status": "won"},
            {"customer": "ACME", "quote_no": "BG-9", "item_key": A.quote_item_key("B2"), "status": "lost", "note": "Không có trong PO P (tự động)"}]
    r = A.win_rate_table(logs, outs, today=today)[0]
    assert (r["Trúng"], r["Trượt"], r["Chờ PO"], r["Trượt do hết hạn"], r["Tỷ lệ trúng"]) == (1, 1, 1, 1, 50.0)
    idx = A.quote_outcomes_index(outs)
    assert A.quote_result([A.quote_item_key("A1"), A.quote_item_key("B2")], idx, "ACME", "BG-9", "2026-10-01", today) == "🟡 Trúng 1/2"


# ---------- DI: thay bộ dòng (PO khách / PO NCC / bảng chi phí) -----------------------------------
def test_DI009_replace_rows_failure_keeps_old(A, fakedb):
    fakedb.tables["db_customer_orders"] = [{"id": 1, "po_number": "P1", "item_code": "A"}]; fakedb.seq = 1
    fakedb.fail[("db_customer_orders", "insert")] = "before"
    with pytest.raises(Exception):
        A.db_replace_rows("db_customer_orders", [1], [{"po_number": "P1", "item_code": "B"}])
    assert [r["item_code"] for r in fakedb.tables["db_customer_orders"]] == ["A"]


def test_DI010_replace_rows_success_replaces(A, fakedb):
    fakedb.tables["db_customer_orders"] = [{"id": 1, "po_number": "P1", "item_code": "A"}]; fakedb.seq = 1
    A.db_replace_rows("db_customer_orders", [1], [{"po_number": "P1", "item_code": "B"}, {"po_number": "P1", "item_code": "C"}])
    assert sorted(r["item_code"] for r in fakedb.tables["db_customer_orders"]) == ["B", "C"]


def test_DI011_replace_rows_resave_twice_no_duplicates(A, fakedb):
    A.db_replace_rows("t", [], [{"k": 1}])
    ids = [r["id"] for r in fakedb.tables["t"]]
    A.db_replace_rows("t", ids, [{"k": 1}])
    assert len(fakedb.tables["t"]) == 1


def test_DI012_no_delete_before_insert_pattern_left():
    """Quét mã nguồn: không còn chỗ xóa bộ dòng PO/tờ khai TRƯỚC khi ghi bản mới."""
    import re, pathlib
    src = "\n".join(_p.read_text(encoding="utf-8") for _p in [pathlib.Path(__file__).resolve().parents[1] / "streamlit_app.py", *sorted((pathlib.Path(__file__).resolve().parents[1]).glob("streamlit_tab_*.py"))])
    assert 'table("db_customer_orders").delete().in_("id", old_ids)' not in src
    assert 'table(DECL_TABLE).delete().eq("decl_no", no)' not in src
    assert 'if old_ids: supabase.table("crm_shared_history").delete()' not in src
    i_del = src.index('if old_ids: supabase.table("db_supplier_orders").delete().in_("id", old_ids)')
    i_ins = src.index('_inserted_ids(db_insert("db_supplier_orders", with_line_keys(recs, "db_supplier_orders")))')
    assert i_ins < i_del


def test_DI013_resave_declaration_updates_header(A, fakedb):
    h, l = _decl()
    A.save_declaration(h, l, [], 0)
    h2 = dict(h, import_tax=99)
    A.save_declaration(h2, l + [dict(l[0], line_no=2)], [], 0)
    assert len(fakedb.tables[A.DECL_TABLE]) == 1 and fakedb.tables[A.DECL_TABLE][0]["import_tax"] == 99
    assert sorted(r["line_no"] for r in fakedb.tables[A.DECL_LINE_TABLE]) == [1, 2]


def test_DI014_header_failure_rolls_back_new_lines(A, fakedb):
    h, l = _decl()
    A.save_declaration(h, l, [], 0)
    fakedb.fail[(A.DECL_TABLE, "update")] = "before"
    with pytest.raises(Exception):
        A.save_declaration(dict(h, import_tax=1), l + [dict(l[0], line_no=2)], [], 0)
    assert [r["line_no"] for r in fakedb.tables[A.DECL_LINE_TABLE]] == [1] and fakedb.tables[A.DECL_TABLE][0]["import_tax"] == 10


# ---- B1 (06/11): bảng đếm ngược giao hàng đồng bộ theo dòng PO khách (một dữ liệu gốc)
import datetime as _dt
import pandas as _pd


def _po_df(*items):
    return _pd.DataFrame([{"Item code": c, "Item name": c, "Q'ty": q, "Leadtime": "2WKS", "Unit price(VND)": 10, "Total price(VND)": 10 * q}
                          for c, q in items])


def test_FL001_removed_line_dropped_from_follow(A, fakedb):
    A.follow_from_crm_po("P1", "ACME", _po_df(("A", 1), ("B", 2)), _dt.date(2026, 11, 1))
    A.follow_from_crm_po("P1", "ACME", _po_df(("A", 1)), _dt.date(2026, 11, 1))
    assert [r["item_code"] for r in fakedb.tables["crm_po_follow"]] == ["A"]


def test_FL002_resave_other_day_no_duplicate_keeps_manual_deadline(A, fakedb):
    A.follow_from_crm_po("P1", "ACME", _po_df(("A", 1)), _dt.date(2026, 11, 1))
    fakedb.tables["crm_po_follow"][0].update(deadline="2026-12-31", deadline_manual="Y")
    A.follow_from_crm_po("P1", "ACME", _po_df(("A", 3)), _dt.date(2026, 11, 6))
    rows = fakedb.tables["crm_po_follow"]
    assert len(rows) == 1 and rows[0]["qty"] == 3 and rows[0]["deadline"] == "2026-12-31" and rows[0]["po_date"] == "2026-11-01"


def test_FL003_delivered_line_kept_and_warned(A, fakedb, monkeypatch):
    notes = []
    monkeypatch.setitem(A._ns, "notify", lambda t, *a, **k: notes.append(t))
    A.follow_from_crm_po("P1", "ACME", _po_df(("A", 1), ("B", 1)), _dt.date(2026, 11, 1))
    next(r for r in fakedb.tables["crm_po_follow"] if r["item_code"] == "B")["status"] = "delivered"
    A.follow_from_crm_po("P1", "ACME", _po_df(("A", 1)), _dt.date(2026, 11, 1))
    assert {r["item_code"] for r in fakedb.tables["crm_po_follow"]} == {"A", "B"} and notes and "ĐÃ GIAO" in notes[0]


def test_FL004_other_po_and_sheet_rows_untouched(A, fakedb):
    fakedb.tables["crm_po_follow"] = [{"id": 900, "source": "SHEET", "po_no": "P1", "customer": "ACME", "follow_key": "x", "status": "open"},
                                     {"id": 901, "source": "CRM", "po_no": "P2", "customer": "ACME", "follow_key": "y", "status": "open"},
                                     {"id": 902, "source": "CRM", "po_no": "P1", "customer": "BETA", "follow_key": "z", "status": "open"}]
    A.follow_from_crm_po("P1", "ACME", _po_df(("A", 1)), _dt.date(2026, 11, 1))
    assert {900, 901, 902} <= {r["id"] for r in fakedb.tables["crm_po_follow"]}


# ---- Kho: nút "♻️ Import & GHI ĐÈ dòng trùng" phải ghi đè thật (06/11, lỗi từ thread test: 90 RMB vẫn là 100)
def test_KO001_overwrite_replaces_price_keeps_blank_cells(A, fakedb):
    fakedb.tables["crm_purchases"] = [{"id": 1, "po_no": "P1", "item_name": "Van", "buying_price_rmb": 100, "leadtime": "2W", "qty": 1}]
    cur = dict(fakedb.tables["crm_purchases"][0])
    assert A.kho_overwrite_rows([(cur, {"po_no": "P1", "item_name": "Van", "buying_price_rmb": 90, "leadtime": "", "qty": 1})]) == 1
    row = fakedb.tables["crm_purchases"][0]
    assert row["buying_price_rmb"] == 90 and row["leadtime"] == "2W"


def test_KO002_overwrite_logs_before_after(A, fakedb, monkeypatch):
    logs = []
    monkeypatch.setitem(A._ns, "audit", lambda *a, **k: logs.append(k))
    fakedb.tables["crm_purchases"] = [{"id": 1, "buying_price_rmb": 100}]
    A.kho_overwrite_rows([(dict(fakedb.tables["crm_purchases"][0]), {"buying_price_rmb": 90})])
    assert {"before": {"id": 1, "buying_price_rmb": 100}, "after": {"buying_price_rmb": 90}}.items() <= logs[-1].items()


def test_KO003_failure_midway_restores_rows(A, fakedb, monkeypatch):
    fakedb.tables["crm_purchases"] = [{"id": 1, "buying_price_rmb": 100}, {"id": 2, "buying_price_rmb": 200}]
    real = A._ns["db_update"]; n = {"c": 0}
    def flaky(t, pay, col, val):
        n["c"] += 1
        if n["c"] == 2: raise TimeoutError("mất mạng")
        return real(t, pay, col, val)
    monkeypatch.setitem(A._ns, "db_update", flaky)
    cur = [dict(r) for r in fakedb.tables["crm_purchases"]]
    import pytest
    with pytest.raises(TimeoutError):
        A.kho_overwrite_rows([(cur[0], {"buying_price_rmb": 90}), (cur[1], {"buying_price_rmb": 190})])
    assert [r["buying_price_rmb"] for r in fakedb.tables["crm_purchases"]] == [100, 200]


def test_KO004_identical_row_not_rewritten(A, fakedb):
    fakedb.tables["crm_purchases"] = [{"id": 1, "buying_price_rmb": 100.0, "item_name": "Van"}]
    assert A.kho_overwrite_rows([(dict(fakedb.tables["crm_purchases"][0]), {"buying_price_rmb": 100, "item_name": " Van "})]) == 0


def test_KO005_unmatched_customer_message_restored():
    import pathlib
    src = "\n".join(_p.read_text(encoding="utf-8") for _p in [pathlib.Path(__file__).resolve().parents[1] / "streamlit_app.py", *sorted((pathlib.Path(__file__).resolve().parents[1]).glob("streamlit_tab_*.py"))])
    assert "dòng chưa ghép được khách (bỏ qua – thêm khách ở Master data rồi import lại)" in src
    assert "hrecs, n_dup, n_noc = price_history_records" in src


def test_KO006_not_null_error_is_not_reported_as_missing_column(A):
    """Ô bắt buộc trống (not-null) trước đây bị báo nhầm 'Supabase thiếu cột item_code' -> người dùng đi sửa DB sai chỗ."""
    nn = 'null value in column "item_code" of relation "crm_purchases" violates not-null constraint'
    miss = 'column "foo" of relation "crm_purchases" does not exist'
    assert A._missing_column(Exception(nn)) is None
    assert A._missing_column(Exception(miss)) == "foo"
    assert A._missing_column(Exception("Could not find the 'bar' column of 'x' in the schema cache")) == "bar"
