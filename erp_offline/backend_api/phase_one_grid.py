"""Read models and MISA preview for the phase-one Web Grid."""
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Body, HTTPException, Security, UploadFile
from pydantic import BaseModel

from inventory_master_preview import workbook_bytes, parse_workbook
from master_sku_delta import bearer, grid_session
from phase_one_batches import PARTNERS, partner_plan, stock_plan

router = APIRouter(prefix="/api/phase-one")
VIEWS = {
    "inventory": ("Kho hàng", "crm_purchases"),
    "groups": ("Kho hàng", "crm_purchases"),
    "counts": ("Kho hàng", "crm_stock_counts"),
    "stock": ("Kho hàng", "crm_misa_stock"),
    "skus": ("Master data", "crm_items"),
    "customers": ("Master data", "crm_customers"),
    "suppliers": ("Master data", "crm_suppliers"),
}


def fresh_rows(ns, table):
    db = ns["supabase"]
    rows, offset = [], 0
    while True:
        page = db.table(table).select("*,xmin").order("id").range(offset, offset + 499).execute().data or []
        rows.extend(page)
        if len(page) < 500:
            return rows
        offset += len(page)


def versions(rows):
    return {str(row["id"]): str(row["xmin"]) for row in rows}


@router.get("/rows/{view}")
def get_rows(view: str, credentials=Security(bearer)):
    if view not in VIEWS:
        raise HTTPException(404, "Không có màn hình này.")
    page, table = VIEWS[view]
    with grid_session(credentials, page, "kho_compact", "is_director", "is_kho_history") as ns:
        rows = fresh_rows(ns, table)
        if view in ("inventory", "groups"):
            rows.sort(key=lambda row: (row["row_order"] is None, row["row_order"] or 0, row["id"]))
            if view == "groups":
                lookup = {row["id"]: row for row in rows}
                rows, _ = ns["kho_compact"](rows)
                for row in rows:
                    row["versions"] = versions([lookup[i] for i in row["_ids"]])
            for row in rows:
                row["_history"] = ns["is_kho_history"](row)
        return {"rows": rows, "can_approve": ns["is_director"]()}


class CountLine(BaseModel):
    item_code: str
    actual_qty: float
    reason: str = ""


@router.post("/counts")
def create_count(lines: list[CountLine] = Body(..., min_length=1), credentials=Security(bearer)):
    from erp_stock import count_lines

    with grid_session(credentials, "Kho hàng", "stock_now", "vn_now", "db_insert", "audit", "_RUN_CACHE") as ns:
        ns["_RUN_CACHE"].clear()
        balance, key_of = ns["stock_now"]()
        day = ns["vn_now"]()
        count_id = f"KK-{day:%Y%m%d%H%M%S}-{uuid4().hex[:6]}"
        rows = count_lines(balance, [line.model_dump() for line in lines], key_of, count_id,
                           ns["CURRENT_USER"]["username"], day.date().isoformat())
        if not rows:
            raise HTTPException(422, "Chưa có dòng nào có mã và số lượng thực tế.")
        ns["db_insert"]("crm_stock_counts", rows)
        ns["audit"]("lập phiếu kiểm kê", "crm_stock_counts", f"{count_id} · {len(rows)} mã")
        return {"count_id": count_id, "rows": len(rows)}


@router.post("/misa/partners/{kind}/preview")
def preview_partner(kind: Literal["customers", "suppliers"], file: UploadFile, credentials=Security(bearer)):
    with grid_session(credentials, "Master data", "read_misa_partner_list", "derive_short_name") as ns:
        frame = parse_workbook("read_misa_partner_list", workbook_bytes(file))
        if frame.empty:
            raise HTTPException(422, "Không đọc được file danh sách đối tác MISA.")
        pending, created, linked = partner_plan(ns, fresh_rows(ns, PARTNERS[kind][0]), frame)
        return {"rows": frame.to_dict("records"), "versions": versions([r for r, _ in pending.values()]),
                "created": len(created), "linked": linked}


@router.post("/misa/stock/preview")
def preview_stock(file: UploadFile, credentials=Security(bearer)):
    with grid_session(credentials, "Kho hàng", "SKU_PREFIX", "norm_key", "stock_anomalies") as ns:
        day, frame = parse_workbook("read_misa_stock", workbook_bytes(file))
        if frame.empty:
            raise HTTPException(422, "Không đọc được file Tổng hợp tồn kho.")
        pending, created = stock_plan(ns, fresh_rows(ns, "crm_items"), frame)
        prior = ns["supabase"].table("crm_misa_stock").select("id,xmin").eq("as_of", day)
        old, offset = [], 0
        while True:
            page = prior.order("id").range(offset, offset + 499).execute().data or []
            old.extend(page)
            if len(page) < 500:
                break
            offset += len(page)
        anomalies = ns["stock_anomalies"](frame)
        return {"rows": frame.to_dict("records"), "as_of": day, "created": len(created),
                "item_versions": versions([r for r, _ in pending]), "stock_versions": versions(old),
                "anomalies": {name: len(rows) for name, rows in anomalies.items()}}

