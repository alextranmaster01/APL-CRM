"""LK-xxx: khóa lưu trên DATABASE (crm_save_locks) giữa 2 TIẾN TRÌNH thật trên Supabase STAGING (08/11).
Chạy: python tests-audit/staging_save_lock.py  (cần ~/.streamlit/secrets.toml trỏ staging). Chỉ dùng khóa tên AUDIT-LOCK, tự dọn."""
import os, sys, json, time, multiprocessing as mp, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
KEY = "AUDIT-LOCK"


def app():
    import _load
    A = _load.app()
    assert urllib.parse.urlparse(A.SUPABASE_URL).hostname == "qxmmqwrnbfibhvdimusl.supabase.co", "CHỈ chạy trên staging"
    A._ns["CURRENT_USER"] = {"username": "audit"}
    return A


def worker(name, q, hold):
    A = app()
    lk = A._SaveLock(KEY)
    q.put(("ready", name, time.time()))
    while time.time() < float(os.environ["T0"]): time.sleep(0.01)
    with lk:
        t1 = time.time(); time.sleep(hold); t2 = time.time()
    q.put(("held", name, (t1, t2, bool(lk._owner is None))))


if __name__ == "__main__":
    R = []
    A = app()
    db = A._raw_supabase
    db.table("crm_save_locks").delete().eq("lock_key", KEY).execute()
    os.environ["T0"] = str(time.time() + 25)
    q = mp.Queue()
    ps = [mp.Process(target=worker, args=(n, q, 3)) for n in ("P1", "P2")]
    [p.start() for p in ps]; [p.join() for p in ps]
    held = []
    while not q.empty():
        m = q.get()
        if m[0] == "held": held.append(m[2])
    (a1, a2, _), (b1, b2, _) = sorted(held)
    R.append({"id": "LK-001", "goal": "2 tiến trình cùng vào khóa 'cùng lúc' -> lần lượt, không chồng thời gian", "status": "PASS" if a2 <= b1 + 0.05 else "FAIL",
              "detail": f"P đầu {a2 - a1:.1f}s, P sau vào sau {b1 - a2:+.2f}s"})
    left = db.table("crm_save_locks").select("lock_key").eq("lock_key", KEY).execute().data
    R.append({"id": "LK-002", "goal": "Lưu xong tự trả khóa (không còn dòng khóa)", "status": "PASS" if not left else "FAIL", "detail": len(left)})
    # khóa hết hạn (app chết giữa chừng) -> người sau tự lấy được
    db.table("crm_save_locks").insert({"lock_key": KEY, "owner": "dead", "holder": "audit", "expires_at": "2000-01-01T00:00:00+00:00"}).execute()
    t = time.time()
    with A._SaveLock(KEY): got = time.time() - t
    R.append({"id": "LK-003", "goal": "Khóa cũ hết hạn -> người sau lấy được ngay", "status": "PASS" if got < 5 else "FAIL", "detail": f"{got:.1f}s"})
    # khóa đang được giữ quá lâu -> báo người dùng thử lại, KHÔNG ghi
    db.table("crm_save_locks").insert({"lock_key": KEY, "owner": "other", "holder": "nguoi-khac", "expires_at": "2099-01-01T00:00:00+00:00"}).execute()
    A._ns["_db_lease_acquire"].__defaults__ = (90, 2)
    try:
        with A._SaveLock(KEY): blocked = False
    except RuntimeError as e: blocked = "nguoi-khac" in str(e)
    R.append({"id": "LK-004", "goal": "Người khác đang giữ khóa -> báo rõ ai đang lưu, không ghi", "status": "PASS" if blocked else "FAIL"})
    db.table("crm_save_locks").delete().eq("lock_key", KEY).execute()
    print(json.dumps(R, ensure_ascii=False, indent=1))
