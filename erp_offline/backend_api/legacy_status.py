"""Trạng thái Duyệt báo giá (quote_approval) + Khóa kỳ (erp_period_lock) – gọi đúng hàm gốc của app:
qa_cfg / qa_approvals / qa_block_msg / QA.* (streamlit_app.py ~11795) và period_lock / _PL.* (streamlit_app.py ~1882)."""
from legacy_loader import LOCK, legacy

APP = ("qa_cfg", "qa_approvals", "qa_block_msg", "QA", "period_lock", "_PL", "safe_str", "_read_table")
_ready = False


def ensure():
    global _ready
    with LOCK:
        if not _ready:
            legacy().load_app(*APP)
            _ready = True
        return legacy().ns


def user_role(ns, user):
    """Vai trò của tài khoản (crm_users.role) – quyết định ai được xuất báo giá chưa duyệt (QA.APPROVE_ROLES)."""
    u = (user or "").strip().lower()
    if not u: return ""
    try: return next((ns["safe_str"](r.get("role")) for r in ns["_read_table"]("crm_users") if ns["safe_str"](r.get("username")).lower() == u), "")
    except Exception: return ""


def quote_status(body):
    ns = ensure()
    with LOCK:
        QA = ns["QA"]; rows = body.get("rows") or []; cust = (body.get("customer") or "").strip()
        cfg = ns["qa_cfg"](); appr = ns["qa_approvals"](); role = user_role(ns, body.get("user"))
        need = QA.needs_approval(rows, cfg)
        st = QA.status(rows, cfg, appr, cust, (body.get("quote_no") or "").strip()) if need else ""
        can = QA.can_send(rows, cfg, appr, cust, role=role)        # như nút XUẤT gốc (không truyền số BG)
        pct = QA.low_pct(rows, cfg)
        return {"enabled": cfg.get("enabled"), "min_pct": cfg.get("min_pct"), "scope": cfg.get("scope"), "pct": pct,
                "needs_approval": need, "status": st, "can_send": can, "role": role,
                "message": ns["qa_block_msg"](rows, cfg) if not can else ""}


def period_status(body):
    ns = ensure()
    with LOCK:
        PL = ns["_PL"]; lock = ns["period_lock"]()
        d = PL.to_date(body.get("date")) if body.get("date") else None
        locked = bool(lock and d and d <= lock)
        return {"lock_until": lock.isoformat() if lock else None, "date": d.isoformat() if d else None, "locked": locked,
                "message": f"🔒 {PL.message(lock)}" if locked else ""}
