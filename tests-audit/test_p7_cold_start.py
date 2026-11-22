"""PA1/P7: đọc lịch sử báo giá dừng ở trang chưa đầy (không gọi thêm trang rỗng) và vẫn đủ mọi dòng; luồng tự tìm ảnh chờ trước vòng đầu."""
import ast, pathlib, types

SRC = pathlib.Path("streamlit_app.py").read_text(encoding="utf-8")
def _fn(name, ns):
    node = next(n for n in ast.parse(SRC).body if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(ast.get_source_segment(SRC, node), ns); return ns[name]


class _Q:
    def __init__(self, db, calls): self.db, self.calls, self.after, self.n = db, calls, None, None
    def select(self, *a, **k): return self
    def order(self, *a, **k): return self
    def limit(self, n): self.n = n; return self
    def gt(self, c, v): self.after = v; return self
    def execute(self):
        self.calls.append(self.after)
        rows = [r for r in self.db if self.after is None or r["winrate_row_id"] > self.after][: self.n]
        return types.SimpleNamespace(data=rows)


def _read(n_rows, page=1000):
    db, calls = [{"winrate_row_id": i} for i in range(1, n_rows + 1)], []
    sb = types.SimpleNamespace(table=lambda t: _Q(db, calls))
    rows = _fn("_read_quote_history", {"supabase": sb})(page)
    return rows, calls


def test_reads_all_rows_without_empty_page():
    rows, calls = _read(2012)
    assert [r["winrate_row_id"] for r in rows] == list(range(1, 2013)) and len(calls) == 3   # trước: 4 lượt (thêm 1 trang rỗng)


def test_exact_multiple_still_complete():
    rows, calls = _read(2000)
    assert len(rows) == 2000 and len(calls) == 3      # trang đầy cuối cùng -> cần 1 lượt xác nhận hết, như cũ


def test_empty_table():
    rows, calls = _read(0)
    assert rows == [] and len(calls) == 1


def test_auto_image_loop_waits_before_first_cycle():
    slept = []
    class Stop(Exception): pass
    def sleep(s):
        slept.append(s); raise Stop
    ns = {"time": types.SimpleNamespace(sleep=sleep), "AUTO_IMG_START_DELAY": 180}
    loop = _fn("_auto_image_loop", ns)
    try: loop(client=None)
    except Stop: pass
    assert slept == [180]
