"""Versioned single-row edits using the APL-CRM transport."""
from typing import Literal

from fastapi import APIRouter, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, ConfigDict, Field

from master_sku_delta import bearer, grid_session, sku_conflict

router = APIRouter()
PARTNERS = {"customers": ("crm_customers", "cust_code"), "suppliers": ("crm_suppliers", "supp_code")}
PARTNER_FIELDS = frozenset(
    "no short_name eng_name vn_name address_1 address_2 contact_person director phone fax "
    "tax_code destination payment_term misa_code".split()
)
STOCK_FIELDS = frozenset(
    "no item_code item_name specs qty buying_price_rmb exchange_rate buying_price_vnd "
    "leadtime supplier_name type nuoc sku po_date customer po_no hev_code imv_code "
    "po_unit_price_vnd po_total_price_vnd note".split()
)
STOCK_NUMBERS = frozenset(
    "qty buying_price_rmb exchange_rate buying_price_vnd po_unit_price_vnd po_total_price_vnd".split()
)


class RowDelta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    xmin: str = Field(pattern=r"^[0-9]{1,10}$")
    changes: dict[str, str | float | bool | None]
    password: str = ""


def read_row(ns, table, row_id, columns="*,xmin"):
    rows = ns["supabase"].table(table).select(columns).eq("id", row_id).execute().data or []
    return rows[0] if rows else None


def require_version(ns, table, row_id, version):
    row = read_row(ns, table, row_id)
    if not row or str(row["xmin"]) != version:
        raise sku_conflict(row_id, row)
    return row


def validate_fields(changes, allowed):
    unknown = set(changes) - allowed
    if unknown:
        raise HTTPException(422, "Cột không được chỉnh sửa: " + ", ".join(sorted(unknown)))


def require_clear_password(ns, current, changes, password):
    clean = ns["safe_str"]
    if any(clean(current.get(key)) and not clean(value) for key, value in changes.items()):
        if not ns["verify_password"](password):
            raise HTTPException(403, "Nhập đúng mật khẩu để xác nhận xoá trắng ô đang có dữ liệu.")


def save_versioned(ns, table, row_id, delta, current, patch):
    if not patch:
        return {"changed": False, "row": current}
    result = ns["supabase"].table(table).update(patch).eq("id", row_id).eq("xmin", delta.xmin).execute()
    if not result.data:
        raise sku_conflict(row_id, read_row(ns, table, row_id))
    return {"changed": True, "row": read_row(ns, table, row_id)}


@router.patch("/api/master/{kind}/{row_id}", tags=["Master data"])
def update_partner(kind: Literal["customers", "suppliers"], row_id: int, delta: RowDelta,
                   credentials: HTTPAuthorizationCredentials = Security(bearer)):
    """Save an existing partner's fields. Code assignment uses the registry workflow."""
    table, _ = PARTNERS[kind]
    allowed = PARTNER_FIELDS | ({"is_epe", "province"} if kind == "customers" else set())
    with grid_session(credentials, "Master data", "verify_password", "pay_term_error", "is_true") as ns:
        current = require_version(ns, table, row_id, delta.xmin)
        validate_fields(delta.changes, allowed)
        clean = ns["safe_str"]
        patch = {}
        for key, value in delta.changes.items():
            normalized = ("Y" if ns["is_true"](value) else "") if key == "is_epe" else clean(value)
            if normalized != clean(current.get(key)):
                patch[key] = normalized
        if "short_name" in patch and not patch["short_name"]:
            raise HTTPException(422, "Tên viết tắt là bắt buộc.")
        if "payment_term" in patch:
            error = ns["pay_term_error"](patch["payment_term"])
            if error:
                raise HTTPException(422, error)
        require_clear_password(ns, current, {k: v for k, v in patch.items() if k != "is_epe"}, delta.password)
        return save_versioned(ns, table, row_id, delta, current, patch)


@router.get("/api/master/{kind}/{row_id}", tags=["Master data"])
def get_partner(kind: Literal["customers", "suppliers"], row_id: int,
                credentials: HTTPAuthorizationCredentials = Security(bearer)):
    with grid_session(credentials, "Master data") as ns:
        row = read_row(ns, PARTNERS[kind][0], row_id)
        if not row:
            raise HTTPException(404, "Đối tác không tồn tại.")
        return row


@router.get("/api/inventory/rows/{row_id}", tags=["Kho hàng"])
def get_stock(row_id: int, credentials: HTTPAuthorizationCredentials = Security(bearer)):
    with grid_session(credentials, "Kho hàng") as ns:
        row = read_row(ns, "crm_purchases", row_id)
        if not row:
            raise HTTPException(404, "Dòng kho không tồn tại.")
        return row


@router.patch("/api/inventory/rows/{row_id}", tags=["Kho hàng"])
def update_stock(row_id: int, delta: RowDelta, credentials: HTTPAuthorizationCredentials = Security(bearer)):
    """Save a single history-view row using the rules at streamlit_tab_inventory.py:732–788."""
    with grid_session(credentials, "Kho hàng", "verify_password", "is_kho_history", "KHO_HISTORY_LOCK",
                      "MISA_CODE_MAX", "parse_number", "is_cell_formula", "eval_cell_formula", "fmt_num") as ns:
        current = require_version(ns, "crm_purchases", row_id, delta.xmin)
        validate_fields(delta.changes, STOCK_FIELDS)
        patch = stock_patch(ns, current, delta)
        return save_versioned(ns, "crm_purchases", row_id, delta, current, patch)


def stock_patch(ns, current, delta):
    clean, number = ns["safe_str"], ns["parse_number"]
    values = {**current, **delta.changes}
    price_fields = (("buying_price_rmb", "RMB", 2), ("exchange_rate", "RATE", 2), ("buying_price_vnd", "BUY", 0))
    formula_values = {key: number(current.get(col)) for col, key, _ in price_fields}
    formula_values["QTY"] = number(current.get("qty"))
    for field, key, places in price_fields:
        if field in delta.changes and ns["is_cell_formula"](values[field]):
            result = ns["eval_cell_formula"](values[field], formula_values)
            if result is None:
                raise HTTPException(422, f"Công thức không hợp lệ: {field}.")
            formula_values[key] = round(result, places)
            values[field] = ns["fmt_num"](formula_values[key])

    changes = {key: values[key] for key in delta.changes if clean(values[key]) != clean(current.get(key))}
    if ns["is_kho_history"](current) and set(changes) & ns["KHO_HISTORY_LOCK"]:
        raise HTTPException(422, "Không được sửa cột đã khóa của dòng lịch sử PO.")
    if len(clean(changes.get("item_code"))) > ns["MISA_CODE_MAX"]:
        raise HTTPException(422, "Mã nội bộ vượt giới hạn độ dài của MISA.")
    require_clear_password(ns, current, changes, delta.password)
    if not changes:
        return {}

    patch = {key: number(value) if key in STOCK_NUMBERS else clean(value) for key, value in changes.items()}
    if "sku" in patch:
        patch["sku"] = patch["sku"].upper()
    rmb, rate, vnd, qty = (number(values.get(key)) for key in ("buying_price_rmb", "exchange_rate", "buying_price_vnd", "qty"))
    qty = qty or 1
    if {"buying_price_rmb", "exchange_rate"} & changes.keys() and "buying_price_vnd" not in changes and rmb > 0 and rate > 0:
        vnd = round(rmb * rate, 0)
        patch["buying_price_vnd"] = vnd
    patch["total_buying_price_rmb"] = round(rmb * qty, 2)
    patch["total_buying_price_vnd"] = round(vnd * qty, 0)
    if {"po_unit_price_vnd", "qty"} & changes.keys() and "po_total_price_vnd" not in changes:
        patch["po_total_price_vnd"] = round(number(values.get("po_unit_price_vnd")) * qty, 0)
    return patch

