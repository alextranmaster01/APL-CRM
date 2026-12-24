"""HTTP delivery checks with a transaction fence around otherwise append-only journals."""
import os
import secrets
import subprocess
import sys
import time
from uuid import uuid4
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import httpx
from openpyxl import Workbook
from main import legacy
from phase_two_e2e_8009 import expect, test_expiry

CHILD = """
import os
import psycopg2
import uvicorn
import phase_one_transaction as pg
import phase_two
import main
from contextlib import contextmanager, nullcontext

real_session = phase_two.grid_session
@contextmanager
def fixture_session(credentials, page, *dependencies):
    with real_session(credentials, page, *dependencies) as ns:
        if "doc_link_po" not in dependencies or ns["CURRENT_USER"]["username"] != os.environ["APL_TEST_DELIVERY_TAG"]:
            yield ns
            return
        original = {key: ns[key] for key in ("doc_link_po", "cost_recalc_watch") if key in dependencies}
        ns["doc_link_po"] = lambda *_args, **_kwargs: (True, "")
        if "cost_recalc_watch" in original:
            ns["cost_recalc_watch"] = lambda *_args, **_kwargs: nullcontext()
        try:
            yield ns
        finally:
            ns.update(original)
phase_two.grid_session = fixture_session

native_connect = psycopg2.connect
conn = None
cost_audit_failure = False

class TestCursor(psycopg2.extras.RealDictCursor):
    def execute(self, query, values=None):
        global cost_audit_failure
        if isinstance(query, str) and query.startswith('SELECT po_no,entity,folder_id,file_id,orig_name FROM public.crm_documents') and values[1] == os.environ['APL_TEST_DELIVERY_TAG']:
            super().execute(
                "INSERT INTO public.crm_documents(doc_no, customer, po_no, entity, doc_type, file_id, folder_id, orig_name) "
                "VALUES (%s,%s,%s,'APL','Biên bản giao hàng',%s,%s,'TEST-WEBGRID.pdf')",
                (values[0], values[1], values[1], values[1], values[1]),
            )
        if isinstance(query, str) and query.startswith('SELECT xmin::text AS xmin FROM public.crm_delivery_batches') and values == (os.environ['APL_TEST_DELIVERY_FAIL'],):
            return super().execute('SELECT %s::int', ('TEST-WEBGRID-last-step',))
        if isinstance(query, str) and query.startswith('SELECT public.crm_delivery_batch_reverse') and values[1] == os.environ['APL_TEST_REVERSE_FAIL']:
            super().execute(query, values)
            return super().execute('SELECT %s::int', ('TEST-WEBGRID-reverse-last-step',))
        if isinstance(query, str) and query.startswith("SELECT public.crm_atomic_replace('customs'") and len(values) == 6:
            head = values[3].adapted['crm_customs_decl'][0]
            cost_audit_failure = head['freight_vnd'] == 3
            if head['freight_vnd'] == 1:
                super().execute(query, values)
                return super().execute('SELECT %s::int', ('TEST-WEBGRID-ecus-last-step',))
        if isinstance(query, str) and query.startswith("SELECT public.crm_receive_outside_shipment") and values[3] == 'TEST-WEBGRID-ROLLBACK':
            super().execute(query, values)
            return super().execute('SELECT %s::int', ('TEST-WEBGRID-receipt-last-step',))
        if isinstance(query, str) and query.startswith("SELECT public.crm_apply_dhl_inbox") and values[4].adapted["awb"] == '1234567891':
            super().execute(query, values)
            return super().execute('SELECT %s::int', ('TEST-WEBGRID-dhl-last-step',))
        if isinstance(query, str) and query.startswith("SELECT public.crm_tracking_save_declared_price") and values[2] == 94:
            super().execute(query, values)
            return super().execute('SELECT %s::int', ('TEST-WEBGRID-valuation-last-step',))
        return super().execute(query, values)

class RollbackFence:
    def __enter__(self):
        with conn.cursor() as cur:
            cur.execute('SAVEPOINT http_request')
        return self
    def __exit__(self, error, *_):
        with conn.cursor() as cur:
            if error:
                cur.execute('ROLLBACK TO SAVEPOINT http_request')
            cur.execute('RELEASE SAVEPOINT http_request')
    def close(self):
        pass
    def cursor(self, **_):
        return conn.cursor(cursor_factory=TestCursor)

def connect(*args, **kwargs):
    global conn
    if conn is None:
        conn = native_connect(*args, **kwargs)
    return RollbackFence()

pg.psycopg2.connect = connect
native_audit = pg.PhaseOneTransaction.audit
def audit(self, action, table, detail):
    native_audit(self,action,table,detail)
    if action == 'tính lại giá vốn' and cost_audit_failure:
        self.cursor.execute('SELECT %s::int', ('TEST-WEBGRID-cost-audit-last-step',))
    if action == 'xác nhận thông quan' and detail.endswith(os.environ['APL_TEST_CLEARANCE_FAIL']):
        self.cursor.execute('SELECT %s::int', ('TEST-WEBGRID-clearance-last-step',))
pg.PhaseOneTransaction.audit = audit

@main.app.get("/__test__/landed-cost")
def test_landed_cost():
    tag = os.environ["APL_TEST_DELIVERY_TAG"]
    po = tag + "-URGENT"
    supplier_po = tag + "-HQ"
    landed_cost = main.legacy().load_app("item_landed_cost")[0]
    with conn.cursor(cursor_factory=TestCursor) as cur:
        cur.execute("SELECT * FROM db_supplier_orders WHERE po_number=%s", (supplier_po,))
        orders = cur.fetchall()
        cur.execute("SELECT * FROM crm_customs_decl WHERE supplier_pos=%s", (supplier_po,))
        declarations = cur.fetchall()
        cur.execute("SELECT * FROM crm_customs_lines WHERE decl_no=ANY(%s)", ([row["decl_no"] for row in declarations],))
        lines = cur.fetchall()
        cur.execute("SELECT payment_status, source FROM crm_payments WHERE po_no=%s", (po,))
        payments = cur.fetchall()
    return {"items": landed_cost(po, tag, orders, [], declarations, lines), "payments": payments}

@main.app.get("/__test__/delivery-state")
def test_delivery_state():
    tag = os.environ["APL_TEST_DELIVERY_TAG"]
    with conn.cursor(cursor_factory=TestCursor) as cur:
        cur.execute("SELECT status, delivered_on, xmin::text AS xmin FROM crm_tracking WHERE po_no=%s AND order_type='KH'", (tag,))
        return cur.fetchone()

try:
    uvicorn.run('main:app', host='127.0.0.1', port=int(os.environ.get('APL_E2E_PORT', '8009')), access_log=False)
finally:
    if conn:
        conn.rollback()
        conn.close()
"""

def run():
    db, pw, sha, now, url = legacy().load_app("supabase", "hash_pw", "_sha", "vn_now", "SUPABASE_URL")
    assert url.startswith(("http://127.0.0.1:", "http://localhost:"))
    tag = "TEST-WEBGRID-" + secrets.token_hex(6).upper()
    token = secrets.token_urlsafe(24)
    operation, failure, reverse, reverse_failure = (str(uuid4()) for _ in range(4))
    declaration = "9900" + str(secrets.randbelow(10**10)).zfill(10)
    day = now().date().isoformat()
    yesterday = date.fromisoformat(day) - timedelta(days=1)
    cleanup = []
    source_order = None
    if os.environ.get("APL_E2E_REAL_PO") == "1":
        candidates = db.table("db_supplier_orders").select("id,po_number,item_code,qty,total_vnd") \
            .not_.like("po_number", "TEST-WEBGRID-%").gt("qty", 0).gt("total_vnd", 0) \
            .order("id", desc=True).limit(150).execute().data
        source_order = next((row for row in candidates if row["po_number"] and row["item_code"]), None)
        assert source_order, "No suitable real supplier PO line"
    source_code = source_order["item_code"] if source_order else tag
    source_qty = float(source_order["qty"]) if source_order else 1
    source_cost = float(source_order["total_vnd"]) if source_order else 1000

    def insert(table, column, **record):
        cleanup.append((table, column, record[column]))
        return db.table(table).insert(record).execute().data[0]

    with httpx.Client(base_url=f"http://127.0.0.1:{os.environ.get('APL_E2E_PORT', '8009')}", headers={"Authorization": "Bearer "+token},
                      trust_env=False, timeout=40) as http:
        try:
            http.get("/api/health")
        except httpx.ConnectError:
            pass
        else:
            raise RuntimeError("Test port already listening")
        server = None
        try:
            insert("crm_users", "username", username=tag, full_name=tag, role="Giám đốc", active="Y", pw_hash=pw(token))
            insert("crm_sessions", "username", username=tag, token_hash=sha(token), expires_at=test_expiry())
            insert("db_customer_orders", "po_number", po_number=tag, customer=tag, quote_ref="APL-"+tag,
                   item_code=tag, item_name=tag, qty=2, unit_price=100, total_price=200, order_date=day)
            insert("crm_po_follow", "follow_key", follow_key=tag, po_no=tag, source="CRM", customer=tag,
                   item_code=tag, item_name=tag, qty=2, unit_price=100, amount=200, status="open")
            insert("crm_tracking", "po_no", po_no=tag, order_type="KH", status="Waiting", partner=tag)
            insert("crm_stock_moves", "ref", ref=tag, item_code=tag, date=day, qty=2, kind="Kiểm kê", created_by=tag)
            receipt_po = tag + "-RECEIVE"
            receipt_row = insert("crm_tracking", "po_no", po_no=receipt_po, order_type="NCC", status="Shipping", partner=receipt_po)
            insert("db_supplier_orders", "po_number", po_number=receipt_po, supplier=receipt_po,
                   customer=tag, customer_po=tag, item_code=tag, qty=2, qty_received=0, order_date=day)
            insert("crm_shared_history", "history_id", history_id=tag, quote_no=tag, customer=tag,
                   config_data={"full_data":[{"Item code":tag,"Q'ty":2,"Total price(VND)":1000,"Thuế NK %":0}]})
            urgent_po = tag + "-URGENT"
            urgent_supplier_po = tag + "-HQ"
            insert("db_customer_orders", "po_number", po_number=urgent_po, customer=tag, quote_ref="APL-"+tag,
                   item_code=source_code, item_name=source_code, qty=source_qty, unit_price=2000, total_price=2000, order_date=day)
            insert("crm_tracking", "po_no", po_no=urgent_supplier_po, partner=urgent_supplier_po, order_type="NCC", status="Shipping")
            insert("db_supplier_orders", "po_number", po_number=urgent_supplier_po, supplier=urgent_supplier_po,
                   customer=tag, customer_po=urgent_po, item_code=source_code, qty=source_qty, total_vnd=source_cost, order_date=day)
            insert("crm_payments", "po_no", po_no=urgent_po, partner=tag,
                   source="giao gấp", payment_status="Đợi xuất hóa đơn", amount=100)
            dhl_po = tag + "-DHL"
            insert("crm_tracking", "po_no", po_no=dhl_po, order_type="NCC", status="Ordered", partner=dhl_po)
            for awb in ("1234567890", "1234567891"):
                insert("crm_bill_inbox", "msg_id", msg_id=tag+"-"+awb, status="new",
                       sender=dhl_po, subject="AWB "+awb, carrier="DHL", awb=awb)
            server = subprocess.Popen([sys.executable, "-B", "-c", CHILD],
                                      env={**os.environ, "APL_TEST_DELIVERY_FAIL": failure, "APL_TEST_DELIVERY_TAG": tag,
                                           "APL_TEST_REVERSE_FAIL": reverse_failure,
                                           "APL_TEST_CLEARANCE_FAIL": yesterday.strftime("%d/%m/%Y")},
                                      creationflags=subprocess.CREATE_NO_WINDOW)
            for _ in range(80):
                assert server.poll() is None, ("server exited", server.returncode)
                try:
                    expect(http.get("/api/health"), 200)
                    break
                except httpx.ConnectError:
                    time.sleep(.5)
            else:
                raise RuntimeError("Test port startup timeout")
            customs = "/api/phase-two/tracking/customs/ecus"
            query = {"declaration": declaration}
            original = expect(http.get(customs + "/version", params=query), 200)
            assert not original["exists"]
            workbook = Workbook()
            for line in (("<IMP>",), ("Số tờ khai", declaration),
                         ("Ngày đăng ký", (yesterday-timedelta(days=1)).strftime("%d/%m/%Y")), ("<1>",),
                         ("Mã số hàng hóa", "85011099"), ("Mô tả hàng hóa", source_code),
                         ("Số lượng (1)", str(source_qty), "EA")):
                workbook.active.append(line)
            buffer = BytesIO()
            workbook.save(buffer)
            files = {"file": (tag + ".xlsx", buffer.getvalue())}
            data = {"version": original["version"], "allocation": "qty", "pos": urgent_supplier_po}
            expect(http.post(customs, files=files, data={**data, "freight": "1"}), 422)
            assert expect(http.get(customs + "/version", params=query), 200) == original
            fault = expect(http.post(customs, files=files, data={**data, "freight": "3"}), 422)
            assert "hoàn tác" in fault["detail"], fault
            assert expect(http.get(customs + "/version", params=query), 200) == original
            expect(http.post(customs, files=files, data={**data, "freight": "2"}), 200)
            print("ECUS cost audit: final injected failure 422 and original customs snapshot restored.", flush=True)
            expect(http.post(customs, files=files, data=data), 409)
            current = expect(http.get(customs + "/version", params=query), 200)
            assert current["exists"] and current["version"] != original["version"]
            manual = {"version": current["version"], "allocation": "manual", "freight": "200",
                      "manual_values": "100", "manual_unit": "percent", "weights": "2", "pos": urgent_supplier_po}
            expect(http.post(customs, files=files, data={**manual, "manual_values": "50"}), 422)
            assert expect(http.get(customs + "/version", params=query), 200) == current
            with ThreadPoolExecutor(max_workers=20) as workers:
                responses = list(workers.map(lambda _: http.post(customs, files=files, data=manual), range(20)))
            codes = [response.status_code for response in responses]
            assert codes.count(200) == 1 and codes.count(409) == 19, codes
            original_cost = expect(http.get("/__test__/landed-cost"), 200)
            assert len(original_cost["items"]) == 1, original_cost
            item = original_cost["items"][0]
            assert item["Giá mua"] == source_cost and item["Cước"] == 200, item
            assert item["Giá vốn"] == source_cost + 200, item
            assert abs(item["Giá vốn / 1"] - (source_cost + 200) / source_qty) < 1, item
            print("ECUS: 20 simultaneous requests on one snapshot, one 200 and nineteen 409.", flush=True)
            before_release = expect(http.get(customs + "/version", params=query), 200)
            release = {"declaration": declaration, "version": before_release["version"], "release_on": day}
            fault = expect(http.post(customs + "/clearance", json={**release, "release_on": yesterday.isoformat()}), 422)
            assert "hoàn tác" in fault["detail"], fault
            assert expect(http.get(customs + "/version", params=query), 200) == before_release
            assert expect(http.get("/__test__/landed-cost"), 200) == original_cost
            assert expect(http.post(customs + "/clearance", json=release), 200)["released_invoices"] == 1
            expect(http.post(customs + "/clearance", json=release), 409)
            released_cost = expect(http.get("/__test__/landed-cost"), 200)
            assert released_cost["items"] == original_cost["items"]
            assert released_cost["payments"] != original_cost["payments"]
            print("Original landed cost matched expected purchase plus allocated freight; late clearance fault restored cost and invoice status.", flush=True)
            print("Customs release: invoice unlocked in same transaction, 200/409, late SQL failure 422 and snapshot restored.", flush=True)
            valuation="/api/phase-two/tracking/customs/valuation"
            initial_valuation=expect(http.get(valuation,params={"po":receipt_po,"profit":5}),200)
            assert initial_valuation["rows"][0]["declaration_unit"] is not None
            val={"po":receipt_po,"version":initial_valuation["version"],"profit":5}
            assert "hoàn tác" in expect(http.post(valuation,json={**val,"profit":6}),422)["detail"]
            assert expect(http.get(valuation,params={"po":receipt_po,"profit":5}),200)==initial_valuation
            assert expect(http.post(valuation,json=val),200)["code"]=="HQ-"+receipt_po
            expect(http.post(valuation,json=val),409)
            print("Declared price: original calculation, 200 saved, 409 stale, 422 late fault with valuation snapshot restored.",flush=True)
            print("ECUS: 200 save, 409 stale, 422 after final SQL and original snapshot restored.", flush=True)
            prefix = "/api/phase-two/tracking"
            receipt = f"{prefix}/rows/{receipt_row['id']}/receipt"
            current_receipt = expect(http.get(receipt), 200)
            order = current_receipt["orders"][0]
            receive = {"xmin":str(current_receipt["tracking"]["xmin"]),
                       "order_versions":{str(order["id"]):str(order["xmin"])}, "received_on":day,
                       "quantities":{str(order["id"]):1}, "reason":"TEST-WEBGRID-ROLLBACK"}
            assert "hoàn tác" in expect(http.post(receipt,json=receive),422)["detail"]
            assert expect(http.post(receipt,json={**receive,"reason":"TEST-WEBGRID thiếu một sản phẩm"}),200)["status"] == "Shipping"
            expect(http.post(receipt,json=receive),409)
            inbox = prefix+"/awb/inbox"
            messages = {item["awb"]: item for item in expect(http.get(inbox),200)["rows"] if item["sender"] == dhl_po}
            bad = messages["1234567891"]
            good = messages["1234567890"]
            def sync(item):
                return http.post(inbox+"/sync",json={"messages":{str(item["id"]):str(item["xmin"])}})
            assert "hoàn tác" in expect(sync(bad),422)["detail"]
            assert expect(sync(good),200)["matched"] == 1
            expect(sync(good),409)
            print("Outside receipt and DHL: 200, replay 409, late failure 422 and original version still writable.", flush=True)
            prefix = "/api/phase-two/tracking"
            line = expect(http.get(prefix+"/delivery-lines", params={"customer":tag}), 200)["rows"][0]
            initial = {"operation_id": failure, "customer": tag, "day": day,
                       "lines":[{"id":line["id"], "xmin":str(line["xmin"]), "qty":2}]}
            before_delivery = expect(http.get("/__test__/delivery-state"), 200)
            assert "hoàn tác" in expect(http.post(prefix+"/deliveries", json=initial), 422)["detail"]
            assert expect(http.get("/__test__/delivery-state"), 200) == before_delivery
            applied = expect(http.post(prefix+"/deliveries", json={**initial, "operation_id": operation}), 200)
            delivered = expect(http.get("/__test__/delivery-state"), 200)
            assert delivered["status"] == "Delivered"
            expect(http.post(prefix+"/deliveries", json={**initial, "operation_id": str(uuid4())}), 409)
            reverse_url = prefix + f"/deliveries/{operation}/reverse"
            reverse_body = {"base_version": applied["xmin"], "password": token}
            assert "hoàn tác" in expect(http.post(reverse_url, json={
                **reverse_body, "operation_id": reverse_failure,
            }), 422)["detail"]
            assert expect(http.get("/__test__/delivery-state"), 200) == delivered
            result = expect(http.post(reverse_url, json={**reverse_body, "operation_id": reverse}), 200)
            assert result["ok"]
            assert expect(http.get("/__test__/delivery-state"), 200)["status"] == before_delivery["status"]
            print("Delivery: create and reverse final SQL failures 422, retries on original versions 200, stale 409.", flush=True)
        finally:
            if server:
                server.terminate()
                server.wait(timeout=15)
            for table, column, value in reversed(cleanup):
                db.table(table).delete().eq(column, value).execute()
                assert not db.table(table).select(column).eq(column, value).execute().data
            if source_order:
                assert db.table("db_supplier_orders").select("id,po_number,item_code,qty,total_vnd") \
                    .eq("id", source_order["id"]).execute().data == [source_order]
                print("Real supplier PO line unchanged; test used a separate PO with copied item, quantity and value.", flush=True)
            for table, column, values in (
                ("crm_delivery_batches", "id", [operation, failure]),
                ("crm_atomic_operations", "operation_id", [operation, failure, reverse, reverse_failure]),
                ("crm_payments", "po_no", [tag]),
                ("crm_documents", "customer", [tag]),
                ("crm_customs_decl", "decl_no", [declaration]),
                ("crm_customs_lines", "decl_no", [declaration]),
                ("crm_audit", "username", [tag]),
                ("crm_customs_valuation_batches", "supplier_po", [tag+"-RECEIVE"]),
                ("crm_customs_valuation_lines", "supplier_po", [tag+"-RECEIVE"]),
                ("crm_customs_valuation_audit", "actor", [tag]),
            ):
                assert not db.table(table).select(column).in_(column, values).execute().data
            try:
                http.get("/api/health")
            except httpx.ConnectError:
                pass
            else:
                raise RuntimeError("8009 still listening")
            print("Delivery journal, fixture and port cleanup verified.", flush=True)

if __name__ == "__main__":
    run()
