"""Single-process staging pilot. Requires an explicitly configured private rclone remote."""
import json
import os
import re
import subprocess
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock


class MirrorError(RuntimeError):
    """Safe message: never return provider output or credentials."""


@dataclass(frozen=True)
class Receipt:
    state: str
    sha256: str
    path: str


_guard = Lock()
_LIMIT = 10 * 1024 * 1024
_DRIVE = "0 APL CRM DATABASE/drive"
_QA_ROOT = _DRIVE + "/ERP_EXPORTS/STAGING"


def _segment(value):
    if (not isinstance(value, str) or not value.strip() or value in (".", "..")
            or len(value.encode()) > 240 or re.search(r"[/\\:\x00-\x1f\x7f]", value)):
        raise ValueError("Tên file hoặc thư mục không hợp lệ.")
    return value


class Mirror:
    def __init__(self, remote, root):
        if not re.fullmatch(r"[A-Za-z0-9_]{1,32}", remote) or root != _QA_ROOT:
            raise ValueError("Pilot chỉ ghi vào remote đã cấu hình và folder QA riêng.")
        self.remote, self.root = remote, root

    def _run(self, *args, allow_missing=False):
        try:
            result = subprocess.run(["rclone", "--contimeout", "8s", "--timeout", "15s",
                                     "--retries", "1", "--low-level-retries", "1", *args],
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    check=False, timeout=35)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise MirrorError("Không kết nối được nơi lưu bản sao.") from exc
        if allow_missing and result.returncode == 3:  # rclone: directory not found
            return None
        if result.returncode:
            raise MirrorError("Máy chủ chưa xác nhận lưu/đọc được bản sao.")
        return result.stdout

    def _entries(self, parent, name):
        payload = self._run("lsjson", "--files-only", parent, allow_missing=True)
        try:
            return [x for x in json.loads(payload or b"[]") if x.get("Name") == name]
        except (TypeError, ValueError, AttributeError) as exc:
            raise MirrorError("Không xác định được file trên nơi lưu bản sao.") from exc

    def put(self, path, name, data):
        if not isinstance(data, bytes) or not data or len(data) > _LIMIT:
            raise ValueError("Pilot chỉ nhận file có nội dung, tối đa 10 MiB.")
        name = _segment(name)
        folder = "/".join([self.root, *map(_segment, path)])
        parent = f"{self.remote}:{folder}"
        dst = f"{parent}/{name}"
        expected = sha256(data).hexdigest()
        with _guard:
            existing = self._entries(parent, name)
            if len(existing) > 1:
                raise MirrorError("Có nhiều file cùng tên, chưa ghi bản sao.")
            if existing:
                if existing[0].get("Size") != len(data):
                    raise MirrorError("File đích khác nội dung, không ghi đè.")
                actual = self._run("cat", "--count", str(len(data) + 1), dst)
                if sha256(actual).hexdigest() != expected:
                    raise MirrorError("File đích khác nội dung, không ghi đè.")
                return Receipt("already_stored", expected, f"{folder}/{name}")
            with TemporaryDirectory(prefix="apl-stage-mirror-") as tmp:
                source = Path(tmp) / "payload"
                source.write_bytes(data)
                self._run("copyto", "--immutable", str(source), dst)
            matches = self._entries(parent, name)
            if len(matches) != 1 or matches[0].get("Size") != len(data):
                raise MirrorError("Chưa xác nhận bản sao duy nhất đúng dung lượng.")
            actual = self._run("cat", "--count", str(len(data) + 1), dst)
            if sha256(actual).hexdigest() != expected:
                raise MirrorError("File tải lại không khớp SHA-256.")
            return Receipt("stored", expected, f"{folder}/{name}")


def mirror_qa_quote(customer, drive_folder, path, name, data):
    """Only the designated synthetic Staging customer after a successful Drive write."""
    if os.environ.get("APL_MEGA_MIRROR_PILOT") != "1" or customer != "QA-LM-QC-1211" or not drive_folder:
        return None
    expected_id = os.environ.get("APL_MEGA_STAGING_FOLDER_ID", "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,32}", expected_id):
        raise MirrorError("Chưa xác nhận mã thư mục MEGA thử nghiệm.")
    target = Mirror("aplmegaqa", _QA_ROOT)
    # Require a real MEGA remote and prove the existing leaf, not just its name.
    remotes = target._run("listremotes", "--long").decode("utf-8", errors="replace").splitlines()
    if not any(line.split()[:2] == ["aplmegaqa:", "mega"] for line in remotes):
        raise MirrorError("Staging chưa cấu hình remote MEGA thử nghiệm.")
    parent, _, leaf = _QA_ROOT.rpartition("/")
    try:
        listing = json.loads(target._run("lsjson", "--dirs-only", f"aplmegaqa:{parent}"))
        if not isinstance(listing, list):
            raise ValueError("Expected a directory listing")
        matches = [entry for entry in listing if isinstance(entry, dict) and entry.get("Name") == leaf]
    except (TypeError, ValueError) as exc:
        raise MirrorError("Không xác nhận được thư mục MEGA đích.") from exc
    if len(matches) != 1 or matches[0].get("IsDir") is not True or matches[0].get("ID") != expected_id:
        raise MirrorError("MEGA chưa xác nhận đúng thư mục STAGING đã duyệt; chưa ghi file.")
    return target.put(path, name, data)
