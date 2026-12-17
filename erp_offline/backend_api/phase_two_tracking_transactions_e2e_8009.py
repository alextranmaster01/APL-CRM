import os, secrets, subprocess, sys, time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse
import httpx
from main import legacy

db,url,pw,sha,app_key=legacy().load_app("supabase","SUPABASE_URL","hash_pw","_sha","SUPABASE_KEY")
assert urlparse(url).hostname in ("localhost","127.0.0.1")
port = int(os.environ.get("APL_E2E_PORT", "8009"))
tag="TEST-WEBGRID-"+secrets.token_hex(5).upper()
token=secrets.token_urlsafe(24)
fixtures=[]
child=r"""
import os, uvicorn
from phase_one_transaction import PhaseOneTransaction
original=PhaseOneTransaction.audit
def audit(self, action, table, detail):
    original(self,action,table,detail)
    if os.path.exists(os.environ["APL_E2E_FAULT"]):
        self.cursor.execute("SELECT %s::int",("TEST-WEBGRID-fault",))
PhaseOneTransaction.audit=audit
uvicorn.run("main:app",host="127.0.0.1",port=int(os.environ.get("APL_E2E_PORT", "8009")),access_log=False)
"""
from tempfile import TemporaryDirectory
from pathlib import Path

def insert(table, values):
    row=db.table(table).insert([values]).execute().data[0]
    fixtures.append((table,row["id"]))
    return row

def read(table, id):
    return db.table(table).select("*,xmin").eq("id",id).execute().data[0]

def expect(response,code):
    assert response.status_code==code,(response.status_code,response.text)
    return response.json()

with TemporaryDirectory() as tmp, httpx.Client(base_url=f"http://127.0.0.1:{port}",timeout=15,trust_env=False,
    headers={"Authorization":"Bearer "+token}) as h:
    try:
        h.get("/api/health")
    except httpx.ConnectError:
        pass
    else:
        raise RuntimeError(f"{port} already in use")
    p=None
    fault=Path(tmp)/"fault"
    try:
        insert("crm_users",dict(username=tag,full_name=tag,role="Giám đốc",active="Y",pw_hash=pw(token)))
        insert("crm_sessions",dict(username=tag,token_hash=sha(token),expires_at=(datetime.now(timezone.utc)+timedelta(minutes=15)).isoformat()))
        tr=insert("crm_tracking",dict(po_no=tag,partner=tag,order_type="NCC",status="Shipping"))
        msg=insert("crm_bill_inbox",dict(msg_id=tag,subject="DHL AWB: 1234567890",body="Fixture",awb="1234567890",sender=tag,carrier="DHL",status="new"))
        order=insert("db_supplier_orders",dict(po_number=tag,supplier=tag,item_code=tag,item_name=tag,qty=4))
        p=subprocess.Popen([sys.executable,"-B","-c",child],env={**os.environ,"APL_E2E_FAULT":str(fault)},creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(45):
            assert p.poll() is None
            try:
                if h.get("/api/health").status_code==200: break
            except httpx.ConnectError: pass
            time.sleep(1)
        else: raise RuntimeError(f"{port} failed")
        path="/api/phase-two/tracking/awb/inbox/sync"
        mid=msg["id"]; tid=tr["id"]; oid=order["id"]
        snapshot=[read("crm_bill_inbox",mid),read("crm_tracking",tid)]
        body={"messages":{str(mid):str(snapshot[0]["xmin"])}}
        fault.touch()
        expect(h.post(path,json=body),422)
        assert snapshot==[read("crm_bill_inbox",mid),read("crm_tracking",tid)]
        assert not db.table("crm_audit").select("id").eq("username",tag).execute().data
        fault.unlink()
        assert expect(h.post(path,json=body),200)["matched"]==1
        expect(h.post(path,json=body),409)
        assert read("crm_tracking",tid)["awb"]=="1234567890"
        print("DHL inbox: 200, stale 409, injected SQL 422 with rollback verified",flush=True)
        path=f"/api/phase-two/tracking/rows/{tid}/receipt"
        snap=expect(h.get(path),200)
        body=dict(xmin=str(snap["tracking"]["xmin"]),order_versions={str(oid):str(snap["orders"][0]["xmin"])},
                  received_on="2026-12-01",quantities={str(oid):2},reason="TEST-WEBGRID partial")
        bad={**body,"reason":""}
        snapshot=[read("crm_tracking",tid),read("db_supplier_orders",oid)]
        expect(h.post(path,json=bad),422)
        assert snapshot==[read("crm_tracking",tid),read("db_supplier_orders",oid)]
        assert not db.table("crm_progress_events").select("id").eq("po_no",tag).execute().data
        expect(h.post(path,json=body),200)
        expect(h.post(path,json=body),409)
        assert float(read("db_supplier_orders",oid)["qty_received"])==2
        print("Partial receipt: 200, stale 409, late missing-reason 422 and rollback verified",flush=True)
        final=expect(h.get(path),200)
        complete={**body,"xmin":str(final["tracking"]["xmin"]),
                  "order_versions":{str(oid):str(final["orders"][0]["xmin"])},
                  "quantities":{str(oid):4},"reason":""}
        fault.touch()
        original_audit = [read("crm_tracking",tid), read("db_supplier_orders",oid)]
        # A quantity outside the PO cannot advance a previously partial order.
        expect(h.post(path,json={**complete,"quantities":{str(oid):5}}),422)
        assert original_audit == [read("crm_tracking",tid), read("db_supplier_orders",oid)]
        fault.unlink()
        assert expect(h.post(path,json=complete),200)["status"] == "Arrived"
        assert float(read("db_supplier_orders",oid)["qty_received"]) == 4
        delivery_path = f"/api/phase-two/tracking/rows/{tid}/status"
        before_delivery = [read("crm_tracking", tid), read("db_supplier_orders", oid)]
        audit_before = db.table("crm_audit").select("id").eq("username", tag).execute().data
        delivery = {"xmin": str(before_delivery[0]["xmin"]), "status": "Delivered"}
        fault.touch()
        failure = expect(h.patch(delivery_path, json=delivery), 422)
        assert "hoàn tác" in failure["detail"]
        assert [read("crm_tracking", tid), read("db_supplier_orders", oid)] == before_delivery
        assert db.table("crm_audit").select("id").eq("username", tag).execute().data == audit_before
        fault.unlink()
        assert expect(h.patch(delivery_path, json=delivery), 200)["row"]["status"] == "Delivered"
        delivered = read("crm_tracking", tid)
        assert delivered["status"] == "Delivered"
        assert delivered["received_on"] == before_delivery[0]["received_on"]
        assert delivered["delivered_on"] == before_delivery[0]["delivered_on"]
        assert read("db_supplier_orders", oid) == before_delivery[1]
        expect(h.patch(delivery_path, json=delivery), 409)
        print("NCC outside Delivered: 200 persisted, stale 409, late 422 restored Tracking, order and audit", flush=True)
        expect(h.post(path,json=complete),409)
        mail_id=f"<{tag}@example.test>"
        mail_po=tag+"-MAIL"
        insert("crm_tracking",dict(po_no=mail_po,partner=mail_po,order_type="NCC",status="Shipping"))
        mail=f"Message-ID: {mail_id}\r\nSubject: DHL AWB: 1234567892 Nguoi gui: {mail_po}\r\n\r\nFixture\r\n".encode()
        imported="/api/phase-two/tracking/awb/inbox/import"
        files={"files":(tag+".eml",mail)}
        first=expect(h.post(imported,files=files),200)
        assert first["inserted"]==1 and first["matched"]==1,first
        second=expect(h.post(imported,files=files),200)
        assert second["inserted"]==0 and second["duplicate"]==1,second
        print("Receipt complete: Arrived 200, stale 409, over-receipt 422. EML input: matched 200, duplicate 200 ignored.",flush=True)
        gmail_id = tag + "-GMAIL"
        payload = {
            "msg_id": gmail_id, "received_at": datetime.now(timezone.utc).isoformat(),
            "subject": "DHL AWB: 1234567893 Nguoi gui: " + gmail_id, "sender": gmail_id,
            "body": "PO NCC: " + gmail_id, "files": "[]", "awb": "1234567893",
            "carrier": "DHL", "status": "new",
        }
        with httpx.Client(timeout=15, trust_env=False) as postgrest:
            for _ in range(2):
                response = postgrest.post(
                    url.rstrip("/") + "/rest/v1/crm_bill_inbox",
                    params={"on_conflict": "msg_id"}, json=payload,
                    headers={"apikey": app_key, "Authorization": "Bearer " + app_key,
                             "Prefer": "resolution=ignore-duplicates"},
                )
                assert response.status_code in (200, 201, 204), response.status_code
        accepted = db.table("crm_bill_inbox").select("*,xmin").eq("msg_id", gmail_id).execute().data
        assert len(accepted) == 1
        inbox = accepted[0]
        sync = "/api/phase-two/tracking/awb/inbox/sync"
        outcome = expect(h.post(sync, json={"messages": {str(inbox["id"]): str(inbox["xmin"])}}), 200)
        assert outcome["pending"] == 1 and outcome["matched"] == 0, outcome
        pending = read("crm_bill_inbox", inbox["id"])
        assert pending["status"] == "pending"
        listed = expect(h.get("/api/phase-two/tracking/awb/inbox"), 200)["rows"]
        assert any(row["id"] == inbox["id"] and row["status"] == "pending" for row in listed)
        target = insert("crm_tracking", dict(po_no=tag+"-MANUAL", partner=tag, order_type="NCC", status="Shipping"))
        target = read("crm_tracking", target["id"])
        match = {"messages": {str(inbox["id"]): str(pending["xmin"])},
                 "manual": {"tracking_id": target["id"], "xmin": str(target["xmin"]), "awb": payload["awb"]}}
        stale = {**match, "manual": {**match["manual"], "xmin": "1"}}
        expect(h.post(sync, json=stale), 409)
        assert pending == read("crm_bill_inbox", inbox["id"])
        assert expect(h.post(sync, json=match), 200)["matched"] == 1
        expect(h.post(sync, json=match), 409)
        assert read("crm_tracking", target["id"])["awb"] == payload["awb"]
        print("quetDHL REST payload: duplicate ignored; pending 200; manual 200; stale tracking and replay 409.", flush=True)
        for kind, targets in (("NCC", ("Chờ đặt hàng", "Ordered", "ImportClearance", "AtOffice")),
                              ("KH", ("Waiting", "ImportClearance", "AtOffice"))):
            for index, state in enumerate(targets):
                po = f"{tag}-{kind}-{index}"
                row = insert("crm_tracking", dict(po_no=po, partner=tag, order_type=kind, status="Shipping" if kind == "NCC" else "AtOffice"))
                row_id = row["id"]
                path = f"/api/phase-two/tracking/rows/{row_id}/status"
                before = read("crm_tracking", row_id)
                body = {"xmin": str(before["xmin"]), "status": state}
                terminal = insert("crm_tracking", dict(po_no=po + "-FINAL", partner=tag, order_type=kind, status="Delivered"))
                terminal_id = terminal["id"]
                other_before = read("crm_tracking", terminal_id)
                expect(h.patch(f"/api/phase-two/tracking/rows/{terminal_id}/status",
                               json={"xmin": str(other_before["xmin"]), "status": state}), 422)
                assert read("crm_tracking", row_id) == before
                assert read("crm_tracking", terminal_id) == other_before
                assert expect(h.patch(path, json=body), 200)["row"]["status"] == state
                expect(h.patch(path, json=body), 409)
                assert read("crm_tracking", row_id)["status"] == state
                print(f"{kind} {state}: validation 422 and unchanged rows, 200, stale 409", flush=True)
    finally:
        if p:
            p.terminate();p.wait(timeout=10)
        for table,key in (("crm_progress_events","po_no"),("crm_audit","username")):
            db.table(table).delete().eq(key,tag).execute()
            assert not db.table(table).select("id").eq(key,tag).execute().data
        for table,id in reversed(fixtures):
            db.table(table).delete().eq("id",id).execute()
            assert not db.table(table).select("id").eq("id",id).execute().data
        for message_id in (f"eml:<{tag}@example.test>", tag + "-GMAIL"):
            db.table("crm_bill_inbox").delete().eq("msg_id", message_id).execute()
            assert not db.table("crm_bill_inbox").select("id").eq("msg_id", message_id).execute().data
        print(f"Cleaned fixtures; {port} stopped",flush=True)

