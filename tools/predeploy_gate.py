"""Fail-closed, read-only QA checks. Run on qa/* BEFORE promoting to staging."""
from __future__ import annotations

import ast
import importlib
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))


def check_syntax():
    files = sorted(p for p in ROOT.rglob("*.py")
                   if ".git" not in p.parts and ".venv" not in p.parts)
    if not files:
        raise AssertionError("No Python files found")
    for path in files:
        source = path.read_bytes()
        compile(source, str(path), "exec", dont_inherit=True)
    print(f"PASS syntax: {len(files)} Python files", flush=True)


def check_imports():
    required = ("streamlit_app.py", "erp_v4_home.py", "erp_workflow.py",
                "erp_alert_ui.py", "streamlit_glass_theme.py")
    for name in required:
        if not (ROOT / name).is_file():
            raise AssertionError(f"Required module missing: {name}")
    # Resolve local imports statically so no database/session side effects happen.
    local = {p.stem for p in ROOT.glob("*.py")}
    for filename in required:
        tree = ast.parse((ROOT / filename).read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                top = node.module.split(".")[0]
                if top.startswith(("erp_", "crm_", "streamlit_glass")) and top not in local:
                    raise AssertionError(f"{filename}: local module not found: {top}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top.startswith(("erp_", "crm_", "streamlit_glass")) and top not in local:
                        raise AssertionError(f"{filename}: local module not found: {top}")
    for module in ("erp_workflow", "erp_alert_ui", "erp_v4_home"):
        importlib.import_module(module)
    print("PASS imports: required modules + static app references", flush=True)


def check_logic_links():
    from erp_alert_ui import identity, bucket_for, filter_actions, explain
    from erp_v4_home import profit_kpi, unique_customer_pos
    action = {"_group": "follow_today", "PO": "PO-QA-001",
              "Đối tác": "QA-CUSTOMER", "Trang xử lý": "Tracking",
              "Hành động tiếp": "Kiểm tra giao hàng"}
    assert bucket_for("follow_today") == "Sắp đến hạn"
    assert filter_actions([action], keyword="PO-QA-001") == [action]
    assert "PO-QA-001" in identity(action)
    assert explain(action)["owner"] == "Tracking"
    assert unique_customer_pos([{"customer": "QA", "po_number": "001"},
                                {"customer": "QA", "po_number": "001"}]) == 1
    assert profit_kpi([], 2026, 11) == (None, None, 0)
    print("PASS integration: alert -> PO identity -> target + dashboard KPI", flush=True)


def check_server_health():
    proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "streamlit_app.py",
         "--server.headless=true", "--server.port=8765",
         "--browser.gatherUsageStats=false"],
        stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    try:
        for _ in range(35):
            if proc.poll() is not None:
                raise AssertionError(f"Streamlit server exited: {proc.returncode}")
            try:
                with urllib.request.urlopen("http://127.0.0.1:8765/_stcore/health",
                                            timeout=1) as res:
                    if res.status == 200:
                        print("PASS smoke: Streamlit server health", flush=True)
                        return
            except Exception:
                time.sleep(1)
        raise AssertionError("Streamlit server health timed out")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def check_app_execution():
    # Health alone is not enough: this executes the Streamlit script itself.
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=20)
    at.run(timeout=20)
    errors = list(at.exception)
    if errors:
        raise AssertionError("AppTest runtime exception(s): " +
                             "; ".join(str(e.message) for e in errors))
    print("PASS smoke: application script executed without exceptions", flush=True)


if __name__ == "__main__":
    check_syntax()
    check_imports()
    check_logic_links()
    check_server_health()
    check_app_execution()
    print("ALL PREDEPLOY GATES PASSED; staging promotion may be considered", flush=True)
