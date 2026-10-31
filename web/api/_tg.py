# TỰ SINH: python web/api/_extract.py streamlit_app.py tg_digest > web/api/_tg.py – KHÔNG sửa tay.
import re, io, math
import json, html
import pandas as pd
from datetime import datetime, date, timedelta
from openpyxl import load_workbook
class np:  # không cần numpy trên Vercel
    integer = floating = ()

TG_MAX_LINES = 12

TG_SECTIONS = [("po", "🧾 ĐƠN HÀNG"), ("project", "🛠 DỰ ÁN"), ("issue", "⚠️ ISSUE"), ("other", "📌 KHÁC")]

def vn_now():
    """Giờ Việt Nam (server Streamlit Cloud chạy giờ UTC)."""
    return datetime.utcnow() + timedelta(hours=7)

def tg_esc(s):
    return safe_str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def _task_pct(v):
    return int(to_float(re.split(r"[%\s]", safe_str(v) or "0")[0]))

def tg_watch_items(data, today, now_utc=None):
    """Các việc cần chú ý: {key: (mục, dòng mô tả, quá_hạn?)}. data = {'tracking','payments','tasks','projects','issues'} (list dict).
    key có kèm HẠN -> đổi hạn rồi lại quá hạn thì báo lại 1 lần."""
    out = {}
    for r in data.get("tracking", []):
        otype, status = safe_str(r.get("order_type")), safe_str(r.get("status"))
        if (otype == "NCC" and status in ("Arrived", "Delivered")) or (otype == "KH" and status == "Delivered"): continue
        d = parse_date(r.get("eta"))
        if d and d < today:
            who = "giao cho khách" if otype == "KH" else "NCC giao về"
            out[f"late:trk:{otype}:{safe_str(r.get('po_no'))}:{d}"] = (
                "po", f"🔴 PO <b>{tg_esc(r.get('po_no'))}</b> · {tg_esc(r.get('partner'))} – {who} QUÁ HẠN {(today - d).days} ngày (hạn {d:%d/%m})", True)
    for r, h in order_pending(data.get("tracking", []), now_utc):     # PO NCC quá 24h chưa xác nhận đặt hàng
        if h >= ORDER_CONFIRM_HOURS:
            out[f"late:order:{safe_str(r.get('po_no'))}"] = (
                "po", f"🛒 PO NCC <b>{tg_esc(r.get('po_no'))}</b> · {tg_esc(r.get('partner'))} – {int(h)} giờ CHƯA xác nhận đã đặt hàng (quên đặt?)", True)
    late_po = {}                                     # Đếm ngược PO (crm_po_follow): gộp theo PO, không mỗi dòng hàng 1 tin
    for r in data.get("follow", []):
        if safe_str(r.get("status")) == "delivered": continue
        d = parse_po_date(r.get("deadline"))
        if d and d < today:
            k = (safe_str(r.get("customer")), safe_str(r.get("po_no")))
            late_po.setdefault(k, []).append((d, r))
    for (cus, po), lst in late_po.items():
        d = min(x[0] for x in lst)
        out[f"late:follow:{cus}:{po}:{d}"] = (
            "po", f"🔴 PO <b>{tg_esc(po)}</b> · {tg_esc(cus)} – {len(lst)} mặt hàng chưa giao, QUÁ HẠN {(today - d).days} ngày (hạn {d:%d/%m})", True)
    for p in data.get("payments", []):
        if is_paid_row(p): continue
        d = parse_date(p.get("eta_payment"))
        if d and d < today:
            out[f"late:pay:{safe_str(p.get('po_no'))}:{safe_str(p.get('invoice_no'))}:{d}"] = (
                "po", f"💰 Công nợ PO <b>{tg_esc(p.get('po_no'))}</b> · {tg_esc(p.get('partner'))} · HĐ {tg_esc(p.get('invoice_no')) or '-'} – "
                      f"QUÁ HẠN {(today - d).days} ngày (hạn {d:%d/%m}), kế toán CHƯA xác nhận đã nhận tiền", True)
    pname = {safe_str(p.get("project_code")): safe_str(p.get("project_name")) or safe_str(p.get("project_code")) for p in data.get("projects", [])}
    for t in data.get("tasks", []):
        if safe_str(t.get("status")) == "Done" or _task_pct(t.get("progress_pct")) >= 100: continue
        d = parse_date(t.get("end_date"))
        if d and d < today:
            out[f"late:task:{safe_str(t.get('project_code'))}:{safe_str(t.get('task_name'))}:{d}"] = (
                "project", f"🛠 <b>{tg_esc(pname.get(safe_str(t.get('project_code')), t.get('project_code')))}</b> · {tg_esc(t.get('task_name'))} "
                           f"({tg_esc(t.get('assignee')) or 'chưa giao'}) – QUÁ HẠN {(today - d).days} ngày, đang {_task_pct(t.get('progress_pct'))}%", True)
    for p in data.get("projects", []):              # Dự án: BƯỚC TIẾP THEO quá hạn (chống quên – user 24/10)
        if not prj_is_open(p): continue
        d = parse_date(p.get("next_due"))
        if d and d < today:
            out[f"late:prjnext:{safe_str(p.get('project_code'))}:{d}:{norm_key(p.get('next_action'))[:40]}"] = (
                "project", f"⏰ <b>{tg_esc(p.get('project_name') or p.get('project_code'))}</b> · bước tiếp theo "
                           f"<i>{tg_esc(p.get('next_action')) or '(chưa ghi)'}</i> ({tg_esc(p.get('owner')) or 'chưa giao'}) – QUÁ HẠN {(today - d).days} ngày", True)
    for i in data.get("issues", []):
        if safe_str(i.get("status")) in ("Resolved", "Closed"): continue
        d = parse_date(safe_str(i.get("last_updated"))[:10])
        if d and (today - d).days >= 2:
            out[f"stale:issue:{i.get('id')}:{d}"] = (
                "issue", f"⚠️ Issue <b>{tg_esc(safe_str(i.get('description'))[:80])}</b> ({tg_esc(i.get('assignee')) or 'chưa giao'}) – "
                         f"{(today - d).days} ngày chưa cập nhật", True)
    return out

def tg_digest(data, today, now=None):
    """BẢN TỔNG HỢP buổi sáng: 1 tin duy nhất – việc quá hạn + việc team đang theo dõi (📌)."""
    now = now or vn_now()
    items = tg_watch_items(data, today, now - timedelta(hours=7))   # now = giờ VN, created_ts = UTC
    lines = [f"☀️ <b>TỔNG HỢP CRM</b> · {today:%d/%m/%Y}"]
    for kind, title in TG_SECTIONS[:3]:
        ls = [v[1] for v in items.values() if v[0] == kind]
        if not ls: continue
        lines += ["", f"<b>{title}</b> ({len(ls)})"] + [f"• {x}" for x in ls[:TG_MAX_LINES]]
        if len(ls) > TG_MAX_LINES: lines.append(f"<i>… +{len(ls) - TG_MAX_LINES} việc khác (xem Tracking / Dự án / Issue)</i>")
    soon = []
    for r in data.get("tracking", []):
        if safe_str(r.get("status")) in ("Arrived", "Delivered"): continue
        d = parse_date(r.get("eta"))
        if d and 0 <= (d - today).days <= 3:
            soon.append(f"🟠 PO <b>{tg_esc(r.get('po_no'))}</b> · {tg_esc(r.get('partner'))} – còn {(d - today).days} ngày (hạn {d:%d/%m})")
    fsoon = {}
    for r in data.get("follow", []):
        d = parse_po_date(r.get("deadline"))
        if safe_str(r.get("status")) != "delivered" and d and 0 <= (d - today).days <= 3:
            fsoon.setdefault((safe_str(r.get("customer")), safe_str(r.get("po_no"))), []).append(d)
    for (cus, po), ds in fsoon.items():
        soon.append(f"🟠 PO <b>{tg_esc(po)}</b> · {tg_esc(cus)} – {len(ds)} mặt hàng, còn {(min(ds) - today).days} ngày (hạn {min(ds):%d/%m})")
    for p in data.get("projects", []):
        d = parse_date(p.get("next_due"))
        if prj_is_open(p) and d and 0 <= (d - today).days <= 3:
            soon.append(f"⏰ Dự án <b>{tg_esc(p.get('project_name') or p.get('project_code'))}</b> · {tg_esc(p.get('next_action'))} "
                        f"({tg_esc(p.get('owner')) or '-'}) – {'HÔM NAY' if d == today else f'còn {(d - today).days} ngày'}")
    if soon: lines += ["", f"<b>⏳ SẮP ĐẾN HẠN ≤ 3 NGÀY</b> ({len(soon)})"] + [f"• {x}" for x in soon[:TG_MAX_LINES]]
    rem = tg_pay_reminders(data, today)
    if rem: lines += ["", f"<b>💰 SẮP ĐẾN HẠN THANH TOÁN ≤ {PAY_REMIND_DAYS} NGÀY</b> ({len(rem)})"] + [f"• {x}" for x in list(rem.values())[:TG_MAX_LINES]]
    if today.day >= INVOICE_REMIND_DAY:             # cuối tháng: nhắc xuất hoá đơn các đơn đã giao
        w = invoice_waiting(data.get("payments", []))
        if w:
            lines += ["", f"<b>🧾 CUỐI THÁNG – CHỜ XUẤT HOÁ ĐƠN</b> ({sum(len(v) for v in w.values())} đơn)"]
            lines += [f"• {tg_esc(c)}: {len(v)} đơn ({tg_esc(', '.join(safe_str(p.get('po_no')) for p in v[:5]))}{'…' if len(v) > 5 else ''})"
                      for c, v in list(w.items())[:TG_MAX_LINES]]
    urg = [p for p in data.get("payments", []) if urgent_waiting(p)]
    if urg:
        lines += ["", f"<b>⚡ GIAO GẤP – CHỜ HÀNG NK VỀ ĐỂ BÙ HĐ</b> ({len(urg)} PO)"]
        lines += [f"• {tg_esc(p.get('po_no'))} · {tg_esc(p.get('partner'))} – giao {tg_esc(p.get('delivered_date'))}" for p in urg[:TG_MAX_LINES]]
    watched = [f"📌 Dự án <b>{tg_esc(p.get('project_name') or p.get('project_code'))}</b> – {tg_esc(prj_stage(p))}"
               + (f" · ➡️ {tg_esc(p.get('next_action'))}" if safe_str(p.get("next_action")) else "")
               for p in data.get("projects", []) if p.get("watch") in (True, "true", "TRUE", 1) and prj_is_open(p)]
    watched += [f"📌 Issue <b>{tg_esc(safe_str(i.get('description'))[:80])}</b> – {tg_esc(i.get('status'))} {_task_pct(i.get('progress_pct'))}%"
                for i in data.get("issues", []) if i.get("watch") in (True, "true", "TRUE", 1) and safe_str(i.get("status")) != "Closed"]
    if watched: lines += ["", "<b>📌 TEAM ĐANG THEO DÕI</b>"] + [f"• {x}" for x in watched[:TG_MAX_LINES]]
    if len(lines) == 1: lines.append("✅ Không có việc quá hạn. Chúc cả team một ngày tốt lành!")
    return "\n".join(lines), set(items)

PAY_REMIND_DAYS = 2

def tg_pay_reminders(data, today):
    """Công nợ đã xuất HĐ, chưa nhận tiền, còn ≤ 2 ngày đến hạn -> {key: dòng nhắc}. Hạn = ngày HĐ + điều khoản thanh toán của khách."""
    out = {}
    for p in data.get("payments", []):
        if is_paid_row(p) or safe_str(p.get("payment_status")) == INVOICE_WAIT: continue
        d = parse_date(p.get("eta_payment"))
        if d and 0 <= (d - today).days <= PAY_REMIND_DAYS:
            out[f"remind:pay:{safe_str(p.get('po_no'))}:{safe_str(p.get('invoice_no'))}:{d}"] = (
                f"💰 PO <b>{tg_esc(p.get('po_no'))}</b> · {tg_esc(p.get('partner'))} · HĐ {tg_esc(p.get('invoice_no')) or '-'} – "
                f"{'ĐẾN HẠN HÔM NAY' if d == today else f'còn {(d - today).days} ngày'} (hạn {d:%d/%m})")
    return out

PRJ_STAGES = ["1. Yêu cầu / khảo sát", "2. Chuẩn bị data / giải pháp", "3. Gửi KH đánh giá / thử nghiệm", "4. Báo giá", "5. Có PO",
              "6. Thực hiện / giao", "7. Nghiệm thu / bảo hành", "Đóng – Thắng", "Đóng – Thua", "Đóng – Hoãn"]

PRJ_LEGACY = {"Completed": "Đóng – Thắng", "Cancelled": "Đóng – Thua", "On Hold": "Đóng – Hoãn", "In Progress": "6. Thực hiện / giao"}

def prj_stage(p):
    """Giai đoạn hiện tại; dự án cũ (chỉ có status In Progress / Completed…) -> quy đổi."""
    s = safe_str(p.get("stage"))
    return s if s in PRJ_STAGES else PRJ_LEGACY.get(safe_str(p.get("status")), PRJ_STAGES[0])

def prj_is_open(p):
    return not prj_stage(p).startswith("Đóng")

INVOICE_WAIT = "Đợi xuất hóa đơn"

INVOICE_REMIND_DAY = 25

URGENT_SRC = "giao gấp"

def urgent_waiting(p):
    return safe_str(p.get("source")) == URGENT_SRC and safe_str(p.get("payment_status")) == INVOICE_WAIT

def invoice_waiting(payments, today=None):
    """Đơn đã giao CHỜ XUẤT HOÁ ĐƠN gom theo khách: {khách: [phiếu…]} (khách nhiều đơn lên trước)."""
    g = {}
    for p in payments:
        if safe_str(p.get("payment_status")) == INVOICE_WAIT and not urgent_waiting(p): g.setdefault(safe_str(p.get("partner")) or "(chưa rõ khách)", []).append(p)
    return dict(sorted(g.items(), key=lambda kv: (-len(kv[1]), kv[0])))

_NULL_STR = frozenset(("nan", "none", "null", "nat", ""))

def safe_str(val):
    if val is None: return ""
    s = (val if val.__class__ is str else str(val)).strip()
    if len(s) <= 4 and s.lower() in _NULL_STR: return ""
    return s

def parse_number(val, default=0.0):
    """Đọc số theo cách người Việt gõ: '500.000' = 500 nghìn, '1.234.567,5', '12,5' = 12.5, '1,000' = 1000,
    '500k', '1,5tr', '2 tỷ', '10 pcs', '¥1,200', '(5,000)' = -5000. Số thật (int/float) giữ nguyên."""
    if val is None: return default
    if isinstance(val, bool): return float(val)
    if isinstance(val, (int, float, np.integer, np.floating)):
        f = float(val); return default if (f != f or f in (float("inf"), float("-inf"))) else f
    s = str(val).strip().lower()
    if not s or s in ("nan", "none", "null", "-", "n/a"): return default
    m = re.search(r"([-(]?)\s*(\d[\d.,\s]*\d|\d)\s*(k|nghìn|ngàn|tr|triệu|trieu|tỷ|ty)?(?![a-zà-ỹ])", s)
    if not m: return default
    neg = m.group(1) in ("-", "("); ns = re.sub(r"\s", "", m.group(2)); suf = m.group(3) or ""
    if "." in ns and "," in ns:          # dấu xuất hiện sau cùng là dấu thập phân
        dec = "." if ns.rfind(".") > ns.rfind(",") else ","
        ns = ns.replace("," if dec == "." else ".", "").replace(",", ".")
    elif "," in ns:
        ns = ns.replace(",", "") if re.fullmatch(r"[1-9]\d{0,2}(,\d{3})+", ns) else ns.replace(",", ".")
    elif "." in ns:
        if re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+", ns): ns = ns.replace(".", "")   # 500.000 / 1.234.567
    try: f = float(ns)
    except ValueError:
        try: f = float(ns.replace(".", "", ns.count(".") - 1))
        except ValueError: return default
    f *= {"k": 1e3, "nghìn": 1e3, "ngàn": 1e3, "tr": 1e6, "triệu": 1e6, "trieu": 1e6, "tỷ": 1e9, "ty": 1e9}.get(suf, 1)
    return -f if neg else f

def to_float(val):
    return parse_number(val, 0.0)

_NORM_KEY_MEMO = {}

def norm_key(val):
    """Khóa so khớp: bỏ dấu tiếng Việt, chữ thường, chỉ giữ a-z0-9 ('Dây quay-01' == 'day quay 01')."""
    raw = safe_str(val); out = _NORM_KEY_MEMO.get(raw)
    if out is None:
        import unicodedata
        s = raw.lower().replace("đ", "d")
        s = "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")
        out = re.sub(r"[^a-z0-9]", "", s)
        if len(_NORM_KEY_MEMO) < 200_000: _NORM_KEY_MEMO[raw] = out
    return out

_PARSE_DATE_MEMO = {}

def parse_date(val):
    """Đọc ngày dạng dd/mm/YYYY hoặc YYYY-mm-dd (có/không giờ). Trả về date hoặc None."""
    s = safe_str(val)
    if not s: return None
    if s in _PARSE_DATE_MEMO: return _PARSE_DATE_MEMO[s]
    out = None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
        try: out = datetime.strptime(s[:10], fmt).date(); break
        except ValueError: pass
    else:
        try: out = pd.to_datetime(s).date()
        except Exception: out = None
    if len(_PARSE_DATE_MEMO) < 100_000: _PARSE_DATE_MEMO[s] = out
    return out

def parse_po_date(v, ym=None):
    """Ngày PO trong file theo dõi: '16/9', '1/10/26', '2026-10-02', datetime. Excel hay đảo ngày/tháng ('3/9' thành 2026-03-09 ở
    sheet tháng 9) -> nếu tháng lệch với tháng của sheet mà NGÀY = tháng sheet thì đảo lại. Thiếu năm -> năm của sheet."""
    import datetime as _dt
    Y, M = ym or (datetime.now().year, None)
    if v is None or safe_str(v) == "": return None
    if isinstance(v, (_dt.datetime, _dt.date)):
        d = v.date() if isinstance(v, _dt.datetime) else v
        if M and d.month != M and d.day == M and d.month <= 12:
            try: d = _dt.date(d.year, d.day, d.month)
            except ValueError: pass
        return d
    if isinstance(v, (int, float)) and 20000 < float(v) < 80000:       # số serial Excel
        return (_dt.date(1899, 12, 30) + _dt.timedelta(days=int(v)))
    s = safe_str(v)
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T].*)?", s)
    if m: return parse_po_date(_dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))), ym)
    m = re.fullmatch(r"(\d{1,2})\s*[/.\-]\s*(\d{1,2})(?:\s*[/.\-]\s*(\d{2,4}))?\.?", s)
    if not m: return None
    d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
    y = (2000 + int(y) if len(y) == 2 else int(y)) if y else (Y - 1 if M and mo > M + 1 else Y)   # 'Dec' trong sheet tháng 1 = năm trước
    try: return _dt.date(y, mo, d)
    except ValueError: return None

ORDER_WAIT = "Chờ đặt hàng"

ORDER_CONFIRM_HOURS = 24

def order_pending(trk, now_utc=None):
    """PO NCC còn 'Chờ đặt hàng': [(dòng, số giờ đã chờ)]. Mốc = created_ts (app ghi) hoặc created_at (Supabase tự ghi)."""
    now_utc = now_utc or datetime.utcnow()
    out = []
    for r in trk:
        if safe_str(r.get("order_type")) != "NCC" or safe_str(r.get("status")) != ORDER_WAIT: continue
        s = safe_str(r.get("created_ts")) or safe_str(r.get("created_at"))
        try: t0 = datetime.fromisoformat(s.replace("Z", "+00:00")[:19])
        except ValueError: t0 = None
        out.append((r, (now_utc - t0).total_seconds() / 3600 if t0 else 0.0))
    return out

PAID_STATUS = "Đã nhận thanh toán"

def is_paid_row(r):
    return safe_str(r.get("payment_status")) == PAID_STATUS and parse_date(r.get("payment_date")) is not None

