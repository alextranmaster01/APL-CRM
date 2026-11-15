"""Thanh tiến độ 8 bước dùng chung (anh Alex 15/11): màu + %, bỏ qua có lý do, đóng PO chưa đủ, loại hàng Nội địa/Nhập khẩu.
Logic thuần (không Streamlit) để test; dữ liệu quyết định lưu 1 dòng crm_settings key=FLOW_KEY (JSON), không cần SQL mới."""
import re
from datetime import datetime

FLOW_KEY = "po_flow"
STEPS = ["Báo giá", "PO khách", "Đặt NCC", "Hàng về / HQ", "Giao khách", "Biên bản", "Hóa đơn", "Thu tiền / Trả NCC"]
MONEY = {"Thu tiền / Trả NCC"}                       # bước tiền: không bỏ qua, chỉ ghi chênh lệch chấp nhận
COLOR = {"done": "#26D991", "doing": "#3B82F6", "todo": "#8A8F98", "bad": "#F45D67", "skip": "#A855F7", "na": "#5B6170"}
ICON = {"done": "✓", "doing": "◐", "todo": "○", "bad": "⚠", "skip": "⏭", "na": "–"}
SKIP_REASONS = ["Khách không yêu cầu", "Hàng có sẵn trong kho", "Hàng nội địa – không qua HQ", "Giao thẳng từ NCC tới khách", "Làm ngoài hệ thống", "Khác (gõ tay)"]
DOMESTIC, IMPORT = "Nội địa", "Nhập khẩu"
_FLAG_STEP = (("Trễ giao", "Giao khách"), ("QC", "Hàng về / HQ"), ("Thiếu biên bản", "Biên bản"), ("Thiếu file hóa đơn", "Hóa đơn"),
              ("Trả NCC quá hạn", "Thu tiền / Trả NCC"), ("Cần đối chiếu giao", "Giao khách"))

def _num(v):
    try: return float(str(v).replace(",", "")) if str(v).strip() not in ("", "None") else 0.0
    except ValueError: return 0.0

def po_id(customer, number):
    return f"{str(customer or '').strip().upper()}|{str(number or '').strip().upper()}"

def guess_kind(supplier_row, tracking_row=None):
    """Tự đoán Nội địa: NCC ở VN / giá VND (không RMB/ngoại tệ) / không có tracking quốc tế."""
    s = supplier_row or {}
    addr = " ".join(str(s.get(k) or "") for k in ("supplier_country", "country", "supplier_address", "address")).upper()
    if any(w in addr for w in ("CHINA", "TRUNG QUỐC", "TQ", "JAPAN", "KOREA", "TAIWAN", "USA", "GERMANY")): return IMPORT
    if _num(s.get("total_rmb")) > 0 or _num(s.get("buying_price_rmb")) > 0 or str(s.get("currency") or "VND").upper() not in ("", "VND"): return IMPORT
    tr = tracking_row or {}
    if str(tr.get("tracking_no") or tr.get("intl_tracking") or "").strip(): return IMPORT
    return DOMESTIC

def kind_of(supplier, rows, flow, tracking_row=None):
    """Đã chọn tay (nhớ theo NCC) thắng; chưa có thì đoán."""
    k = ((flow or {}).get("ncc_kind") or {}).get(str(supplier or "").strip().upper())
    return k if k in (DOMESTIC, IMPORT) else guess_kind(rows[0] if rows else {}, tracking_row)

def _frac_placing(t):
    m = re.search(r"(\d+)\s*/\s*(\d+)", t or "")
    return int(m.group(1)) / int(m.group(2)) if m and int(m.group(2)) else 0.0

def build(g, steps, flags, flow, kinds=(), ncc=None, decl_pos=None):
    """g = nhóm PO (po_register_groups), steps = po_timeline, flags = po_master fl, flow = dict đã lưu.
    ncc = [(khoá PO NCC, loại hàng)], decl_pos = {khoá PO NCC đã có tờ khai nhập} (None = chưa có bảng tờ khai → không xét HQ).
    Hàng nội địa: bước "Hàng về / HQ" chỉ tính NHẬN hàng. Hàng nhập khẩu: tính cả tờ khai (nhận 50% + tờ khai 50%).
    -> list[{name, text, level, page, frac, note}] đúng 8 bước STEPS."""
    rec = ((flow or {}).get("po") or {}).get(po_id(g.get("customer"), g.get("number"))) or {}
    by = {n: (t, l, p) for n, t, l, p in steps}
    placed = sum(max(0, _num(r.get("qty"))) for r in g.get("suppliers") or [])
    recv = sum(min(max(0, _num(r.get("qty"))), max(0, _num(r.get("qty_received")))) for r in g.get("suppliers") or [])
    fr = g.get("follows") or []
    domestic = bool(kinds) and all(k == DOMESTIC for k in kinds)
    base = {
        "Báo giá": by.get("Báo giá"), "PO khách": by.get("PO khách"), "Đặt NCC": by.get("Đặt NCC"),
        "Hàng về / HQ": by.get("Nhận hàng"), "Giao khách": by.get("Giao khách"), "Biên bản": by.get("Biên bản"), "Hóa đơn": by.get("Hóa đơn"),
    }
    frac = {"Đặt NCC": _frac_placing((base["Đặt NCC"] or ("",))[0]), "Hàng về / HQ": recv / placed if placed else 0.0,
            "Giao khách": sum(str(r.get("status")) == "delivered" for r in fr) / len(fr) if fr else 0.0}
    pay, sup = by.get("Thanh toán"), by.get("Trả NCC")
    if sup and sup[1] != "na":
        lv = "done" if pay[1] == "done" and sup[1] == "done" else "doing" if "done" in (pay[1], sup[1]) or "doing" in (pay[1], sup[1]) else "todo"
        base["Thu tiền / Trả NCC"] = (f"Thu: {pay[0]} · Trả NCC: {sup[0]}", lv, pay[2])
    else: base["Thu tiền / Trả NCC"] = pay
    bad = {s for f, l in flags or () if l in ("bad", "warn") for k, s in _FLAG_STEP if f.startswith(k)}
    imp = sorted({k for k, kd in ncc or [] if kd == IMPORT and k})
    out = []
    for n in STEPS:
        t, lv, page = base.get(n) or ("Chưa có dữ liệu", "todo", "Quản lý PO")
        note = ""
        sk = (rec.get("skip") or {}).get(n)
        if n == "Hàng về / HQ" and domestic:
            t, note = t + " · hàng nội địa (không qua HQ)", "Nội địa – không tính hải quan"
        elif n == "Hàng về / HQ" and imp and decl_pos is not None and lv != "na":
            hq = sum(k in decl_pos for k in imp) / len(imp)
            t += f" · tờ khai {sum(k in decl_pos for k in imp)}/{len(imp)} PO NCC nhập khẩu"
            frac[n] = ((1.0 if lv == "done" else frac.get(n, 0.0)) + hq) / 2
            if hq < 1 and lv == "done": lv = "doing"
            note = f"Nhập khẩu · tờ khai {sum(k in decl_pos for k in imp)}/{len(imp)}"
        if sk and n not in MONEY and lv != "done":
            lv, note = "skip", f"Bỏ qua: {sk.get('why', '')}" + (" · cần làm bù" if sk.get("fix") else "")
        elif sk and n in MONEY and lv != "done":
            lv, note = "done", f"Chênh lệch chấp nhận {sk.get('diff', 0):,.0f}: {sk.get('why', '')}"
        elif n in bad and lv != "done": lv = "bad"
        out.append({"name": n, "text": t, "level": lv, "page": page, "frac": 1.0 if lv == "done" else frac.get(n, 0.0) if lv in ("doing", "bad") else 0.0, "note": note})
    return out

def active(fs):
    """Công đoạn PO đang nằm: mọi bước đang làm dở / trễ + bước chưa làm đầu tiên (giao từng phần, thu tiền trước → PO ở 2 công đoạn)."""
    a = {s["name"] for s in fs if s["level"] in ("doing", "bad")}
    first = next((s["name"] for s in fs if s["level"] == "todo"), None)
    return a | ({first} if first else set())

def pct(fs):
    c = [s for s in fs if s["level"] not in ("na", "skip")]
    return round(100 * sum(s["frac"] for s in c) / len(c)) if c else 100

def missing(fs):
    return [s["name"] for s in fs if s["level"] not in ("done", "na", "skip")]

def closed_info(flow, customer, number):
    return ((((flow or {}).get("po") or {}).get(po_id(customer, number))) or {}).get("closed")

def score(fs):
    """'x/n' cho nhãn Hoàn tất: x = bước xong thật, n = số bước của mẫu (bỏ bước không áp dụng)."""
    n = [s for s in fs if s["level"] != "na"]
    return sum(s["level"] == "done" for s in n), len(n)

def fix_list(flow):
    """Bước 'Cần bù' (bỏ qua có làm bù / đóng PO còn bước cần bù) -> [(po_id, bước, lý do)] cho Việc của tôi."""
    out = []
    for pid, r in ((flow or {}).get("po") or {}).items():
        for n, s in (r.get("skip") or {}).items():
            if s.get("fix"): out.append((pid, n, s.get("why", "")))
        for n, s in ((r.get("closed") or {}).get("steps") or {}).items():
            if s.get("fix"): out.append((pid, n, s.get("why", "")))
    return out

def apply(flow, action, pid, user, **kw):
    """Đổi flow (trả bản mới, không sửa bản cũ) + dòng audit (trước/sau). action: skip | unskip | close | reopen | kind."""
    import copy, json
    f = copy.deepcopy(flow or {}); f.setdefault("po", {}); f.setdefault("ncc_kind", {})
    at, before = datetime.now().strftime("%d/%m/%Y %H:%M"), None
    if action == "kind":
        key = str(kw["supplier"]).strip().upper(); before = f["ncc_kind"].get(key); f["ncc_kind"][key] = kw["kind"]
        return f, (f"đổi loại hàng NCC {kw['supplier']}", before, kw["kind"])
    r = f["po"].setdefault(pid, {})
    if action == "skip":
        r.setdefault("skip", {})[kw["step"]] = {"why": kw.get("why", ""), "fix": bool(kw.get("fix")), "diff": float(kw.get("diff") or 0), "by": user, "at": at}
    elif action == "unskip":
        before = (r.get("skip") or {}).pop(kw["step"], None)
    elif action == "close":
        r["closed"] = {"by": user, "at": at, "steps": kw.get("steps") or {}}
    elif action == "reopen":
        before = r.pop("closed", None)
    if not r: f["po"].pop(pid, None)
    return f, (f"{action} {pid} {kw.get('step', '')}".strip(), json.dumps(before, ensure_ascii=False) if before else None, json.dumps(r, ensure_ascii=False))
