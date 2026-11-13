"""T09 (MISA M07-05): sửa chứng từ cũ (PO NCC / trả NCC / tờ khai) -> tính lại giá vốn, lãi PO khách phía sau, ghi lịch sử, cảnh báo.
Gọi hàm thật (po_profit_actual / item_landed_cost); không sao chép công thức."""
import json, types
from datetime import date
import pytest
import erp_cost_recalc as R


def so(po, cpo, code, total, cust="ACME", qty=1):
    return {"po_number": po, "customer_po": cpo, "customer": cust, "item_code": code, "item_name": code, "specs": "", "qty": qty, "total_vnd": total}


def hist(po, cust, profit, buy):
    return {"quote_no": po, "customer": cust, "profit_vnd": profit,
            "config_data": json.dumps({"full_data": [{"Total buying price(VND)": buy, "Import tax(%)": 0, "Transportation": 0, "VAT": 0}]})}


@pytest.fixture
def env(A, monkeypatch):
    db = {"db_supplier_orders": [so("N1", "P1", "AAAA1", 100)],
          "db_customer_orders": [{"po_number": "P1", "customer": "ACME", "total_price": 1000, "order_date": "2026-11-01"}],
          "crm_shared_history": [hist("P1", "ACME", 300, 100)], "crm_supplier_payments": [], "crm_customs_decl": [], "crm_customs_lines": []}
    logs, notes = [], []
    rows = lambda t: [dict(r) for r in db.get(t, [])]
    fake_st = types.SimpleNamespace(session_state={}, secrets={})
    for k, v in {"fetch_all_rows": rows, "supplier_pay_rows": lambda: rows("crm_supplier_payments"), "decl_rows": lambda: rows("crm_customs_decl"),
                 "decl_line_rows": lambda: rows("crm_customs_lines"), "audit_flush": lambda: None, "is_epe_customer": lambda c: False,
                 "audit": lambda action, table="", detail="", before=None, after=None: logs.append({"action": action, "tbl": table, "detail": detail,
                                                                                                   "before": before, "after": after, "ts": "2026-11-13 10:00:00", "username": "alex"}),
                 "notify": lambda text, level="warn", key=None: notes.append(text), "st": fake_st, "supabase": None}.items():
        monkeypatch.setitem(A._ns, k, v)
    import erp_expenses
    monkeypatch.setattr(erp_expenses, "read_rows", lambda client: [])
    return types.SimpleNamespace(db=db, logs=logs, notes=notes, st=fake_st)


def edit(A, env, fn, source="sửa PO NCC N1", **kw):
    with A.cost_recalc_watch(source, **kw): fn()


# ---------- tính lại khi sửa giá mua
def test_M01_buy_price_change_recomputes_cost_profit_pct(A, env):
    def change():
        env.db["db_supplier_orders"][0]["total_vnd"] = 150
        env.db["crm_shared_history"] = [hist("P1", "ACME", 250, 150)]   # save_cost cùng lần lưu
    edit(A, env, change, sup_pos=["N1"])
    assert len(env.logs) == 1 and env.logs[0]["action"] == R.ACTION
    assert env.logs[0]["before"] == {"cost": 100, "profit": 300, "pct": 30.0} and env.logs[0]["after"] == {"cost": 150, "profit": 250, "pct": 25.0}
    assert env.logs[0]["detail"].startswith("P1 · ACME | Giá vốn đổi từ 100 → 150 do sửa PO NCC N1")
    assert "P1 · ACME" in env.st.session_state["_cost_recalc_msg"][0] and not env.notes


def test_M02_paid_fx_change_moves_real_profit(A, env):
    env.db["crm_supplier_payments"] = [{"supplier_po": "N1", "status": A.SUP_PAY_DONE, "amount_vnd_paid": 100, "amount_vnd_est": 100}]
    edit(A, env, lambda: env.db["crm_supplier_payments"][0].update(amount_vnd_paid=130), sup_pos=["N1"])
    b, a = env.logs[0]["before"], env.logs[0]["after"]
    assert (b["cost"], a["cost"]) == (100, 130) and a["profit"] - b["profit"] == -30   # lãi thực = dự kiến + (dự kiến − thực)


def test_M03_edit_twice_logs_each_step(A, env):
    for v in (150, 120):
        edit(A, env, lambda v=v: env.db["db_supplier_orders"][0].update(total_vnd=v), sup_pos=["N1"])
    assert [(l["before"]["cost"], l["after"]["cost"]) for l in env.logs] == [(100, 150), (150, 120)]
    w = R.warnings_for(env.logs, "acme", "p1")
    assert len(w) == 2 and all("ngày 13/11/2026" in x and "(alex)" in x for x in w)


def test_M04_one_supplier_po_two_customer_pos(A, env):
    env.db["db_supplier_orders"].append(so("N1", "P2", "BBBB2", 100, cust="BETA"))
    env.db["db_customer_orders"].append({"po_number": "P2", "customer": "BETA", "total_price": 500, "order_date": "2026-11-02"})
    env.db["crm_supplier_payments"] = [{"supplier_po": "N1", "status": A.SUP_PAY_DONE, "amount_vnd_paid": 200}]
    edit(A, env, lambda: env.db["crm_supplier_payments"][0].update(amount_vnd_paid=300), "trả NCC PO N1", sup_pos=["N1"])
    got = {l["detail"].split(" | ")[0]: (l["before"]["cost"], l["after"]["cost"]) for l in env.logs}
    assert got == {"P1 · ACME": (100, 150), "P2 · BETA": (100, 150)}   # chia theo trị giá dòng PO NCC


def test_M05_decl_freight_change(A, env):
    env.db["crm_customs_decl"] = [{"kind": "IMP", "decl_no": "1", "supplier_pos": "N1", "import_tax": 10, "freight_vnd": 20, "vat": 0}]
    edit(A, env, lambda: env.db["crm_customs_decl"][0].update(freight_vnd=50), "sửa tờ khai HQ 1 / phân bổ cước", sup_pos=["N1"])
    assert (env.logs[0]["before"]["cost"], env.logs[0]["after"]["cost"]) == (130, 160)


# ---------- kỳ khóa: không tự sửa, chỉ cảnh báo
def test_M06_locked_period_warns_only(A, env, monkeypatch):
    monkeypatch.setitem(A._ns, "cost_lock_until", lambda: date(2026, 11, 30))
    edit(A, env, lambda: env.db["db_supplier_orders"][0].update(total_vnd=150), sup_pos=["N1"])
    assert R.LOCK_NOTE in env.logs[0]["detail"] and env.notes and "P1 · ACME" in env.notes[0]
    assert R.LOCK_NOTE in R.warnings_for(env.logs, "ACME", "P1")[0]


def test_M07_lock_date_before_po_not_locked(A, env, monkeypatch):
    monkeypatch.setitem(A._ns, "cost_lock_until", lambda: date(2026, 10, 31))
    edit(A, env, lambda: env.db["db_supplier_orders"][0].update(total_vnd=150), sup_pos=["N1"])
    assert R.LOCK_NOTE not in env.logs[0]["detail"] and not env.notes


# ---------- ca biên: không đổi, PO mới, lưu lỗi, rỗng, 0, âm
def test_M08_no_change_no_log(A, env):
    edit(A, env, lambda: env.db["db_supplier_orders"][0].update(total_vnd=100.4), sup_pos=["N1"])   # < 1 đồng sau làm tròn
    assert env.logs == []


def test_M09_new_po_not_logged(A, env):
    env.db["db_supplier_orders"] = []
    edit(A, env, lambda: env.db["db_supplier_orders"].append(so("N1", "P1", "AAAA1", 100)), sup_pos=["N1"], cus_pos=["P1"])
    assert env.logs == []   # tạo PO NCC lần đầu không phải sửa chứng từ cũ


def test_M10_failed_save_logs_nothing(A, env):
    with pytest.raises(RuntimeError):
        with A.cost_recalc_watch("sửa PO NCC N1", sup_pos=["N1"]):
            env.db["db_supplier_orders"][0]["total_vnd"] = 150; raise RuntimeError("mất mạng")
    assert env.logs == []


def test_M11_empty_and_unknown_inputs(A, env):
    edit(A, env, lambda: None, sup_pos=[], cus_pos=[])
    edit(A, env, lambda: None, sup_pos=["", None, "KHONG-CO"])
    assert env.logs == [] and R.affected_customer_pos([], ["N1"]) == set()


def test_M12_zero_and_negative(A, env):
    edit(A, env, lambda: env.db["db_supplier_orders"][0].update(total_vnd=0), sup_pos=["N1"])
    edit(A, env, lambda: env.db["db_supplier_orders"][0].update(total_vnd=-20), sup_pos=["N1"])   # điều chỉnh giảm
    assert [(l["before"]["cost"], l["after"]["cost"]) for l in env.logs] == [(100, 0), (0, -20)]


def test_M13_snapshot_error_does_not_block_save(A, env, monkeypatch):
    monkeypatch.setitem(A._ns, "_cost_snapshot", lambda keys: 1 / 0)
    edit(A, env, lambda: env.db["db_supplier_orders"][0].update(total_vnd=150), sup_pos=["N1"])
    assert env.db["db_supplier_orders"][0]["total_vnd"] == 150 and env.logs == []


def test_M14_moving_supplier_po_to_other_customer_po(A, env):
    """Sửa PO NCC chuyển dòng sang PO khách khác: PO cũ giảm giá vốn (về 0) vẫn được ghi."""
    env.db["db_customer_orders"].append({"po_number": "P2", "customer": "ACME", "total_price": 0, "order_date": "2026-11-02"})
    edit(A, env, lambda: env.db["db_supplier_orders"][0].update(customer_po="P2"), sup_pos=["N1"])
    assert [(l["detail"].split(" | ")[0], l["before"]["cost"], l["after"]["cost"]) for l in env.logs] == [("P1 · ACME", 100, 0)]
    assert env.logs[0]["after"]["pct"] == 30.0


# ---------- module thuần
def test_M15_warnings_filter_and_dates():
    rows = [{"action": R.ACTION, "ts": "2026-11-10 09:00:00", "username": "a", "detail": "P1 · ACME | Giá vốn đổi từ 1 → 2 do sửa PO NCC N1 | Lãi 5 → 4 (50.0% → 40.0%)"},
            {"action": R.ACTION, "ts": "2026-11-12 09:00:00", "username": "", "detail": "P10 · ACME | Giá vốn đổi từ 1 → 3 do x"},
            {"action": "khác", "ts": "2026-11-12", "detail": "P1 · ACME | Giá vốn đổi từ 9 → 9 do y"}]
    assert R.warnings_for(rows, " acme ", "p1") == ["Giá vốn đổi từ 1 → 2 do sửa PO NCC N1 ngày 10/11/2026 (a) · Lãi 5 → 4 (50.0% → 40.0%)"]
    assert R.warnings_for([], "ACME", "P1") == [] and R.pct(10, 0) == 0.0 and R.pct(-10, 100) == -10.0


def test_M16_parse_lock_and_dates():
    assert R.parse_lock("2026-10-31") == date(2026, 10, 31) == R.parse_lock("31/10/2026") and R.parse_lock("") is None and R.parse_lock("abc") is None
    assert not R.is_locked(None, date(2026, 1, 1)) and not R.is_locked(date(2026, 1, 1), None) and R.is_locked(date(2026, 1, 1), date(2026, 1, 1))


def test_M17_lock_config_from_secrets(A, monkeypatch):
    monkeypatch.setitem(A._ns, "st", types.SimpleNamespace(secrets={"period_lock_until": "2026-10-31"}, session_state={}))
    monkeypatch.delitem(A._ns, "period_lock_until", raising=False)
    assert A.cost_lock_until() == date(2026, 10, 31)
    monkeypatch.setitem(A._ns, "st", types.SimpleNamespace(secrets={}, session_state={}))
    assert A.cost_lock_until() is None
