import os
import secrets
import subprocess
import sys
import time
from phase_two_e2e_8009 import test_expiry
from pathlib import Path
from urllib.parse import urlparse

import httpx
from main import legacy

root = Path(__file__).resolve().parents[1]
db, url, password, sha = legacy().load_app("supabase", "SUPABASE_URL", "hash_pw", "_sha")
assert urlparse(url).hostname in ("127.0.0.1", "localhost")
tag = "TEST-WEBGRID-" + secrets.token_hex(4).upper()
token = secrets.token_urlsafe(24)
declaration = "9900" + str(secrets.randbelow(10**10)).zfill(10)
processes = []

def seed(table, row):
    return db.table(table).insert([row]).execute().data[0]

def launch(args, cwd, env):
    proc = subprocess.Popen([sys.executable, "-B", *args], cwd=cwd, env=env,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    processes.append(proc)
    return proc

api_port = int(os.environ.get("APL_E2E_PORT", "8019"))
ui_port = int(os.environ.get("APL_E2E_UI_PORT", "8529"))
ports = {api_port: "/api/health", ui_port: "/_stcore/health"}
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
             expires_at=test_expiry()))
        seed("crm_tracking", dict(po_no=tag, partner=tag, order_type="NCC", status="Shipping"))
        seed("crm_tracking", dict(po_no=tag + "-KH", partner=tag, order_type="KH", status="Waiting"))
        seed("db_supplier_orders", dict(po_number=tag, item_code=tag, supplier=tag, qty=2, qty_received=0))
        seed("crm_repair_projects", dict(project_key=tag, project_name=tag, customer=tag, created_by=tag))
        seed("crm_customs_decl", dict(decl_no=declaration, kind="IMP", created_by=tag))
        seed("crm_bill_inbox", dict(msg_id=tag, sender=tag, carrier="DHL",
                                   awb="1234567894", status="pending"))
        env = {**os.environ, "APL_WEB_GRID_URL": f"http://127.0.0.1:{api_port}/grid/",
               "APL_TEST_TOKEN": token, "APL_TEST_TAG": tag, "APL_TEST_DECLARATION": declaration}
        backend = launch(["-m", "uvicorn", "main:app", "--port", str(api_port), "--no-access-log"], root / "backend_api", env)
        frontend = launch(["-m", "streamlit", "run", "streamlit_app.py", "--server.port", str(ui_port),
                           "--server.address", "127.0.0.1", "--server.headless", "true",
                           "--browser.gatherUsageStats", "false"], root / "frontend", env)
        for port, proc in ((api_port, backend), (ui_port, frontend)):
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
        subprocess.run(["node", "phase_two_8019.mjs"], cwd=root / "phase_one_ui", env=env, check=True, timeout=200)
    finally:
        for proc in reversed(processes):
            proc.terminate()
            proc.wait(timeout=15)
        for table, field in (("crm_bill_inbox","msg_id"), ("crm_tracking","po_no"), ("crm_sessions","username"),
                             ("crm_users","username"), ("crm_audit","username"), ("db_supplier_orders","po_number"),
                             ("crm_repair_projects","project_key"), ("crm_customs_decl","decl_no")):
            values = [tag, tag + "-KH"] if table == "crm_tracking" else [declaration if table == "crm_customs_decl" else tag]
            db.table(table).delete().in_(field,values).execute()
            assert not db.table(table).select(field).in_(field,values).execute().data, table
        print("Verified fixture cleanup and stopped both temporary services.", flush=True)

