"""T05 – Duyệt báo giá lãi thấp (MISA M24-01). Logic thuần (không Streamlit / DB) để test được.

Quy tắc:
- crm_settings: quote_approval_enabled (mặc định TẮT), quote_approval_min_pct, quote_approval_scope ('total' | 'line', mặc định total).
- % lãi = Σ Profit(VND) / Σ Total price(VND) × 100 (đúng công thức quote_calculate, KHÔNG tính lại lãi).
- pct < ngưỡng -> phải duyệt; bằng ngưỡng -> không. Chờ duyệt = chưa có quyết định cho đúng bản (khách + số BG + chữ ký nội dung).
- Sửa giá sau khi duyệt -> chữ ký đổi (lưu lại thành -R1…) -> về Chờ duyệt.
"""
import json, re

SETTINGS_TABLE = "crm_settings"
APPROVAL_TABLE = "crm_quote_approvals"
APPROVE_ROLES = {"Giám đốc"}
PENDING, APPROVED, REJECTED, NOT_NEEDED = "Chờ duyệt", "Đã duyệt", "Từ chối", ""


def _num(v):
    if v is None or isinstance(v, bool): return 0.0
    if isinstance(v, (int, float)): return float(v) if v == v and abs(v) != float("inf") else 0.0
    s = re.sub(r"[^\d.\-]", "", str(v).replace(",", ""))
    try: return float(s) if s not in ("", "-", ".", "-.") else 0.0
    except ValueError: return 0.0


def _true(v):
    return str(v).strip().lower() in ("1", "true", "y", "yes", "on", "bật", "có")


def config(settings_rows):
    """[{key, value}] -> {enabled, min_pct, scope}. Bảng chưa có / thiếu khóa / sai số -> TẮT (giữ hành vi cũ)."""
    kv = {str(r.get("key") or "").strip(): r.get("value") for r in (settings_rows or [])}
    try: min_pct = float(str(kv.get("quote_approval_min_pct", "")).replace(",", "."))
    except ValueError: min_pct = None
    scope = "line" if str(kv.get("quote_approval_scope") or "").strip().lower() == "line" else "total"
    on = _true(kv.get("quote_approval_enabled")) and min_pct is not None
    return {"enabled": on, "min_pct": min_pct if min_pct is not None else 0.0, "scope": scope}


def _pair(r):
    """Dòng bảng tính (Profit(VND)/Total price(VND)) hoặc dòng crm_quotations_log (profit_vnd/total_price_vnd)."""
    if "Total price(VND)" in r or "Profit(VND)" in r: return _num(r.get("Profit(VND)")), _num(r.get("Total price(VND)"))
    return _num(r.get("profit_vnd")), _num(r.get("total_price_vnd"))


def total_pct(rows):
    """% lãi tổng báo giá; tổng giá bán <= 0 -> None (không xét được)."""
    p = t = 0.0
    for r in rows or []:
        a, b = _pair(r); p += a; t += b
    return p / t * 100 if t > 0 else None


def low_pct(rows, cfg):
    """% lãi dùng để xét theo phạm vi cấu hình: tổng, hoặc dòng thấp nhất (scope=line)."""
    if cfg.get("scope") == "line":
        ps = [a / b * 100 for a, b in map(_pair, rows or []) if b > 0]
        return min(ps) if ps else None
    return total_pct(rows)


def needs_approval(rows, cfg):
    if not cfg.get("enabled"): return False
    pct = low_pct(rows, cfg)
    return pct is not None and pct < float(cfg.get("min_pct", 0))


def content_sig(rows):
    """Chữ ký bản báo giá (dòng bảng tính / full_data): hàng, SL, giá bán, AP, giá vốn, lãi. Đổi giá -> đổi chữ ký."""
    g = lambda r, *ks: next((r.get(k) for k in ks if k in r), "")
    key = sorted((str(g(r, "Item code", "item_code")).strip().upper(), str(g(r, "Item name", "item_name")).strip().upper(),
                  str(g(r, "Specs", "specs")).strip().upper(), round(_num(g(r, "Q'ty", "qty")), 6),
                  round(_num(g(r, "Unit price(VND)", "unit_price")), 4), round(_num(g(r, "AP price(VND)", "ap_price_vnd")), 4),
                  round(_num(g(r, "Buying price(VND)", "buying_price_vnd")), 4), round(_pair(r)[0]))
                 for r in rows or [])
    return json.dumps(key, ensure_ascii=False)


def _k(customer, quote_no):
    return (str(customer or "").strip().lower(), str(quote_no or "").strip().upper())


def decision(approvals, customer, quote_no, sig):
    """Quyết định MỚI NHẤT cho đúng khách + số BG + chữ ký; không có -> None."""
    hit = [a for a in approvals or [] if _k(a.get("customer"), a.get("quote_no")) == _k(customer, quote_no) and a.get("sig") == sig]
    return max(hit, key=lambda a: (str(a.get("decided_at") or ""), _num(a.get("id")))) if hit else None


def approved_sig(approvals, customer, sig):
    """Bảng tính đang mở (chưa biết số bản) khớp 1 bản đã duyệt của khách này (cùng chữ ký, quyết định mới nhất = duyệt)."""
    last = {}
    for a in approvals or []:
        if str(a.get("customer") or "").strip().lower() != str(customer or "").strip().lower() or a.get("sig") != sig: continue
        k = _k(a.get("customer"), a.get("quote_no"))
        if k not in last or (str(a.get("decided_at") or ""), _num(a.get("id"))) > (str(last[k].get("decided_at") or ""), _num(last[k].get("id"))):
            last[k] = a
    return any(a.get("status") == "approved" for a in last.values())


def status(rows, cfg, approvals, customer, quote_no):
    """'' (không cần duyệt / tắt) | Chờ duyệt | Đã duyệt | Từ chối."""
    if not needs_approval(rows, cfg): return NOT_NEEDED
    d = decision(approvals, customer, quote_no, content_sig(rows))
    return {None: PENDING, "approved": APPROVED, "rejected": REJECTED}[d and d.get("status")]


def can_send(rows, cfg, approvals, customer, quote_no=None, role=""):
    """Được xuất PDF / gửi khách / chuyển PO? Người có quyền duyệt không bị chặn (tự chịu trách nhiệm)."""
    if role in APPROVE_ROLES or not needs_approval(rows, cfg): return True
    if quote_no: return status(rows, cfg, approvals, customer, quote_no) == APPROVED
    return approved_sig(approvals, customer, content_sig(rows))


def make_decision(customer, quote_no, rows, approve, reason, user, role, now):
    """-> dòng crm_quote_approvals. Sales tự duyệt -> PermissionError; Từ chối thiếu lý do -> ValueError."""
    if role not in APPROVE_ROLES: raise PermissionError("Chỉ Giám đốc được duyệt / từ chối báo giá.")
    reason = str(reason or "").strip()
    if not approve and not reason: raise ValueError("Từ chối báo giá phải ghi lý do.")
    pct = total_pct(rows)
    return {"customer": str(customer or "").strip(), "quote_no": str(quote_no or "").strip(), "sig": content_sig(rows),
            "pct": round(pct, 4) if pct is not None else None, "status": "approved" if approve else "rejected",
            "reason": reason, "decided_by": user, "decided_at": now}


def pending_quotes(logs, cfg, approvals):
    """crm_quotations_log -> bản MỚI NHẤT mỗi (khách, số BG gốc) đang Chờ duyệt, mới nhất trước.
    Dùng full_data trong config_data (giống bảng tính) để chữ ký khớp lúc Sales xuất file."""
    if not cfg.get("enabled"): return []
    groups, latest = {}, {}
    base = lambda q: re.sub(r"-R\d+$", "", str(q or "").strip(), flags=re.I).upper()
    rev = lambda q: int(m.group(1)) if (m := re.search(r"-R(\d+)$", str(q or "").strip(), flags=re.I)) else 0
    for h in logs or []:
        if str(h.get("history_id") or "").startswith("IMP-") or not str(h.get("quote_no") or "").strip(): continue
        c, q = str(h.get("customer") or "").strip(), str(h.get("quote_no") or "").strip()
        groups.setdefault((c, q), []).append(h)
        b = (c.lower(), base(q))
        if rev(q) >= rev(latest.get(b, ("", ""))[1]): latest[b] = (c, q)
    out = []
    for c, q in latest.values():
        recs = groups[(c, q)]
        try: rows = (json.loads(recs[0].get("config_data") or "{}") or {}).get("full_data") or []
        except (ValueError, TypeError): rows = []
        rows = rows or recs
        if status(rows, cfg, approvals, c, q) == PENDING:
            out.append({"customer": c, "quote_no": q, "date": str(recs[0].get("date") or "")[:10], "created_by": str(recs[0].get("created_by") or ""),
                        "pct": low_pct(rows, cfg), "total": sum(_pair(r)[1] for r in rows), "rows": rows})
    return sorted(out, key=lambda x: (x["date"], x["quote_no"]), reverse=True)
