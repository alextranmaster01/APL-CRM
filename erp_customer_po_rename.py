"""Verified-app-entry wrapper for linked customer PO renaming.

Do not call until Streamlit integration explicitly supplies authenticated user,
trusted role and existing password verification callback. No password is stored.
"""
from dataclasses import dataclass
from typing import Callable, Any


class PORenameRejected(ValueError):
    pass


@dataclass(frozen=True)
class RenameRequest:
    customer: str
    old_po: str
    new_po: str
    username: str
    role: str


def rename_customer_po(
    request: RenameRequest,
    *,
    password: str,
    confirmed: bool,
    verify_current_password: Callable[[str, str], bool],
    rpc: Callable[[str, dict], Any],
) -> Any:
    """Run a privileged, atomic, DB-side rename after authorization.

    `rpc` must be a backend-only connector authorized to execute the new RPC.
    The UI must never ship a service-role token to the browser.
    """
    if request.role not in ("Giám đốc", "Admin"):
        raise PORenameRejected("Chỉ Giám đốc/Admin có quyền đổi số PO khách.")
    if not request.username.strip():
        raise PORenameRejected("Phiên đăng nhập không xác định; đăng nhập lại.")
    if not request.customer.strip() or not request.old_po.strip() or not request.new_po.strip():
        raise PORenameRejected("Nhập đầy đủ khách hàng và số PO cũ/mới.")
    if request.old_po.strip().casefold() == request.new_po.strip().casefold():
        raise PORenameRejected("Số PO mới trùng số PO cũ.")
    if not confirmed:
        raise PORenameRejected("Chưa tick xác nhận đổi số PO.")
    if not password:
        raise PORenameRejected("Chưa nhập mật khẩu tài khoản đang đăng nhập.")
    if not verify_current_password(request.username, password):
        raise PORenameRejected("Mật khẩu xác nhận không đúng.")

    payload = {
        "p_customer": request.customer.strip(),
        "p_old": request.old_po.strip(),
        "p_new": request.new_po.strip(),
        "p_actor": request.username.strip(),
    }
    # All table mutations must happen in the single Postgres function.
    result = rpc("crm_rename_linked_customer_po_v1", payload)
    if result is None:
        raise PORenameRejected("RPC không trả kết quả; kiểm tra lại trước khi thử tiếp.")
    return result
