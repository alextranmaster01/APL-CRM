"""Fail-closed routing for customer-PO versus unlinked stock-PO renames.

This module does not mutate data. It prevents the stock-only RPC from being
selected for a persisted customer PO. Integrate into Streamlit PO manager only
after end-to-end tests of linked-PO transaction and dependent tables.
"""
from dataclasses import dataclass
from enum import Enum


class RenameKind(str, Enum):
    CUSTOMER_PO = "customer_po"
    UNLINKED_STOCK_PO = "unlinked_stock_po"


@dataclass(frozen=True)
class PORenameContext:
    customer: str
    old_po: str
    new_po: str
    customer_order_rows: int
    stock_rows: int
    linked_rows: int


class UnsafePORename(ValueError):
    pass


def choose_rename_kind(ctx: PORenameContext) -> RenameKind:
    """Choose a target *without* performing an update.

    Never fall back to stock-only RPC when a customer PO exists. Refuse
    linked customer POs until a verified atomic linked-PO workflow exists.
    """
    if not all((ctx.customer.strip(), ctx.old_po.strip(), ctx.new_po.strip())):
        raise UnsafePORename("Thiếu khách hàng hoặc số PO cũ/mới.")
    if ctx.old_po.strip().casefold() == ctx.new_po.strip().casefold():
        raise UnsafePORename("Số PO mới trùng số PO hiện tại.")
    if min(ctx.customer_order_rows, ctx.stock_rows, ctx.linked_rows) < 0:
        raise UnsafePORename("Số dòng kiểm tra không hợp lệ.")
    if ctx.customer_order_rows:
        if ctx.linked_rows:
            raise UnsafePORename(
                "PO khách đã có liên kết. Không dùng công cụ đổi PO Kho; "
                "cần quy trình đổi PO khách đồng bộ nguyên tử và đối soát toàn bộ liên kết."
            )
        return RenameKind.CUSTOMER_PO
    if ctx.linked_rows:
        raise UnsafePORename("PO có liên kết; từ chối đổi trực tiếp.")
    if ctx.stock_rows:
        return RenameKind.UNLINKED_STOCK_PO
    raise UnsafePORename("Không tìm thấy PO gốc trong PO khách hoặc Kho.")
