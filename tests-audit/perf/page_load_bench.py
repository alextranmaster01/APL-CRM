"""Đo tải trang (Supabase giả RAM, không ra mạng): mỗi tab → số lần gọi DB/RPC/HTTP + thời gian CPU, lần mở đầu (cache lạnh) và lần bấm lại (rerun).
Chạy: python tests-audit/perf/page_load_bench.py [thư_mục_app] [out.json]   (dữ liệu: tests-audit/realdb/*.json nếu có)
So 2 bản: chạy với 2 worktree rồi so 2 file json."""
import os, sys, json, time, collections
APP = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = sys.argv[2] if len(sys.argv) > 2 else None
sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), APP]; os.chdir(APP)
import _ramdb as fake, supabase, httpx
supabase.create_client = fake.create_client
CALLS = collections.Counter()
_ex = fake.Q.execute
LAT = float(os.environ.get("LAT", "0"))   # trễ giả mỗi lượt gọi DB (giây), vd LAT=0.3 ≈ Streamlit Cloud ↔ Supabase thật
def _q(self):
    CALLS["db:" + self.t] += 1
    if LAT: time.sleep(LAT)
    return _ex(self)
fake.Q.execute = _q
class RPC(fake.RPC):
    def execute(self):
        CALLS["rpc:" + self.name] += 1
        if LAT: time.sleep(LAT)
        if self.name == "crm_recovery_generation": return fake.Res("g-bench")
        return fake.Res([])
fake.Client.rpc = lambda self, name, args=None, **k: RPC(name, args)
def _net(name):
    def f(*a, **k): CALLS["http:" + name + ":" + str(a[0] if a else k.get("url", ""))[:60]] += 1; raise httpx.ConnectError("bench offline")
    return f
httpx.get, httpx.post = _net("get"), _net("post")
import requests; requests.get = requests.post = requests.request = _net("requests")
from streamlit.testing.v1 import AppTest
from streamlit.runtime.scriptrunner import script_runner as SR
SCRIPT = [0.0]; _orig_run = SR.ScriptRunner._run_script
def _timed(self, *a, **k):   # chỉ tính thời gian chạy script app (bỏ phần AppTest/biên dịch)
    t = time.perf_counter()
    try: return _orig_run(self, *a, **k)
    finally: SCRIPT[0] += time.perf_counter() - t
SR.ScriptRunner._run_script = _timed
from streamlit.runtime.scriptrunner_utils import script_run_context as SRC   # dung lượng gửi về trình duyệt + số iframe/thẻ html
BYTES = collections.Counter(); _enq = SRC.ScriptRunContext.enqueue
def _enq2(self, msg):
    try:
        BYTES["b"] += msg.ByteSize()
        if msg.HasField("delta") and msg.delta.HasField("new_element"):
            BYTES["el:" + msg.delta.new_element.WhichOneof("type")] += 1
            BYTES["elb:" + msg.delta.new_element.WhichOneof("type")] += msg.ByteSize()
    except Exception: pass
    return _enq(self, msg)
SRC.ScriptRunContext.enqueue = _enq2
from streamlit.runtime.scriptrunner import script_cache as SC   # như server thật: biên dịch script 1 lần, không tính vào thời gian
_BC = {}; _gb = SC.ScriptCache.get_bytecode
SC.ScriptCache.get_bytecode = lambda self, path: _BC.get(path) or _BC.setdefault(path, _gb(self, path))
PAGES = ["Trung tâm công việc", "Việc hôm nay", "Dashboard", "Báo giá", "Quản lý PO", "Dự án", "Tracking", "Giao nhận & sửa chữa",
         "Hóa đơn & Chứng từ", "Chi phí", "Kho hàng", "Master data", "Issue", "Người dùng"]
res = {}
def run(at):
    CALLS.clear(); BYTES.clear(); SCRIPT[0] = 0.0; t = time.process_time(); w = time.time()
    try: at.run(timeout=600)
    except Exception as e: return {"n": -1, "cpu": 0, "wall": 0, "calls": {}, "exc": ["AppTest: " + str(e)[:120]]}
    return {"n": sum(CALLS.values()), "cpu": round(SCRIPT[0], 3), "cho": round(time.time() - w, 2), "wall": round(time.time() - w, 2), "calls": dict(CALLS), "kb": round(BYTES["b"] / 1024), "el": {k: v for k, v in BYTES.items() if k != "b"}, "exc": [str(e.message)[:200] for e in at.exception]}
for i, p in enumerate(PAGES):
    at = AppTest.from_file(os.path.join(APP, "streamlit_app.py"), default_timeout=600)
    at.query_params["s"] = "tok-audit_gd"; at.session_state["main_nav"] = p
    first = run(at); again = run(at); third = run(at)
    res[p] = {"mo": first, "bam": again, "bam2": third}
    print(f"{p:24s} mở {first['n']:3d} gọi {first['cpu']:5.2f}s chờ {first.get('cho', 0):5.2f}s | bấm {again['n']:3d} gọi {again['cpu']:5.2f}s {again.get('kb', 0):5d}KB | bấm2 {third['n']:3d} {third['cpu']:5.2f}s",
          "EXC" if first["exc"] or again["exc"] else "", flush=True)
    for k in ("bam",):
        if res[p][k]["calls"]: print("    bấm:", res[p][k]["calls"])
if OUT: json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)
import resource; print("RAM tối đa (MB):", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
