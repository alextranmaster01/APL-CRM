"""Đọc nhanh phải giữ nguyên JSON, payload ghi và audit so với mã gốc."""
import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def web_reads():
    result = subprocess.run(
        ["node", "tests-audit/perf/read-equivalence.mjs"], cwd=ROOT,
        capture_output=True, text=True, encoding="utf-8", timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return json.loads(result.stdout)


@pytest.mark.parametrize("case", [
    "outputs", "writes", "pagination", "request_isolation", "edit_cancel",
    "retry", "mock_and_off",
])
def test_web_read_equivalence(web_reads, case):
    assert web_reads[case] is True


@pytest.mark.parametrize("op", ["insert", "update", "delete"])
def test_streamlit_existing_cache_invalidated_after_write(A, monkeypatch, op):
    from conftest import FakeDB

    ns = A._ns
    monkeypatch.setitem(ns, "audit", lambda *a, **k: None)
    monkeypatch.setitem(ns, "_money_before", lambda *a, **k: None)
    name = "perf_read_invalidation"
    db = FakeDB()
    db.tables[name] = [{"id": 1, "amount": 0, "currency": "VND"}]
    cache = ns["_RUN_CACHE"]
    cache[name] = [{"id": 1, "amount": -1}]
    version = ns["_shared"]()["ver"][name]
    query = A._QueryProxy(db.table(name), table=name)
    if op == "insert":
        query = query.insert({"amount": -10, "currency": "USD"})
    elif op == "update":
        query = query.update({"amount": 0, "currency": "RMB"}).eq("id", 1)
    else:
        query = query.delete().eq("id", 1)
    query.execute()
    assert name not in cache
    assert ns["_shared"]()["ver"][name] == version + 1
