import os, secrets, subprocess, sys, time
from datetime import datetime, timedelta
from io import BytesIO
from urllib.parse import urlparse

import httpx
from openpyxl import Workbook
from main import legacy

db, url, pw, sha = legacy().load_app("supabase", "SUPABASE_URL", "hash_pw", "_sha")
assert urlparse(url).hostname in ("localhost", "127.0.0.1")
tag = "TEST-WEBGRID-" + secrets.token_hex(4).upper()
token = secrets.token_urlsafe(24)
headers = {"Authorization": "Bearer " + token}
day = "03/12/2099"
server = None
fixtures = []


def insert(table, row):
    record = db.table(table).insert([row]).execute().data[0]
    fixtures.append((table, record["id"]))
    return record


def rows(table, column, value):
    return db.table(table).select("*,xmin").eq(column, value).execute().data


def versions(records):
    return {str(row["id"]): str(row["xmin"]) for row in records}


def workbook(*records):
    wb = Workbook()
    for record in records:
        wb.active.append(record)
    buf = BytesIO()
    wb.save(buf)
    return {"file": ("test.xlsx", buf.getvalue())}


def expect(response, status):
    assert response.status_code == status, (response.url, response.status_code, response.text)


child = """
import os
import uvicorn
from phase_one_transaction import PhaseOneTransaction
original = PhaseOneTransaction.insert
target = os.environ['APL_PHASE_ONE_TEST_TAG'] + '-FAIL'
def inject(self, table, row):
    marker = row.get('item_code') or row.get('misa_code') or row.get('sku')
    if marker == target and table in ('crm_stock_moves', 'crm_customers', 'crm_misa_stock'):
        self.cursor.execute("SELECT %s::integer", ("TEST-WEBGRID-invalid-integer",))
    return original(self, table, row)
PhaseOneTransaction.insert = inject
uvicorn.run('main:app',host='127.0.0.1',port=8009,access_log=False)
"""
with httpx.Client(base_url="http://127.0.0.1:8009", timeout=12, trust_env=False, headers=headers) as http:
    try:
        http.get("/api/health")
    except httpx.ConnectError:
        pass
    else:
        raise RuntimeError("8009 already listening")
    try:
        insert("crm_users", dict(username=tag, full_name=tag, role="Giám đốc", active="Y", pw_hash=pw(token)))
        insert("crm_sessions", dict(username=tag, token_hash=sha(token),
               expires_at=(datetime.now()+timedelta(minutes=20)).strftime("%Y-%m-%d %H:%M:%S")))
        customer = insert("crm_customers", dict(short_name=tag, misa_code=tag, address_1=""))
        other = insert("crm_customers", dict(short_name=tag+"-KEEP", address_1="Unchanged"))
        for quantity, order in ((2, 711), (3, 712)):
            insert("crm_purchases", dict(item_code=tag,item_name=tag,qty=quantity, row_order=order,
                   buying_price_rmb=2,exchange_rate=3500,buying_price_vnd=7000))
        for suffix in ("OK", "BAD"):
            for marker in (tag, tag+("-FAIL" if suffix == "BAD" else "-OK")):
                insert("crm_stock_counts", dict(count_id=tag+"-"+suffix,item_code=marker,system_qty=1,
                       actual_qty=3,diff=2,status="pending",counted_by=tag,date="2099-12-03"))
        snap = insert("crm_misa_stock", dict(as_of=day,sku=tag,qty=1,value=5,item_name="Old",warehouse=tag,unit="cái"))
        insert("crm_items", dict(sku=tag,item_name="Old"))
        assert len(rows("crm_misa_stock", "as_of", day)) == 1, "Test snapshot date already contains data"

        server = subprocess.Popen([sys.executable,"-B","-c",child], env={**os.environ,"APL_PHASE_ONE_TEST_TAG":tag},
                                  creationflags=subprocess.CREATE_NO_WINDOW)
        for k in range(45):
            assert server.poll() is None
            try:
                if http.get("/api/health").status_code == 200:
                    break
            except httpx.ConnectError:
                pass
            time.sleep(1)
        else:
            raise RuntimeError("8009 startup timeout")

        cid = customer["id"]
        path = f"/api/master/customers/{cid}/code"
        body = dict(xmin=str(rows("crm_customers","id",cid)[0]["xmin"]),code=tag)
        expect(http.post(path,json=body),200)
        expect(http.post(path,json=body),409)
        assert len(rows("crm_code_registry","code",tag)) == 1
        print("Partner code 200/409",flush=True)

        group = rows("crm_purchases","item_code",tag)
        from main import legacy as load_legacy
        compact, = load_legacy().load_app("kho_compact")
        rep = compact(sorted(group, key=lambda r:r["row_order"]))[0][0]
        path = f"/api/inventory/groups/{rep['id']}"
        body = dict(xmin=str(rep["xmin"]),versions=versions(group),changes={"note":"applied to both"})
        expect(http.patch(path,json=body),200)
        expect(http.patch(path,json=body),409)
        assert all(row["note"]=="applied to both" for row in rows("crm_purchases","item_code",tag))
        print("Stock group 200/409",flush=True)

        for suffix,status in (("OK",200),("BAD",422)):
            key=tag+"-"+suffix
            before=rows("crm_stock_counts","count_id",key)
            response=http.post(f"/api/master/stock-counts/{key}/approve",json={"versions":versions(before)})
            expect(response,status)
            after=rows("crm_stock_counts","count_id",key)
            moves=rows("crm_stock_moves","ref",key)
            if status==200:
                assert len(moves)==2 and all(x["status"]=="approved" for x in after)
            else:
                assert versions(after)==versions(before) and not moves and all(x["status"]=="pending" for x in after)
            print(f"Stock approval {suffix}: HTTP {status}, DB verified",flush=True)

        path="/api/master/misa/partners/customers/sync"
        for marker,status in ((tag+"-FAIL",422),(tag+"-NEW",200)):
            before=rows("crm_customers","id",cid)
            response=http.post(path,data={"versions":__import__("json").dumps({"versions":versions(before)})},
                files=workbook(["Mã khách hàng","Tên khách hàng","Địa chỉ"],
                               [tag,tag,"MISA new address"],[marker,marker,"New"]))
            expect(response,status)
            after=rows("crm_customers","id",cid)
            if status==422:
                assert after==before and not rows("crm_customers","misa_code",marker)
            else:
                assert after[0]["address_1"]=="MISA new address" and len(rows("crm_customers","misa_code",marker))==1
            assert rows("crm_customers","id",other["id"])[0]["address_1"]=="Unchanged"
            print(f"MISA partners: HTTP {status}, DB verified",flush=True)

        path="/api/master/misa/stock/replace"
        for marker,status in ((tag+"-FAIL",422),(tag+"-NEW",200)):
            old_stock=rows("crm_misa_stock","as_of",day)
            old_item=rows("crm_items","sku",tag)
            data={key:__import__("json").dumps({"versions":versions(value)}) for key,value in (
                ("stock_versions",old_stock),("item_versions",old_item))}
            response=http.post(path,data=data,files=workbook(
                ["Đến ngày "+day],["Tên kho","Mã hàng","Tên hàng","ĐVT","Cuối kỳ",None],
                [None,None,None,None,"Số lượng","Giá trị"],
                [tag,tag,"New","cái",2,10],[tag,marker,"Second","cái",3,15]))
            expect(response,status)
            if status==422:
                assert rows("crm_misa_stock","as_of",day)==old_stock and rows("crm_items","sku",tag)==old_item
                assert not rows("crm_items","sku",marker)
            else:
                assert len(rows("crm_misa_stock","as_of",day))==2
                assert rows("crm_items","sku",tag)[0]["item_name"]=="New"
            print(f"MISA stock: HTTP {status}, DB verified",flush=True)
    finally:
        if server:
            server.terminate()
            server.wait(timeout=10)
        for table,column,targets in [
            ("crm_stock_moves","ref",[tag+"-OK",tag+"-BAD"]),
            ("crm_misa_stock","warehouse",[tag]),
            ("crm_items","sku",[tag,tag+"-NEW",tag+"-FAIL"]),
            ("crm_customers","misa_code",[tag+"-NEW",tag+"-FAIL"]),
            ("crm_code_registry","code",[tag]),
            ("crm_audit","username",[tag]),
        ]:
            for value in targets:
                if rows(table,column,value):
                    db.table(table).delete().eq(column,value).execute()
                    assert not rows(table,column,value)
        for table,rid in reversed(fixtures):
            if rows(table,"id",rid):
                db.table(table).delete().eq("id",rid).execute()
                assert not rows(table,"id",rid)
        print("Cleanup verified, server stopped",flush=True)

