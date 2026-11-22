"""PA1/P8: luồng làm ấm đọc sẵn bảng chung khi server bật; không đè bản mới khi có người ghi (phiên bản đổi) hoặc ↻ Làm mới (epoch đổi)."""
import ast, collections, pathlib, time

SRC = pathlib.Path("streamlit_app.py").read_text(encoding="utf-8")
def _fn(name, ns):
    node = next(n for n in ast.parse(SRC).body if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(ast.get_source_segment(SRC, node), ns); return ns[name]


def _env(read):
    store, busy = {}, {}
    sh = {"ver": collections.defaultdict(int), "warm_ep": "E1"}
    ns = {"_TABLE_STORE": store, "_TABLE_BUSY": busy, "CACHE_TTL": 90, "WARM_EVERY": 0, "time": time, "_read_table_parallel": read,
          "_store_put": lambda t, v, rows, ep: store.__setitem__(t, (v, time.time(), rows, ep))}
    return _fn("_warm_loop", ns), sh, store


def test_warms_all_tables_once():
    calls = []
    loop, sh, store = _env(lambda t: calls.append(t) or [{"t": t}])
    loop(sh, ["a", "b", "c"], every=0)
    assert sorted(calls) == ["a", "b", "c"] and store["b"][2] == [{"t": "b"}] and store["b"][3] == "E1" and sh["warm_done"]


def test_fresh_entry_not_reread():
    calls = []
    loop, sh, store = _env(lambda t: calls.append(t) or [])
    store["a"] = (0, time.time(), ["cũ"], "E1")
    loop(sh, ["a"], every=0)
    assert calls == [] and store["a"][2] == ["cũ"]


def test_write_during_read_keeps_new_version():
    loop, sh, store = _env(None)
    def read(t):
        sh["ver"][t] += 1          # có người lưu qua app trong lúc luồng nền đang đọc
        return ["bản cũ"]
    loop.__globals__["_read_table_parallel"] = read
    loop(sh, ["a"], every=0)
    assert "a" not in store        # không ghi bản đọc trước lúc lưu -> lần đọc thật lấy bản mới


def test_refresh_epoch_change_not_overwritten():
    loop, sh, store = _env(None)
    def read(t):
        sh["warm_ep"] = "E2"       # người dùng bấm ↻ Làm mới trong lúc đọc
        return ["x"]
    loop.__globals__["_read_table_parallel"] = read
    loop(sh, ["a"], every=0)
    assert "a" not in store


def test_warm_tables_cover_all_seed_pages():
    ns = {}
    exec(ast.get_source_segment(SRC, next(n for n in ast.parse(SRC).body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "PREFETCH_SEED")), ns)
    tabs = _fn("_warm_tables", ns)()
    assert set(tabs) == {t for v in ns["PREFETCH_SEED"].values() for t in v} and "db_customer_orders" in tabs


def test_called_before_login():
    assert SRC.index("\nensure_cache_warmer()") < SRC.index("\nCURRENT_USER = require_login()")
