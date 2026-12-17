"""Session-authenticated SKU delta edits for Master data."""
from contextlib import contextmanager

from fastapi import APIRouter, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field

from legacy_loader import LOCK, legacy
from occ import Conflict

router = APIRouter(prefix="/api/master", tags=["Master data"])
bearer = HTTPBearer(auto_error=False)
SKU_COLUMNS = "id,xmin,sku,item_name,specs,unit,item_type,vat_pct,source,misa_synced"
CONFLICT_TEXT = "Dữ liệu dòng này vừa được người khác cập nhật, vui lòng tải lại để tránh ghi đè"


class SkuDelta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    xmin: str = Field(pattern=r"^[0-9]{1,10}$")
    item_name: str | None = None
    specs: str | None = None
    unit: str | None = None
    item_type: str | None = None
    vat_pct: float | None = None
    misa_synced: bool | None = None
    password: str = ""


class RequestStreamlit:
    def __init__(self, original, token):
        self.original = original
        self.query_params = {"s": token}
        self.session_state = {}

    def __getattr__(self, name):
        return getattr(self.original, name)


def sku_conflict(row_id, row=None):
    return Conflict(CONFLICT_TEXT, {"version": str(row["xmin"]) if row else ""}, [row_id])


@contextmanager
def grid_session(credentials, page, *dependencies):
    if not credentials:
        raise HTTPException(401, "Cần phiên đăng nhập APL-CRM.")
    lg = legacy()
    with LOCK:
        lg.load_app("_resume_session", "load_users", "ROLE_PAGES", *dependencies)
        ns = lg.ns
        original_st = ns["st"]
        context = RequestStreamlit(original_st, credentials.credentials)
        had_user = "CURRENT_USER" in ns
        original_user = ns.get("CURRENT_USER")
        ns["st"] = context
        try:
            user = ns["_resume_session"](ns["load_users"]())
            if not user:
                raise HTTPException(401, "Phiên đăng nhập đã hết hạn hoặc không hợp lệ.")
            actor = context.session_state["auth_user"]
            if page not in ns["ROLE_PAGES"].get(actor["role"], ()):
                raise HTTPException(403, f"Không có quyền truy cập {page}.")
            ns["CURRENT_USER"] = actor
            yield ns
        finally:
            ns["st"] = original_st
            if had_user:
                ns["CURRENT_USER"] = original_user
            else:
                ns.pop("CURRENT_USER", None)


@router.get("/skus/{row_id}")
def get_sku(row_id: int, credentials: HTTPAuthorizationCredentials = Security(bearer)):
    with grid_session(credentials, "Master data") as ns:
        rows = ns["supabase"].table("crm_items").select(SKU_COLUMNS).eq("id", row_id).execute().data or []
        if not rows:
            raise HTTPException(404, "Mã hàng đã bị xoá hoặc không tồn tại.")
        return rows[0]


@router.patch("/skus/{row_id}")
def save_sku(row_id: int, delta: SkuDelta, credentials: HTTPAuthorizationCredentials = Security(bearer)):
    with grid_session(credentials, "Master data", "verify_password", "SKU_PREFIX", "vat_opt", "is_true") as ns:
        return apply_sku_delta(ns, row_id, delta)


def apply_sku_delta(ns, row_id, delta):
    """Use the SKU save rules in streamlit_tab_master.py, lines 473–482."""
    db = ns["supabase"]
    current_rows = db.table("crm_items").select(SKU_COLUMNS).eq("id", row_id).execute().data or []
    current = current_rows[0] if current_rows else None
    if current is None or str(current["xmin"]) != delta.xmin:
        raise sku_conflict(row_id, current)

    clean = ns["safe_str"]
    patch = {}
    cleared = False
    for field in ("item_name", "specs", "unit", "item_type"):
        if field in delta.model_fields_set and clean(getattr(delta, field)) != clean(current.get(field)):
            value = clean(getattr(delta, field))
            if field == "item_type" and value and value not in ns["SKU_PREFIX"]:
                raise HTTPException(422, "Loại mã hàng không hợp lệ.")
            cleared |= not value
            patch[field] = value

    if "vat_pct" in delta.model_fields_set:
        value = delta.vat_pct
        if value is not None and value not in (0, 8, 10):
            raise HTTPException(422, "VAT phải là 0, 8 hoặc 10%.")
        old_vat = float(ns["vat_opt"](current["vat_pct"])) if clean(current.get("vat_pct")) else None
        if value != old_vat:
            cleared |= value is None
            patch["vat_pct"] = ns["to_float"](value)

    if "misa_synced" in delta.model_fields_set:
        value = bool(delta.misa_synced)
        if value != ns["is_true"](current.get("misa_synced")):
            patch["misa_synced"] = "Y" if value else ""

    if cleared and not ns["verify_password"](delta.password):
        raise HTTPException(403, "Nhập đúng mật khẩu để xác nhận xoá trắng ô đang có dữ liệu.")
    if not patch:
        return {"changed": False, "row": current}

    updated = db.table("crm_items").update(patch).eq("id", row_id).eq("xmin", delta.xmin).execute().data or []
    if not updated:
        raise sku_conflict(row_id)
    rows = db.table("crm_items").select(SKU_COLUMNS).eq("id", row_id).execute().data or []
    return {"changed": True, "row": rows[0] if rows else None}

