"""Require a fresh explicit decision when a saved quotation already exists."""
from dataclasses import dataclass
from hashlib import sha256
import json
import re

REVISION = re.compile(r"-R(\d+)$", re.IGNORECASE)


@dataclass(frozen=True)
class QuoteSaveChoice:
    action: str
    quote_no: str
    history_id: str = ""
    token: str = ""
    business_date: str = ""


def _text(value):
    return str(value or "").strip()


def _family(value):
    return REVISION.sub("", _text(value))


def _version(value):
    match = REVISION.search(_text(value))
    return int(match.group(1)) if match else 0


def quote_revision_choice(rows, customer, quote_no, choice=None, token=None):
    customer, quote_no = _text(customer), _text(quote_no)
    family = _family(quote_no)
    if not family or not customer:
        raise ValueError("Cần khách hàng và số báo giá.")
    rows = [r for r in rows if _family(r.get("quote_no")).casefold() == family.casefold()
            and not _text(r.get("history_id")).startswith("IMP-")]
    if any(_text(r.get("customer")).casefold() != customer.casefold() for r in rows):
        raise ValueError("Số báo giá đã thuộc khách hàng khác.")
    if choice == "cancel":
        return QuoteSaveChoice("cancel", quote_no)
    if not rows:
        if choice is not None:
            raise ValueError("Lịch sử đã thay đổi. Hãy mở lại báo giá trước khi lưu.")
        return QuoteSaveChoice("create", f"{family}-R1")

    latest = max(rows, key=lambda r: _version(r.get("quote_no")))
    exact = [r for r in rows if _text(r.get("quote_no")).casefold() == quote_no.casefold()]
    if not exact and _version(quote_no) and _version(quote_no) != 1:
        raise ValueError("Không tìm thấy phiên bản đang sửa. Hãy mở lại báo giá từ lịch sử.")
    target = exact or [r for r in rows if _text(r.get("quote_no")).casefold() == _text(latest.get("quote_no")).casefold()]
    ids = {_text(r.get("history_id")) for r in target}
    if len(ids) != 1 or "" in ids:
        raise ValueError("Không xác định duy nhất bản cần ghi đè.")
    keyed = [json.dumps(r, sort_keys=True, default=str, ensure_ascii=False) for r in rows]
    current = sha256(json.dumps([customer.casefold(),quote_no.casefold(), sorted(keyed)],ensure_ascii=False).encode()).hexdigest()
    history_id = next(iter(ids))
    name = _text(target[0].get("quote_no"))
    days = {_text(r.get("date")) for r in target}
    matched_day = next(iter(days)) if len(days) == 1 else ""
    if choice is None:
        return QuoteSaveChoice("confirm", name, history_id, current, matched_day)
    if token != current:
        raise ValueError("Lịch sử đã thay đổi. Hãy xem lại rồi xác nhận lại.")
    if choice == "overwrite":
        return QuoteSaveChoice("overwrite", name, history_id, current, matched_day)
    if choice == "version":
        return QuoteSaveChoice("create", f"{_family(latest.get('quote_no'))}-R{max(1, _version(latest.get('quote_no'))) + 1}")
    raise ValueError("Lựa chọn lưu không hợp lệ.")


@dataclass(frozen=True)
class SaveConfirmation:
    decision: QuoteSaveChoice
    digest: str
    actor: str
    export: bool


def _digest_payload(rows):
    return sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


def bind_save_confirmation(decision, draft_rows, actor, export):
    if decision.action != "confirm":
        raise ValueError("Không thể xác nhận báo giá này.")
    return SaveConfirmation(decision, _digest_payload(draft_rows), str(actor), bool(export))


def check_save_confirmation(pending, draft_rows, actor, choice):
    if choice not in {"overwrite", "version"} or pending.actor != str(actor) or pending.digest != _digest_payload(draft_rows):
        raise ValueError("Bản nháp đã thay đổi. Hãy bấm Lưu hoặc Xuất để xác nhận lại.")
    return pending.decision.token, pending.export


def overwrite_rows(decision, records, current, lock=None, *, selected_day=None):
    from crm_quote_business_date import parse_quote_business_date as to_date
    if decision.action != "overwrite" or not decision.history_id or not records:
        raise ValueError("Không xác định được báo giá cần ghi đè.")
    target = [r for r in current if _text(r.get("history_id")) == decision.history_id]
    dates = {_text(r.get("date")) for r in target}
    owners = {_text(r.get("created_by")) for r in target}
    customers = {_text(r.get("customer")) for r in target}
    if (not target or len(dates) != 1 or not to_date(next(iter(dates))) or len(owners) != 1 or len(customers) != 1
            or any(_text(r.get("quote_no")) != decision.quote_no for r in target)
            or any(r.get("winrate_row_id") is None for r in target)):
        raise ValueError("Bản đã lưu có định danh hoặc ngày không thống nhất; không ghi đè.")
    saved = next(iter(dates))
    if selected_day is not None and to_date(saved) != to_date(selected_day):
        raise ValueError("Không ghi đè khi đổi ngày báo giá. Chọn Tạo phiên bản mới hoặc giữ ngày cũ.")
    if lock and to_date(saved) <= lock:
        raise ValueError("Kỳ của báo giá đã khóa; không được ghi đè.")
    result = [{**{k:v for k,v in r.items() if k not in {"id", "winrate_row_id"}},
               "history_id": decision.history_id, "quote_no": decision.quote_no,
               "date": saved, "created_by": next(iter(owners)), "customer": next(iter(customers))}
              for r in records]
    return result, target
