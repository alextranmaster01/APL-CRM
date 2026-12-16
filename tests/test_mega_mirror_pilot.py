from hashlib import sha256
from pathlib import Path
from shutil import which

import pytest

from erp_mega_mirror_pilot import Mirror, MirrorError, _QA_ROOT

pytestmark = pytest.mark.skipif(not which("rclone"), reason="requires real rclone executable")
PARTS = ("QUOTATION_HISTORY", "QA ONLY", "2026", "AUG", "QA-R1")
NAME = "QA-VAT.xlsx"


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    root = tmp_path / "remote"
    root.mkdir()
    monkeypatch.setenv("RCLONE_CONFIG_APLQA_TYPE", "alias")
    monkeypatch.setenv("RCLONE_CONFIG_APLQA_REMOTE", str(root))
    return root, Mirror("APLQA", _QA_ROOT)


def test_write_read_and_retry_one_file(sandbox):
    root, target = sandbox
    first = target.put(PARTS, NAME, b"synthetic quote")
    again = target.put(PARTS, NAME, b"synthetic quote")
    assert first.state == "stored" and again.state == "already_stored"
    assert first.sha256 == again.sha256 == sha256(b"synthetic quote").hexdigest()
    assert list(root.rglob("*.xlsx")) == [root.joinpath(_QA_ROOT, *PARTS, NAME)]
    assert list(root.rglob("*.xlsx"))[0].read_bytes() == b"synthetic quote"


def test_never_overwrite_different_payload(sandbox):
    root, target = sandbox
    target.put(PARTS, NAME, b"old")
    with pytest.raises(MirrorError, match="khác nội dung"):
        target.put(PARTS, NAME, b"new")
    assert list(root.rglob("*.xlsx"))[0].read_bytes() == b"old"


@pytest.mark.parametrize("path", [("..",), ("../outside",), ("/outside",), ("\\outside",), ("folder\nnew",)])
def test_reject_path_escape(sandbox, path):
    root, target = sandbox
    with pytest.raises(ValueError):
        target.put(path, NAME, b"file")
    assert not list(root.rglob("*"))


def test_missing_remote_never_reports_success(monkeypatch):
    monkeypatch.delenv("RCLONE_CONFIG_NOACCOUNT_TYPE", raising=False)
    with pytest.raises(MirrorError):
        Mirror("NOACCOUNT", _QA_ROOT).put(PARTS, NAME, b"file")


def test_pilot_never_mirrors_other_customers_or_unconfirmed_drive(monkeypatch):
    import erp_mega_mirror_pilot as pilot
    calls = []
    monkeypatch.setenv("APL_MEGA_MIRROR_PILOT", "1")
    monkeypatch.setattr(pilot, "Mirror", lambda *args: calls.append(args))
    cases = [("REAL CUSTOMER", "drive-folder"), ("QA-LM-QC-1211", "")]
    for customer, drive_folder in cases:
        assert pilot.mirror_qa_quote(customer, drive_folder, PARTS, NAME, b"sample") is None
    assert not calls


def test_pilot_disabled_keeps_drive_only(monkeypatch):
    import erp_mega_mirror_pilot as pilot
    monkeypatch.delenv("APL_MEGA_MIRROR_PILOT", raising=False)
    monkeypatch.setattr(pilot, "Mirror", lambda *_: pytest.fail("pilot must not contact remote"))
    assert pilot.mirror_qa_quote("QA-LM-QC-1211", "drive-folder", PARTS, NAME, b"sample") is None
