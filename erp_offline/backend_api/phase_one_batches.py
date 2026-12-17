"""The phase-one batch workflows, with one transaction per request."""
import re
from typing import Literal

from fastapi import APIRouter, Form, HTTPException, Security, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from inventory_master_delta import (
    PARTNERS, STOCK_FIELDS, RowDelta, require_clear_password, stock_patch, validate_fields,
)
from inventory_master_preview import workbook_bytes
from master_sku_delta import bearer, grid_session, sku_conflict
from phase_one_transaction import phase_one_transaction

router = APIRouter()
TX_HELPERS = ("_PL", "_recovery_gen_fresh", "_RUN_CACHE", "_bump", "datetime", "safe_str")


class Versions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    versions: dict[int, str]


class GroupDelta(RowDelta):
    versions: dict[int, str]


class PartnerCode(BaseModel):
    model_config = ConfigDict(extra="forbid")
    xmin: str = Field(pattern=r"^[0-9]{1,10}$")
    code: str
    password: str = ""


def verify_versions(rows, versions):
    actual = {row["id"]: row["xmin"] for row in rows}
    if actual != versions:
        changed = sorted(key for key in actual.keys() | versions.keys() if actual.get(key) != versions.get(key))
        raise sku_conflict(changed[0])


@router.post("/api/master/{kind}/{row_id}/code")
def set_partner_code(kind: Literal["customers", "suppliers"], row_id: int, body: PartnerCode,
                     credentials=Security(bearer)):
    """Preserve the partner grid's code registry and case-insensitive uniqueness rules."""
    table, column = PARTNERS[kind]
    code_kind = "KH" if kind == "customers" else "NCC"
    with grid_session(credentials, "Master data", *TX_HELPERS, "verify_password", "used_codes") as ns:
        with phase_one_transaction(ns, table, "crm_code_registry") as tx:
            rows = tx.rows(table, {"id": row_id})
            verify_versions(rows, {row_id: body.xmin})
            row = rows[0]
            clean = ns["safe_str"]
            code, old = clean(body.code), clean(row.get(column))
            if code == old:
                return {"changed": False}
            patch = {column: code}
            require_clear_password(ns, row, patch, body.password)
            if code and code.upper() != old.upper():
                ns["_RUN_CACHE"].clear()
                if code.upper() in ns["used_codes"](code_kind):
                    raise HTTPException(422, f"Mã {code} đã được dùng.")
                tx.insert("crm_code_registry", {"code": code, "kind": code_kind, "owner": row["short_name"]})
            tx.update(table, row, patch)
            tx.audit("update", table, f"Mã kín đối tác · id {row_id}")
    return {"changed": True}


@router.patch("/api/inventory/groups/{row_id}")
def update_stock_group(row_id: int, body: GroupDelta, credentials=Security(bearer)):
    """Apply the group representative edit and legacy propagation as one unit."""
    with grid_session(credentials, "Kho hàng", *TX_HELPERS, "verify_password", "is_kho_history", "KHO_HISTORY_LOCK",
                      "MISA_CODE_MAX", "parse_number", "is_cell_formula", "eval_cell_formula", "fmt_num",
                      "to_float", "kho_compact") as ns:
        with phase_one_transaction(ns, "crm_purchases") as tx:
            rows = tx.rows("crm_purchases")
            rows.sort(key=lambda row: (row["row_order"] is None, row["row_order"] or 0, row["id"]))
            items = ns["kho_compact"](rows)[0]
            group = next((item for item in items if item["id"] == row_id and item["_n"] > 1), None)
            if not group or body.versions.get(row_id) != body.xmin:
                raise sku_conflict(row_id)
            member_ids = set(group["_ids"])
            members = [row for row in rows if row["id"] in member_ids]
            verify_versions(members, body.versions)
            original = next(row for row in members if row["id"] == row_id)
            validate_fields(body.changes, STOCK_FIELDS - {"qty"})
            patch = stock_patch(ns, original, body)
            if not patch:
                return {"changed": False}
            tx.update("crm_purchases", original, patch)
            same = {key: value for key, value in patch.items()
                    if key in ("exchange_rate", "sku", "note", "nuoc", "leadtime", "supplier_name", "buying_price_vnd")}
            if {"buying_price_rmb", "exchange_rate", "buying_price_vnd"} & patch.keys():
                same["buying_price_vnd"] = patch.get("buying_price_vnd", ns["parse_number"](original.get("buying_price_vnd")))
            if same:
                for row in members:
                    if row["id"] == row_id:
                        continue
                    propagated = dict(same)
                    if "buying_price_vnd" in same:
                        qty = ns["to_float"](row.get("qty")) or 1
                        rmb = patch.get("buying_price_rmb", original.get("buying_price_rmb"))
                        propagated["total_buying_price_rmb"] = round(ns["to_float"](rmb) * qty, 2)
                        propagated["total_buying_price_vnd"] = round(same["buying_price_vnd"] * qty)
                    tx.update("crm_purchases", row, propagated)
            tx.audit("update", "crm_purchases", f"Sửa dòng kho gộp · id {row_id}")
    return {"changed": True}


@router.post("/api/master/stock-counts/{count_id}/approve")
def approve_count(count_id: str, body: Versions, credentials=Security(bearer)):
    """Execute the approved branch of render_stock_count as one unit."""
    from erp_stock import approve_moves

    with grid_session(credentials, "Kho hàng", *TX_HELPERS, "is_director", "vn_now") as ns:
        if not ns["is_director"]():
            raise HTTPException(403, "Chỉ Giám đốc duyệt kiểm kê.")
        me = ns["CURRENT_USER"]["username"]
        now = ns["vn_now"]()
        with phase_one_transaction(ns, "crm_stock_counts", "crm_stock_moves") as tx:
            rows = [row for row in tx.rows("crm_stock_counts", {"count_id": count_id}) if row["status"] == "pending"]
            if not rows:
                raise sku_conflict(count_id)
            rows.sort(key=lambda row: row["id"])
            verify_versions(rows, body.versions)
            moves = approve_moves(rows, me, now.date().isoformat())
            for move in moves:
                tx.insert("crm_stock_moves", move)
            for row in rows:
                tx.update("crm_stock_counts", row, {
                    "status": "approved", "approved_by": me, "approved_at": now.isoformat(timespec="seconds"),
                })
            tx.audit("duyệt kiểm kê", "crm_stock_moves", f"{count_id} · {len(moves)} dòng điều chỉnh · Σ {sum(m['qty'] for m in moves):g}")
    return {"approved": len(rows), "moves": len(moves)}


def form_versions(value):
    try:
        return Versions.model_validate_json(value).versions
    except ValueError as exc:
        raise HTTPException(422, "Phiên bản dòng MISA không hợp lệ.") from exc


@router.post("/api/master/misa/partners/{kind}/sync")
def sync_partners(kind: Literal["customers", "suppliers"], file: UploadFile, versions: str = Form(...),
                  credentials=Security(bearer)):
    """Use the matching and insert/update rules from streamlit_tab_master.py:732–764."""
    table = PARTNERS[kind][0]
    with grid_session(credentials, "Master data", *TX_HELPERS, "read_misa_partner_list", "derive_short_name") as ns:
        frame = ns["read_misa_partner_list"](workbook_bytes(file))
        if frame.empty:
            raise HTTPException(422, "Không đọc được file danh sách đối tác MISA.")
        with phase_one_transaction(ns, table) as tx:
            crm = tx.rows(table)
            pending, created, linked = partner_plan(ns, crm, frame)
            verify_versions([row for row, _ in pending.values()], form_versions(versions))
            for row, patch in pending.values():
                tx.update(table, row, patch)
            for row in created:
                tx.insert(table, row)
            tx.audit("đồng bộ đối tác MISA", table, f"{linked} liên kết · {len(created)} thêm mới")
    return {"linked": linked, "created": len(created)}


@router.post("/api/master/misa/stock/replace")
def replace_misa_stock(file: UploadFile, item_versions: str = Form(...), stock_versions: str = Form(...),
                       credentials=Security(bearer)):
    """Preserve the SKU and snapshot rules from streamlit_tab_master.py:804–821."""
    with grid_session(credentials, "Kho hàng", *TX_HELPERS, "read_misa_stock", "SKU_PREFIX", "norm_key") as ns:
        as_of, frame = ns["read_misa_stock"](workbook_bytes(file))
        if frame.empty:
            raise HTTPException(422, "Không đọc được file Tổng hợp tồn kho.")
        with phase_one_transaction(ns, "crm_items", "crm_misa_stock") as tx:
            pending, created = stock_plan(ns, tx.rows("crm_items"), frame)
            old = tx.rows("crm_misa_stock", {"as_of": as_of})
            verify_versions([row for row, _ in pending], form_versions(item_versions))
            verify_versions(old, form_versions(stock_versions))
            for row, patch in pending:
                tx.update("crm_items", row, patch)
            for row in created:
                tx.insert("crm_items", row)
            for row in old:
                tx.delete_snapshot(row)
            for row in frame.to_dict("records"):
                tx.insert("crm_misa_stock", {**row, "as_of": as_of})
            tx.audit("nhập tồn kho MISA", "crm_misa_stock", f"{as_of} · {len(frame)} dòng")
    return {"as_of": as_of, "inserted": len(frame), "updated_items": len(pending), "new_items": len(created)}


def partner_plan(ns, crm, frame):
    clean = ns["safe_str"]
    by_mst, by_misa = {}, {}
    for row in crm:
        digits = re.sub(r"\D", "", clean(row.get("tax_code")))
        if digits:
            by_mst.setdefault(digits, []).append(row)
        if clean(row.get("misa_code")):
            by_misa.setdefault(clean(row["misa_code"]).upper(), []).append(row)
    shorts = {clean(row["short_name"]).upper() for row in crm}
    pending, created, linked = {}, [], 0
    for entry in frame.to_dict("records"):
        misa, tax = entry["misa_code"], entry["tax_code"]
        mst = re.sub(r"\D", "", tax) or (re.sub(r"\D", "", misa) if re.fullmatch(r"[\d-]+", misa) else "")
        hits = {row["id"]: row for row in by_misa.get(misa.upper(), []) + by_mst.get(mst, [])}
        if hits:
            for rid, row in hits.items():
                patch = {"misa_code": misa}
                if not clean(row.get("tax_code")) and tax:
                    patch["tax_code"] = tax
                if not clean(row.get("address_1")) and entry["address"]:
                    patch["address_1"] = entry["address"]
                if clean(row.get("misa_code")) != misa or len(patch) > 1:
                    old, prior = pending.get(rid, (row, {}))
                    pending[rid] = (old, {**prior, **patch})
            linked += 1
        else:
            base = short = ns["derive_short_name"](entry["name"])
            suffix = 2
            while short.upper() in shorts:
                short = f"{base} {suffix}"
                suffix += 1
            shorts.add(short.upper())
            created.append({"short_name": short, "eng_name": entry["name"], "vn_name": entry["name"],
                            "address_1": entry["address"], "tax_code": tax or mst, "misa_code": misa})
    return pending, created, linked


def stock_plan(ns, items, frame):
    clean = ns["safe_str"]
    have = {clean(row["sku"]).upper(): row for row in items}
    pending, created = [], []
    for row in frame.drop_duplicates("sku").to_dict("records"):
        existing = have.get(row["sku"])
        if existing:
            patch = {k: row[k] for k in ("item_name", "unit") if row[k] and clean(existing.get(k)) != row[k]}
            if clean(existing.get("misa_synced")) != "Y":
                patch["misa_synced"] = "Y"
            if patch:
                pending.append((existing, patch))
        else:
            item_type = next((t for t in ns["SKU_PREFIX"] if ns["norm_key"](t) in ns["norm_key"](row["warehouse"])), "Hàng hóa")
            created.append({k: row[k] for k in ("sku", "item_name", "unit")} |
                           {"item_type": item_type, "source": "MISA", "misa_synced": "Y"})
    return pending, created

