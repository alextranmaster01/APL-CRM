import hashlib

import pytest

from erp_repair_folders import repair_qa_drive_preflight


TEST_PROJECT = "QA-STG-DRIVE-REPAIR-SYNTHETIC"
STAGING_URL = "https://qxmmqwrnbfibhvdimusl.supabase.co"


@pytest.mark.parametrize("db, folder", [
    (STAGING_URL, ""),
    (STAGING_URL, "production-or-unverified-folder"),
    ("http://qxmmqwrnbfibhvdimusl.supabase.co", "expected"),
    ("https://qxmmqwrnbfibhvdimusl.supabase.co.example.com", "expected"),
    ("https://production.supabase.co", "expected"),
])
def test_qa_refuses_to_write_without_both_exact_targets(db, folder):
    assert repair_qa_drive_preflight(TEST_PROJECT, db, folder) == "blocked"


def test_qa_accepts_verified_digest_and_staging_host(monkeypatch):
    class Digest:
        def hexdigest(self):
            return "93f17460fe3b72903c4e2ff98aa1b0af8db47c6a0bcc7f17ccec1fb7b44edc6d"

    monkeypatch.setattr(hashlib, "sha256", lambda data: Digest())
    assert repair_qa_drive_preflight(TEST_PROJECT, STAGING_URL, "verified-id") == "ok"
    assert repair_qa_drive_preflight(TEST_PROJECT, "https://production.supabase.co", "verified-id") == "blocked"
    assert repair_qa_drive_preflight("RP-ORDINARY", "", "") == ""
