"""Run the Tracking ETA and atomic Repair checks against local apl_erp."""
import os
import secrets
import subprocess
import sys
import tempfile
import time
import json
from io import BytesIO
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse
from uuid import uuid4

import httpx
from PIL import Image, ImageDraw, ImageFont
from openpyxl import Workbook, load_workbook
import psycopg2

from main import legacy
from phase_one_transaction import local_dsn


def expect(response, status):
    assert response.status_code == status, (response.url, response.status_code, response.text)
    return response.json()


def test_expiry():
    return (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat(timespec="seconds")


def bill_pdf(awb):
    stream = f"BT /F1 12 Tf 40 100 Td (AWB: {awb}) Tj ET".encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out.extend(f"{number} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(out)
    out.extend(b"xref\n0 6\n0000000000 65535 f \n")
    for offset in offsets[1:]:
        out.extend(f"{offset:010d} 00000 n \n".encode())
    out.extend(f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(out)


def carryout_image():
    image = Image.new("RGB", (1300, 350), "white")
    pen = ImageDraw.Draw(image)
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 41)
    for x, heading, value in zip(
        (190, 500, 785, 1105),
        ("Item name", "Qty", "Serial no", "Model"),
        ("Service motor", "2", "AX7482", "MX400"),
        strict=True,
    ):
        pen.text((x, 75), heading, fill="black", font=font, anchor="mm")
        pen.text((x, 150), value, fill="black", font=font, anchor="mm")
    pen.text((30, 265), "Return due date: 2099-12-18", fill="black", font=font)
    result = BytesIO()
    image.save(result, "PNG")
    return result.getvalue()


def run():
    db, url, password, sha, vn_now = legacy().load_app("supabase", "SUPABASE_URL", "hash_pw", "_sha", "vn_now")
    assert urlparse(url).hostname in ("127.0.0.1", "localhost")
    tag = "TEST-WEBGRID-" + secrets.token_hex(6).upper()
    token = secrets.token_urlsafe(24)
    child = """
import os
import uvicorn
from contextlib import contextmanager
from phase_one_transaction import PhaseOneTransaction
import phase_two

grid_session = phase_two.grid_session
@contextmanager
def fixture_session(credentials, page, *dependencies):
    with grid_session(credentials, page, *dependencies) as ns:
        if 'upload_to_drive_structured' not in dependencies or ns['CURRENT_USER']['username'] != os.environ['APL_PHASE_TWO_TAG']:
            yield ns
            return
        upload = ns['upload_to_drive_structured']
        def test_upload(file, path, name, public=True):
            assert os.environ['APL_PHASE_TWO_TAG'] in path
            assert public is False
            assert file.read(2) == (b'%P' if 'PROJECTS' in path else bytes([255, 216]))
            return '', 'TEST-WEBGRID-DRIVE-' + name
        ns['upload_to_drive_structured'] = test_upload
        try:
            yield ns
        finally:
            ns['upload_to_drive_structured'] = upload
phase_two.grid_session = fixture_session

save_shipment_rpc = phase_two.save_shipment_rpc
def fail_shipment(tx, actor, shipment_id, version, meta, lines, receipts):
    result = save_shipment_rpc(tx, actor, shipment_id, version, meta, lines, receipts)
    if actor == os.environ['APL_PHASE_TWO_TAG'] and meta.get('note') == 'TEST-WEBGRID-ROLLBACK':
        tx.cursor.execute('SELECT %s::integer', ('TEST-WEBGRID-invalid',))
    return result
phase_two.save_shipment_rpc = fail_shipment

audit = PhaseOneTransaction.audit
def fail_last(self, action, table, detail):
    audit(self, action, table, detail)
    is_test_actor = self.ns['CURRENT_USER']['username'] == os.environ['APL_PHASE_TWO_TAG']
    is_repair_failure = table == 'crm_repair_jobs' and detail.rsplit(' ', 2)[-2:] == ['2', 'dòng']
    if is_test_actor and (is_repair_failure or table == 'crm_delivery_batches'):
        self.cursor.execute('SELECT %s::integer', ('TEST-WEBGRID-invalid',))
PhaseOneTransaction.audit = fail_last
from main import app

@app.get('/__phase_two_e2e_ready')
def ready():
    return {'tag': os.environ['APL_PHASE_TWO_TAG']}

uvicorn.run(app, host='127.0.0.1', port=8009, access_log=False)
"""
    cleanup = []
    server = None

    def fixture(table, key, value, **data):
        cleanup.append((table, key, value))
        return db.table(table).insert({key: value, **data}).execute().data[0]

    def snapshot(table, key):
        order = "job_key" if table == "crm_repair_jobs" else "id"
        query = db.table(table).select("*,xmin").eq(key, tag)
        if table == "crm_audit":
            query = query.eq("tbl", "crm_repair_jobs")
        return query.order(order).execute().data

    headers = {"Authorization": f"Bearer {token}"}
    with httpx.Client(base_url="http://127.0.0.1:8009", timeout=httpx.Timeout(45, connect=3),
                      trust_env=False, headers=headers) as http:
        try:
            http.get("/api/health")
        except httpx.ConnectError:
            pass
        else:
            raise RuntimeError("8009 already listening")
        try:
            fixture("crm_users", "username", tag, full_name=tag, role="Giám đốc", active="Y", pw_hash=password(token))
            fixture("crm_sessions", "username", tag, token_hash=sha(token),
                    expires_at=test_expiry())
            track = fixture("crm_tracking", "po_no", tag, partner=tag, order_type="KH", status="Shipping")
            fixture("crm_repair_projects", "project_key", tag, project_name=tag, customer=tag, created_by=tag)
            cleanup.append(("crm_repair_jobs", "project_key", tag))
            cleanup.append(("crm_audit", "username", tag))
            with tempfile.TemporaryFile(mode="w+b") as server_log:
                server = subprocess.Popen([sys.executable, "-B", "-c", child],
                                          env={**os.environ, "APL_PHASE_TWO_TAG": tag},
                                          stdout=server_log, stderr=subprocess.STDOUT,
                                          creationflags=subprocess.CREATE_NO_WINDOW)
                for _ in range(60):
                    if server.poll() is not None:
                        server_log.seek(0)
                        raise RuntimeError(server_log.read().decode("utf-8", errors="replace"))
                    try:
                        probe = http.get("/__phase_two_e2e_ready")
                        if probe.status_code == 200 and probe.json().get("tag") == tag:
                            break
                        time.sleep(0.5)
                    except httpx.ConnectError:
                        time.sleep(0.5)
                else:
                    raise RuntimeError("8009 startup timeout")

            tracking = "/api/phase-two/tracking/rows"
            expect(http.get(tracking, headers={"Authorization": ""}), 401)
            initial = expect(http.get(tracking, params={"q": tag}), 200)["rows"]
            assert len(initial) == 1 and initial[0]["id"] == track["id"]
            patch = {"xmin": str(initial[0]["xmin"]), "eta": "2099-12-05"}
            row_url = f"{tracking}/{track['id']}"
            expect(http.patch(row_url, json=patch), 200)
            expect(http.patch(row_url, json=patch), 409)
            assert snapshot("crm_tracking", "po_no")[0]["eta"] == "05/12/2099"
            print("Tracking: 401 unauthenticated; GET 200; PATCH 200; stale 409.", flush=True)

            vendor = fixture("crm_tracking", "po_no", tag+"-NCC", partner=tag, order_type="NCC", status="Ordered")
            row = expect(http.get(tracking, params={"q":tag+"-NCC"}), 200)["rows"][0]
            awb_url = f"{tracking}/{vendor['id']}/awb"
            patch = {"xmin": str(row["xmin"]), "awb": tag.lower(), "carrier": "DHL"}
            saved = expect(http.patch(awb_url, json=patch), 200)["row"]
            assert saved["awb"] == tag and saved["status"] == "Shipping"
            expect(http.patch(awb_url, json=patch), 409)
            print("Tracking AWB: 200 and stale 409.", flush=True)
            preview_url = "/api/phase-two/tracking/awb/preview"
            bill = expect(http.post(preview_url, files={"file":("TEST-WEBGRID.pdf", bill_pdf("1234567890"))}), 200)
            assert bill["awb"] == "1234567890"
            bill_image = Image.new("RGB", (1000, 220), "white")
            ImageDraw.Draw(bill_image).text((50, 50), "AWB: 1234567890", fill="black",
                                            font=ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 72))
            with BytesIO() as encoded:
                bill_image.save(encoded, "PNG")
                scanned = expect(http.post(preview_url, files={"file": ("TEST-WEBGRID.png", encoded.getvalue())}), 200)
            assert scanned["awb"] == "1234567890", scanned
            mail = b"From: fixture@example.invalid\r\nSubject: DHL AWB: 1234567890\r\n\r\nShipment notice."
            parsed = expect(http.post("/api/phase-two/tracking/awb/email/preview",
                                      files={"file": ("TEST-WEBGRID.eml", mail)}), 200)
            assert parsed["awb"] == "1234567890", parsed
            print("Tracking: real image OCR and EML parsing both 200.", flush=True)
            book = Workbook()
            for cells in (("<IMP>",), ("Số tờ khai", "12345678901"), ("<1>",),
                          ("Mã số hàng hóa", "85011099"), ("Mô tả hàng hóa", "Fixture motor"),
                          ("Số lượng (1)", "2", "EA")):
                book.active.append(cells)
            ecus_url = "/api/phase-two/tracking/customs/ecus/preview"
            with BytesIO() as encoded:
                book.save(encoded)
                ecus = expect(http.post(ecus_url, files={"file": ("TEST-WEBGRID.xlsx", encoded.getvalue())}), 200)
            assert ecus["header"]["decl_no"] == "12345678901" and ecus["lines"][0]["qty"] == 2
            expect(http.post(ecus_url, files={"file": ("TEST-WEBGRID.xlsx", b"invalid")}), 422)
            print("ECUS: workbook preview 200; malformed workbook 422.", flush=True)
            status_body = {"xmin": str(saved["xmin"]), "status": "ImportClearance"}
            status_url = f"{tracking}/{vendor['id']}/status"
            assert expect(http.patch(status_url, json=status_body), 200)["row"]["status"] == "ImportClearance"
            expect(http.patch(status_url, json=status_body), 409)
            print("Tracking: AWB PDF preview 200; transit status 200 and stale 409.", flush=True)
            report = http.get("/api/phase-two/tracking/export", params={"q": tag})
            assert report.status_code == 200 and report.content.startswith(b"PK")

            repair = f"/api/phase-two/repair/projects/{tag}/jobs"
            day = vn_now().date().isoformat()
            item = {"item_name": tag, "received_on": day}
            created = expect(http.post(repair, json={"additions": [item]}), 200)
            rows = expect(http.get(repair), 200)["rows"]
            assert len(rows) == 1 and rows[0]["job_key"] == created["created"][0]
            edit = {"job_key": rows[0]["job_key"], "xmin": str(rows[0]["xmin"]), "updated_at": rows[0]["updated_at"],
                    "item": {**item, "sent_on": day, "supplier": tag}}
            expect(http.post(repair, json=edit), 200)
            expect(http.post(repair, json=edit), 409)
            before = snapshot("crm_repair_jobs", "project_key")
            audit_before = snapshot("crm_audit", "username")
            edit["xmin"] = str(before[0]["xmin"])
            edit["updated_at"] = before[0]["updated_at"]
            edit["item"]["note"] = "must roll back"
            edit["additions"] = [item, item]
            assert "hoàn tác" in expect(http.post(repair, json=edit), 422)["detail"]
            assert snapshot("crm_repair_jobs", "project_key") == before
            assert snapshot("crm_audit", "username") == audit_before
            print("Repair: GET 200; create 200; status 200; stale 409; final SQL error 422; rows and audit rolled back.", flush=True)
            accountant = tag + "-KT"
            restricted_token = secrets.token_urlsafe(24)
            fixture("crm_users", "username", accountant, full_name=accountant, role="Kế toán", active="Y",
                    pw_hash=password(restricted_token))
            fixture("crm_sessions", "username", accountant, token_hash=sha(restricted_token),
                    expires_at=test_expiry())
            restricted = {"Authorization": f"Bearer {restricted_token}"}
            restricted_rows = expect(http.get(repair, headers=restricted), 200)["rows"]
            assert restricted_rows and all("repair_cost" not in row for row in restricted_rows)
            expect(http.post(repair, json={"additions": [item]}, headers=restricted), 403)
            print("Repair authorization: accountant can read without costs; writes return 403.", flush=True)
            report = http.get(repair.removesuffix("/jobs") + "/export")
            assert report.status_code == 200 and report.content.startswith(b"PK")
            project_url = repair.removesuffix("/jobs")
            project = expect(http.get(repair), 200)["project"]
            file = [("files", ("TEST-WEBGRID.pdf", bill_pdf("1234567890"), "application/pdf"))]
            form = {"updated_at":project["updated_at"]}
            attachment = expect(http.post(project_url + "/documents", data=form, files=file), 200)
            assert attachment["added"] == 1 and attachment["documents"][0]["file_id"].startswith("TEST-WEBGRID-DRIVE-")
            expect(http.post(project_url + "/documents", data=form, files=file), 409)
            form["updated_at"] = attachment["updated_at"]
            duplicate = expect(http.post(project_url + "/documents", data=form, files=file), 200)
            assert duplicate["added"] == 0 and duplicate["documents"] == attachment["documents"]
            expect(http.post(project_url + "/documents", data=form,
                             files=[("files", ("bad.exe", b"fixture", "application/octet-stream"))]), 422)
            assert expect(http.get(repair), 200)["project"]["documents"] == attachment["documents"]
            print("Project dossier: attach 200; stale 409; duplicate hash skipped with Drive stub only.", flush=True)

            picture = BytesIO()
            Image.new("RGB", (24, 24), "white").save(picture, "PNG")
            files = [("files", ("TEST-WEBGRID.png", picture.getvalue(), "image/png"))]
            preview = http.post("/api/phase-two/repair/carryout/ocr/preview", files=files)
            assert preview.status_code in (422, 503), (preview.status_code, preview.text)
            print(f"Carry Out OCR blank-image/runtime probe: HTTP {preview.status_code}.", flush=True)
            reviewed = {"item_name": tag, "serial_no": "SERIAL-1", "qty": 1, "source": 1}
            if preview.status_code != 503:
                files = [("files", ("TEST-WEBGRID.png", carryout_image(), "image/png"))]
                recognized = expect(http.post("/api/phase-two/repair/carryout/ocr/preview", files=files), 200)["rows"][0]
                assert recognized["qty"] == 2 and recognized["return_due_on"] == "2099-12-18", recognized
                assert recognized["serial_no"] or recognized["specs"], recognized
                reviewed = {key: recognized[key] for key in (
                    "item_name", "serial_no", "specs", "unit", "qty", "return_due_on"
                )} | {"source": recognized["Ảnh nguồn"]}
                print("Carry Out OCR real Tesseract: recognized quantity, return deadline and serial/model from PNG.", flush=True)
            carryout = repair.removesuffix("/jobs") + "/carryout"
            review = {"received_on": day, "reviewed": True, "rows": [reviewed]}
            created = expect(http.post(carryout, data={"review": json.dumps(review)}, files=files), 200)
            before = snapshot("crm_repair_jobs", "project_key")
            audit_before = snapshot("crm_audit", "username")
            saved = next(row for row in before if row["job_key"] == created["created"][0])
            assert saved["images"][0]["file_id"].startswith("TEST-WEBGRID-DRIVE-")
            assert saved["qty"] == reviewed["qty"] and saved["return_due_on"] == reviewed.get("return_due_on")
            review["rows"].append({**review["rows"][0], "serial_no": "SERIAL-2"})
            assert "hoàn tác" in expect(http.post(carryout, data={"review": json.dumps(review)}, files=files), 422)["detail"]
            assert snapshot("crm_repair_jobs", "project_key") == before
            assert snapshot("crm_audit", "username") == audit_before
            print("Carry Out: reviewed save 200; final SQL failure 422; DB and audit rolled back; Drive stub only.", flush=True)

            op = str(uuid4())
            fixture("db_customer_orders", "po_number", tag, customer=tag, quote_ref="APL-" + tag,
                    item_code=tag, qty=1, total_price=1000, order_date=day)
            follow = fixture("crm_po_follow", "po_no", tag, customer=tag, item_code=tag, item_name=tag,
                             qty=1, amount=1000, status="pending", deadline=day)
            draft_url = "/api/phase-two/tracking/handover/draft"
            params = {"po": tag, "day": day}
            xlsx = http.get(draft_url, params=params)
            assert xlsx.status_code == 200 and xlsx.headers["content-disposition"].endswith('.xlsx"'), xlsx.text
            assert load_workbook(BytesIO(xlsx.content), read_only=True).sheetnames
            pdf = http.get(draft_url, params={**params, "format": "pdf"})
            if pdf.status_code == 200:
                assert pdf.headers["content-type"] == "application/pdf" and pdf.content.startswith(b"%PDF")
            else:
                assert pdf.status_code == 503 and "Excel" in pdf.json()["detail"], pdf.text
            print(f"Handover: XLSX 200 and readable; PDF {pdf.status_code}.", flush=True)
            fixture("crm_stock_moves", "ref", tag, item_code=tag, date=day, qty=1, kind="Kiểm kê", created_by=tag)
            cleanup.append(("crm_payments", "po_no", tag))
            cleanup.append(("crm_progress_events", "po_no", tag))
            line_version = str(snapshot("crm_po_follow", "po_no")[0]["xmin"])
            deadline = f"/api/phase-two/tracking/delivery-lines/{follow['id']}/deadline"
            new_deadline = {"xmin":line_version, "deadline":"2099-12-01", "reason":"TEST-WEBGRID"}
            expect(http.patch(deadline, json=new_deadline), 200)
            expect(http.patch(deadline, json=new_deadline), 409)
            print("Tracking line deadline: 200 and stale 409.", flush=True)
            delivery = "/api/phase-two/tracking/deliveries"
            expect(http.get(delivery), 200)
            before_follow = snapshot("crm_po_follow", "po_no")
            before_track = snapshot("crm_tracking", "po_no")
            before_audit = snapshot("crm_audit", "username")
            line = dict(id=follow["id"], xmin="0", qty=1)
            body = dict(customer=tag, day=day, operation_id=op, lines=[line], qc_override=True)
            expect(http.post(delivery, json=body), 409)
            line["xmin"] = str(before_follow[0]["xmin"])
            fault = expect(http.post(delivery, json=body), 422)
            assert "biên bản" in fault["detail"], fault
            assert snapshot("crm_po_follow", "po_no") == before_follow
            assert snapshot("crm_tracking", "po_no") == before_track
            assert snapshot("crm_audit", "username") == before_audit
            assert not snapshot("crm_payments", "po_no")
            with psycopg2.connect(local_dsn(), connect_timeout=5) as conn, conn.cursor() as cursor:
                cursor.execute(
                    "SELECT (SELECT count(*) FROM crm_delivery_batches WHERE id = %s), "
                    "(SELECT count(*) FROM crm_atomic_operations WHERE operation_id = %s)", (op, op),
                )
                assert cursor.fetchone() == (0, 0)
            print("Delivery: history 200; stale 409; missing proof 422; no changes or journals.", flush=True)

            purchase = fixture("db_supplier_orders", "po_number", tag+"-NCC", customer=tag, supplier=tag,
                               customer_po=tag, item_code=tag, qty=2, qty_received=0, order_date=day)
            shipments = "/api/phase-two/tracking/shipments"
            package = expect(http.post(shipments, json={"carrier":"DHL", "bill_no":tag+"-BILL", "dispatched_on":day,
                "confirmed":True, "lines":[{"supplier_order_id":purchase["id"], "qty":2}]}), 200)["shipment"]
            cleanup.extend((("crm_shipments", "id", package["id"]), ("crm_shipment_lines", "shipment_id", package["id"]),
                            ("crm_progress_events", "po_no", tag+"-BILL")))
            detail = expect(http.get(shipments, params={"q":tag+"-BILL"}), 200)["rows"][0]
            shipment_url = f"{shipments}/{package['id']}"
            receipt = {"id":detail["lines"][0]["id"], "received_qty":1, "received_on":day}
            update = {"xmin":str(package["xmin"]), "phase":"In transit", "confirmed":True, "receipts":[receipt]}
            expect(http.patch(shipment_url, json={**update, "note":"TEST-WEBGRID-ROLLBACK"}), 422)
            restored = expect(http.get(shipments, params={"q":tag+"-BILL"}), 200)["rows"][0]
            assert restored == detail
            result = expect(http.patch(shipment_url, json=update), 200)["shipment"]
            assert result["status"] == "Partial"
            expect(http.patch(shipment_url, json=update), 409)
            print("Shipment: create 200; receive partial 200; SQL error at the end 422 rolled back; stale 409.", flush=True)
            qc = "/api/phase-two/tracking/qc"
            pending = next(row for row in expect(http.get(qc), 200)["rows"] if row["id"] == purchase["id"])
            qc_body = {"xmin": str(pending["xmin"]), "status": "Lỗi", "fail_qty": 0, "note": ""}
            expect(http.patch(f"{qc}/{purchase['id']}", json=qc_body), 422)
            assert next(row for row in expect(http.get(qc), 200)["rows"] if row["id"] == purchase["id"]) == pending
            qc_body.update(fail_qty=1, note="Fixture QC")
            expect(http.patch(f"{qc}/{purchase['id']}", json=qc_body), 200)
            expect(http.patch(f"{qc}/{purchase['id']}", json=qc_body), 409)
            print("QC: GET 200; rejected invalid input 422 with unchanged row; PATCH 200; stale 409.", flush=True)
        finally:
            if server is not None:
                server.terminate()
                server.wait(timeout=15)
            errors = []
            for table, key, value in reversed(cleanup):
                try:
                    db.table(table).delete().eq(key, value).execute()
                    assert not db.table(table).select(key).eq(key, value).execute().data
                except Exception as exc:
                    errors.append((table, str(exc)))
            assert not errors, (tag, errors)
            try:
                http.get("/api/health")
            except httpx.ConnectError:
                print("Verified fixture cleanup and stopped port 8009.", flush=True)
            else:
                raise RuntimeError("8009 still listening")


if __name__ == "__main__":
    run()
