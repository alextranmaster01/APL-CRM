"""Pure presentation helpers for actionable APL CRM alerts.

No database writes and no business calculations. Designed for Streamlit 1.52.1.
"""
from __future__ import annotations
from collections import Counter
from typing import Mapping, Sequence

PAGE_SIZE = 8

# A single bucket may contain several operational groups; every warning opens its own list.
BUCKETS = (
    ("Quá hạn / khẩn", {"not_ordered", "late_ncc", "overdue", "follow_overdue", "pay_overdue", "supplier_pay_overdue"}),
    ("Sắp đến hạn", {"order_soon", "due_soon", "follow_today", "follow_soon", "pay_soon", "supplier_pay_soon"}),
    ("Thiếu thông tin", {"delivery_due_unknown", "doc_review", "customer_due_unknown", "customer_paid_unverified", "supplier_due_unknown", "supplier_paid_unverified", "supplier_plan_review", "customs_review"}),
    ("Việc cần thực hiện", {"ready", "need_invoice"}),
)


def identity(action: Mapping) -> str:
    """Stable selection key; using an index would open a different PO after filtering."""
    return "\x1f".join(str(action.get(k) or "") for k in ("_group", "PO", "Đối tác", "_target_kind", "_target_id"))


def counts(actions: Sequence[Mapping]) -> dict[str, int]:
    return {label: sum(str(item.get("_group")) in kinds for item in actions) for label, kinds in BUCKETS}


def bucket_for(group: str) -> str:
    for label, kinds in BUCKETS:
        if group in kinds:
            return label
    return "Tất cả"


def filter_actions(actions: Sequence[Mapping], category: str = "Tất cả", group: str = "", keyword: str = "") -> list[Mapping]:
    kinds = next((kinds for label, kinds in BUCKETS if label == category), None)
    term = str(keyword or "").strip().casefold()
    return [item for item in actions
            if (kinds is None or item.get("_group") in kinds)
            and (not group or item.get("_group") == group)
            and (not term or term in " ".join(str(item.get(k) or "") for k in
                 ("PO", "Đối tác", "Công việc", "Hạn / tình trạng", "Hành động tiếp")).casefold())]


def page_actions(actions: Sequence[Mapping], page: int, size: int = PAGE_SIZE):
    """Return bounded page and actual index; no alert is silently hidden after five cards."""
    total_pages = max(1, (len(actions) + size - 1) // size)
    page = max(1, min(int(page), total_pages))
    return list(actions[(page - 1) * size: page * size]), page, total_pages


def explain(action: Mapping) -> dict[str, str]:
    """Display the exact problem, owner and safe next step. Never say a record is complete from missing evidence."""
    due = str(action.get("Hạn / tình trạng") or "").strip() or "Chưa xác minh thời hạn / tình trạng"
    return {
        "title": str(action.get("Công việc") or "Cần kiểm tra"),
        "po": str(action.get("PO") or "").strip() or "Chưa xác định số PO / mã kiện",
        "partner": str(action.get("Đối tác") or "").strip() or "Chưa xác định đối tác",
        "due": due,
        "owner": str(action.get("Trang xử lý") or "Trung tâm công việc"),
        "next": str(action.get("Hành động tiếp") or "Kiểm tra chứng từ và trạng thái trước khi cập nhật"),
        "priority": str(action.get("Mức") or "Theo dõi"),
    }
