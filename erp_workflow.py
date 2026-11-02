"""Pure, read-only ERP workflow helpers for APL CRM.

No Streamlit, no Supabase calls, no side effects. Safe to test without secrets.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import date, datetime
from typing import Any, Iterable, Mapping
import unicodedata

# Priority is explicit, not inferred from text descriptions.
ALERT_TYPES = {
    "not_ordered": ("Chưa xác nhận đặt NCC", "Nghiêm trọng", "Tracking", "Mở cảnh báo và cập nhật xác nhận đã đặt hàng"),
    "order_soon": ("Sắp quá hạn đặt NCC", "Cao", "Tracking", "Xác nhận đặt hàng NCC trước khi quá hạn"),
    "late_ncc": ("NCC giao trễ", "Nghiêm trọng", "Tracking", "Liên hệ NCC, cập nhật ETA có bằng chứng"),
    "overdue": ("Giao khách quá hạn", "Nghiêm trọng", "Tracking", "Kiểm tra hàng sẵn, liên hệ khách và cập nhật tiến độ"),
    "due_soon": ("Sắp hạn giao", "Cao", "Tracking", "Kiểm tra điều kiện giao và lịch vận chuyển"),
    "ready": ("Hàng sẵn cần giao", "Cao", "Tracking", "Chốt giao tại Tracking, lưu hình ảnh và biên bản"),
    "need_invoice": ("Đã giao chưa hóa đơn", "Cao", "Hóa đơn & Chứng từ", "Kiểm tra chứng từ và xuất hóa đơn"),
    "pay_overdue": ("Công nợ quá hạn", "Nghiêm trọng", "Hóa đơn & Chứng từ", "Đối chiếu AR và đôn đốc thu tiền"),
    "pay_soon": ("Công nợ sắp hạn", "Theo dõi", "Hóa đơn & Chứng từ", "Đối chiếu điều khoản và ngày thanh toán"),
    "follow_overdue": ("PO đếm ngược đã quá hạn", "Nghiêm trọng", "Tracking", "Mở Đếm ngược giao hàng, chọn PO và cập nhật số lượng đã giao"),
    "follow_today": ("PO phải giao hôm nay", "Cao", "Tracking", "Kiểm tra tồn thực tế, chứng từ và chốt lịch giao"),
    "follow_soon": ("PO sẽ đến hạn giao", "Theo dõi", "Tracking", "Xác nhận kế hoạch giao trước hạn"),
    "delivery_due_unknown": ("PO chưa có hạn giao", "Nghiêm trọng", "Tracking", "Vào Đếm ngược giao hàng → nhập ngày phải giao chính xác"),
    "doc_review": ("Hồ sơ giao hàng / hóa đơn chưa đủ", "Cao", "Hóa đơn & Chứng từ", "Vào Theo PO → kiểm tra rồi tải đúng file chứng từ tại tab Chứng từ"),
    "customer_due_unknown": ("Chưa rõ hạn khách trả tiền", "Cao", "Hóa đơn & Chứng từ", "Mở Thanh toán & xuất HĐ → xác nhận ngày đến hạn với khách"),
    "customer_paid_unverified": ("Đã thu nhưng thiếu ngày nhận", "Cao", "Hóa đơn & Chứng từ", "Đối chiếu sao kê và cập nhật ngày thực nhận"),
    "supplier_pay_overdue": ("Quá hạn trả nhà cung cấp", "Nghiêm trọng", "Hóa đơn & Chứng từ", "Vào Trả NCC → đối chiếu UNC, ngày trả và xác nhận kế hoạch thanh toán"),
    "supplier_pay_soon": ("Sắp đến hạn trả nhà cung cấp", "Cao", "Hóa đơn & Chứng từ", "Vào Trả NCC → chuẩn bị lệnh chuyển tiền và chứng từ"),
    "supplier_due_unknown": ("Chưa xác minh hạn trả NCC", "Cao", "Hóa đơn & Chứng từ", "Vào Trả NCC → xác nhận điều khoản và ngày hạn trả"),
    "supplier_paid_unverified": ("Trả NCC chưa đủ thông tin", "Cao", "Hóa đơn & Chứng từ", "Vào Trả NCC → bổ sung ngày thanh toán và số UNC"),
    "supplier_plan_review": ("PO NCC chưa có lịch thanh toán", "Cao", "Hóa đơn & Chứng từ", "Vào Trả NCC → kiểm tra điều khoản rồi tạo lịch trả"),
    "customs_review": ("Bộ hồ sơ nhập khẩu cần kiểm tra", "Cao", "Tracking", "Vào Kiện hàng & HQ → bổ sung invoice, thông quan hoặc tờ khai ECUS theo cảnh báo"),
}
PRIORITY = {"Nghiêm trọng": 0, "Cao": 1, "Theo dõi": 2}

WORKFLOW_STEPS = (
    ("01", "Nhận yêu cầu", "Báo giá", "Xác định khách hàng, mã hàng và yêu cầu"),
    ("02", "Báo giá", "Báo giá", "Giá mua, tỷ giá, phí, lãi và phiên bản báo giá"),
    ("03", "Khách chấp nhận", "Báo giá", "Ghi nhận trúng báo giá hoặc lý do từ chối"),
    ("04", "Nhận PO khách", "Quản lý PO", "Kiểm số PO, khách và từng dòng hàng"),
    ("05", "Tạo PO nhà cung cấp", "Quản lý PO", "Khớp chi tiết PO khách với đơn mua"),
    ("06", "Xác nhận đã đặt NCC", "Tracking", "Chỉ chuyển trạng thái khi thực tế đã gửi và NCC xác nhận"),
    ("07", "Vận chuyển & hải quan", "Tracking", "Theo dõi kiện, tờ khai, phí và ETA"),
    ("08", "Nhận hàng & QC", "Tracking", "Kiểm đếm thực nhận, chất lượng và chênh lệch"),
    ("09", "Hàng mượn / thay thế", "Tracking", "Theo dõi riêng hàng cho mượn và lịch thu hồi / bù hàng"),
    ("10", "Giao hàng khách", "Tracking", "Một điểm chốt giao, ảnh chứng từ và số lượng thực giao"),
    ("11", "Hóa đơn & bộ chứng từ", "Hóa đơn & Chứng từ", "Đối chiếu số lượng đã giao và điều kiện xuất HĐ"),
    ("12", "Thu tiền & trả NCC", "Hóa đơn & Chứng từ", "Theo dõi AR/AP, số tiền còn phải thu/phải trả"),
    ("13", "Đóng PO & phân tích", "Dashboard", "Đủ thanh toán, chứng từ, đóng và ghi nhận lãi thực"),
)


def _norm(value: Any) -> str:
    """Normalize identifiers consistently without transliterating meaningful codes."""
    return unicodedata.normalize("NFKC", str(value or "")).strip().casefold()


def po_customers_for_number(rows: Iterable[Mapping[str, Any]], po: Any, customer: Any) -> list[str]:
    """Warn about a PO used by OTHER customers. Repeated item lines are not duplicates."""
    number, excluded = _norm(po), _norm(customer)
    if not number or not excluded:
        return []
    result: dict[str, str] = {}
    for row in rows:
        if _norm(row.get("po_number")) != number:
            continue
        other = str(row.get("customer") or "").strip()
        if other and _norm(other) != excluded:
            result[_norm(other)] = other
    return sorted(result.values(), key=str.casefold)


def cross_customer_conflicts(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Return one conflict per PO, not one warning per line item."""
    groups: dict[str, dict[str, str]] = defaultdict(dict)
    originals: dict[str, str] = {}
    for row in rows:
        po = str(row.get("po_number") or "").strip()
        customer = str(row.get("customer") or "").strip()
        if not po or not customer:
            continue
        key = _norm(po)
        originals.setdefault(key, po)
        groups[key][_norm(customer)] = customer
    return [
        {"Số PO": originals[k], "Khách hàng khác nhau": ", ".join(sorted(v.values(), key=str.casefold)), "Số khách": len(v)}
        for k, v in sorted(groups.items()) if len(v) > 1
    ]


def _safe_due(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raw = str(value or "").strip()[:10]
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            pass
    return None


def follow_delivery_alerts(rows: Iterable[Mapping[str, Any]], today: date) -> dict[str, list[dict[str, Any]]]:
    """Aggregate incomplete PO-follow *item rows* to one actionable PO per customer.

    This adds file-synced PO rows that might have no matching crm_tracking entry.
    No writes, and no assumption that one delivered item means an entire PO is delivered.
    """
    grouped: dict[tuple[str, str], list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        po = str(row.get("po_no") or "").strip()
        customer = str(row.get("customer") or "").strip()
        if po and customer and _norm(row.get("status")) != "delivered":
            grouped[(_norm(customer), _norm(po))].append(row)
    result: dict[str, list[dict[str, Any]]] = {
        "follow_overdue": [], "follow_today": [], "follow_soon": []
    }
    for items in grouped.values():
        due_rows = [(_safe_due(r.get("deadline")), r) for r in items]
        due_rows = [(d, r) for d, r in due_rows if d is not None]
        if not due_rows:
            continue
        due, row = min(due_rows, key=lambda pair: pair[0])
        remaining = (due - today).days
        group = "follow_overdue" if remaining < 0 else "follow_today" if remaining == 0 else "follow_soon" if remaining <= 7 else None
        if group is None:
            continue
        result[group].append({
            "PO": str(row.get("po_no") or "").strip(),
            "Đối tác": str(row.get("customer") or "").strip(),
            "Hạn": due.strftime("%d/%m/%Y") + (f" · quá {abs(remaining)} ngày" if remaining < 0 else " · hôm nay" if remaining == 0 else f" · còn {remaining} ngày"),
            "__target_kind": "follow",
            "__target_id": row.get("id"),
        })
    return result


def action_queue(alerts: Mapping[str, Iterable[Mapping[str, Any]]], allowed_pages: Iterable[str]) -> list[dict[str, Any]]:
    """Read-only queue. Respect page visibility, do not expose hidden accounting data."""
    pages = set(allowed_pages)
    actions = []
    unique = set()
    for group, (label, priority, route, instructions) in ALERT_TYPES.items():
        if route not in pages or "Tracking" not in pages:
            continue
        for row in (alerts or {}).get(group, ()):
            po = str(row.get("PO") or "").strip()
            who = str(row.get("Đối tác") or row.get("Khách hàng") or "").strip()
            identity = (group, _norm(po), _norm(who), str(row.get("__target_id") or ""))
            if identity in unique:
                continue
            unique.add(identity)
            actions.append({
                "Mức": priority,
                "Công việc": label,
                "PO": po,
                "Đối tác": who,
                "Hạn / tình trạng": str(row.get("Hạn") or ""),
                "Trang xử lý": route,
                "Hành động tiếp": instructions,
                "_group": group,
                "_target_kind": row.get("__target_kind"),
                "_target_id": row.get("__target_id"),
            })
    # Không đếm hai lần một PO KH nếu cả Tracking và bảng Đếm ngược cùng báo hạn.
    tracked = {(_norm(a["PO"]), _norm(a["Đối tác"])) for a in actions
               if a["_group"] in ("overdue", "due_soon", "ready")}
    actions = [a for a in actions if not (a["_group"].startswith("follow_") and
               (_norm(a["PO"]), _norm(a["Đối tác"])) in tracked)]
    actions.sort(key=lambda r: (PRIORITY[r["Mức"]], r["Công việc"], _norm(r["PO"])))
    return actions
