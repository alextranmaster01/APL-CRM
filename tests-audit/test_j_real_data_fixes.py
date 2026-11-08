"""08/11 rà lỗi tiềm ẩn trên DỮ LIỆU THẬT (bản chụp main, chỉ đọc). Mỗi test tái hiện đúng 1 lỗi đã thấy trong dữ liệu thật."""
import datetime as dt
import pandas as pd
from test_d_integrity import log


# ---------- RQ: 1 PO có cả bản gốc và bản -R1 của cùng báo giá -> 1 outcome (thật: 1 item TRÚNG 2 lần) ----------
def test_RQ001_base_and_revision_same_item_one_outcome(A, fakedb):
    fakedb.tables["crm_quotations_log"] = [log("BG-9", code="A1"), log("BG-9-R1", code="A1", hid="H2")]
    df = pd.DataFrame([{"_quote_no": "BG-9", "Item code": "A1", "Item name": "Valve", "SPECS": "", "Q'ty": 2},
                       {"_quote_no": "BG-9-R1", "Item code": "A1", "Item name": "Valve", "SPECS": "", "Q'ty": 3}])
    A.record_quote_wins("ACME", "PO-1", df)
    won = [r for r in fakedb.tables["crm_quote_outcomes"] if r["status"] == "won"]
    assert len(won) == 1 and won[0]["qty"] == 5 and won[0]["quote_rev"] == "BG-9-R1"


# ---------- SP: điều khoản NCC thật "Within 45 working days" = 45 ngày làm việc, không phải trả ngay ----------
def test_SP101_working_days_skip_weekend(A):
    eta = dt.date(2026, 10, 10)                       # thứ Bảy
    plan = A.supplier_pay_plan("100% within 45 working days after delivery", dt.date(2026, 9, 1), eta)
    assert [p[1] for p in plan] == [100]
    due = pd.to_datetime(plan[0][2]).date()
    assert due == dt.date(2026, 12, 11) and due.weekday() < 5


def test_SP102_calendar_days_unchanged(A):
    eta = dt.date(2026, 10, 10)
    plan = A.supplier_pay_plan("NET 30", dt.date(2026, 9, 1), eta)
    assert pd.to_datetime(plan[0][2]).date() == eta + dt.timedelta(days=30)


def test_SP103_vietnamese_working_days(A):
    eta = dt.date(2026, 11, 2)                        # thứ Hai
    plan = A.supplier_pay_plan("thanh toán 100% trong 5 ngày làm việc", dt.date(2026, 10, 1), eta)
    assert pd.to_datetime(plan[0][2]).date() == dt.date(2026, 11, 9)


# ---------- QJ: dòng 'Total' / dòng trống từ file RFQ (thật: 5 dòng đã lưu) ----------
def test_QJ001_junk_line_detection(A):
    assert A.quote_line_junk({"Item code": "Total"})
    assert A.quote_line_junk({"Item name": "Tổng cộng"})
    assert A.quote_line_junk({"Item code": "", "Item name": "", "Specs": ""})
    assert not A.quote_line_junk({"Item code": "TOTAL", "Unit price(VND)": "1,000"})   # có giá -> là hàng thật, không bỏ
    assert not A.quote_line_junk({"Item code": "X1"})
    assert not A.quote_line_junk({"Item name": "Total station", "Specs": "Leica TS07"})


def test_QJ002_win_rate_ignores_saved_total_rows(A):
    today = dt.date(2026, 11, 8)
    logs = [dict(log("BG-1", code="A1"), date="2026-11-01"), dict(log("BG-1", code="Total", price=0), item_name="", date="2026-11-01")]
    assert sum(r["Báo"] for r in A.win_rate_table(logs, [], today=today)) == 1


# ---------- LK: khóa lưu ----------
class _Lease:
    """Bảng crm_save_locks giả: khóa chính lock_key (trùng -> lỗi 23505)."""
    def __init__(self): self.rows = []
    def table(self, t): self.q = {"op": "select", "f": []}; return self
    def insert(self, r): self.q.update(op="insert", p=r); return self
    def select(self, *a): return self
    def delete(self): self.q["op"] = "delete"; return self
    def eq(self, c, v): self.q["f"].append((c, v)); return self
    def execute(self):
        hit = [r for r in self.rows if all(r.get(c) == v for c, v in self.q["f"])]
        if self.q["op"] == "insert":
            if any(r["lock_key"] == self.q["p"]["lock_key"] for r in self.rows): raise Exception("duplicate key (23505)")
            self.rows.append(dict(self.q["p"])); return type("R", (), {"data": [self.q["p"]]})
        if self.q["op"] == "delete": self.rows = [r for r in self.rows if r not in hit]
        return type("R", (), {"data": hit})


def test_LK101_no_table_falls_back_to_thread_lock(A, monkeypatch):
    monkeypatch.setitem(A._ns, "table_has_col", lambda *a: False)
    lk = A._SaveLock("t1")
    with lk:
        with lk: pass                                # lồng nhau không tự khóa chết
    assert lk._depth == 0


def test_LK102_db_lease_taken_and_released(A, monkeypatch):
    db = _Lease()
    monkeypatch.setitem(A._ns, "table_has_col", lambda *a: True)
    monkeypatch.setitem(A._ns, "_raw_supabase", db)
    monkeypatch.setitem(A._ns, "CURRENT_USER", {"username": "u1"})
    with A._SaveLock("t2"):
        assert [r["lock_key"] for r in db.rows] == ["t2"]
    assert db.rows == []


def test_LK103_held_lock_tells_user_and_writes_nothing(A, monkeypatch):
    db = _Lease()
    far = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5)).isoformat()
    db.rows.append({"lock_key": "t3", "owner": "x", "expires_at": far, "holder": "lan"})
    monkeypatch.setitem(A._ns, "table_has_col", lambda *a: True)
    monkeypatch.setitem(A._ns, "_raw_supabase", db)
    import pytest
    with pytest.raises(RuntimeError, match="lan đang lưu"):
        A._db_lease_acquire("t3", wait=0)


def test_LK104_expired_lock_taken_over(A, monkeypatch):
    db = _Lease()
    old = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=5)).isoformat()
    db.rows.append({"lock_key": "t4", "owner": "dead", "expires_at": old, "holder": "lan"})
    monkeypatch.setitem(A._ns, "table_has_col", lambda *a: True)
    monkeypatch.setitem(A._ns, "_raw_supabase", db)
    owner = A._db_lease_acquire("t4", wait=0)
    assert owner and [r["owner"] for r in db.rows] == [owner]
