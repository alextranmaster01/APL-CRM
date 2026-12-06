"""Read-only order urgency classifier. No API, database access or side effects."""
from datetime import date
from typing import Optional

def urgency(due_iso: Optional[str], completed: bool = False, missing_prerequisite: bool = False, today: Optional[date] = None) -> dict:
    if completed:
        return {"level": "done", "days": None, "reason": "Đã hoàn tất"}
    if not due_iso:
        return {"level": "unknown", "days": None, "reason": "Thiếu hạn giao"}
    try:
        due = date.fromisoformat(due_iso)
    except (TypeError, ValueError):
        return {"level": "unknown", "days": None, "reason": "Hạn giao không hợp lệ"}
    days = (due - (today or date.today())).days
    if days < 0:
        return {"level": "critical", "days": days, "reason": "Quá hạn chưa hoàn tất"}
    if missing_prerequisite and days <= 3:
        return {"level": "warning", "days": days, "reason": "Sắp đến hạn và thiếu điều kiện giao"}
    if missing_prerequisite:
        return {"level": "attention", "days": days, "reason": "Thiếu điều kiện giao"}
    return {"level": "normal", "days": days, "reason": "Chưa phát hiện nguy cơ theo quy tắc cơ bản"}
