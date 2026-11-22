"""APL auto backup: Supabase + Google Drive, 5 phút/lần, CHỈ khi data đổi.

Chạy:  pythonw apl_backup.py --loop     (ngầm, Startup Windows gọi)
       python  apl_backup.py --once     (chạy 1 vòng, xem log)
Cấu hình: <home>/secrets.toml = dán nguyên Secrets Streamlit ([supabase] url/key, [google_oauth] ...).
Thư mục gốc <home> = %APL_BACKUP_HOME% hoặc ~/APL_Backup.
Không bao giờ xoá/ghi lên Supabase hay Drive: chỉ đọc.
"""
import argparse, datetime as dt, gzip, hashlib, io, json, logging, logging.handlers, os, shutil, sys, time
from pathlib import Path

try: import tomllib
except ImportError: import tomli as tomllib  # Python < 3.11

HOME = Path(os.environ.get("APL_BACKUP_HOME") or Path.home() / "APL_Backup")
INTERVAL = 300
DEFAULT_ROOT = "1R25mnCtDNzeLTBa2uSBruD0XXf1Zqn9M"         # = ROOT_FOLDER_ID mặc định của app
DEFAULT_EXTRA = ["1Qbcw6OUYijy9W-i0dyU948PYkbM1BaWg"]      # Sheet 'TC -Part Order' (PO_FOLLOW_SHEET)
FALLBACK_FULL_EVERY = 3600                                 # chưa có hàm SQL fingerprint -> tải đủ tối đa 1 lần/giờ
EXPORT = {"application/vnd.google-apps.spreadsheet": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ".xlsx"),
          "application/vnd.google-apps.document": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", ".docx"),
          "application/vnd.google-apps.presentation": ("application/vnd.openxmlformats-officedocument.presentationml.presentation", ".pptx"),
          "application/vnd.google-apps.drawing": ("application/pdf", ".pdf")}
FOLDER = "application/vnd.google-apps.folder"
FFIELDS = "id,name,mimeType,md5Checksum,modifiedTime,parents,trashed"
log = logging.getLogger("apl_backup")


def now_tag(): return dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:19]
def sha(b): return hashlib.sha256(b).hexdigest()
def canon(rows): return json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str).encode()
def safe(name): return "".join("_" if c in '<>:"/\\|?*' or ord(c) < 32 else c for c in str(name)).strip(" .") or "_"


def load_json(p, default):
    try: return json.loads(Path(p).read_text("utf-8"))
    except Exception: return default


def save_json(p, data):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp"); tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8"); os.replace(tmp, p)


def load_config(home=HOME):
    f = home / "secrets.toml"
    if not f.exists(): return None
    cfg = tomllib.loads(f.read_text("utf-8-sig"))
    b = cfg.get("backup", {})
    return dict(sb_url=cfg.get("supabase", {}).get("url", "").rstrip("/"), sb_key=cfg.get("supabase", {}).get("key", ""),
                google=cfg.get("google_oauth", {}), root=b.get("root_folder_id") or cfg.get("google_oauth", {}).get("root_folder_id") or DEFAULT_ROOT,
                extra=list(b.get("extra_file_ids", DEFAULT_EXTRA)), keep_days=int(b.get("keep_days", 30)),
                out=Path(b.get("backup_dir") or home / "data"), drive=bool(b.get("drive", True)), supabase=bool(b.get("supabase", True)))


# ----------------------------------------------------------------------------- Supabase
class Supabase:
    def __init__(self, url, key, http=None):
        import httpx
        self.url, self.h = url, {"apikey": key, "Authorization": f"Bearer {key}"}
        self.http = http or httpx.Client(timeout=60)

    def fingerprint(self):
        r = self.http.post(f"{self.url}/rest/v1/rpc/apl_backup_fingerprint", headers=self.h, json={})
        if r.status_code in (404, 400): return None
        r.raise_for_status(); return r.json()

    def tables(self):
        r = self.http.get(f"{self.url}/rest/v1/", headers=self.h); r.raise_for_status()
        return sorted(k for k in (r.json().get("definitions") or {}) if not k.startswith("rpc"))

    def rows(self, table, page=1000):
        out, order = [], "id"
        while True:
            q = {"select": "*", "offset": len(out), "limit": page}
            if order: q["order"] = order
            r = self.http.get(f"{self.url}/rest/v1/{table}", headers=self.h, params=q)
            if r.status_code == 400 and order: order = None; out = []; continue   # bảng không có cột id
            r.raise_for_status(); chunk = r.json(); out += chunk
            if len(chunk) < page: return out


def backup_supabase(sb, out, state, tag):
    st = state.setdefault("supabase", {"fp": {}, "hash": {}, "last_full": 0})
    fp = sb.fingerprint()
    if fp is None:                                  # chưa chạy sql/20261122_backup_fingerprint.sql
        if time.time() - st.get("last_full", 0) < FALLBACK_FULL_EVERY: return []
        names = sb.tables(); todo = names
    else:
        names = sorted(fp); todo = [t for t in names if st["fp"].get(t) != fp[t] or t not in st["hash"]]
    changed = []
    for t in todo:
        data = canon(sb.rows(t)); h = sha(data)
        if st["hash"].get(t) != h:
            for d in (out / "supabase" / "history" / tag, out / "supabase" / "latest"):
                d.mkdir(parents=True, exist_ok=True)
                with gzip.open(d / f"{t}.json.gz", "wb") as f: f.write(data)
            st["hash"][t] = h; changed.append(t)
        if fp is not None: st["fp"][t] = fp[t]
    for t in set(st["hash"]) - set(names):          # bảng bị drop: giữ file cũ, chỉ quên trạng thái
        st["hash"].pop(t, None); st["fp"].pop(t, None)
    if fp is None: st["last_full"] = time.time()
    return changed


# ----------------------------------------------------------------------------- Google Drive
def drive_service(g):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    creds = Credentials(None, refresh_token=g["refresh_token"], token_uri="https://oauth2.googleapis.com/token",
                        client_id=g["client_id"], client_secret=g["client_secret"])
    return build("drive", "v3", credentials=creds, cache_discovery=False)


class Drive:
    """Bọc API Drive để test thay bằng fake."""
    def __init__(self, srv): self.s = srv

    def start_token(self): return self.s.changes().getStartPageToken().execute()["startPageToken"]

    def children(self, fid):
        tok, out = None, []
        while True:
            r = self.s.files().list(q=f"'{fid}' in parents and trashed=false", fields=f"nextPageToken,files({FFIELDS})",
                                    pageSize=1000, pageToken=tok, supportsAllDrives=True, includeItemsFromAllDrives=True).execute()
            out += r.get("files", []); tok = r.get("nextPageToken")
            if not tok: return out

    def get(self, fid): return self.s.files().get(fileId=fid, fields=FFIELDS, supportsAllDrives=True).execute()

    def changes(self, token):
        out = []
        while True:
            r = self.s.changes().list(pageToken=token, fields=f"nextPageToken,newStartPageToken,changes(fileId,removed,file({FFIELDS}))",
                                      pageSize=1000, includeRemoved=True, supportsAllDrives=True, includeItemsFromAllDrives=True).execute()
            out += r.get("changes", [])
            if r.get("newStartPageToken"): return out, r["newStartPageToken"]
            token = r["nextPageToken"]

    def download(self, f):
        from googleapiclient.http import MediaIoBaseDownload
        ex = EXPORT.get(f["mimeType"])
        req = self.s.files().export_media(fileId=f["id"], mimeType=ex[0]) if ex else self.s.files().get_media(fileId=f["id"], supportsAllDrives=True)
        buf = io.BytesIO(); dl = MediaIoBaseDownload(buf, req); done = False
        while not done: _, done = dl.next_chunk()
        return buf.getvalue()


def _rel(st, f):
    """Đường dẫn tương đối trong mirror; None nếu file không thuộc cây CRM/không theo dõi."""
    if f["id"] in st["extra"]: base = "_extra"
    else:
        par = next((p for p in f.get("parents") or [] if p in st["folders"]), None)
        if par is None: return None
        base = st["folders"][par]
    name, ext = safe(f["name"]), EXPORT.get(f["mimeType"], ("", ""))[1]
    if ext and not name.lower().endswith(ext): name += ext
    rel = f"{base}/{name}" if base else name
    if any(v["path"] == rel and k != f["id"] for k, v in st["files"].items()):
        p = Path(name); rel = f"{base}/{p.stem}__{f['id'][:8]}{p.suffix}".lstrip("/")
    return rel


def _ver(f): return f.get("md5Checksum") or f.get("modifiedTime")


def _move_old(out, rel, kind, tag):
    src = out / "drive" / "latest" / rel
    if src.exists():
        dst = out / "drive" / kind / tag / rel; dst.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(src), str(dst))


def _save(drv, out, st, f, rel, tag):
    old = st["files"].get(f["id"])
    if old: _move_old(out, old["path"], "versions", tag)
    dst = out / "drive" / "latest" / rel; dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(drv.download(f)); st["files"][f["id"]] = {"path": rel, "v": _ver(f)}


def backup_drive(drv, out, state, root, extra, tag):
    st = state.get("drive")
    changed = []
    if not st or st.get("root") != root:            # lần đầu: chụp toàn bộ cây
        st = state["drive"] = {"root": root, "token": drv.start_token(), "folders": {root: ""}, "files": {}, "extra": list(extra)}
        queue = [root]
        while queue:
            fid = queue.pop()
            for f in drv.children(fid):
                if f["mimeType"] == FOLDER:
                    st["folders"][f["id"]] = f"{st['folders'][fid]}/{safe(f['name'])}".lstrip("/"); queue.append(f["id"])
                else: _save(drv, out, st, f, _rel(st, f), tag); changed.append(st["files"][f["id"]]["path"])
        for x in extra:
            try:
                f = drv.get(x)
                if not f.get("trashed"): _save(drv, out, st, f, _rel(st, f), tag); changed.append(st["files"][x]["path"])
            except Exception as e: log.warning("Không đọc được file thêm %s: %s", x, e)
        return changed
    st["extra"] = list(extra)
    chs, new_token = drv.changes(st["token"])
    for c in chs:
        f, fid = c.get("file") or {}, c["fileId"]
        gone = c.get("removed") or f.get("trashed")
        if fid in st["folders"] and fid != root:      # thư mục: đổi tên/xoá -> cập nhật cây (file cũ giữ nguyên trong mirror)
            par = next((p for p in f.get("parents") or [] if p in st["folders"] and p != fid), None)
            if gone or par is None: st["folders"].pop(fid)
            else: st["folders"][fid] = f"{st['folders'][par]}/{safe(f['name'])}".lstrip("/")
            continue
        if f.get("mimeType") == FOLDER and not gone:
            par = next((p for p in f.get("parents") or [] if p in st["folders"]), None)
            if par is not None:
                st["folders"][fid] = f"{st['folders'][par]}/{safe(f['name'])}".lstrip("/")
                for k in drv.children(fid):            # file tạo trước khi biết thư mục
                    if k["mimeType"] == FOLDER: chs.append({"fileId": k["id"], "file": k})
                    elif k["id"] not in st["files"]: chs.append({"fileId": k["id"], "file": k})
            continue
        if gone:
            if fid in st["files"]: _move_old(out, st["files"].pop(fid)["path"], "deleted", tag); changed.append(f"-{fid}")
            continue
        rel = _rel(st, f)
        if rel is None:
            if fid in st["files"]: _move_old(out, st["files"].pop(fid)["path"], "deleted", tag); changed.append(f"-{fid}")  # chuyển ra ngoài cây
            continue
        old = st["files"].get(fid)
        if old and old["v"] == _ver(f) and old["path"] == rel: continue
        _save(drv, out, st, f, rel, tag); changed.append(rel)
    st["token"] = new_token
    return changed


# ----------------------------------------------------------------------------- vòng chạy
def prune(out, keep_days):
    lim = (dt.datetime.now() - dt.timedelta(days=keep_days)).strftime("%Y%m%d_%H%M%S")
    for d in (out / "supabase" / "history", out / "drive" / "versions", out / "drive" / "deleted"):
        for x in d.glob("*") if d.exists() else []:
            if x.is_dir() and x.name < lim: shutil.rmtree(x, ignore_errors=True)


def run_once(home=HOME, sb=None, drv=None):
    cfg = load_config(home)
    if not cfg: log.warning("Chưa có %s -> dán Secrets Streamlit vào file này.", home / "secrets.toml"); return None
    out, tag = cfg["out"], now_tag(); out.mkdir(parents=True, exist_ok=True)
    state_f = out / "state.json"; state = load_json(state_f, {})
    status = load_json(home / "status.json", {})
    res = {}
    for name, on, fn in (("supabase", cfg["supabase"] and cfg["sb_url"], lambda: backup_supabase(sb or Supabase(cfg["sb_url"], cfg["sb_key"]), out, state, tag)),
                         ("drive", cfg["drive"] and cfg["google"].get("refresh_token"), lambda: backup_drive(drv or Drive(drive_service(cfg["google"])), out, state, cfg["root"], cfg["extra"], tag))):
        if not on: continue
        try:
            ch = fn(); res[name] = ch
            status[name] = {"ok": now_tag(), "changed": len(ch), "error": None, "last_change": now_tag() if ch else status.get(name, {}).get("last_change")}
            if ch: log.info("%s: %d thay đổi -> đã backup (%s)", name, len(ch), ", ".join(map(str, ch[:8])) + (" ..." if len(ch) > 8 else ""))
        except Exception as e:
            log.exception("%s lỗi", name); status.setdefault(name, {})["error"] = f"{now_tag()} {str(e)[:300]}"
        save_json(state_f, state)                    # lưu sau từng phần: lỗi Drive không làm mất tiến độ Supabase
    prune(out, cfg["keep_days"]); save_json(home / "status.json", status)
    return res


def single_instance(home):
    f = open(home / ".lock", "a+")
    try:
        if os.name == "nt":
            import msvcrt; msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl; fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError: return None


def main(argv=None):
    a = argparse.ArgumentParser(); a.add_argument("--loop", action="store_true"); a.add_argument("--once", action="store_true")
    a.add_argument("--interval", type=int, default=INTERVAL); args = a.parse_args(argv)
    HOME.mkdir(parents=True, exist_ok=True)
    hs = [logging.handlers.RotatingFileHandler(HOME / "backup.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8")]
    if sys.stdout and not args.loop: hs.append(logging.StreamHandler())
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=hs)
    if not args.loop: run_once(); return
    lock = single_instance(HOME)
    if not lock: return                              # đã có 1 bản đang chạy
    log.info("Bắt đầu chạy ngầm, %ss/lần", args.interval)
    while True:
        t = time.time()
        try: run_once()
        except Exception: log.exception("vòng backup lỗi")
        time.sleep(max(30, args.interval - (time.time() - t)))


if __name__ == "__main__": main()
