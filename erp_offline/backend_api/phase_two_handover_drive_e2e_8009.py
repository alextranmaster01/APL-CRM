import os, secrets, subprocess, sys, time
from uuid import uuid4
from urllib.parse import urlparse
import psycopg2
import httpx
from googleapiclient.errors import HttpError
from main import legacy
from phase_one_transaction import local_dsn
from phase_two_e2e_8009 import test_expiry, bill_pdf

if os.environ.get('APL_APPROVE_HANDOVER_FIXTURE_CLEANUP') != 'yes':
    raise SystemExit('This real Drive test requires explicit approval for the two permanent fixture deletions.')

db,url,pw,sha,now,drive=legacy().load_app("supabase","SUPABASE_URL","hash_pw","_sha","vn_now","get_drive_service")
assert urlparse(url).hostname in ("127.0.0.1","localhost")
port=int(os.environ.get("APL_E2E_PORT","8009"))
tag="TEST-WEBGRID-"+secrets.token_hex(7).upper()
token=secrets.token_urlsafe()
day=now().date().isoformat()
fixtures=[]
def insert(table,row):
    result=db.table(table).insert(row).execute().data[0]
    fixtures.append((table,result["id"]))
def docs():
    return db.table("crm_documents").select("id,file_id,doc_type,doc_no,po_no,customer,uploaded_by").eq("customer",tag).execute().data
with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=110, trust_env=False, headers={"Authorization":"Bearer "+token}) as h:
    try: h.get("/api/health")
    except httpx.ConnectError: pass
    else: raise RuntimeError("Test port is already in use")
    process=None
    try:
        insert("crm_users",dict(username=tag,full_name=tag,role="Giám đốc",active="Y",pw_hash=pw(token)))
        insert("crm_sessions",dict(username=tag,token_hash=sha(token),expires_at=test_expiry()))
        insert("db_customer_orders",dict(po_number=tag,customer=tag,quote_ref="APL-"+tag,order_date=day,item_code=tag,item_name=tag,qty=2,unit_price=10,total_price=20))
        process=subprocess.Popen([sys.executable,"-B","-m","uvicorn","main:app","--port",str(port),"--no-access-log"],creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(60):
            assert process.poll() is None
            try:
                if h.get("/api/health").status_code==200: break
            except httpx.ConnectError: pass
            time.sleep(.5)
        else: raise RuntimeError("Test port startup timeout")
        prefix="/api/phase-two/tracking/handover"
        assert h.post(prefix+"/print",headers={"Authorization":""},json={"po":tag,"day":day}).status_code==401
        printed=h.post(prefix+"/print",json={"po":tag,"day":day})
        assert printed.status_code==200,(printed.status_code,printed.text[:600])
        assert printed.content.startswith(b"%PDF") and "BBGH-APL-" in printed.headers["content-disposition"]
        files=docs()
        assert len(files)==1 and files[0]["doc_type"]=="Biên bản giao hàng (bản in)"
        service=drive()
        from io import BytesIO
        download,=legacy().load_app("download_from_drive")
        assert download(files[0]["file_id"]).getvalue()==printed.content
        signed=bill_pdf(str(secrets.randbelow(10**10)).zfill(10))
        fields={"po":tag,"day":day,"operation_id":str(uuid4())}
        result=h.post(prefix+"/signed",data=fields,files={"file":(tag+".pdf",signed,"application/pdf")})
        assert result.status_code==200,(result.status_code,result.text[:600])
        signed_id=result.json()["id"]
        listed=h.get(prefix+"/signed",params={"po":tag})
        assert listed.status_code==200 and {x["id"] for x in listed.json()["documents"]}=={signed_id}
        fetched=h.get(prefix+f"/signed/{signed_id}",params={"po":tag})
        assert fetched.status_code==200 and fetched.content==signed
        assert len(docs())==2
        print("Drive HTTP E2E: issued print 200, verified print bytes and DB row; signed upload/list/download 200 with exact bytes.",flush=True)
    finally:
        if process:
            process.terminate()
            process.wait(timeout=15)
        linked=docs()
        if linked:
            assert 1<=len(linked)<=2 and len({r["doc_type"] for r in linked})==len(linked)
            assert all(r["po_no"]==tag and r["customer"]==tag and r["uploaded_by"]==tag and r["file_id"] and r["doc_type"] in ("Biên bản giao hàng","Biên bản giao hàng (bản in)") for r in linked)
            service=drive()
            for row in linked:
                file_id=row["file_id"]
                service.files().delete(fileId=file_id).execute()
                try: service.files().get(fileId=file_id,fields="id").execute()
                except HttpError as exc: assert exc.resp.status==404
                else: raise RuntimeError("Drive fixture remains")
            with psycopg2.connect(local_dsn(),connect_timeout=5) as connection, connection.cursor() as cur:
                cur.execute("SET LOCAL lock_timeout='5s'")
                cur.execute("LOCK TABLE public.crm_documents IN ACCESS EXCLUSIVE MODE")
                cur.execute("SELECT id,file_id FROM public.crm_documents WHERE id=ANY(%s) AND customer=%s AND po_no=%s AND uploaded_by=%s FOR UPDATE",([r["id"] for r in linked],tag,tag,tag))
                assert set(cur.fetchall())=={(r["id"],r["file_id"]) for r in linked}
                cur.execute("ALTER TABLE public.crm_documents DISABLE TRIGGER crm_documents_no_delete")
                cur.execute("DELETE FROM public.crm_documents WHERE id=ANY(%s) AND customer=%s AND po_no=%s AND uploaded_by=%s",([r["id"] for r in linked],tag,tag,tag))
                assert cur.rowcount==len(linked)
                cur.execute("ALTER TABLE public.crm_documents ENABLE TRIGGER crm_documents_no_delete")
                cur.execute("SELECT tgenabled FROM pg_trigger WHERE tgrelid='public.crm_documents'::regclass AND tgname='crm_documents_no_delete'")
                assert cur.fetchone()==("O",)
        assert not docs()
        for table,id in reversed(fixtures):
            db.table(table).delete().eq("id",id).execute()
            assert not db.table(table).select("id").eq("id",id).execute().data
        db.table("crm_audit").delete().eq("username",tag).execute()
        assert not db.table("crm_audit").select("id").eq("username",tag).execute().data
        print("Drive files deleted, document trigger verified enabled, test DB rows and test port cleaned.",flush=True)
