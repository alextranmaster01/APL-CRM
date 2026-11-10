import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pytest
import _load


@pytest.fixture(scope="session")
def A():
    # Keep audit loading offline even when local test configuration exists.
    from unittest.mock import patch
    import _ramdb
    with patch("supabase.create_client", _ramdb.create_client):
        return _load.app()


class FakeTable:
    """Bộ giả Supabase tối thiểu: ghi nhớ bảng trong RAM, có thể cài lỗi để mô phỏng sự cố."""
    def __init__(self, db, name):
        self.db, self.name, self.op, self.payload, self.filters = db, name, None, None, []
    def insert(self, rows): self.op, self.payload = "insert", rows; return self
    def update(self, p): self.op, self.payload = "update", p; return self
    def delete(self): self.op = "delete"; return self
    def select(self, *a, **k): self.op = "select"; return self
    def eq(self, c, v): self.filters.append((c, v)); return self
    def in_(self, c, vs): self.filters.append((c, ("__in__", tuple(str(x) for x in vs)))); return self
    def limit(self, n): return self
    def range(self, a, b): return self
    def execute(self):
        rows = self.db.tables.setdefault(self.name, [])
        hook = self.db.fail.get((self.name, self.op))
        if hook == "before": raise TimeoutError(f"giả lập lỗi {self.op} {self.name}")
        match = lambda r: all((str(r.get(c)) in v[1]) if isinstance(v, tuple) else str(r.get(c)) == str(v) for c, v in self.filters)
        if self.op == "insert":
            new = []
            for r in (self.payload if isinstance(self.payload, list) else [self.payload]):
                self.db.seq += 1; rows.append({"id": self.db.seq, **r}); new.append(dict(rows[-1]))
            if hook == "after": raise ConnectionError(f"giả lập mất mạng SAU KHI insert {self.name} đã ghi")
            return type("R", (), {"data": new})()
        elif self.op == "update":
            for r in rows:
                if match(r): r.update(self.payload)
        elif self.op == "delete":
            self.db.tables[self.name] = [r for r in rows if not match(r)]
        out = type("R", (), {"data": [dict(r) for r in rows if match(r)]})()
        if hook == "after": raise ConnectionError(f"giả lập mất mạng SAU KHI {self.op} {self.name} đã ghi")
        return out


class FakeDB:
    def __init__(self): self.tables, self.fail, self.seq = {}, {}, 0
    def table(self, name): return FakeTable(self, name)


@pytest.fixture
def fakedb(A, monkeypatch):
    db = FakeDB()
    ns = A._ns
    monkeypatch.setitem(ns, "supabase", db)
    monkeypatch.setitem(ns, "fetch_all_rows", lambda t, *a, **k: [dict(r) for r in db.tables.get(t, [])])
    for f in ("_bump", "audit", "notify", "urgent_release"):
        monkeypatch.setitem(ns, f, lambda *a, **k: None)
    monkeypatch.setitem(ns, "CURRENT_USER", {"username": "audit"})
    return db


