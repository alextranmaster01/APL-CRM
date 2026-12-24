"""Session-authenticated Tracking and Repair endpoints."""
from datetime import date, datetime
from hashlib import sha256
from io import BytesIO
import json
import os
import base64
from pathlib import Path
import re
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, File, Form, HTTPException, Security, UploadFile
from fastapi.responses import Response
from PIL import Image
from psycopg2 import Error as DatabaseError, sql
from psycopg2.extras import Json
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, ValidationError

from inventory_master_preview import workbook_bytes
from legacy_loader import legacy
from master_sku_delta import bearer, grid_session, sku_conflict
from phase_one_grid import fresh_rows
from phase_one_transaction import phase_one_transaction

router = APIRouter(prefix="/api/phase-two")
TRACKING = "Tracking"
REPAIR = "Giao nhận & sửa chữa"
REPAIR_TAB = "streamlit_tab_repair.py"
REPAIR_ROLES = ("Giám đốc", "Sales", "Admin")

tessdata = Path(__file__).resolve().parents[1] / "tools" / "Tesseract-OCR" / "tessdata"
if all((tessdata / f"{language}.traineddata").is_file() for language in ("eng", "vie", "chi_sim")):
    os.environ.setdefault("TESSDATA_PREFIX", str(tessdata))


TRACKING_COLUMNS = (
    "id,xmin,po_no,partner,order_type,status,eta,received_on,delivered_on,"
    "ordered_by,ordered_at,last_update,awb,carrier,bill_note,proof_folder,proof_files,proof_image"
)


def patch_version(current, expected, key):
    if current is None or str(current["xmin"]) != expected:
        raise sku_conflict(key, current)


@router.get("/tracking/rows")
def tracking_rows(q: str = "", status: str = "", order_type: str = "",
                  view: Literal["active", "history"] = "active", credentials=Security(bearer)):
    with grid_session(credentials, TRACKING, "norm_key", "is_paid_row", "trk_line_due", "deadline_badge") as ns:
        db = ns["supabase"]
        norm = ns["norm_key"]
        matches = set()
        term = norm(q)
        if term:
            for table, fields in (
                ("db_customer_orders", ("item_code", "item_name", "specs", "customer")),
                ("db_supplier_orders", ("item_code", "item_name", "specs", "supplier")),
                ("crm_purchases", ("item_code", "item_name", "specs")),
            ):
                for row in fresh_rows(ns, table):
                    if any(term in norm(row.get(field)) for field in fields):
                        matches.update(norm(row.get(key)) for key in ("po_number", "po_no", "customer_po") if row.get(key))
        result = []
        for offset in range(0, 2**31, 500):
            query = db.table("crm_tracking").select(TRACKING_COLUMNS).order("id")
            if status:
                query = query.eq("status", status)
            if order_type:
                query = query.eq("order_type", order_type)
            page = query.range(offset, offset + 499).execute().data or []
            result.extend(row for row in page if not term or norm(row.get("po_no")) in matches or any(
                term in norm(row.get(field)) for field in ("po_no", "partner", "awb", "bill_note")
            ))
            if len(page) < 500:
                paid = {str(row.get("po_no") or "").strip().upper()
                        for row in fresh_rows(ns, "crm_payments") if ns["is_paid_row"](row)}
                follow = fresh_rows(ns, "crm_po_follow")
                visible = []
                for row in ns["trk_line_due"](result, follow):
                    customer = row.get("order_type") == "KH"
                    done = row.get("status") == "Delivered" if customer else row.get("status") in ("Arrived", "Delivered")
                    proof = str(row.get("proof_image") or "").strip()
                    historical = done and (str(row.get("po_no") or "").strip().upper() in paid if customer
                                           else len(proof) > 10 and proof.lower().startswith("http"))
                    if historical == (view == "history"):
                        visible.append({**row, "deadline": ns["deadline_badge"](row.get("eta"), done)})
                return {"rows": visible, "can_view_ecus": "Invoice(HQ)" in ns["ROLE_PAGES"].get(ns["CURRENT_USER"]["role"], ())}


def xlsx_report(rows, fields, sheet, filename):
    export, dataframe = legacy().load_app("xlsx_bytes", "pd")

    def cell(value):
        return "'" + value if isinstance(value, str) and value.startswith("=") else value

    frame = dataframe.DataFrame(
        [{field: cell(row.get(field)) for field in fields} for row in rows], columns=fields,
    )
    return Response(export({sheet: frame}),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{filename}.xlsx"'})


@router.get("/tracking/export")
def export_tracking(q: str = "", status: str = "", order_type: str = "",
                    view: Literal["active", "history"] = "active", credentials=Security(bearer)):
    rows = tracking_rows(q, status, order_type, view, credentials)["rows"]
    return xlsx_report(rows, ["po_no", "partner", "order_type", "status", "eta", "deadline", "awb", "carrier",
                              "received_on", "delivered_on", "proof_folder"], "Tracking", "Tracking")


class TrackingDates(BaseModel):
    model_config = ConfigDict(extra="forbid")
    xmin: str = Field(pattern=r"^[0-9]{1,10}$")
    eta: date


class TrackingBill(BaseModel):
    model_config = ConfigDict(extra="forbid")
    xmin: str = Field(pattern=r"^[0-9]{1,10}$")
    awb: str = Field(min_length=1, max_length=120)
    carrier: Literal["DHL", "FedEx", "UPS", "SF Express", "TNT", "Khác"]


class TrackingStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")
    xmin: str = Field(pattern=r"^[0-9]{1,10}$")
    status: str


class QCUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    xmin: str = Field(pattern=r"^[0-9]{1,10}$")
    status: Literal["Đạt", "Lỗi"]
    fail_qty: FiniteFloat = Field(default=0, ge=0)
    note: str = Field(default="", max_length=2000)


QC_FIELDS = ("id", "xmin", "po_number", "supplier", "item_code", "item_name",
             "qty_received", "qc_status", "qc_fail_qty", "qc_note", "qc_by", "qc_at")


@router.get("/tracking/qc")
def qc_queue(credentials=Security(bearer)):
    with grid_session(credentials, TRACKING, "qc_pending", "QC_FAIL") as ns:
        orders = fresh_rows(ns, "db_supplier_orders")
        pending = ns["qc_pending"](orders)
        failed = [row for row in orders if row.get("qc_status") == ns["QC_FAIL"]]
        return {"rows": [{key: row.get(key) for key in QC_FIELDS} for row in pending + failed]}


@router.patch("/tracking/qc/{row_id}")
def save_qc(row_id: int, body: QCUpdate, credentials=Security(bearer)):
    """Save one result using the checks and fields in render_qc."""
    with grid_session(credentials, TRACKING, "qc_pending", "QC_FAIL", "vn_now", "safe_str", "_bump", "_RUN_CACHE") as ns:
        db = ns["supabase"]
        rows = db.table("db_supplier_orders").select(",".join(QC_FIELDS)).eq("id", row_id).execute().data
        current = rows[0] if rows else None
        patch_version(current, body.xmin, row_id)
        if not ns["qc_pending"]([current]):
            raise HTTPException(422, "Dòng hàng chưa nhận hoặc đã ghi QC.")
        failed = body.status == ns["QC_FAIL"]
        note = ns["safe_str"](body.note)
        if failed and (body.fail_qty <= 0 or not note):
            raise HTTPException(422, "Dòng Lỗi cần SL lỗi và ghi chú.")
        patch = {"qc_status": body.status, "qc_fail_qty": body.fail_qty if failed else 0,
                 "qc_note": note, "qc_by": ns["CURRENT_USER"]["username"],
                 "qc_at": ns["vn_now"]().strftime("%d/%m/%Y %H:%M")}
        rows = db.table("db_supplier_orders").update(patch).eq("id", row_id).eq("xmin", body.xmin).execute().data
        if not rows:
            raise sku_conflict(row_id)
        ns["_bump"]("db_supplier_orders")
        ns["_RUN_CACHE"].clear()
        return {"ok": True}


@router.post("/tracking/customs/ecus/preview")
def preview_ecus(file: UploadFile, freight: FiniteFloat = Form(0, ge=0),
                 allocation: Literal["kg", "qty", "value", "manual"] = Form("kg"), credentials=Security(bearer),
                 manual_values: str = Form(""), manual_unit: Literal["amount", "percent"] = Form("amount"),
                 weights: str = Form("")):
    """Read the original ECUS workbook under Tracking's Invoice(HQ) permission."""
    with grid_session(credentials, TRACKING, "parse_ecus_declaration", "allocate_freight") as ns:
        role = ns["CURRENT_USER"]["role"]
        if "Invoice(HQ)" not in ns["ROLE_PAGES"].get(role, ()):
            raise HTTPException(403, "Không có quyền xem tờ khai Hải quan.")
        max_bytes = 10 * 1024 * 1024
        data = file.file.read(max_bytes + 1)
        if not data or len(data) > max_bytes or not (file.filename or "").lower().endswith((".xls", ".xlsx")):
            raise HTTPException(422, "Chọn tờ khai ECUS .xls hoặc .xlsx, tối đa 10 MB.")
        try:
            header, lines = ns["parse_ecus_declaration"](data)
        except (ValueError, OSError, ImportError) as exc:
            raise HTTPException(422, "Không đọc được tờ khai ECUS.") from exc
        try:
            if weights.strip():
                quantities = [float(value.strip() or "0") for value in weights.split(";")]
                if len(quantities) != len(lines) or any(not 0 <= value < float("inf") for value in quantities):
                    raise ValueError("Cần khối lượng hợp lệ cho đủ từng dòng.")
                for line, weight in zip(lines, quantities, strict=True):
                    line["est_kg"] = weight
            manual = [value.strip() or "0" for value in manual_values.split(";")] if manual_values.strip() else None
            ns["allocate_freight"](lines, freight, header["gross_kg"], allocation, manual, manual_unit)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        return {"header": header, "lines": lines}


@router.post("/tracking/awb/preview")
def preview_awb(file: UploadFile, credentials=Security(bearer)):
    """Find the vendor PO and AWB using the original bill reader."""
    limit = 10 * 1024 * 1024
    name = file.filename or ""
    if not name.lower().endswith((".pdf", ".png", ".jpg", ".jpeg", ".webp")):
        raise HTTPException(422, "Chọn ảnh hoặc PDF vận đơn.")
    with grid_session(credentials, TRACKING, "file_text", "pn_find", "awb_find", "bill_candidates") as ns:
        data = file.file.read(limit + 1)
        if not data or len(data) > limit:
            raise HTTPException(422, "Chọn tệp có dữ liệu và không quá 10 MB.")
        text = ns["file_text"](data, name)
        if not text:
            raise HTTPException(422, "Không đọc được chữ trong vận đơn. Có thể nhập tay.")
        pos = ns["pn_find"](text)
        rows = fresh_rows(ns, "crm_tracking")
        return {"awb": ns["awb_find"](text), "po_numbers": ns["bill_candidates"](pos, "", rows)}


@router.post("/tracking/awb/email/preview")
def preview_awb_email(file: UploadFile, credentials=Security(bearer)):
    """Apply the original bill inbox matching rules to one exported email."""
    from email import policy
    from email.parser import BytesParser

    limit = 10 * 1024 * 1024
    with grid_session(credentials, TRACKING, "safe_str", "file_text", "awb_find",
                      "bill_sender", "pn_find", "bill_candidates") as ns:
        raw = file.file.read(limit + 1)
        if not raw or len(raw) > limit or not (file.filename or "").lower().endswith(".eml"):
            raise HTTPException(422, "Chọn tệp email .eml không quá 10 MB.")
        message = BytesParser(policy=policy.default).parsebytes(raw)
        subject = str(message.get("subject", ""))
        plain = message.get_body(preferencelist=("plain",))
        pieces = [subject, plain.get_content() if plain is not None else ""]
        for attachment in message.iter_attachments():
            name = attachment.get_filename() or ""
            if name.lower().endswith((".pdf", ".png", ".jpg", ".jpeg", ".webp")):
                data = attachment.get_payload(decode=True)
                if data:
                    pieces.append(ns["file_text"](data, name))
        content = "\n".join(pieces)
        awb = ns["awb_find"](subject) or ns["awb_find"](content)
        sender = ns["bill_sender"](subject)
        candidates = ns["bill_candidates"](ns["pn_find"](content), sender,
                                          fresh_rows(ns, "crm_tracking"), fresh_rows(ns, "crm_suppliers"))
        return {"awb": awb, "po_numbers": candidates, "sender": sender}


@router.patch("/tracking/rows/{row_id}")
def tracking_eta(row_id: int, body: TrackingDates, credentials=Security(bearer)):
    """Update ETA using the original Tracking date representation."""
    with grid_session(credentials, TRACKING, "po_key", "norm_key", "kh_line_due", "po_follow_rows", "_RUN_CACHE") as ns:
        db = ns["supabase"]
        ns["_RUN_CACHE"].clear()
        rows = fresh_rows(ns, "crm_tracking")
        current = next((row for row in rows if row["id"] == row_id), None)
        patch_version(current, body.xmin, row_id)
        po = current["po_no"]
        if len({ns["norm_key"](row["partner"]) for row in rows if ns["po_key"](row["po_no"]) == ns["po_key"](po)}) > 1:
            raise HTTPException(422, "Trùng số PO giữa nhiều đối tác. Đối chiếu PO trước khi lưu.")
        identity = (ns["po_key"](po), ns["norm_key"](current["partner"]))
        if current["order_type"] == "KH" and identity in ns["kh_line_due"](ns["po_follow_rows"]()[0]):
            raise HTTPException(422, "Sửa hạn từng dòng ở Đếm ngược.")
        patch = {"eta": body.eta.strftime("%d/%m/%Y"), "last_update": ns["datetime"].now().strftime("%d/%m/%Y")}
        changed = db.table("crm_tracking").update(patch).eq("id", row_id).eq("xmin", body.xmin).execute().data
        if not changed:
            raise sku_conflict(row_id)
        ns["_RUN_CACHE"].clear()
        ns["_bump"]("crm_tracking")
        return {"row": db.table("crm_tracking").select(TRACKING_COLUMNS).eq("id", row_id).execute().data[0]}


@router.patch("/tracking/rows/{row_id}/status")
def tracking_status(row_id: int, body: TrackingStatus, credentials=Security(bearer)):
    """Use the original Active form's transition rules."""
    if body.status == "Delivered":
        return mark_ncc_outside_delivered(row_id, body.xmin, credentials)
    with grid_session(credentials, TRACKING, "ORDER_WAIT", "TRACK_TRANSIT_STATUSES", "_RUN_CACHE", "_bump",
                      "supplier_po_file", "po_key", "safe_str", "vn_now", "datetime") as ns:
        ns["_RUN_CACHE"].clear()
        rows = fresh_rows(ns, "crm_tracking")
        old = next((row for row in rows if row["id"] == row_id), None)
        patch_version(old, body.xmin, row_id)
        order_wait = ns["ORDER_WAIT"]
        kind = old["order_type"]
        ncc = kind == "NCC"
        valid = (order_wait, "Ordered", "Shipping") if ncc else ("Waiting",)
        if kind not in ("NCC", "KH") or body.status not in (*valid, *ns["TRACK_TRANSIT_STATUSES"]):
            raise HTTPException(422, "Chọn trạng thái chờ hoặc vận chuyển. Xác nhận nhận/giao ở luồng nghiệp vụ tương ứng.")
        current_state = ns["safe_str"](old["status"]) or "Ordered"
        if current_state in ("Arrived", "Delivered"):
            raise HTTPException(422, "Dòng đã nhận hoặc đã giao. Kiểm tra trong lịch sử trước khi điều chỉnh.")
        po = old["po_no"]
        partners = {ns["safe_str"](row["partner"]).casefold() for row in rows if ns["po_key"](row["po_no"]) == ns["po_key"](po)}
        if len(partners) > 1:
            raise HTTPException(422, "Trùng số PO giữa nhiều đối tác. Đối chiếu PO trước khi lưu.")
        patch = {"status": body.status, "last_update": ns["datetime"].now().strftime("%d/%m/%Y")}
        if ncc and current_state in ("Waiting", order_wait) and body.status != order_wait:
            if not ns["supplier_po_file"](po):
                raise HTTPException(422, "Chưa có file PO NCC.")
            patch.update(ordered_at=ns["vn_now"]().strftime("%Y-%m-%d %H:%M"), ordered_by=ns["CURRENT_USER"]["username"])
        db = ns["supabase"]
        changed = db.table("crm_tracking").update(patch).eq("id", row_id).eq("xmin", body.xmin).execute().data
        if not changed:
            raise sku_conflict(row_id)
        ns["_RUN_CACHE"].clear()
        ns["_bump"]("crm_tracking")
        return {"row": db.table("crm_tracking").select(TRACKING_COLUMNS).eq("id", row_id).execute().data[0]}


def mark_ncc_outside_delivered(row_id, version, credentials):
    """Apply the NCC Delivered branch of streamlit_tab_tracking.py's Active form."""
    with grid_session(credentials, TRACKING, "_raw_supabase", "_PL", "_RUN_CACHE", "_bump", "datetime",
                      "vn_now", "ORDER_WAIT", "safe_str", "supplier_po_file", "import_decl_pos", "urgent_ready",
                      "ncc_links", "URGENT_SRC", "URGENT_DONE", "INVOICE_WAIT") as ns:
        with phase_one_transaction(ns) as tx:
            cur = tx.cursor
            cur.execute("LOCK TABLE public.db_supplier_orders, public.crm_shipment_lines IN SHARE ROW EXCLUSIVE MODE")
            cur.execute("SELECT *,xmin::text AS xmin FROM public.crm_tracking WHERE id=%s FOR UPDATE", (row_id,))
            row = cur.fetchone()
            patch_version(row, version, row_id)
            if row["order_type"] != "NCC":
                raise HTTPException(422, "Dùng Tạo đợt giao hàng để xác nhận giao cho khách.")
            if row["status"] == "Delivered":
                raise HTTPException(422, "PO NCC đã ở trạng thái Đã giao.")
            po = row["po_no"]
            cur.execute("SELECT DISTINCT lower(btrim(coalesce(partner,''))) AS partner FROM public.crm_tracking "
                        "WHERE upper(btrim(po_no))=upper(btrim(%s))", (po,))
            if len(cur.fetchall()) > 1:
                raise HTTPException(422, "Trùng số PO giữa nhiều đối tác. Đối chiếu PO trước khi lưu.")
            cur.execute("SELECT 1 FROM public.crm_shipment_lines s JOIN public.db_supplier_orders o "
                        "ON o.id=s.supplier_order_id WHERE upper(btrim(o.po_number))=upper(btrim(%s)) LIMIT 1", (po,))
            if cur.fetchone():
                raise HTTPException(422, "PO đã chia kiện. Nhận từng dòng trong Kiện hàng.")
            patch = {"status": "Delivered", "last_update": ns["datetime"].now().strftime("%d/%m/%Y")}
            if row["status"] in ("Waiting", ns["ORDER_WAIT"]):
                ns["_RUN_CACHE"].clear()
                if not ns["supplier_po_file"](po):
                    raise HTTPException(422, "Chưa có file PO NCC.")
                patch.update(ordered_at=ns["vn_now"]().strftime("%Y-%m-%d %H:%M"),
                             ordered_by=ns["CURRENT_USER"]["username"])
            tx.guard("crm_tracking", "update", [row], patch)
            cur.execute("SELECT public.crm_mark_ncc_outside_delivered(%s,%s,%s)", (row_id, version, Json(patch)))
            release_ecus_invoices(tx, ns, {"kind": "IMP", "supplier_pos": po})
            tx.audit("cập nhật trạng thái NCC ngoài kiện", "crm_tracking", f"{po} · {row['status']} → Delivered")
        return {"row": ns["supabase"].table("crm_tracking").select(TRACKING_COLUMNS).eq("id", row_id).execute().data[0]}


@router.patch("/tracking/rows/{row_id}/awb")
def update_awb(row_id: int, body: TrackingBill, credentials=Security(bearer)):
    """Manual bill_apply branch with row identity and compare-and-write."""
    with grid_session(credentials, TRACKING, "BILL_OPEN", "TRACK_TRANSIT_STATUSES", "vn_now",
                      "datetime", "supabase", "_RUN_CACHE", "_bump", "safe_str") as ns:
        db = ns["supabase"]
        current_rows = db.table("crm_tracking").select(TRACKING_COLUMNS).eq("id", row_id).execute().data
        current = current_rows[0] if current_rows else None
        patch_version(current, body.xmin, row_id)
        awb = ns["safe_str"](body.awb).upper()
        if current["order_type"] != "NCC" or not awb:
            raise HTTPException(422, "Vận đơn phải gắn với PO NCC và có số AWB.")
        patch = {"awb": awb, "carrier": body.carrier, "bill_note": "Nhập tay",
                 "bill_at": ns["vn_now"]().strftime("%Y-%m-%d %H:%M"),
                 "last_update": ns["datetime"].now().strftime("%d/%m/%Y")}
        status = ns["safe_str"](current["status"])
        if status in ns["BILL_OPEN"] and status not in ns["TRACK_TRANSIT_STATUSES"]:
            patch["status"] = "Shipping"
        changed = db.table("crm_tracking").update(patch).eq("id", row_id).eq("xmin", body.xmin).execute().data
        if not changed:
            raise sku_conflict(row_id)
        ns["_RUN_CACHE"].clear()
        ns["_bump"]("crm_tracking")
        return {"row": db.table("crm_tracking").select(TRACKING_COLUMNS).eq("id", row_id).execute().data[0]}


class RepairLine(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_name: str
    specs: str = ""
    serial_no: str = ""
    qty: FiniteFloat = Field(default=1, gt=0)
    unit: str = "EA"
    supplier: str = ""
    received_on: date
    sent_on: date | None = None
    expected_return_on: date | None = None
    returned_on: date | None = None
    repair_success: bool | None = None
    repair_cost: FiniteFloat | None = Field(default=None, ge=0)
    warranty_required: bool = False
    warranty_months: int = Field(default=0, ge=0, le=120)
    warranty_claim_on: date | None = None
    delivered_on: date | None = None
    delivery_method: str = ""
    return_due_on: date | None = None
    note: str = ""


class RepairGrid(BaseModel):
    model_config = ConfigDict(extra="forbid")
    job_key: str | None = None
    xmin: str | None = Field(default=None, pattern=r"^[0-9]{1,10}$")
    updated_at: datetime | None = None
    item: RepairLine | None = None
    additions: list[RepairLine] = Field(default_factory=list, max_length=500)


@router.get("/repair/projects/{project_key}/jobs")
def repair_jobs(project_key: str, q: str = "", credentials=Security(bearer)):
    with grid_session(credentials, REPAIR, "supabase", "can", "norm_key") as ns:
        stage, warranty = legacy().load_tab(REPAIR_TAB, "repair_stage", "repair_warranty")
        db = ns["supabase"]
        projects = db.table("crm_repair_projects").select("*").eq("project_key", project_key).execute().data
        if not projects:
            raise HTTPException(404, "Không tìm thấy dự án sửa chữa.")
        rows = []
        for offset in range(0, 2**31, 500):
            page = (db.table("crm_repair_jobs").select("*,xmin").eq("project_key", project_key)
                    .order("job_key").range(offset, offset + 499).execute().data or [])
            for row in page:
                if row.get("archived") or (q and not any(
                    ns["norm_key"](q) in ns["norm_key"](row.get(k))
                    for k in ("job_key", "item_name", "specs", "serial_no")
                )):
                    continue
                if not ns["can"]("see_cost"):
                    row.pop("repair_cost", None)
                rows.append({**row, "stage": stage(row), "warranty": warranty(row)})
            if len(page) < 500:
                return {"project": projects[0], "rows": rows}


@router.get("/repair/projects/{project_key}/export")
def export_repair(project_key: str, q: str = "", credentials=Security(bearer)):
    records = repair_jobs(project_key, q, credentials)["rows"]
    fields = ["job_key", "customer", "item_name", "specs", "serial_no", "qty", "unit", "supplier", "stage",
              "received_on", "sent_on", "expected_return_on", "returned_on", "return_due_on", "delivered_on",
              "repair_success", "warranty_required", "warranty_months", "warranty_claim_on", "delivery_method", "note"]
    if any("repair_cost" in row for row in records):
        fields.append("repair_cost")
    return xlsx_report(records, fields, "Repair", "Repair")


@router.get("/repair/projects")
def repair_projects(credentials=Security(bearer)):
    with grid_session(credentials, REPAIR, "fetch_all_rows", "_RUN_CACHE") as ns:
        ns["_RUN_CACHE"].clear()
        can_edit = ns["CURRENT_USER"]["role"] in REPAIR_ROLES
        return {"projects": ns["fetch_all_rows"]("crm_repair_projects"), "can_edit": can_edit,
                "customers": sorted({row["short_name"] for row in ns["fetch_all_rows"]("crm_customers")
                                     if row.get("short_name")}) if can_edit else []}


class CarryoutLine(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_name: str
    serial_no: str = ""
    specs: str = ""
    unit: str = ""
    qty: FiniteFloat
    return_due_on: date | None = None
    source: int = Field(ge=1, le=4)


class CarryoutSave(BaseModel):
    model_config = ConfigDict(extra="forbid")
    received_on: date
    reviewed: bool
    rows: list[CarryoutLine] = Field(min_length=1, max_length=500)


@router.post("/repair/projects/{project_key}/carryout")
def save_carryout(project_key: str, files: list[UploadFile] = File(...),
                  review: str = Form(...), credentials=Security(bearer)):
    """Save reviewed OCR rows with one private Drive image per original document."""
    from carryout_ocr import valid_quantity

    try:
        body = CarryoutSave.model_validate_json(review)
    except ValidationError as exc:
        raise HTTPException(422, "Dữ liệu đối chiếu Carry Out không hợp lệ.") from exc
    if not body.reviewed or not 1 <= len(files) <= 4 or any(line.source > len(files) for line in body.rows):
        raise HTTPException(422, "Cần xác nhận đã đối chiếu và chọn đúng ảnh nguồn cho mỗi dòng.")
    with grid_session(credentials, REPAIR, "supabase", "_raw_supabase", "_PL", "_RUN_CACHE", "_bump",
                      "upload_to_drive_structured", "safe_fname", "vn_now", "datetime") as ns:
        actor = ns["CURRENT_USER"]
        if actor["role"] not in REPAIR_ROLES:
            raise HTTPException(403, "Không có quyền lưu Carry Out.")
        projects = (ns["supabase"].table("crm_repair_projects").select("customer").eq("project_key", project_key)
                    .execute().data)
        if not projects:
            raise HTTPException(404, "Không tìm thấy dự án sửa chữa.")
        customer = projects[0]["customer"]
        validate, = legacy().load_tab(REPAIR_TAB, "validate_repair")
        key = f"SC-{ns['vn_now']():%Y%m%d}-{uuid4().hex[:6].upper()}"
        records = []
        for index, line in enumerate(body.rows, 1):
            name, serial, specs = line.item_name.strip(), line.serial_no.strip(), line.specs.strip()
            if not name or not (serial or specs) or not valid_quantity(line.qty):
                raise HTTPException(422, f"Dòng {index}: thiếu tên, số lượng hợp lệ hoặc serial/quy cách.")
            due = line.return_due_on
            record = {
                "job_key": f"{key}-{index:03d}", "customer": customer, "created_by": actor["username"],
                "item_name": name, "serial_no": serial, "specs": specs, "qty": line.qty,
                "unit": line.unit.strip() or "EA", "supplier": "", "received_on": body.received_on.isoformat(),
                "return_due_on": due.isoformat() if due else None, "repair_cost": 0,
                "warranty_required": False, "warranty_months": 0, "delivery_method": "", "note": "",
            }
            errors = validate(record)
            if due and due < body.received_on:
                errors.append("Hạn trả khách không được trước ngày nhận.")
            if errors:
                raise HTTPException(422, f"Dòng {index}: " + " ".join(errors))
            records.append(record)
        prepared = {}
        limit = 5 * 1024 * 1024
        for index in sorted({line.source for line in body.rows}):
            file = files[index - 1]
            raw = file.file.read(limit + 1)
            if len(raw) > limit:
                raise HTTPException(422, "Mỗi ảnh không quá 5 MB.")
            try:
                with Image.open(BytesIO(raw), formats=("PNG", "JPEG", "WEBP")) as source:
                    image = source.convert("RGB")
                image.thumbnail((1600, 1600))
                buffer = BytesIO()
                image.save(buffer, format="JPEG", quality=88)
                buffer.seek(0)
            except (OSError, Image.DecompressionBombError) as exc:
                raise HTTPException(422, f"Ảnh {index} không đọc được.") from exc
            prepared[index] = (buffer, sha256(raw).hexdigest(), file.filename or f"{index}.jpg")
        images = {}
        for index, (buffer, digest, name) in prepared.items():
            _, file_id = ns["upload_to_drive_structured"](
                buffer, ["GIAO_NHAN", str(body.received_on.year), ns["safe_fname"](customer), key],
                digest[:12] + ".jpg", public=False,
            )
            if not file_id:
                raise HTTPException(503, "Ảnh chưa lưu được lên Drive; chưa ghi phiếu.")
            images[index] = {"file_id": file_id, "file_name": name, "sha256": digest}
        for record, line in zip(records, body.rows, strict=True):
            record["images"] = [images[line.source]]
        with phase_one_transaction(ns) as tx:
            tx.cursor.execute("SELECT customer FROM public.crm_repair_projects WHERE project_key=%s FOR SHARE",
                              (project_key,))
            current = tx.cursor.fetchone()
            if current is None or current["customer"] != customer:
                raise sku_conflict(project_key)
            tx.guard("crm_repair_jobs", "insert", patch=records)
            tx.cursor.execute("SELECT public.crm_save_repair_grid(%s,NULL,NULL,'{}'::jsonb,%s)",
                              (project_key, Json(records)))
            tx.audit("lưu Carry Out", "crm_repair_jobs", f"{project_key} · thêm {len(records)} dòng")
        return {"created": [record["job_key"] for record in records]}


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_name: str = Field(min_length=1, max_length=250)
    customer: str = Field(min_length=1)


class ProjectRename(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_name: str = Field(min_length=1, max_length=250)
    updated_at: datetime


@router.patch("/repair/projects/{project_key}")
def rename_project(project_key: str, body: ProjectRename, credentials=Security(bearer)):
    with grid_session(credentials, REPAIR, "supabase", "datetime", "_RUN_CACHE", "_bump") as ns:
        if ns["CURRENT_USER"]["role"] not in REPAIR_ROLES:
            raise HTTPException(403, "Không có quyền đổi tên dự án.")
        name = body.project_name.strip()
        if not name:
            raise HTTPException(422, "Tên dự án không được trống.")
        patch = {"project_name": name, "updated_at": ns["datetime"].utcnow().isoformat() + "Z"}
        changed = (ns["supabase"].table("crm_repair_projects").update(patch)
                   .eq("project_key", project_key).eq("updated_at", body.updated_at.isoformat()).execute().data)
        if not changed:
            raise sku_conflict(project_key)
        ns["_RUN_CACHE"].clear()
        ns["_bump"]("crm_repair_projects")
        return {"project": changed[0]}


@router.post("/repair/projects/{project_key}/documents")
def attach_project_documents(project_key: str, updated_at: datetime = Form(...),
                             files: list[UploadFile] = File(...), credentials=Security(bearer)):
    """Apply the original dossier attachment, privacy and hash-deduplication rules."""
    if not 1 <= len(files) <= 10:
        raise HTTPException(422, "Chọn tối đa 10 chứng từ.")
    with grid_session(credentials, REPAIR, "supabase", "datetime", "upload_to_drive_structured",
                      "_RUN_CACHE", "_bump") as ns:
        if ns["CURRENT_USER"]["role"] not in REPAIR_ROLES:
            raise HTTPException(403, "Không có quyền lưu chứng từ dự án.")
        db = ns["supabase"]
        rows = db.table("crm_repair_projects").select("documents,updated_at").eq("project_key", project_key).execute().data
        if not rows or datetime.fromisoformat(rows[0]["updated_at"]) != updated_at:
            raise sku_conflict(project_key)
        docs = rows[0]["documents"] or []
        if not isinstance(docs, list):
            docs = []
        hashes = {item.get("sha256") for item in docs if isinstance(item, dict)}
        for offset in range(0, 2**31, 500):
            jobs = (db.table("crm_repair_jobs").select("images,archived").eq("project_key", project_key)
                    .order("job_key").range(offset, offset + 499).execute().data or [])
            for job in jobs:
                if job["archived"]:
                    continue
                images = job.get("images") or []
                if isinstance(images, str):
                    try:
                        images = json.loads(images)
                    except ValueError:
                        continue
                if isinstance(images, list):
                    hashes.update(item.get("sha256") for item in images if isinstance(item, dict))
            if len(jobs) < 500:
                break
        pending = []
        limit = 20 * 1024 * 1024
        for file in files:
            name = file.filename or ""
            ext = name.rsplit(".", 1)[-1].lower()
            if ext not in ("png", "jpg", "jpeg", "webp", "pdf"):
                raise HTTPException(422, "Chọn ảnh hoặc PDF.")
            data = file.file.read(limit + 1)
            if not data or len(data) > limit:
                raise HTTPException(422, "Mỗi chứng từ không quá 20 MB.")
            if ext == "pdf":
                if not data.startswith(b"%PDF-"):
                    raise HTTPException(422, "Tệp PDF không hợp lệ.")
            else:
                try:
                    with Image.open(BytesIO(data), formats=("PNG", "JPEG", "WEBP")) as image:
                        image.verify()
                except (OSError, Image.DecompressionBombError) as exc:
                    raise HTTPException(422, "Ảnh chứng từ không hợp lệ.") from exc
            digest = sha256(data).hexdigest()
            if digest not in hashes:
                pending.append((name, ext, data, digest))
                hashes.add(digest)
        if not pending:
            return {"documents": docs, "added": 0, "updated_at": rows[0]["updated_at"]}
        for name, ext, data, digest in pending:
            _, file_id = ns["upload_to_drive_structured"](
                BytesIO(data), ["GIAO_NHAN", "PROJECTS", project_key], digest[:20] + "." + ext, public=False,
            )
            if not file_id:
                raise HTTPException(503, "Tệp chưa lưu được lên Drive.")
            docs.append({"file_id": file_id, "file_name": name, "sha256": digest})
        patch = {"documents": docs, "updated_at": ns["datetime"].utcnow().isoformat() + "Z"}
        changed = (db.table("crm_repair_projects").update(patch).eq("project_key", project_key)
                   .eq("updated_at", rows[0]["updated_at"]).execute().data)
        if not changed:
            raise sku_conflict(project_key)
        ns["_RUN_CACHE"].clear()
        ns["_bump"]("crm_repair_projects")
        return {"documents": changed[0]["documents"], "added": len(pending), "updated_at": changed[0]["updated_at"]}


@router.post("/repair/projects")
def create_project(body: ProjectCreate, credentials=Security(bearer)):
    """Use the original project identity, customer catalog and insert guardrails."""
    with grid_session(credentials, REPAIR, "supabase", "db_insert", "fetch_all_rows") as ns:
        actor = ns["CURRENT_USER"]
        if actor["role"] not in REPAIR_ROLES:
            raise HTTPException(403, "Không có quyền tạo dự án.")
        title, customer = body.project_name.strip(), body.customer.strip()
        if not title or customer not in {row.get("short_name") for row in ns["fetch_all_rows"]("crm_customers")}:
            raise HTTPException(422, "Nhập tên dự án và chọn khách hàng.")
        project_key = "RP-" + uuid4().hex
        ns["db_insert"]("crm_repair_projects", [dict(project_key=project_key,
            project_name=title, customer=customer, created_by=actor["username"])])
        return {"project_key": project_key}


@router.post("/repair/projects/{project_key}/excel/preview")
def repair_excel(project_key: str, file: UploadFile, credentials=Security(bearer)):
    with grid_session(credentials, REPAIR, "supabase", "can", "norm_key", "parse_date", "io", "pd") as ns:
        if ns["CURRENT_USER"]["role"] not in REPAIR_ROLES:
            raise HTTPException(403, "Không có quyền nhập phiếu.")
        if not (file.filename or "").lower().endswith(".xlsx"):
            raise HTTPException(422, "Chọn tệp Excel .xlsx.")
        projects = ns["supabase"].table("crm_repair_projects").select("customer").eq(
            "project_key", project_key).limit(1).execute().data or []
        if not projects:
            raise HTTPException(404, "Không tìm thấy dự án sửa chữa.")
        content = workbook_bytes(file)
        parser, columns = legacy().load_tab(REPAIR_TAB, "read_repair_excel", "repair_columns")
        fields = [field for field in columns if field != "repair_cost" or ns["can"]("see_cost")]
        try:
            rows = parser(content, fields, projects[0]["customer"])
        except Exception as exc:
            raise HTTPException(422, f"Không đọc được Excel: {exc}") from exc
        if len(rows) > 500:
            raise HTTPException(422, "Mỗi lượt lưu tối đa 500 dòng.")
        return {"rows": rows.to_dict("records")}


@router.post("/repair/carryout/ocr/preview")
def carryout_preview(files: list[UploadFile], credentials=Security(bearer)):
    """Run the original sparse-table, grid fallback and return-deadline parsing."""
    with grid_session(credentials, REPAIR, "find_tesseract", "_ocr_langs", "_ocr_words", "_ocr_grid") as ns:
        if ns["CURRENT_USER"]["role"] not in REPAIR_ROLES:
            raise HTTPException(403, "Không có quyền nhập phiếu Carry Out.")
        from io import BytesIO
        from PIL import Image
        import pytesseract
        from carryout_ocr import extract_deadline, parse_grid, sparse_table

        if not 1 <= len(files) <= 4:
            raise HTTPException(422, "Chọn tối đa 4 ảnh chứng từ.")
        command = ns["find_tesseract"]()
        if not command:
            raise HTTPException(503, "Chưa cài Tesseract.")
        pytesseract.pytesseract.tesseract_cmd = command
        if not {"vie", "eng", "chi_sim"}.issubset(ns["_ocr_langs"]()):
            raise HTTPException(503, "Thiếu gói OCR Việt/Anh/Trung.")
        language = "vie+eng+chi_sim"
        rows = []
        for index, file in enumerate(files, 1):
            content = file.file.read(5 * 1024 * 1024 + 1)
            if len(content) > 5 * 1024 * 1024:
                raise HTTPException(413, "Ảnh vượt 5 MiB.")
            try:
                with Image.open(BytesIO(content)) as source:
                    if source.format not in ("PNG", "JPEG", "WEBP"):
                        raise ValueError("Định dạng ảnh không hợp lệ.")
                    image = source.convert("RGB")
                image.thumbnail((3000, 3000))
                found = sparse_table(image, language)
                if not found:
                    words, horizontal, vertical, height, width = ns["_ocr_words"](image, language)
                    found = parse_grid(ns["_ocr_grid"](words, horizontal, vertical, height, width))
                    due = extract_deadline(pytesseract.image_to_string(
                        image, lang=language, config="--psm 11", timeout=20).splitlines())
                    for row in found:
                        row["return_due_on"] = due.isoformat() if due else ""
            except (OSError, ValueError, RuntimeError, Image.DecompressionBombError) as exc:
                raise HTTPException(422, f"Không đọc được ảnh {index}.") from exc
            if not found:
                raise HTTPException(422, f"Ảnh {index}: chưa nhận ra bảng có tên, SL và serial/quy cách.")
            for row in found:
                row["Ảnh nguồn"] = index
                row.setdefault("ocr_warning", "")
                row.setdefault("unit", "")
                rows.append(row)
        return {"rows": rows}


@router.post("/repair/projects/{project_key}/jobs")
def save_jobs(project_key: str, body: RepairGrid, credentials=Security(bearer)):
    if ((body.job_key is None) != (body.item is None)
            or (body.job_key is None) != (body.xmin is None)
            or (body.item is None and not body.additions)):
        raise HTTPException(422, "Cần phiếu, phiên bản và nội dung sửa, hoặc ít nhất một phiếu mới.")
    with grid_session(credentials, REPAIR, "_PL", "_raw_supabase", "_RUN_CACHE", "_bump", "datetime", "can", "vn_now") as ns:
        actor = ns["CURRENT_USER"]
        if actor["role"] not in REPAIR_ROLES:
            raise HTTPException(403, "Không có quyền lưu phiếu sửa chữa.")
        validate, = legacy().load_tab(REPAIR_TAB, "validate_repair")
        with phase_one_transaction(ns) as tx:
            cur = tx.cursor
            cur.execute("SELECT customer FROM public.crm_repair_projects WHERE project_key = %s FOR SHARE", (project_key,))
            project = cur.fetchone()
            if project is None:
                raise HTTPException(404, "Không tìm thấy dự án sửa chữa.")
            old = None
            if body.job_key is not None:
                cur.execute(
                    "SELECT *, xmin::text AS xmin FROM public.crm_repair_jobs "
                    "WHERE project_key = %s AND job_key = %s AND archived IS NOT TRUE FOR UPDATE",
                    (project_key, body.job_key),
                )
                old = cur.fetchone()
                patch_version(old, body.xmin, body.job_key)
                if old["updated_at"] != body.updated_at:
                    raise sku_conflict(body.job_key, old)
            batch = f"SC-{ns['vn_now']():%Y%m%d}-{uuid4().hex[:6].upper()}"

            def payload(line, key, prior=None):
                if "repair_cost" in line.model_fields_set and not ns["can"]("see_cost"):
                    raise HTTPException(403, "Không có quyền ghi giá sửa.")
                data = line.model_dump(mode="json")
                data.update(customer=project["customer"], job_key=key, created_by=actor["username"])
                data["images"] = (prior.get("images") or []) if prior else []
                if "repair_cost" not in line.model_fields_set:
                    data["repair_cost"] = float(prior["repair_cost"]) if prior and prior["repair_cost"] is not None else 0
                elif data["repair_cost"] is None:
                    data["repair_cost"] = 0
                errors = validate(data)
                if line.return_due_on and line.return_due_on < line.received_on:
                    errors.append("Hạn trả khách không được trước ngày nhận.")
                if errors:
                    raise HTTPException(422, errors)
                return data

            edited = payload(body.item, body.job_key, old) if old else {}
            added = [payload(line, f"{batch}-{i:03d}") for i, line in enumerate(body.additions, 1)]
            if old:
                tx.guard("crm_repair_jobs", "update", [old], edited)
            if added:
                tx.guard("crm_repair_jobs", "insert", patch=added)
            cur.execute("SELECT public.crm_save_repair_grid(%s,%s,%s,%s,%s)",
                        (project_key, body.job_key, body.updated_at if old else None, Json(edited), Json(added)))
            tx.audit("lưu bảng Repair", "crm_repair_jobs",
                     f"{project_key} · {body.job_key or 'phiếu mới'} · thêm {len(added)} dòng")
        return {"ok": True, "job_key": body.job_key, "created": [row["job_key"] for row in added]}


class DeliveryLine(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: int
    xmin: str = Field(pattern=r"^[0-9]{1,10}$")
    qty: FiniteFloat = Field(gt=0)


class DeliveryBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation_id: UUID
    customer: str
    day: date
    lines: list[DeliveryLine] = Field(min_length=1, max_length=500)
    qc_override: bool = False
    urgent: bool = False


class FollowDeadline(BaseModel):
    model_config = ConfigDict(extra="forbid")
    xmin: str = Field(pattern=r"^[0-9]{1,10}$")
    deadline: date
    reason: str = Field(min_length=1, max_length=1000)


class ShipmentItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    supplier_order_id: int
    qty: FiniteFloat = Field(gt=0)


class ShipmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    carrier: str = Field(min_length=1, max_length=200)
    bill_no: str = Field(min_length=1, max_length=200)
    dispatched_on: date
    eta: date | None = None
    confirmed: bool
    lines: list[ShipmentItem] = Field(min_length=1, max_length=500)


class ShipmentReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: int
    received_qty: FiniteFloat = Field(ge=0)
    received_on: date


class ShipmentChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    xmin: str = Field(pattern=r"^[0-9]{1,10}$")
    phase: Literal["In transit", "Customs pending", "Customs clearance"]
    customs_provider: str | None = None
    invoice_no: str | None = None
    invoice_date: date | None = None
    note: str | None = None
    eta: date | None = None
    confirmed: bool
    receipts: list[ShipmentReceipt] = Field(default_factory=list, max_length=500)


@router.get("/tracking/shipments")
def shipments(q: str = "", credentials=Security(bearer)):
    with grid_session(credentials, TRACKING, "supabase", "norm_key", "shipment_available") as ns:
        norm = ns["norm_key"]
        term = norm(q)
        lines = fresh_rows(ns, "crm_shipment_lines")
        orders = fresh_rows(ns, "db_supplier_orders")
        safe_fields = ("id", "po_number", "customer_po", "supplier", "item_code", "item_name", "specs",
                       "qty", "qty_received", "has_logo", "customs_method")
        order_by_id = {row["id"]: {key: row.get(key) for key in safe_fields} for row in orders}
        available = ns["shipment_available"](orders, lines)
        linked = {}
        for row in lines:
            linked.setdefault(row["shipment_id"], []).append({**row, "order": order_by_id.get(row["supplier_order_id"])})
        rows = []
        for shipment in fresh_rows(ns, "crm_shipments"):
            items = linked.get(shipment["id"], [])
            candidates = [shipment, *(item["order"] or {} for item in items)]
            if not term or any(term in norm(value) for row in candidates for value in row.values()):
                rows.append({**shipment, "lines": items})
        candidates = [{**order_by_id[key], "available": qty} for key, qty in available.items()
                      if qty > 0 and (not term or any(term in norm(value) for value in order_by_id[key].values()))]
        return {"rows": rows, "available_items": candidates}


def save_shipment_rpc(tx, actor, shipment_id, version, meta, lines, receipts):
    try:
        tx.cursor.execute("SELECT public.crm_save_shipment(%s,%s,%s,%s,%s,%s) AS result",
                          (shipment_id, version, Json(meta), Json(lines), Json(receipts), actor))
    except DatabaseError as exc:
        if exc.pgcode == "P0001":
            raise HTTPException(422, exc.diag.message_primary) from exc
        raise
    result = tx.cursor.fetchone()["result"]
    tx.cursor.execute("SELECT xmin::text AS xmin FROM public.crm_shipments WHERE id=%s", (result["id"],))
    tx.touched.update(("crm_shipments", "crm_shipment_lines", "db_supplier_orders", "crm_tracking", "crm_progress_events"))
    return {**result, "xmin": tx.cursor.fetchone()["xmin"]}


@router.post("/tracking/shipments")
def create_shipment(body: ShipmentCreate, credentials=Security(bearer)):
    if not body.confirmed or len({line.supplier_order_id for line in body.lines}) != len(body.lines):
        raise HTTPException(422, "Cần xác nhận và chọn các dòng PO NCC khác nhau.")
    with grid_session(credentials, TRACKING, "_raw_supabase", "_PL", "_RUN_CACHE", "_bump") as ns:
        meta = body.model_dump(mode="json", include={"carrier", "bill_no", "dispatched_on", "eta"})
        with phase_one_transaction(ns) as tx:
            result = save_shipment_rpc(tx, ns["CURRENT_USER"]["username"], None, None, meta,
                                       [line.model_dump() for line in body.lines], [])
        return {"shipment": result}


@router.patch("/tracking/shipments/{shipment_id}")
def update_shipment(shipment_id: int, body: ShipmentChange, credentials=Security(bearer)):
    if not body.confirmed or len({line.id for line in body.receipts}) != len(body.receipts):
        raise HTTPException(422, "Cần xác nhận và chọn các dòng kiện khác nhau.")
    with grid_session(credentials, TRACKING, "_raw_supabase", "_PL", "_RUN_CACHE", "_bump") as ns:
        with phase_one_transaction(ns) as tx:
            tx.cursor.execute("SELECT version,xmin::text AS xmin FROM public.crm_shipments WHERE id=%s FOR UPDATE",
                              (shipment_id,))
            row = tx.cursor.fetchone()
            patch_version(row, body.xmin, shipment_id)
            meta = body.model_dump(mode="json", exclude={"xmin", "phase", "confirmed", "receipts"}, exclude_none=True)
            meta["status"] = body.phase
            result = save_shipment_rpc(tx, ns["CURRENT_USER"]["username"], shipment_id, row["version"], meta,
                                       [], [line.model_dump(mode="json") for line in body.receipts])
        return {"shipment": result}


def tracking_customers(ns):
    assignments = fresh_rows(ns, "crm_sales_assignments")
    allowed = ns["my_customers"](ns["sales_periods"](assignments), ns["CURRENT_USER"]["username"])
    return {str(customer).strip().casefold() for customer in allowed}


@router.get("/tracking/delivery-lines")
def delivery_lines(customer: str, credentials=Security(bearer)):
    from delivery_batch import remaining

    with grid_session(credentials, TRACKING, "supabase", "my_customers", "sales_periods") as ns:
        actor = ns["CURRENT_USER"]
        if actor["role"] == "Sales" and customer.strip().casefold() not in tracking_customers(ns):
            raise HTTPException(403, "Khách hàng chưa được phân công.")
        result = []
        for row in fresh_rows(ns, "crm_po_follow"):
            if row.get("customer") == customer:
                result.append({key: row.get(key) for key in (
                    "id", "xmin", "po_no", "item_code", "item_name", "qty", "delivered_qty", "deadline", "status"
                )} | {"remaining": remaining(row)})
        return {"rows": result}


@router.patch("/tracking/delivery-lines/{row_id}/deadline")
def reschedule_delivery_line(row_id: int, body: FollowDeadline, credentials=Security(bearer)):
    """Run the original progress rescheduling RPC while holding the versioned row."""
    with grid_session(credentials, TRACKING, "my_customers", "sales_periods", "_raw_supabase", "_PL",
                      "_RUN_CACHE", "_bump", "safe_str") as ns:
        actor = ns["CURRENT_USER"]
        allowed = tracking_customers(ns) if actor["role"] == "Sales" else None
        with phase_one_transaction(ns) as tx:
            cur = tx.cursor
            cur.execute("SELECT customer,status,xmin::text AS xmin FROM public.crm_po_follow WHERE id=%s FOR UPDATE",
                        (row_id,))
            row = cur.fetchone()
            patch_version(row, body.xmin, row_id)
            if allowed is not None and str(row["customer"]).strip().casefold() not in allowed:
                raise HTTPException(403, "Khách hàng chưa được phân công.")
            try:
                cur.execute("SELECT public.crm_update_progress('follow',%s,'reschedule',%s,%s,%s,'',%s)",
                            (row_id, body.deadline, body.reason.strip(), actor["username"], ns["safe_str"](row["status"])))
            except DatabaseError as exc:
                if exc.pgcode == "P0001":
                    raise HTTPException(422, exc.diag.message_primary) from exc
                raise
            cur.execute("SELECT xmin::text AS xmin,deadline FROM public.crm_po_follow WHERE id=%s", (row_id,))
            result = cur.fetchone()
            tx.touched.update(("crm_po_follow", "crm_progress_events"))
        return {"id": row_id, **result}


@router.post("/tracking/deliveries")
def create_delivery(body: DeliveryBatch, credentials=Security(bearer)):
    """Apply a batch to the exact selected lines and an already linked signed proof."""
    from delivery_batch import plan, prepare
    from erp_stock import issue_check

    picks = {line.id: line.qty for line in body.lines}
    if len(picks) != len(body.lines):
        raise HTTPException(422, "Trùng dòng hàng trong đợt giao.")
    with grid_session(credentials, TRACKING, "_raw_supabase", "_PL", "_RUN_CACHE", "_bump",
                      "_sha", "clear_data_cache", "qc_block", "po_entity", "po_key", "vn_now",
                      "stock_now", "stock_setting_mode") as ns:
        actor = ns["CURRENT_USER"]
        if actor["role"] not in ("Giám đốc", "Sales", "Kế toán"):
            raise HTTPException(403, "Không có quyền tạo đợt giao.")
        if body.day > ns["vn_now"]().date():
            raise HTTPException(422, "Ngày giao không được ở tương lai.")
        ns["_RUN_CACHE"].clear()
        customer = body.customer.strip()
        doc_no = f"GH-{body.operation_id}"
        with phase_one_transaction(ns) as tx:
            cur = tx.cursor
            cur.execute("SELECT id, xmin::text AS xmin FROM public.crm_po_follow WHERE id = ANY(%s) FOR UPDATE", (list(picks),))
            versions = {row["id"]: row for row in cur.fetchall()}
            for line in body.lines:
                patch_version(versions.get(line.id), line.xmin, line.id)
            cur.execute("SELECT public.crm_atomic_replace('delivery','ALL',%s)->'snapshot' AS snapshot", (tx.generation,))
            snapshot = cur.fetchone()["snapshot"]
            lines = plan(snapshot["crm_po_follow"], customer, picks)
            positions = {row["po_no"] for row in lines}
            supplier_orders = fresh_rows(ns, "db_supplier_orders")
            if not body.qc_override and any(ns["qc_block"](po, supplier_orders) for po in positions):
                raise HTTPException(422, "Hàng chưa QC đạt. Cần xác nhận đã kiểm tra và vẫn giao.")
            orders = [row for row in fresh_rows(ns, "db_customer_orders") if row.get("customer") == customer]
            entities = {ns["po_entity"](po, orders) for po in positions}
            if len(entities) != 1 or not next(iter(entities)):
                raise HTTPException(422, "PO không cùng pháp nhân hoặc thiếu thông tin pháp nhân.")
            balance, key_for = ns["stock_now"]()
            level, shortages = issue_check(balance, [
                dict(customer=customer, item_code=row["item_code"], qty=float(row["qty"])) for row in lines
            ], key_for, ns["stock_setting_mode"]())
            if level == "block":
                raise HTTPException(422, "Số lượng giao vượt tồn kho.")
            cur.execute(
                "SELECT po_no,entity,folder_id,file_id,orig_name FROM public.crm_documents "
                "WHERE doc_no=%s AND customer=%s AND doc_type='Biên bản giao hàng' "
                "AND deleted IS NOT TRUE AND purged IS NOT TRUE ORDER BY id FOR SHARE",
                (doc_no, customer),
            )
            docs = cur.fetchall()
            linked = {ns["po_key"](po) for doc in docs for po in re.split(r"[;,]", doc["po_no"] or "") if po.strip()}
            if (not docs or not {ns["po_key"](po) for po in positions}.issubset(linked)
                    or any(not doc["folder_id"] or not doc["file_id"] or not doc["orig_name"]
                           or doc["entity"] not in entities for doc in docs)):
                raise HTTPException(422, "Chưa có biên bản giao đã ký đủ cho các PO đã chọn.")
            folder = "https://drive.google.com/drive/folders/" + docs[0]["folder_id"]
            names = ", ".join(doc["orig_name"] for doc in docs)
            after, lines = prepare(snapshot, customer, picks, body.day.isoformat(), actor["username"], folder, names, body.urgent)
            session_hash = ns["_sha"](credentials.credentials)
            cur.execute("SELECT set_config('request.headers', %s, true)", (Json({
                "x-crm-recovery-generation": tx.generation, "x-crm-session-hash": session_hash,
            }),))
            try:
                cur.execute("SELECT public.crm_delivery_batch_apply(%s,%s,%s,%s,%s,%s::uuid,%s,%s,%s) AS result",
                            (customer, body.day, tx.generation, Json(snapshot), Json(after), str(body.operation_id),
                             actor["username"], session_hash, doc_no))
            except DatabaseError as exc:
                if exc.pgcode == "P0001":
                    message = exc.diag.message_primary or ""
                    if any(term in message.lower() for term in ("stale", "conflict")):
                        raise sku_conflict(str(body.operation_id)) from exc
                    if "session" in message.lower() or "assigned" in message.lower():
                        raise HTTPException(403, "Phiên hoặc quyền giao hàng không hợp lệ.") from exc
                    raise HTTPException(422, message) from exc
                raise
            result = cur.fetchone()["result"]
            if not isinstance(result, dict) or not result.get("ok"):
                raise HTTPException(422, "Không xác minh được giao dịch tạo đợt giao.")
            cur.execute("SELECT xmin::text AS xmin FROM public.crm_delivery_batches WHERE id=%s::uuid",
                        (str(body.operation_id),))
            version = cur.fetchone()["xmin"]
        ns["clear_data_cache"]()
        return {"result": result, "xmin": version, "lines": [{key: value for key, value in line.items() if key != "amount"}
                                             for line in lines], "stock_warnings": shortages}


@router.get("/tracking/deliveries")
def delivery_batches(credentials=Security(bearer)):
    with grid_session(credentials, TRACKING, "supabase", "my_customers", "sales_periods") as ns:
        actor = ns["CURRENT_USER"]
        db = ns["supabase"]
        query = db.table("crm_delivery_batches").select(
            "id,xmin,customer,actor,delivered_on,proof_doc,reversed_at,reversed_by"
        ).order("created_at", desc=True)
        allowed = None
        if actor["role"] == "Sales":
            periods = ns["sales_periods"](fresh_rows(ns, "crm_sales_assignments"))
            allowed = {str(name).strip().casefold() for name in ns["my_customers"](periods, actor["username"])}
        rows = []
        for offset in range(0, 2**31, 500):
            page = query.range(offset, offset + 499).execute().data or []
            rows.extend(row for row in page if allowed is None or str(row["customer"]).strip().casefold() in allowed)
            if len(page) < 500:
                return {"rows": rows}


class ReverseDelivery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation_id: UUID
    base_version: str = Field(pattern=r"^[0-9]{1,10}$")
    password: str


@router.post("/tracking/deliveries/{batch_id}/reverse")
def reverse_delivery(batch_id: UUID, body: ReverseDelivery, credentials=Security(bearer)):
    with grid_session(credentials, TRACKING, "_raw_supabase", "_PL", "_RUN_CACHE", "_bump",
                      "verify_password", "_sha", "clear_data_cache") as ns:
        if ns["CURRENT_USER"]["role"] != "Giám đốc" or not ns["verify_password"](body.password):
            raise HTTPException(403, "Cần Giám đốc xác nhận mật khẩu.")
        with phase_one_transaction(ns) as tx:
            cur = tx.cursor
            cur.execute(
                "SELECT xmin::text AS xmin, reverse_operation::text FROM public.crm_delivery_batches "
                "WHERE id = %s::uuid FOR UPDATE", (str(batch_id),),
            )
            batch = cur.fetchone()
            if batch is None or batch["reverse_operation"] != str(body.operation_id):
                patch_version(batch, body.base_version, str(batch_id))
            session_hash = ns["_sha"](credentials.credentials)
            cur.execute("SELECT set_config('request.headers', %s, true)", (Json({
                "x-crm-recovery-generation": tx.generation, "x-crm-session-hash": session_hash,
            }),))
            try:
                cur.execute("SELECT public.crm_delivery_batch_reverse(%s::uuid,%s::uuid,%s,%s,%s) AS result",
                            (str(batch_id), str(body.operation_id), tx.generation,
                             ns["CURRENT_USER"]["username"], session_hash))
            except DatabaseError as exc:
                if exc.pgcode == "P0001":
                    message = exc.diag.message_primary or ""
                    if any(term in message.lower() for term in ("already reversed", "later delivery", "stale", "conflict")):
                        raise sku_conflict(str(batch_id), batch) from exc
                    raise HTTPException(422, message) from exc
                raise
            result = cur.fetchone()["result"]
            if not isinstance(result, dict) or not result.get("ok"):
                raise HTTPException(422, "Không xác minh được giao dịch đảo đợt giao.")
        ns["clear_data_cache"]()
        return result

@router.get("/tracking/handover/draft")
def handover_draft(po: str, day: date, format: Literal["xlsx", "pdf"] = "xlsx",
                   credentials=Security(bearer)):
    """Render the original handover template for a PO before filing or signing."""
    return build_handover(po, day, format, credentials)


class PrintHandover(BaseModel):
    model_config = ConfigDict(extra="forbid")
    po: str
    day: date


@router.post("/tracking/handover/print")
def issue_print_handover(body: PrintHandover, credentials=Security(bearer)):
    with grid_session(credentials, TRACKING, "handover_number_lock", "HandoverLockBusy") as ns:
        try:
            with ns["handover_number_lock"]():
                return build_handover(body.po, body.day, "pdf", credentials, issue=True)
        except ns["HandoverLockBusy"] as exc:
            raise sku_conflict("handover") from exc


def build_handover(po, day, format, credentials, *, issue=False):
    with grid_session(credentials, TRACKING, "po_key", "po_entity", "bbgh_lines_from_po",
                      "build_bbgh_wb", "xlsx_to_pdf", "my_customers",
                      "sales_periods", "safe_str", "qc_block", "bbgh_number", "DOC_TABLE",
                      "doc_link_po") as ns:
        key = ns["po_key"](po)
        if not key:
            raise HTTPException(422, "Chọn PO khách.")
        normalize = ns["po_key"]
        follow = [row for row in fresh_rows(ns, "crm_po_follow") if normalize(row.get("po_no")) == key]
        orders = [row for row in fresh_rows(ns, "db_customer_orders") if normalize(row.get("po_number")) == key]
        customers = {row.get("customer") for row in follow + orders if row.get("customer")}
        if len(customers) != 1:
            raise HTTPException(422, "PO thiếu khách hàng hoặc trùng giữa nhiều khách.")
        customer = next(iter(customers))
        if ns["CURRENT_USER"]["role"] == "Sales" and customer.strip().casefold() not in tracking_customers(ns):
            raise HTTPException(403, "Khách hàng chưa được phân công.")
        if ns["qc_block"](po, fresh_rows(ns, "db_supplier_orders")):
            raise HTTPException(422, "Hàng chưa QC đạt. Dùng luồng xác nhận QC trước khi in.")
        entity = ns["po_entity"](po, orders)
        lines = ns["bbgh_lines_from_po"](po, follow, orders)
        if not entity or not lines:
            raise HTTPException(422, "PO thiếu pháp nhân hoặc dòng hàng.")
        customer_row = ns["supabase"].table("crm_customers").select(
            "vn_name,eng_name,address_1,contact_person,phone").eq("short_name", customer).limit(1).execute().data
        contact = customer_row[0] if customer_row else {}
        number = "Bản nháp"
        if issue:
            number = ns["bbgh_number"](entity, day, fresh_rows(ns, ns["DOC_TABLE"]))
        info = dict(no=number, date=day, entity=entity, seller=entity, po=po,
                    customer=contact.get("vn_name") or contact.get("eng_name") or customer,
                    cust_addr=contact.get("address_1"), place=contact.get("address_1"),
                    receiver=contact.get("contact_person"), phone=contact.get("phone"))
        # The original workbook writes these cells as text. Escape formula prefixes on document input.
        for row in [info, *lines]:
            for field, value in row.items():
                if isinstance(value, str) and value.startswith("="):
                    row[field] = "'" + value
        workbook = ns["build_bbgh_wb"](info, lines)
        if format == "pdf":
            pdf = ns["xlsx_to_pdf"](workbook)
            if not pdf:
                from handover_pdf import handover_pdf

                pdf = handover_pdf(workbook)
            if issue:
                from types import SimpleNamespace

                file = SimpleNamespace(name=f"{number}.pdf", getvalue=lambda: pdf)
                ok, error = ns["doc_link_po"]([po], [file], "Biên bản giao hàng (bản in)", customer,
                                              number, day, entity=entity,
                                              note=f"Bản in chưa ký · {len(lines)} dòng hàng")
                if not ok:
                    raise HTTPException(503, error or "Chưa lưu được bản in.")
                return Response(pdf, media_type="application/pdf",
                                headers={"Content-Disposition": f'attachment; filename="{number}.pdf"'})
            return Response(pdf, media_type="application/pdf",
                            headers={"Content-Disposition": 'attachment; filename="BBGH-nhap.pdf"'})
        return Response(workbook, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": 'attachment; filename="BBGH-nhap.xlsx"'})

@router.get("/tracking/handover/signed")
def signed_handovers(po: str, credentials=Security(bearer)):
    """List live signed delivery proofs using the original PO/document association."""
    with grid_session(credentials, TRACKING, "doc_pos", "po_key", "is_true", "my_customers",
                      "sales_periods", "DOC_TABLE") as ns:
        key = ns["po_key"](po)
        if not key:
            raise HTTPException(422, "Chọn PO khách.")
        return {"documents": [
            {field: row.get(field) for field in ("id", "doc_no", "orig_name", "doc_date")}
            for row in signed_handover_rows(ns, key)
        ]}


@router.post("/tracking/handover/signed")
def upload_signed_handover(file: UploadFile, po: str = Form(...), operation_id: UUID = Form(...),
                           day: date = Form(...), credentials=Security(bearer)):
    """Register one signed delivery proof using the original private Drive filing path."""
    limit = 20 * 1024 * 1024
    name = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
    data = file.file.read(limit + 1)
    if not data or len(data) > limit:
        raise HTTPException(422, "Chọn biên bản đã ký, tối đa 20 MB.")
    if not (data.startswith(b"%PDF-") and name.lower().endswith(".pdf")):
        try:
            with Image.open(BytesIO(data), formats=("PNG", "JPEG", "WEBP")) as image:
                image.verify()
        except (OSError, Image.DecompressionBombError) as exc:
            raise HTTPException(422, "Biên bản ký phải là ảnh hoặc PDF.") from exc
    with grid_session(credentials, TRACKING, "po_key", "po_entity", "my_customers", "sales_periods", "DOC_TABLE",
                      "doc_file_name", "doc_folder", "doc_sha", "doc_pos", "is_true", "drive_upload_private",
                      "vn_now", "db_insert", "trash_drive_files") as ns:
        key = ns["po_key"](po)
        orders = [row for row in fresh_rows(ns, "db_customer_orders") if key and ns["po_key"](row["po_number"]) == key]
        identities = {(row["po_number"], row["customer"]) for row in orders}
        if len(identities) != 1:
            raise HTTPException(422, "PO thiếu khách hàng hoặc trùng giữa nhiều khách.")
        po, customer = identities.pop()
        if not customer:
            raise HTTPException(422, "PO thiếu khách hàng.")
        actor = ns["CURRENT_USER"]
        if actor["role"] == "Sales" and customer.strip().casefold() not in tracking_customers(ns):
            raise HTTPException(403, "Khách hàng chưa được phân công.")
        entity = ns["po_entity"](po, orders)
        if not entity or day > ns["vn_now"]().date():
            raise HTTPException(422, "Cần xác định pháp nhân và ngày giao hợp lệ.")
        doc_no = f"GH-{operation_id}"
        doc_type = "Biên bản giao hàng"
        digest = ns["doc_sha"](data)
        db = ns["supabase"]
        table = ns["DOC_TABLE"]
        matches = db.table(table).select("id,doc_no,doc_type,customer,po_no,deleted,purged").eq("sha256", digest).execute().data
        for old in matches:
            if ns["is_true"](old["purged"]):
                continue
            if (old["doc_no"], old["doc_type"], old["customer"]) == (doc_no, doc_type, customer) and key in ns["doc_pos"](old) and not ns["is_true"](old["deleted"]):
                return {"doc_no": doc_no, "id": old["id"], "duplicate": True}
            raise HTTPException(409, "Tệp này đã có trong kho chứng từ. Tải lại danh sách trước khi tiếp tục.")
        doc_date = day.strftime("%d/%m/%Y")
        final_name = ns["doc_file_name"](doc_type, doc_no, doc_date, name)
        file_id, folder = ns["drive_upload_private"](data, ns["doc_folder"](entity, customer, po, doc_date), final_name)
        if not file_id:
            raise HTTPException(503, "Không tải được biên bản lên Drive.")
        record = dict(doc_type=doc_type, doc_no=doc_no, doc_date=doc_date, entity=entity, customer=customer,
                      po_no=po, amount=0, note="", file_name=final_name, orig_name=name, file_id=file_id,
                      folder_id=folder, sha256=digest, size_kb=round(len(data) / 1024, 1),
                      uploaded_by=actor["username"], uploaded_at=ns["vn_now"]().strftime("%Y-%m-%d %H:%M"), deleted=False)
        try:
            inserted = ns["db_insert"](table, [record]).data
        except Exception:
            existing = db.table(table).select("id").eq("file_id", file_id).limit(1).execute().data
            if existing:
                return {"doc_no": doc_no, "id": existing[0]["id"], "duplicate": False}
            ns["trash_drive_files"]([file_id])
            raise
        return {"doc_no": doc_no, "id": inserted[0]["id"], "duplicate": False}


def signed_handover_rows(ns, po_key, document_id=None):
    query = ns["supabase"].table(ns["DOC_TABLE"]).select(
        "id,doc_no,orig_name,doc_date,po_no,customer,file_id,sha256,deleted,purged").eq(
        "doc_type", "Biên bản giao hàng")
    if document_id is not None:
        query = query.eq("id", document_id)
    allowed = tracking_customers(ns) if ns["CURRENT_USER"]["role"] == "Sales" else None
    match = []
    for offset in range(0, 2**31, 500):
        rows = query.order("id").range(offset, offset + 499).execute().data or []
        match.extend(row for row in rows if row.get("file_id") and po_key in ns["doc_pos"](row)
                     and not ns["is_true"](row.get("deleted")) and not ns["is_true"](row.get("purged"))
                     and (allowed is None or str(row.get("customer") or "").strip().casefold() in allowed))
        if len(rows) < 500:
            return match


@router.get("/tracking/handover/signed/{document_id}")
def download_signed_handover(document_id: int, po: str, credentials=Security(bearer)):
    from urllib.parse import quote

    with grid_session(credentials, TRACKING, "doc_pos", "po_key", "is_true", "my_customers",
                      "sales_periods", "DOC_TABLE", "doc_get") as ns:
        matches = signed_handover_rows(ns, ns["po_key"](po), document_id)
        if not matches:
            raise HTTPException(404, "Không tìm thấy biên bản đã ký cho PO này.")
        doc = matches[0]
        content, integrity = ns["doc_get"](doc)
        if content is None:
            raise HTTPException(503, "Không tải được biên bản đã ký từ Drive.")
        if integrity != "OK":
            raise HTTPException(422, "Nội dung trên Drive khác mã kiểm tra của chứng từ.")
        name = str(doc["orig_name"] or "bien-ban-da-ky").replace("\\", "/").rsplit("/", 1)[-1]
        data = content
        return Response(data, media_type="application/pdf" if data.startswith(b"%PDF-") else "application/octet-stream",
                        headers={"Content-Disposition": "attachment; filename*=UTF-8''" + quote(name, safe="")})


@router.get("/tracking/customs/ecus")
def list_ecus(credentials=Security(bearer)):
    """Return the original ECUS list under the same Invoice(HQ) permission as the legacy tab."""
    with grid_session(credentials, TRACKING, "decl_rows") as ns:
        if "Invoice(HQ)" not in ns["ROLE_PAGES"].get(ns["CURRENT_USER"]["role"], ()):
            raise HTTPException(403, "Không có quyền xem tờ khai Hải quan.")
        rows = ns["decl_rows"]()
        if rows is None:
            raise HTTPException(503, "Không đọc được danh sách tờ khai Hải quan.")
        return {"rows": rows}


def ecus_snapshot(tx, declaration):
    tx.cursor.execute("SELECT public.crm_atomic_replace('customs',%s,%s)->'snapshot' AS snapshot",
                      (declaration, tx.generation))
    return tx.cursor.fetchone()["snapshot"]


def ecus_version(snapshot):
    return sha256(json.dumps(snapshot, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def apply_ecus_snapshot(tx, ns, credentials, declaration, snapshot, after):
    cur = tx.cursor
    cur.execute("SELECT set_config('request.headers',%s,true)", (Json({
        "x-crm-recovery-generation": tx.generation, "x-crm-session-hash": ns["_sha"](credentials.credentials),
    }),))
    try:
        cur.execute("SELECT public.crm_atomic_replace('customs',%s,%s,%s,%s,%s::uuid,%s) AS result",
                    (declaration, tx.generation, Json(snapshot), Json(after), str(uuid4()),
                     ns["CURRENT_USER"]["username"]))
    except DatabaseError as exc:
        if exc.pgcode == "P0001":
            message = exc.diag.message_primary or ""
            if "stale" in message.lower():
                raise sku_conflict(declaration) from exc
            raise HTTPException(422, message) from exc
        raise
    tx.touched.update(after)
    return cur.fetchone()["result"]


@router.get("/tracking/customs/ecus/version")
def customs_version(declaration: str, credentials=Security(bearer)):
    with grid_session(credentials, TRACKING, "_raw_supabase", "_PL", "_RUN_CACHE", "_bump") as ns:
        if "Invoice(HQ)" not in ns["ROLE_PAGES"].get(ns["CURRENT_USER"]["role"], ()):
            raise HTTPException(403, "Không có quyền Hải quan.")
        with phase_one_transaction(ns) as tx:
            snapshot = ecus_snapshot(tx, declaration.strip())
        return {"version": ecus_version(snapshot), "exists": bool(snapshot["crm_customs_decl"])}


class EcusClearance(BaseModel):
    model_config = ConfigDict(extra="forbid")
    declaration: str = Field(min_length=1, max_length=100)
    version: str = Field(pattern=r"^[0-9a-f]{64}$")
    release_on: date


class DeclaredPrice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    po: str = Field(min_length=1, max_length=160)
    profit: FiniteFloat = Field(ge=0, le=90)
    version: str = Field(pattern=r"^[0-9a-f]{64}$")


def declared_price(po, profit, credentials, expected=None):
    from decimal import Decimal
    from erp_customs_profit import saved_rates, _ov
    from erp_customs_valuation import SAVE_FIELDS, quick_rows

    with grid_session(credentials, TRACKING, "_raw_supabase", "_PL", "_RUN_CACHE", "_bump", "can", "my_customers", "sales_periods") as ns:
        if ("Invoice(HQ)" not in ns["ROLE_PAGES"].get(ns["CURRENT_USER"]["role"], ())
                or not (ns["can"]("see_cost") and ns["can"]("see_price"))):
            raise HTTPException(403, "Không có quyền xem giá và giá vốn Hải quan.")
        with phase_one_transaction(ns) as tx:
            cur = tx.cursor
            if expected is not None:
                cur.execute("LOCK TABLE public.db_supplier_orders, public.crm_shared_history, "
                            "public.crm_customs_valuation_batches, public.crm_customs_valuation_lines "
                            "IN SHARE ROW EXCLUSIVE MODE")
            cur.execute("SELECT to_jsonb(o) AS data FROM public.db_supplier_orders o WHERE lower(po_number)=lower(%s) ORDER BY id", (po.strip(),))
            orders = [row["data"] for row in cur.fetchall()]
            if not orders or len({(row["po_number"], row["supplier"]) for row in orders}) != 1:
                raise HTTPException(422, "Cần một PO NCC có danh sách dòng hợp lệ.")
            if ns["CURRENT_USER"]["role"] == "Sales":
                allowed = tracking_customers(ns)
                if any(str(row.get("customer") or "").strip().casefold() not in allowed for row in orders):
                    raise HTTPException(403, "Khách hàng chưa được phân công.")
            po = orders[0]["po_number"]
            cur.execute("SELECT to_jsonb(h) AS data FROM public.crm_shared_history h WHERE "
                        "customer=ANY(%s) AND quote_no=ANY(%s) ORDER BY id",
                        (list({row["customer"] for row in orders}), list({row["customer_po"] for row in orders})))
            history = [row["data"] for row in cur.fetchall()]
            cur.execute("SELECT to_jsonb(l) AS data FROM public.crm_customs_valuation_lines l WHERE supplier_po=%s ORDER BY id", (po,))
            prior = [row["data"] for row in cur.fetchall()]
            cur.execute("SELECT to_jsonb(b) AS data FROM public.crm_customs_valuation_batches b WHERE batch_code=%s", ("HQ-"+po,))
            batch = cur.fetchone()
            version = ecus_version([orders, history, prior, batch])
            if expected is not None and expected != version:
                raise sku_conflict(po)
            taxes = {key[2]: _ov(value) for key, value in saved_rates(prior).items() if len(key) == 3}
            pct = Decimal(100) - Decimal(str(profit))
            rows = quick_rows(orders, po.casefold(), pct, history, taxes)
            if expected is None:
                return {"po": po, "version": version, "rows": rows}
            if not rows or any(row["declaration_unit"] is None for row in rows):
                raise HTTPException(422, "PO khách thiếu bảng chi phí để tính giá khai.")
            items = [{key: row[key] for key in SAVE_FIELDS} for row in rows]
            try:
                cur.execute("SELECT public.crm_tracking_save_declared_price(%s,%s,%s,%s) AS code",
                            (po, ns["CURRENT_USER"]["username"], pct, Json(items)))
            except DatabaseError as exc:
                if exc.pgcode == "P0001":
                    raise HTTPException(422, exc.diag.message_primary) from exc
                raise
            code = cur.fetchone()["code"]
            tx.touched.update(("crm_customs_valuation_batches", "crm_customs_valuation_lines", "crm_customs_valuation_audit"))
        return {"code": code, "lines": len(rows)}


@router.get("/tracking/customs/valuation")
def preview_declared_price(po: str, profit: float = 5, credentials=Security(bearer)):
    if not 0 <= profit <= 90:
        raise HTTPException(422, "% lãi phải từ 0 đến 90.")
    return declared_price(po, profit, credentials)


@router.post("/tracking/customs/valuation")
def save_declared_price(body: DeclaredPrice, credentials=Security(bearer)):
    return declared_price(body.po, body.profit, credentials, body.version)


def release_ecus_invoices(tx, ns, declaration):
    supplier_pos = ns["import_decl_pos"]([declaration])
    if not supplier_pos:
        return 0
    cur = tx.cursor
    cur.execute("SELECT * FROM public.db_supplier_orders")
    links = ns["ncc_links"](cur.fetchall())
    linked = {(links[po][0], links[po][1].strip().casefold()) for po in supplier_pos
              if po in links and links[po][0] and links[po][1]}
    if not linked:
        return 0
    cur.execute("SELECT * FROM public.crm_tracking WHERE order_type='NCC'")
    tracking = cur.fetchall()
    cur.execute("SELECT kind,supplier_pos FROM public.crm_customs_decl WHERE kind='IMP'")
    imports = ns["import_decl_pos"](cur.fetchall())
    cur.execute("SELECT *,xmin::text AS xmin FROM public.crm_payments WHERE upper(po_no)=ANY(%s) "
                "AND source=%s AND payment_status=%s ORDER BY id FOR UPDATE",
                (sorted({po for po, _ in linked}), ns["URGENT_SRC"], ns["INVOICE_WAIT"]))
    payments = [row for row in cur.fetchall() if (str(row.get("po_no") or "").strip().upper(),
                str(row.get("partner") or "").strip().casefold()) in linked]
    ready = ns["urgent_ready"](payments, tracking, links, imports)
    for payment in ready:
        tx.guard("crm_payments", "update", [payment], {"source": ns["URGENT_DONE"]})
        cur.execute("SELECT public.crm_release_urgent_ecus_invoice(%s,%s)",
                    (payment["id"], payment["xmin"]))
    return len(ready)


@router.post("/tracking/customs/ecus/clearance")
def confirm_ecus_clearance(body: EcusClearance, credentials=Security(bearer)):
    """Confirm the ECUS release date, independently of shipment status."""
    with grid_session(credentials, TRACKING, "_raw_supabase", "_PL", "_RUN_CACHE", "_bump",
                      "_sha", "parse_date", "vn_now", "import_decl_pos", "urgent_ready", "ncc_links",
                      "URGENT_SRC", "URGENT_DONE", "INVOICE_WAIT") as ns:
        if "Invoice(HQ)" not in ns["ROLE_PAGES"].get(ns["CURRENT_USER"]["role"], ()):
            raise HTTPException(403, "Không có quyền Hải quan.")
        declaration = body.declaration.strip()
        with phase_one_transaction(ns) as tx:
            snapshot = ecus_snapshot(tx, declaration)
            if ecus_version(snapshot) != body.version:
                raise sku_conflict(declaration)
            if len(snapshot["crm_customs_decl"]) != 1:
                raise HTTPException(422, "Cần đúng một tờ khai đã đăng ký.")
            current = snapshot["crm_customs_decl"][0]
            registered = ns["parse_date"](current.get("reg_date"))
            if not registered or not registered <= body.release_on <= ns["vn_now"]().date():
                raise HTTPException(422, "Ngày thông quan phải từ ngày đăng ký đến hôm nay.")
            patch = {"release_date": body.release_on.strftime("%d/%m/%Y")}
            tx.guard("crm_customs_decl", "update", [current], patch)
            after = {**snapshot, "crm_customs_decl": [{**current, **patch}]}
            result = apply_ecus_snapshot(tx, ns, credentials, declaration, snapshot, after)
            released = release_ecus_invoices(tx, ns, after["crm_customs_decl"][0])
            tx.audit("xác nhận thông quan", "crm_customs_decl", f"{declaration} · {patch['release_date']}")
        return {"result": result, "declaration": declaration, "released_invoices": released, **patch}


def ecus_cost_rows(tx, table):
    tx.cursor.execute(sql.SQL("SELECT to_jsonb(r) AS data FROM public.{} r ORDER BY id").format(sql.Identifier(table)))
    return [row["data"] for row in tx.cursor.fetchall()]


def ecus_cost_inputs(tx):
    supplier_payments = ecus_cost_rows(tx, "crm_supplier_payments")
    history = ecus_cost_rows(tx, "crm_shared_history")
    orders = ecus_cost_rows(tx, "db_customer_orders")
    customers = ecus_cost_rows(tx, "crm_customers")
    tx.cursor.execute("SELECT public.crm_company_expense_snapshot() AS rows")
    expenses = tx.cursor.fetchone()["rows"]
    return supplier_payments, history, orders, customers, expenses


def ecus_cost_snapshot(tx, ns, keys, supplier_orders, inputs):
    """Use the original item-cost routine against the current declaration state."""
    if not keys:
        return {}
    supplier_payments, history, orders, customers, expenses = inputs
    declarations = ecus_cost_rows(tx, "crm_customs_decl")
    declaration_lines = ecus_cost_rows(tx, "crm_customs_lines")
    safe, number = ns["safe_str"], ns["to_float"]
    results = {}
    for customer, po in keys:
        info = next((row for row in customers if safe(row.get("short_name")).lower() == safe(customer).lower()), {})
        epe = safe(info.get("is_epe")).upper() in ("Y", "YES", "TRUE", "1", "X", "CÓ", "CO")
        profit = ns["po_profit_actual"](po, customer, history, supplier_orders, supplier_payments,
                                        declarations, epe, declaration_lines, expenses=expenses)
        linked = [row for row in orders if ns["po_key"](row.get("po_number")) == ns["po_key"](po)
                  and ns["customer_match"](customer, row.get("customer"))]
        dates = [day for row in linked if (day := ns["parse_date"](row.get("order_date")))]
        results[customer, po] = {
            "cost": sum(row["Giá vốn"] for row in profit["items"]), "profit": profit["real"],
            "n": len(profit["items"]), "revenue": sum(number(row.get("total_price")) for row in linked),
            "date": min(dates, default=None),
        }
    return results


@router.post("/tracking/customs/ecus")
def save_ecus(file: UploadFile, version: str = Form(...), pos: str = Form(""),
              freight: FiniteFloat = Form(0, ge=0), allocation: Literal["kg", "qty", "value", "manual"] = Form("kg"),
              credentials=Security(bearer), manual_values: str = Form(""),
              manual_unit: Literal["amount", "percent"] = Form("amount"), weights: str = Form("")):
    """Persist the original save_declaration header and lines as one customs RPC."""
    parsed = preview_ecus(file, freight, allocation, credentials, manual_values, manual_unit, weights)
    header, lines = parsed["header"], parsed["lines"]
    declaration = str(header.get("decl_no") or "").strip()
    if not declaration or not lines:
        raise HTTPException(422, "Cần tờ khai đã đăng ký và có dòng hàng.")
    positions = list(dict.fromkeys(item.strip() for item in pos.split(";") if item.strip()))
    with grid_session(credentials, TRACKING, "_raw_supabase", "_PL", "_RUN_CACHE", "_bump",
                      "_sha", "suggest_decl_links", "doc_link_po", "parse_date", "po_profit_actual",
                      "customer_match", "po_key", "safe_str", "to_float") as ns:
        if "Invoice(HQ)" not in ns["ROLE_PAGES"].get(ns["CURRENT_USER"]["role"], ()):
            raise HTTPException(403, "Không có quyền Hải quan.")
        imported = header["kind"] == "IMP"
        orders = fresh_rows(ns, "db_supplier_orders" if imported else "db_customer_orders") if positions else []
        if not set(positions).issubset({row["po_number"] for row in orders}):
            raise HTTPException(422, "Có số PO không thuộc danh sách của loại tờ khai.")
        if imported and positions:
            ns["suggest_decl_links"](lines, orders, positions)
        actor = ns["CURRENT_USER"]["username"]
        head = {key: header.get(key) for key in (
            "decl_no", "kind", "type_code", "reg_date", "release_date", "importer", "exporter",
            "invoice_no", "invoice_date", "currency", "invoice_value", "customs_value_vnd", "fx_rate",
            "import_tax", "vat", "gross_kg", "bill_no",
        )}
        head.update(supplier_pos=", ".join(positions) if imported else "",
                    customer_pos="" if imported else ", ".join(positions),
                    freight_vnd=round(freight), file_name=file.filename, created_by=actor)
        records = []
        for line in lines:
            row = {key: line.get(key) for key in (
                "line_no", "hs_code", "description", "qty", "uom", "invoice_value", "unit_price",
                "customs_value_vnd", "import_tax_rate", "import_tax", "vat_rate", "vat", "est_kg", "freight_vnd",
            )}
            row["decl_no"] = declaration
            if imported:
                supplier, _, line_key = (line.get("supplier_ref") or "").partition("|")
                row.update(supplier_po=supplier, supplier_line_key=line_key)
            records.append(row)
        from erp_cost_recalc import ACTION, affected_customer_pos, diff, log_detail

        with phase_one_transaction(ns) as tx:
            snapshot = ecus_snapshot(tx, declaration)
            if ecus_version(snapshot) != version:
                raise sku_conflict(declaration)
            existing = snapshot["crm_customs_decl"]
            affected = positions + [part.strip() for row in existing
                                    for part in (row.get("supplier_pos" if imported else "customer_pos") or "").split(",")
                                    if part.strip()]
            keys, supplier_orders = set(), []
            if affected:
                supplier_orders = ecus_cost_rows(tx, "db_supplier_orders")
                keys = affected_customer_pos(supplier_orders, affected if imported else (), affected if not imported else ())
            inputs = ecus_cost_inputs(tx) if keys else None
            before = ecus_cost_snapshot(tx, ns, keys, supplier_orders, inputs)
            if existing:
                head = {**existing[0], **head}
            after = {"crm_customs_decl": [head], "crm_customs_lines": records}
            result = apply_ecus_snapshot(tx, ns, credentials, declaration, snapshot, after)
            calculated = ecus_cost_snapshot(tx, ns, keys, supplier_orders, inputs)
            for change in diff(before, calculated, tx.lock):
                tx.audit(ACTION, "db_customer_orders", log_detail(change, f"sửa tờ khai HQ {declaration} / phân bổ cước"))
            tx.audit("lưu tờ khai HQ", "crm_customs_decl", f"{declaration} · {', '.join(positions)}")
        warning = ""
        if positions:
            from types import SimpleNamespace

            file.file.seek(0)
            content = file.file.read()
            attachment = SimpleNamespace(name=file.filename, getvalue=lambda: content)
            customer = next((row.get("customer") for row in orders if row["po_number"] == positions[0]), "")
            try:
                ok, error = ns["doc_link_po"](positions, [attachment], "Tờ khai hải quan", customer or "",
                                               declaration, ns["parse_date"](head["reg_date"]),
                                               head["customs_value_vnd"] or head["invoice_value"])
                if not ok:
                    warning = error or "Chưa đưa được tệp nguồn vào kho chứng từ."
            except Exception:
                warning = "Đã lưu tờ khai. Chưa đưa được tệp nguồn vào kho chứng từ."
        return {"result": result, "declaration": declaration, "lines": len(records), "document_warning": warning}


@router.get("/tracking/awb/inbox")
def bill_inbox(credentials=Security(bearer)):
    """Show pending DHL messages from the original CRM inbox without exposing attachments."""
    with grid_session(credentials, TRACKING, "BILL_INBOX", "safe_str") as ns:
        fields = ("id", "xmin", "received_at", "awb", "sender", "status", "note")
        return {"rows": [
            {field: row.get(field) for field in fields} for row in fresh_rows(ns, ns["BILL_INBOX"])
            if ns["safe_str"](row.get("status")) in ("", "new", "pending")
        ]}


class ManualBillMatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tracking_id: int = Field(gt=0)
    xmin: str = Field(pattern=r"^[0-9]{1,10}$")
    awb: str = Field(min_length=1, max_length=120)


class BillSync(BaseModel):
    model_config = ConfigDict(extra="forbid")
    messages: dict[int, str] = Field(min_length=1, max_length=100)
    manual: ManualBillMatch | None = None


@router.post("/tracking/awb/inbox/import")
def import_bill_emails(files: list[UploadFile] = File(...), credentials=Security(bearer)):
    """Accept exported RFC 822 messages using the CRM_DHL_BILL inbox contract."""
    from email import policy
    from email.parser import BytesParser

    if not 1 <= len(files) <= 30:
        raise HTTPException(422, "Chọn tối đa 30 email .eml.")
    records = {}
    with grid_session(credentials, TRACKING, "BILL_INBOX", "bill_sender", "vn_now") as ns:
        for file in files:
            limit = 10 * 1024 * 1024
            raw = file.file.read(limit + 1)
            if not raw or len(raw) > limit or not (file.filename or "").lower().endswith(".eml"):
                raise HTTPException(422, "Chọn email .eml không quá 10 MB.")
            message = BytesParser(policy=policy.default).parsebytes(raw)
            subject = str(message.get("subject", ""))
            awb = re.search(r"AWB#?\s*:?\s*(\d{10})(?!\d)", subject, re.I)
            if not awb:
                raise HTTPException(422, "Tiêu đề email thiếu AWB DHL 10 chữ số.")
            msg_id = str(message.get("Message-ID") or sha256(raw).hexdigest()).strip()
            meta_id = "eml:" + msg_id
            plain = message.get_body(preferencelist=("plain",))
            attachments = []
            for attachment in message.iter_attachments():
                name = attachment.get_filename() or ""
                candidate = name.upper()
                if (re.search(r"INV|INVOICE|PL|PACK", candidate) and "AWB" not in candidate
                        and candidate.endswith((".PDF", ".JPG", ".JPEG", ".PNG"))):
                    content = attachment.get_payload(decode=True)
                    if content and len(content) < 3_000_000:
                        attachments.append({"name": name, "b64": base64.b64encode(content).decode("ascii")})
            records[meta_id] = dict(msg_id=meta_id, subject=subject, awb=awb.group(1),
                                    sender=ns["bill_sender"](subject), carrier="DHL", status="new",
                                    received_at=ns["vn_now"]().isoformat(),
                                    body=plain.get_content()[:4000] if plain is not None else "",
                                    files=json.dumps(attachments))
        db = ns["supabase"]
        table = ns["BILL_INBOX"]
        created = db.table(table).upsert(list(records.values()), on_conflict="msg_id", ignore_duplicates=True).execute().data
        queue = db.table(table).select("id,xmin,status").in_("msg_id", list(records)).execute().data
    versions = {row["id"]: str(row["xmin"]) for row in queue if row["status"] in (None, "", "new")}
    summary = sync_bill_inbox(BillSync(messages=versions), credentials) if versions else {"matched": 0, "pending": 0}
    return {"inserted": len(created), "duplicate": len(files) - len(created), **summary}


@router.post("/tracking/awb/inbox/sync")
def sync_bill_inbox(body: BillSync, credentials=Security(bearer)):
    """Process emails written by CRM_DHL_BILL, using the matching rules in bill_inbox_sync."""
    if body.manual and len(body.messages) != 1:
        raise HTTPException(422, "Chọn đúng một email để đối soát thủ công.")
    with grid_session(credentials, TRACKING, "BILL_INBOX", "BILL_OPEN", "ORDER_WAIT", "TRACK_TRANSIT_STATUSES",
                      "file_text", "awb_find", "pn_find", "bill_sender", "bill_candidates", "safe_str",
                      "vn_now", "datetime", "_raw_supabase", "_PL", "_RUN_CACHE", "_bump") as ns:
        clean = ns["safe_str"]
        source = {row["id"]: row for row in fresh_rows(ns, ns["BILL_INBOX"]) if row["id"] in body.messages}
        tracking = fresh_rows(ns, "crm_tracking")
        suppliers = fresh_rows(ns, "crm_suppliers")
        operations = []
        for message_id, version in sorted(body.messages.items()):
            row = source.get(message_id)
            patch_version(row, version, message_id)
            if clean(row["status"]) not in (("pending",) if body.manual else ("", "new")):
                raise sku_conflict(message_id, row)
            if body.manual:
                target = next((item for item in tracking if item["id"] == body.manual.tracking_id), None)
                patch_version(target, body.manual.xmin, body.manual.tracking_id)
                awb = clean(body.manual.awb)
                if target["order_type"] != "NCC" or not awb:
                    raise HTTPException(422, "Chọn PO NCC và nhập số AWB.")
                inbox = {"awb": awb, "sender": clean(row["sender"]), "note": clean(row["note"]), "manual": True}
            else:
                try:
                    attachments = json.loads(clean(row["files"]) or "[]")
                    text = "\n".join([clean(row["subject"]), clean(row["body"])] + [
                        ns["file_text"](base64.b64decode(item["b64"]), item.get("name", ""))
                        for item in attachments if item.get("b64")
                    ])
                except (ValueError, TypeError, AttributeError) as exc:
                    raise HTTPException(422, "Tệp đính kèm email DHL không hợp lệ.") from exc
                awb = clean(row["awb"]) or ns["awb_find"](row["subject"]) or ns["awb_find"](text)
                sender = clean(row["sender"]) or ns["bill_sender"](row["subject"])
                candidates = ns["bill_candidates"](ns["pn_find"](text), sender, tracking, suppliers)
                targets = [item for item in tracking if item["po_no"] in candidates and item["order_type"] == "NCC"]
                inbox = {"awb": awb, "sender": sender, "note": ", ".join(candidates)}
                target = targets[0] if len(candidates) == 1 and len(targets) == 1 and awb else None
            patch = {}
            if target:
                inbox["po_no"] = target["po_no"]
                patch = {"awb": awb.upper(), "carrier": clean(row["carrier"]) or "DHL",
                         "bill_note": "Email DHL: hàng đã về VN, chờ thông quan",
                         "bill_at": ns["vn_now"]().strftime("%Y-%m-%d %H:%M"),
                         "last_update": ns["datetime"].now().strftime("%d/%m/%Y")}
                status = clean(target["status"])
                if status in ns["BILL_OPEN"] and status not in ns["TRACK_TRANSIT_STATUSES"]:
                    patch["status"] = "Shipping"
                if status == ns["ORDER_WAIT"]:
                    patch.update(ordered_at=patch["bill_at"], ordered_by="auto:bill")
            operations.append((message_id, version, target, inbox, patch))
        if len({target["id"] for _, _, target, _, _ in operations if target}) != sum(bool(target) for _, _, target, _, _ in operations):
            raise HTTPException(422, "Có nhiều email cùng khớp một PO. Chọn từng email để đối chiếu.")
        with phase_one_transaction(ns) as tx:
            matched = 0
            for message_id, version, target, inbox, patch in operations:
                if target:
                    tx.guard("crm_tracking", "update", [target], patch)
                tx.cursor.execute("SELECT public.crm_apply_dhl_inbox(%s,%s,%s,%s,%s,%s) AS matched",
                                  (message_id, version, target["id"] if target else None,
                                   str(target["xmin"]) if target else None, Json(inbox), Json(patch)))
                matched += tx.cursor.fetchone()["matched"]
            tx.audit("đồng bộ DHL", ns["BILL_INBOX"], f"{matched}/{len(operations)}")
            tx.touched.add(ns["BILL_INBOX"])
        return {"matched": matched, "pending": len(operations) - matched}


class FullReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    xmin: str = Field(pattern=r"^[0-9]{1,10}$")
    order_versions: dict[int, str]
    received_on: date
    quantities: dict[int, FiniteFloat] | None = None
    reason: str = Field("", max_length=1000)


def receipt_orders(ns, tracking):
    po = ns["safe_str"](tracking["po_no"]).upper()
    return [row for row in fresh_rows(ns, "db_supplier_orders")
            if ns["safe_str"](row["po_number"]).upper() == po]


@router.get("/tracking/rows/{row_id}/receipt")
def get_full_receipt(row_id: int, credentials=Security(bearer)):
    with grid_session(credentials, TRACKING, "safe_str", "shipment_order_managed") as ns:
        rows = ns["supabase"].table("crm_tracking").select(TRACKING_COLUMNS).eq("id", row_id).execute().data
        if not rows or rows[0]["order_type"] != "NCC":
            raise HTTPException(404, "Không tìm thấy Tracking PO NCC.")
        tracking = rows[0]
        orders = receipt_orders(ns, tracking)
        return {"tracking": tracking, "managed": ns["shipment_order_managed"](tracking["po_no"]),
                "orders": [{key: row.get(key) for key in ("id", "xmin", "item_code", "item_name", "qty", "qty_received")}
                           for row in orders]}


@router.post("/tracking/rows/{row_id}/receipt")
def receive_full_purchase_order(row_id: int, body: FullReceipt, credentials=Security(bearer)):
    """Confirm full receipt outside a shipment using the original lifecycle RPC."""
    with grid_session(credentials, TRACKING, "_raw_supabase", "_PL", "_RUN_CACHE", "_bump", "safe_str",
                      "vn_now", "ORDER_WAIT", "to_float") as ns:
        if body.received_on > ns["vn_now"]().date():
            raise HTTPException(422, "Ngày nhận không được ở tương lai.")
        with phase_one_transaction(ns) as tx:
            cur = tx.cursor
            cur.execute("LOCK TABLE public.db_supplier_orders IN SHARE ROW EXCLUSIVE MODE")
            cur.execute("SELECT *,xmin::text AS xmin FROM public.crm_tracking WHERE id=%s FOR UPDATE", (row_id,))
            tracking = cur.fetchone()
            patch_version(tracking, body.xmin, row_id)
            status = ns["safe_str"](tracking["status"])
            if tracking["order_type"] != "NCC" or status in ("Arrived", "Delivered", "Waiting", ns["ORDER_WAIT"]):
                raise HTTPException(422, "Chỉ xác nhận nhận hàng cho PO NCC đã đặt và chưa nhận đủ.")
            po = tracking["po_no"]
            cur.execute("SELECT id FROM public.crm_tracking WHERE upper(po_no)=upper(%s) AND order_type='NCC'", (po,))
            if len(cur.fetchall()) != 1:
                raise HTTPException(422, "Trùng Tracking PO NCC. Đối chiếu trước khi nhận.")
            cur.execute("SELECT *,xmin::text AS xmin FROM public.db_supplier_orders "
                        "WHERE upper(po_number)=upper(%s) ORDER BY id FOR UPDATE", (po,))
            orders = cur.fetchall()
            if not orders or any(ns["safe_str"](row["supplier"]).casefold()
                                 != ns["safe_str"](tracking["partner"]).casefold() for row in orders):
                raise HTTPException(422, "Không xác định được các dòng của PO NCC và nhà cung cấp này.")
            versions = {row["id"]: row["xmin"] for row in orders}
            if versions != body.order_versions:
                raise sku_conflict(row_id)
            cur.execute("SELECT 1 FROM public.crm_shipment_lines WHERE supplier_order_id = ANY(%s) LIMIT 1",
                        (list(versions),))
            if cur.fetchone() is not None:
                raise HTTPException(422, "PO đã chia kiện. Nhận từng dòng trong Kiện hàng.")
            if body.quantities is not None:
                if set(body.quantities) != set(versions):
                    raise HTTPException(422, "Nhập đủ số lượng cho các dòng PO.")
                for order in orders:
                    tx.guard("db_supplier_orders", "update", [order], {"qty_received": body.quantities[order["id"]]})
                tx.guard("crm_tracking", "update", [tracking], {"progress_note": body.reason.strip()})
                quantities = [{"id": row_id, "qty": value} for row_id, value in body.quantities.items()]
                try:
                    cur.execute("SELECT public.crm_receive_outside_shipment(%s,%s,%s,%s,%s) AS result",
                                (row_id, Json(quantities), body.received_on, body.reason.strip(), ns["CURRENT_USER"]["username"]))
                except DatabaseError as exc:
                    if exc.pgcode == "P0001":
                        raise HTTPException(422, exc.diag.message_primary) from exc
                    raise
                tx.touched.add("crm_progress_events")
                return cur.fetchone()["result"]
            for order in orders:
                tx.guard("db_supplier_orders", "update", [order], {"qty_received": order["qty"]})
            tx.guard("crm_tracking", "update", [tracking], {"status": "Arrived"})
            cur.execute("SELECT public.crm_update_progress('tracking',%s,'received',%s,'',%s,'',%s) AS result",
                        (row_id, body.received_on.isoformat(), ns["CURRENT_USER"]["username"], status))
            return cur.fetchone()["result"]

def quick_valuation_rows(ns, po, pct):
    from erp_customs_valuation import quick_rows

    key = po.strip().casefold()
    role = ns["CURRENT_USER"]["role"]
    if "Invoice(HQ)" not in ns["ROLE_PAGES"].get(role, ()):
        raise HTTPException(403, "Không có quyền xem giá khai.")
    if not key or not 10 <= pct <= 100:
        raise HTTPException(422, "Chọn PO và tỷ lệ giá khai từ 10 đến 100%.")
    selected = [row for row in fresh_rows(ns, "db_supplier_orders")
                if key in (str(row.get("po_number") or "").strip().casefold(),
                           str(row.get("customer_po") or "").strip().casefold())]
    if role == "Sales":
        allowed = tracking_customers(ns)
        selected = [row for row in selected if str(row.get("customer") or "").strip().casefold() in allowed]
    if not selected:
        raise HTTPException(404, "Không tìm thấy dòng hàng được phép xem.")
    keys = {(str(row.get("customer") or "").strip().casefold(),
             str(row.get("customer_po") or "").strip().casefold()) for row in selected}
    history = [row for row in fresh_rows(ns, "crm_shared_history")
               if (str(row.get("customer") or "").strip().casefold(),
                   str(row.get("quote_no") or "").strip().casefold()) in keys]
    return quick_rows(selected, key, pct, history)


@router.get("/tracking/customs/valuation/preview")
def preview_customs_valuation(po: str, pct: FiniteFloat, credentials=Security(bearer)):
    """Calculate the original quick valuation without changing the stored batch."""
    with grid_session(credentials, TRACKING, "my_customers", "sales_periods") as ns:
        rows = quick_valuation_rows(ns, po, pct)
        fields = ("supplier_po", "customer_po", "item_code", "item_name", "qty", "uom",
                  "declaration_unit", "declaration_currency", "tax_pct")
        return {"rows": [{field: row.get(field) for field in fields} for row in rows]}
