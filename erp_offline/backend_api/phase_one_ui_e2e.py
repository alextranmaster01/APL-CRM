import os
import secrets
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse

import httpx
from openpyxl import Workbook
from main import legacy

root = Path(__file__).resolve().parents[1]
db, url, password, sha = legacy().load_app("supabase", "SUPABASE_URL", "hash_pw", "_sha")
assert urlparse(url).hostname in ("127.0.0.1", "localhost")
tag = "TEST-WEBGRID-" + secrets.token_hex(4).upper()
token = secrets.token_urlsafe(24)
processes = []

def seed(table, row):
    return db.table(table).insert([row]).execute().data[0]

def workbook(path, rows):
    book = Workbook()
    for row in rows:
        book.active.append(row)
    book.save(path)

def launch(args, cwd, env):
    proc = subprocess.Popen([sys.executable, "-B", *args], cwd=cwd, env=env,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    processes.append(proc)
    return proc

ports = {8009: "/api/health", 8519: "/_stcore/health"}
with httpx.Client(timeout=4, trust_env=False) as http:
    for port, path in ports.items():
        try:
            http.get(f"http://127.0.0.1:{port}{path}")
        except httpx.ConnectError:
            pass
        else:
            raise RuntimeError(f"Port {port} already in use")
    try:
        seed("crm_users", dict(username=tag, full_name=tag, role="Giám đốc", active="Y", pw_hash=password(token)))
        seed("crm_sessions", dict(username=tag, token_hash=sha(token),
             expires_at=(datetime.now()+timedelta(minutes=25)).strftime("%Y-%m-%d %H:%M:%S")))
        stock = seed("crm_purchases", dict(item_code=tag, item_name=tag, qty=1))
        sku = seed("crm_items", dict(sku=tag, item_name=tag))
        env = {**os.environ, "APL_WEB_GRID_URL": "http://127.0.0.1:8009/grid/",
               "APL_TEST_TOKEN": token, "APL_TEST_TAG": tag, "APL_TEST_SKU_ID": str(sku["id"])}
        backend = launch(["-m", "uvicorn", "main:app", "--port", "8009", "--no-access-log"], root / "backend_api", env)
        frontend = launch(["-m", "streamlit", "run", "streamlit_app.py", "--server.port", "8519",
                           "--server.address", "127.0.0.1", "--server.headless", "true",
                           "--browser.gatherUsageStats", "false"], root / "frontend", env)
        for port, proc in ((8009, backend), (8519, frontend)):
            for _ in range(45):
                assert proc.poll() is None, f"{port} exited"
                try:
                    if http.get(f"http://127.0.0.1:{port}{ports[port]}").status_code == 200:
                        break
                except httpx.ConnectError:
                    pass
                time.sleep(1)
            else:
                raise RuntimeError(f"{port} did not start")
        with tempfile.TemporaryDirectory() as folder:
            stock_path = Path(folder) / "stock.xlsx"
            partner_path = Path(folder) / "partner.xlsx"
            workbook(stock_path, [["Đến ngày 01/12/2099"], ["Tên kho","Mã hàng","Tên hàng","ĐVT","Cuối kỳ",None],
                                  [None,None,None,None,"Số lượng","Giá trị"], ["Test",tag,tag,"cái",1,2]])
            workbook(partner_path, [["Mã khách hàng", "Tên khách hàng"], [tag,tag]])
            env.update(APL_TEST_STOCK_FILE=str(stock_path), APL_TEST_PARTNER_FILE=str(partner_path))
            subprocess.run(["node", "e2e.mjs"], cwd=root / "phase_one_ui", env=env, check=True, timeout=200)
    finally:
        for proc in reversed(processes):
            proc.terminate()
            proc.wait(timeout=15)
        for table, field in (("crm_purchases","item_code"), ("crm_items","sku"), ("crm_sessions","username"),
                             ("crm_users","username"), ("crm_audit","username")):
            db.table(table).delete().eq(field,tag).execute()
            assert not db.table(table).select("id").eq(field,tag).execute().data, table
        print("Verified fixture cleanup and stopped both temporary services.", flush=True)

