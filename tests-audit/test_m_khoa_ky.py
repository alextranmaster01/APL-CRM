"""T06 Khóa kỳ: luật erp_period_lock + chặn ở app (proxy ghi Streamlit) + trigger SQL (Postgres cục bộ nếu có)."""
import os, shutil, subprocess, tempfile, pathlib, time
from datetime import date
import pytest
import erp_period_lock as PL
from _load import app
import _ramdb

LK = date(2026, 10, 31)
MSG = "Kỳ đến 31/10/2026 đã khóa – nhờ Giám đốc mở khóa"


def blocked(*a, **k):
    with pytest.raises(PL.PeriodLocked) as e: PL.check(*a, **k)
    assert str(e.value) == MSG


# ---------- luật thuần ----------
def test_no_lock_allows_everything():
    PL.check("db_customer_orders", "delete", None, [{"order_date": "01/01/2020"}])
    assert PL.lock_date([]) is None and PL.lock_date([{"key": "period_locked_until", "value": ""}]) is None
    assert PL.lock_date([{"key": "period_locked_until", "value": "2026-10-31"}]) == LK


@pytest.mark.parametrize("d,locked", [("30/10/2026", True), ("31/10/2026", True), ("2026-10-31T23:00:00", True), ("01/11/2026", False), ("", False), ("abc", False)])
def test_before_equal_after(d, locked):
    old = [{"id": 1, "order_date": d, "qty": 1}]
    for op, kw in (("delete", {}), ("update", {"payload": {"qty": 2}})):
        if locked: blocked("db_supplier_orders", op, LK, old, **kw)
        else: PL.check("db_supplier_orders", op, LK, old, **kw)


def test_create_new_doc_with_old_date_blocked():
    blocked("db_customer_orders", "insert", LK, payload=[{"order_date": "15/10/2026"}])
    blocked("crm_company_expenses", "insert", LK, payload={"expense_date": "2026-10-01"})
    PL.check("db_customer_orders", "insert", LK, payload=[{"order_date": "13/11/2026"}])
    PL.check("db_customer_orders", "insert", LK, payload=[])


def test_move_date_into_locked_period_blocked():
    blocked("db_customer_orders", "update", LK, [{"order_date": "05/11/2026"}], {"order_date": "05/10/2026"})


def test_unchanged_resave_allowed():
    PL.check("db_customer_orders", "update", LK, [{"order_date": "05/10/2026", "qty": 3}], {"qty": 3.0 if False else 3})


def test_payments_receipt_on_locked_invoice_allowed():
    inv = [{"id": 1, "invoice_no": "HD1", "invoice_date": "20/10/2026", "payment_status": "Đợi thanh toán", "payment_date": "", "amount": 100}]
    # form thu tiền gửi lại invoice_no / invoice_date y hệt + ngày thu sau ngày khóa -> cho
    PL.check("crm_payments", "update", LK, inv, {"invoice_no": "HD1", "invoice_date": "20/10/2026", "payment_status": "Đã nhận thanh toán", "payment_date": "05/11/2026"})
    blocked("crm_payments", "update", LK, inv, {"payment_status": "Đã nhận thanh toán", "payment_date": "30/10/2026"})   # ngày thu trong kỳ khóa
    blocked("crm_payments", "update", LK, inv, {"amount": 90})                                                           # sửa HĐ
    blocked("crm_payments", "delete", LK, inv)


def test_payments_undo_locked_receipt_blocked():
    paid = [{"id": 1, "invoice_date": "05/11/2026", "payment_status": "Đã nhận thanh toán", "payment_date": "31/10/2026"}]
    blocked("crm_payments", "update", LK, paid, {"payment_status": "Đợi thanh toán", "payment_date": ""})
    PL.check("crm_payments", "update", LK, paid, {"invoice_no": "HD9"})   # phần HĐ ngày 05/11 -> sửa được
    blocked("crm_payments", "insert", LK, payload=[{"invoice_date": "05/11/2026", "payment_date": "01/10/2026"}])


def test_supplier_payments_only_paid():
    wait = [{"id": 1, "status": "Chờ trả", "paid_date": "", "due_date": "01/10/2026"}]
    PL.check("crm_supplier_payments", "update", LK, wait, {"due_date": "01/12/2026"})
    blocked("crm_supplier_payments", "update", LK, wait, {"status": "Đã trả", "paid_date": "30/10/2026", "amount_vnd_paid": 5})
    PL.check("crm_supplier_payments", "update", LK, wait, {"status": "Đã trả", "paid_date": "01/11/2026", "amount_vnd_paid": 5})
    done = [{"id": 1, "status": "Đã trả", "paid_date": "30/10/2026", "amount_vnd_paid": 5}]
    blocked("crm_supplier_payments", "update", LK, done, {"amount_vnd_paid": -5})
    blocked("crm_supplier_payments", "delete", LK, done)


def test_customs_lines_follow_declaration_date():
    dd = {"T1": "2026-10-20", "T2": "2026-11-02"}.get
    blocked("crm_customs_lines", "insert", LK, payload=[{"decl_no": "T1", "qty": 1}], decl_date=dd)
    blocked("crm_customs_lines", "delete", LK, [{"decl_no": "T1"}], decl_date=dd)
    PL.check("crm_customs_lines", "insert", LK, payload=[{"decl_no": "T2"}], decl_date=dd)
    PL.check("crm_customs_lines", "insert", LK, payload=[{"decl_no": "MOI"}], decl_date=dd)   # tờ khai chưa có header
    blocked("crm_customs_decl", "update", LK, [{"decl_no": "T1", "reg_date": "20/10/2026", "vat": 1}], {"vat": 2})


def test_other_tables_untouched():
    PL.check("crm_items", "delete", LK, [{"order_date": "01/01/2020"}])


# ---------- chặn ở app (proxy ghi Streamlit) ----------
class _DB:
    def __init__(self, **tables): self.db = {k: [dict(r) for r in v] for k, v in tables.items()}
    def table(self, t): return _ramdb.Q(self.db, t)


@pytest.fixture
def A(monkeypatch):
    a = app()
    monkeypatch.setitem(a._ns, "period_lock", lambda: LK)
    monkeypatch.setitem(a._ns, "audit", lambda *x, **k: None)
    return a


def test_app_proxy_blocks_and_keeps_data(A, monkeypatch):
    db = _DB(db_supplier_orders=[{"id": 1, "po_number": "N1", "order_date": "15/10/2026", "qty": 1}])
    monkeypatch.setitem(A._ns, "_raw_supabase", db)
    with pytest.raises(PL.PeriodLocked):
        A._QueryProxy(db.table("db_supplier_orders"), table="db_supplier_orders").update({"qty": 9}).eq("id", 1).execute()
    with pytest.raises(PL.PeriodLocked):
        A._QueryProxy(db.table("db_supplier_orders"), table="db_supplier_orders").delete().eq("id", 1).execute()
    assert db.db["db_supplier_orders"][0]["qty"] == 1


def test_app_replace_rows_checks_before_insert(A, monkeypatch):
    db = _DB(db_customer_orders=[{"id": 1, "po_number": "K1", "order_date": "10/10/2026"}])
    monkeypatch.setitem(A._ns, "_raw_supabase", db)
    monkeypatch.setitem(A._ns, "supabase", A._ClientProxy(db))
    with pytest.raises(PL.PeriodLocked):
        A.db_replace_rows("db_customer_orders", [1], [{"po_number": "K1", "order_date": "13/11/2026"}])
    assert db.db["db_customer_orders"] == [{"id": 1, "po_number": "K1", "order_date": "10/10/2026"}]   # không ghi mới -> không trùng


def test_app_unlocked_writes_as_before(A, monkeypatch):
    monkeypatch.setitem(A._ns, "period_lock", lambda: None)
    db = _DB(db_supplier_orders=[{"id": 1, "order_date": "15/10/2026", "qty": 1}])
    monkeypatch.setitem(A._ns, "_raw_supabase", db)
    A._QueryProxy(db.table("db_supplier_orders"), table="db_supplier_orders").update({"qty": 9}).eq("id", 1).execute()
    assert db.db["db_supplier_orders"][0]["qty"] == 9


def test_lock_permission_director_only(A):
    assert A.can("lock_period", "Giám đốc") and not any(A.can("lock_period", r) for r in ("Sales", "Kế toán", "Admin"))


# ---------- trigger SQL (Postgres cục bộ) ----------
PG = next((p for p in ("/usr/lib/postgresql/16/bin", "/usr/lib/postgresql/15/bin", "/usr/lib/postgresql/14/bin") if os.path.exists(p + "/initdb")), None)
SQL = pathlib.Path(__file__).resolve().parents[1] / "sql" / "20261113_khoa_ky.sql"


@pytest.fixture(scope="module")
def pg():
    if not PG or os.geteuid() == 0 and not shutil.which("runuser"): pytest.skip("không có Postgres cục bộ")
    d = tempfile.mkdtemp(); port = "54329"
    as_user = ["runuser", "-u", "postgres", "--"] if os.geteuid() == 0 else []
    if as_user: shutil.chown(d, "postgres")
    subprocess.run(as_user + [PG + "/initdb", "-D", d + "/db", "-A", "trust", "-U", "postgres"], check=True, capture_output=True)
    subprocess.run(as_user + [PG + "/pg_ctl", "-D", d + "/db", "-l", d + "/log", "-o", f"-p {port} -k {d}", "-w", "start"], check=True, capture_output=True)

    def q(sql):
        r = subprocess.run(["psql", "-h", d, "-p", port, "-U", "postgres", "-v", "ON_ERROR_STOP=1", "-qAtc", sql], capture_output=True, text=True, timeout=60)
        return r.returncode, (r.stdout + r.stderr).strip()
    for role in ("anon", "authenticated"): q(f"create role {role}")
    q("""create table db_customer_orders(id serial primary key, po_number text, order_date text, qty numeric, created_at timestamptz default now());
         create table crm_payments(id serial primary key, invoice_no text, invoice_date text, payment_status text, payment_date text, amount numeric);
         create table crm_supplier_payments(id serial primary key, status text, paid_date text, amount_vnd_paid numeric);
         create table crm_company_expenses(id serial primary key, expense_date date, amount numeric);
         create table crm_customs_decl(id serial primary key, decl_no text, reg_date text, vat numeric);
         create table crm_customs_lines(id serial primary key, decl_no text, qty numeric);""")
    sql = SQL.read_text(encoding="utf-8")
    assert q(sql)[0] == 0, q(sql)[1]
    assert q(sql)[0] == 0          # chạy lại không lỗi (idempotent)
    yield q
    subprocess.run(as_user + [PG + "/pg_ctl", "-D", d + "/db", "-m", "immediate", "stop"], capture_output=True)


def test_sql_trigger(pg):
    q = pg
    assert q("insert into db_customer_orders(po_number,order_date,qty) values ('K1','10/10/2026',1),('K2','05/11/2026',1)")[0] == 0   # chưa khóa
    assert q("update crm_settings set value='2026-10-31' where key='period_locked_until'")[0] == 0
    rc, out = q("update db_customer_orders set qty=2 where po_number='K1'")
    assert rc != 0 and MSG in out
    assert q("delete from db_customer_orders where po_number='K1'")[0] != 0
    assert q("insert into db_customer_orders(po_number,order_date) values ('K3','2026-10-31')")[0] != 0   # bằng ngày khóa
    assert q("update db_customer_orders set qty=qty where po_number='K1'")[0] == 0                       # ghi y hệt
    assert q("update db_customer_orders set qty=5 where po_number='K2'")[0] == 0
    assert q("update db_customer_orders set order_date='01/10/2026' where po_number='K2'")[0] != 0
    # HĐ kỳ khóa: thu tiền ngày mới được, sửa HĐ không
    q("update crm_settings set value='' where key='period_locked_until'")
    q("insert into crm_payments(invoice_no,invoice_date,payment_status,payment_date,amount) values ('HD1','20/10/2026','Đợi thanh toán','',100)")
    q("insert into crm_supplier_payments(status,paid_date,amount_vnd_paid) values ('Chờ trả','',0)")
    q("insert into crm_company_expenses(expense_date,amount) values ('2026-10-05',1)")
    q("insert into crm_customs_decl(decl_no,reg_date,vat) values ('T1','20/10/2026',1); insert into crm_customs_lines(decl_no,qty) values ('T1',1)")
    q("update crm_settings set value='31/10/2026' where key='period_locked_until'")
    assert q("update crm_payments set invoice_no='HD1', payment_status='Đã nhận thanh toán', payment_date='05/11/2026'")[0] == 0
    assert q("update crm_payments set amount=90")[0] != 0
    assert q("update crm_payments set payment_date='30/10/2026'")[0] != 0
    assert q("update crm_supplier_payments set status='Đã trả', paid_date='30/10/2026'")[0] != 0
    assert q("update crm_supplier_payments set status='Đã trả', paid_date='01/11/2026'")[0] == 0
    assert q("update crm_company_expenses set amount=2")[0] != 0
    assert q("delete from crm_customs_lines where decl_no='T1'")[0] != 0
    assert q("update crm_customs_decl set vat=2")[0] != 0
    # Giám đốc mở khóa -> sửa được
    q("update crm_settings set value='' where key='period_locked_until'")
    assert q("update db_customer_orders set qty=2 where po_number='K1'")[0] == 0
    assert q("delete from crm_customs_lines where decl_no='T1'")[0] == 0


def test_t09_reads_t06_lock(A):
    assert A.period_lock_until is A.period_lock
