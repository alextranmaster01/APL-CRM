"""tools/auto_backup: chỉ backup khi đổi, giữ bản cũ, không ghi lên nguồn."""
import gzip, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "auto_backup"))
import apl_backup as ab


class FakeSB:
    def __init__(self): self.data = {"po": [{"id": 1, "x": "a"}], "kho": [{"id": 1}]}; self.fp = {"po": 1, "kho": 1}; self.reads = []; self.rpc = True
    def fingerprint(self): return dict(self.fp) if self.rpc else None
    def tables(self): return sorted(self.data)
    def rows(self, t): self.reads.append(t); return self.data[t]


F = ab.FOLDER
class FakeDrive:
    def __init__(self):
        self.items = {"R": dict(id="R", name="root", mimeType=F, parents=[]),
                      "d1": dict(id="d1", name="CRM_PROOF", mimeType=F, parents=["R"]),
                      "f1": dict(id="f1", name="a.pdf", mimeType="application/pdf", parents=["d1"], md5Checksum="m1"),
                      "out": dict(id="out", name="private.jpg", mimeType="image/jpeg", parents=["ZZ"], md5Checksum="p"),
                      "sh": dict(id="sh", name="TC", mimeType="application/vnd.google-apps.spreadsheet", parents=["ZZ"], modifiedTime="t1")}
        self.pending = []; self.downloads = []
    def start_token(self): return "1"
    def children(self, fid): return [f for f in self.items.values() if fid in f["parents"]]
    def get(self, fid): return self.items[fid]
    def changes(self, tok): c, self.pending = self.pending, []; return c, str(int(tok) + 1)
    def download(self, f): self.downloads.append(f["id"]); return f"{f['id']}:{f.get('md5Checksum') or f.get('modifiedTime')}".encode()
    def touch(self, fid, **kw): self.items[fid].update(kw); self.pending.append({"fileId": fid, "file": dict(self.items[fid])})


def setup(tmp):
    (tmp / "secrets.toml").write_text('[supabase]\nurl="https://x"\nkey="k"\n[google_oauth]\nrefresh_token="r"\nclient_id="c"\nclient_secret="s"\n'
                                      '[backup]\nroot_folder_id="R"\nextra_file_ids=["sh"]\n', "utf-8")
    return FakeSB(), FakeDrive()


def test_supabase_only_changed(tmp_path):
    sb, drv = setup(tmp_path)
    r = ab.run_once(tmp_path, sb, drv); assert sorted(r["supabase"]) == ["kho", "po"]
    sb.reads.clear(); r = ab.run_once(tmp_path, sb, drv)
    assert r["supabase"] == [] and sb.reads == []                      # không đổi -> không tải gì
    sb.fp["po"] = 2; sb.data["po"] = [{"id": 1, "x": "b"}]
    r = ab.run_once(tmp_path, sb, drv); assert r["supabase"] == ["po"] and sb.reads == ["po"]
    sb.fp["kho"] = 5; r = ab.run_once(tmp_path, sb, drv); assert r["supabase"] == []   # counter đổi, nội dung y nguyên -> không ghi
    latest = json.loads(gzip.open(tmp_path / "data/supabase/latest/po.json.gz").read())
    assert latest == [{"id": 1, "x": "b"}]
    assert len(list((tmp_path / "data/supabase/history").iterdir())) >= 2  # bản cũ vẫn còn


def test_supabase_fallback_without_rpc(tmp_path):
    sb, drv = setup(tmp_path); sb.rpc = False
    assert sorted(ab.run_once(tmp_path, sb, drv)["supabase"]) == ["kho", "po"]
    sb.reads.clear(); ab.run_once(tmp_path, sb, drv); assert sb.reads == []   # tối đa 1 lần/giờ


def test_drive_initial_then_changes(tmp_path):
    sb, drv = setup(tmp_path)
    r = ab.run_once(tmp_path, sb, drv)
    assert sorted(r["drive"]) == ["CRM_PROOF/a.pdf", "_extra/TC.xlsx"] and "out" not in drv.downloads
    L = tmp_path / "data/drive/latest"
    assert (L / "CRM_PROOF/a.pdf").read_bytes() == b"f1:m1"
    drv.downloads.clear(); assert ab.run_once(tmp_path, sb, drv)["drive"] == [] and drv.downloads == []
    drv.touch("f1", md5Checksum="m2"); drv.touch("out", md5Checksum="p2")            # file ngoài cây CRM bị bỏ qua
    assert ab.run_once(tmp_path, sb, drv)["drive"] == ["CRM_PROOF/a.pdf"] and drv.downloads == ["f1"]
    assert (L / "CRM_PROOF/a.pdf").read_bytes() == b"f1:m2"
    assert [p.read_bytes() for p in (tmp_path / "data/drive/versions").rglob("a.pdf")] == [b"f1:m1"]
    # thư mục mới + file mới bên trong
    drv.items["d2"] = dict(id="d2", name="PO 1/2", mimeType=F, parents=["d1"]); drv.items["f2"] = dict(id="f2", name="b.jpg", mimeType="image/jpeg", parents=["d2"], md5Checksum="b")
    drv.pending.append({"fileId": "d2", "file": drv.items["d2"]})
    assert ab.run_once(tmp_path, sb, drv)["drive"] == ["CRM_PROOF/PO 1_2/b.jpg"]
    # xoá file -> mirror chuyển sang deleted, không mất
    drv.pending.append({"fileId": "f1", "removed": True})
    ab.run_once(tmp_path, sb, drv)
    assert not (L / "CRM_PROOF/a.pdf").exists() and list((tmp_path / "data/drive/deleted").rglob("a.pdf"))
    drv.touch("sh", modifiedTime="t2"); assert ab.run_once(tmp_path, sb, drv)["drive"] == ["_extra/TC.xlsx"]


def test_drive_error_keeps_supabase(tmp_path):
    sb, drv = setup(tmp_path)
    drv.start_token = lambda: (_ for _ in ()).throw(RuntimeError("mạng"))
    r = ab.run_once(tmp_path, sb, drv)
    assert sorted(r["supabase"]) == ["kho", "po"] and "drive" not in r
    st = json.loads((tmp_path / "status.json").read_text("utf-8"))
    assert "mạng" in st["drive"]["error"] and st["supabase"]["error"] is None


def test_no_config(tmp_path): assert ab.run_once(tmp_path) is None


def test_prune(tmp_path):
    old = tmp_path / "supabase/history/20200101_000000"; old.mkdir(parents=True); new = tmp_path / "supabase/history" / ab.now_tag(); new.mkdir()
    ab.prune(tmp_path, 30); assert not old.exists() and new.exists()
