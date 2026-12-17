"""CHỐNG GHI ĐÈ DỮ LIỆU (30/11/2026) – Optimistic Locking + Row-level Delta Save cho các nút LƯU của Web Grid.

KHÔNG đổi schema `apl_erp`, KHÔNG viết lại công thức / khối lưu gốc:
- Phiên bản bản ghi = cột hệ thống `xmin` của PostgreSQL (đọc được qua PostgREST, đổi sau MỌI lệnh UPDATE / INSERT; bảng không có updated_at).
  Phiên bản 1 chứng từ (PO / báo giá) = băm các cặp (bảng, id, xmin) của mọi dòng thuộc chứng từ -> thêm / sửa / xoá dòng đều đổi phiên bản.
  Phiên bản 1 dòng hàng = băm nội dung dòng đó trong bảng chi tiết đã lưu (config_data.full_data) -> biết chính xác DÒNG nào người khác vừa đổi.
- Kiểm tra phiên bản chạy BÊN TRONG khoá lưu gốc của app (`_po_save_lock` / `_quote_save_lock` = khoá luồng + khoá DB crm_save_locks
  dùng chung với Streamlit), nên "so phiên bản -> ghi" là nguyên tử với mọi người lưu khác (Web Grid lẫn app Streamlit gốc).
- Lệch phiên bản: dòng người này sửa KHÔNG trùng dòng người kia vừa sửa -> ghép (bản mới nhất trên DB + đúng các dòng thay đổi) rồi tính lại
  bằng `recalculate_po_logic_final` gốc; trùng dòng / không ghép được -> `Conflict` (HTTP 409), không ghi gì.
- Ghi theo từng dòng: trong lúc chạy khối lưu gốc, `db_replace_rows` (ghi mới bộ dòng + xoá bộ cũ) được thay bằng bản ghi DELTA tương đương
  cho db_customer_orders / crm_shared_history: dòng không đổi -> không ghi; dòng đổi -> UPDATE theo id + xmin (so-và-ghi nguyên tử tại DB);
  dòng mới -> INSERT; dòng bị bỏ -> DELETE theo id. Bản ghi do HÀM GỐC dựng (save_customer_po / save_cost) – chỉ đổi cách áp xuống DB.
  Mọi lệnh ghi đi qua client gốc `supabase` (_ClientProxy -> period_guard + audit + RecoveryClient).
- Body không có `base_version` (client cũ) -> chạy như trước (tương thích ngược).
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import math

from legacy_loader import LOCK, legacy


class Conflict(Exception):
    """Người khác vừa lưu chứng từ / dòng này -> HTTP 409, không ghi gì."""

    def __init__(self, message, state=None, rows=None):
        super().__init__(message)
        self.message, self.state, self.rows = message, state or {}, rows or []

    def payload(self):
        s = self.state
        return {"ok": False, "conflict": True, "error": self.message, "current_version": s.get("version", ""),
                "updated_at": s.get("updated_at", ""), "updated_by": s.get("updated_by", ""), "conflict_rows": self.rows}


# chứng từ -> các bảng (cột số chứng từ) tạo nên nó
DOC_TABLES = {
    "po": (("db_customer_orders", "po_number"), ("crm_shared_history", "quote_no"), ("db_supplier_orders", "customer_po")),
    "quote": (("crm_quotations_log", "quote_no"),),
}
DELTA_TABLES = {"db_customer_orders", "crm_shared_history"}
SKIP_KEYS = {"_rid", "Select", "_base_ver"}            # khoá chỉ có trên lưới, không phải dữ liệu


def _ns():
    import legacy_save
    return legacy_save.ensure()


def _like(v):
    """Giá trị cho ilike = so khớp KHÔNG phân biệt hoa thường, không ký tự đại diện."""
    return str(v).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _canon(v):
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v): return None
        return round(v, 6) if v != int(v) else int(v)
    if isinstance(v, dict): return {k: _canon(x) for k, x in v.items()}
    if isinstance(v, list): return [_canon(x) for x in v]
    return v


def row_version(r):
    """Phiên bản 1 dòng hàng = băm nội dung dòng (bỏ khoá chỉ có trên lưới)."""
    d = {k: _canon(v) for k, v in (r or {}).items() if k not in SKIP_KEYS and not str(k).startswith("__")}
    return hashlib.sha1(json.dumps(d, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()[:16]


def _parse(v):
    x = v
    for _ in range(3):
        if isinstance(x, str):
            try: x = json.loads(x or "null")
            except ValueError: return None
    return x


def doc_state(kind, customer, number):
    """Trạng thái hiện tại trên DB (đọc thẳng, không cache) của 1 chứng từ: phiên bản, ai / lúc nào cập nhật, bảng chi tiết + phiên bản dòng."""
    ns = _ns()
    sf = ns["safe_str"]
    sb = ns["_raw_supabase"]
    number, customer = sf(number).strip(), sf(customer).strip()
    parts, recs, newest = [], {}, ""
    if number:
        for table, col in DOC_TABLES[kind]:
            sel = "id,xmin,customer,created_at" + (",history_id" if table == "crm_quotations_log" else "") + (f",{col}" if col else "") + (",config_data" if table in ("crm_shared_history", "crm_quotations_log") else "")
            q = sb.table(table).select(sel)
            q = q.eq(col, number) if kind == "quote" else q.ilike(col, _like(number))
            rows = q.order("id").execute().data or []
            if kind == "quote":     # như khối lưu gốc: quote_no khớp đúng, khách so không phân biệt hoa thường
                rows = [r for r in rows if sf(r.get("customer")).strip().lower() == customer.lower()]
            else:                   # như _same_po gốc: số PO upper, khách lower
                rows = [r for r in rows if sf(r.get(col)).upper() == number.upper() and sf(r.get("customer")).lower() == customer.lower()]
            recs[table] = rows
            for r in rows:
                parts.append(f"{table}:{r.get('id') if r.get('id') is not None else r.get('history_id')}:{r.get('xmin')}")   # crm_quotations_log: id có thể rỗng
                newest = max(newest, sf(r.get("created_at")))
    version = hashlib.sha1(";".join(sorted(parts)).encode()).hexdigest()[:16] if parts else ""
    full = None
    src = recs.get("crm_shared_history" if kind == "po" else "crm_quotations_log") or []
    for r in src:
        c = _parse(r.get("config_data"))
        if isinstance(c, dict) and isinstance(c.get("full_data"), list) and c["full_data"]:
            full = c["full_data"]; break
    updated_at, updated_by = newest, ""
    if number:
        try:   # nhật ký gốc crm_audit: lần ghi gần nhất nhắc tới số chứng từ này
            a = (sb.table("crm_audit").select("ts,username,action").in_("tbl", [t for t, _ in DOC_TABLES[kind]]).ilike("detail", f"*{_like(number)}*")
                 .order("id", desc=True).limit(1).execute().data or [])
            if a: updated_at, updated_by = sf(a[0].get("ts")) or updated_at, sf(a[0].get("username"))
        except Exception:
            pass
    return {"kind": kind, "customer": customer, "number": number, "version": version, "exists": bool(parts),
            "updated_at": updated_at, "updated_by": updated_by, "full_data": full,
            "row_versions": [row_version(r) for r in full] if full else [],
            "counts": {t: len(v) for t, v in recs.items()}}


def public_state(kind, customer, number):
    s = doc_state(kind, customer, number)
    return {k: s[k] for k in ("version", "exists", "updated_at", "updated_by", "full_data", "row_versions", "counts")}


def _who(s):
    return (f" bởi {s['updated_by']}" if s.get("updated_by") else "") + (f" lúc {s['updated_at']}" if s.get("updated_at") else "")


# ------------------------------------------------------------------------------------------------------------------
# Ghép thay đổi theo dòng khi người khác vừa lưu
# ------------------------------------------------------------------------------------------------------------------
def _merge(cur, changes):
    """cur: doc_state hiện tại; changes: {updated: [{base_ver, row}], deleted: [base_ver], created: [row]}.
    Trả (rows ghép, []) hoặc (None, [số dòng xung đột])."""
    if not cur.get("full_data"): return None, []
    rows = [dict(r) for r in cur["full_data"] if str(r.get("No")) != "TOTAL"]
    vers = [row_version(r) for r in rows]
    used, bad = set(), []

    def find(v):
        for i, x in enumerate(vers):
            if x == v and i not in used: used.add(i); return i
        return None

    for u in changes.get("updated") or []:
        i = find(u.get("base_ver"))
        if i is None: bad.append(str((u.get("row") or {}).get("No", "?")))
        else: rows[i] = {k: v for k, v in (u.get("row") or {}).items() if k not in SKIP_KEYS}
    drop = set()
    for v in changes.get("deleted") or []:
        i = find(v)
        if i is None: bad.append("(dòng đã xoá)")
        else: drop.add(i)
    if bad: return None, bad
    out = [r for i, r in enumerate(rows) if i not in drop]
    out += [{k: v for k, v in r.items() if k not in SKIP_KEYS} for r in changes.get("created") or []]
    if all(str(r.get("No", "")).strip().isdigit() for r in out):
        for n, r in enumerate(out, 1): r["No"] = n
    return out, []


def _recalc(rows):
    """Tính lại bảng ghép bằng hàm gốc recalculate_po_logic_final (như /api/po/calculate)."""
    import pandas as pd
    import main
    ns = legacy().ns
    out = ns["recalculate_po_logic_final"](pd.DataFrame(rows))
    return [r for r in main._jsonable(out) if str(r.get("No")) != "TOTAL"]


# ------------------------------------------------------------------------------------------------------------------
# Ghi DELTA thay cho db_replace_rows (ghi mới cả bộ + xoá cả bộ cũ)
# ------------------------------------------------------------------------------------------------------------------
KEEP_COLS = {"id", "created_at", "history_id", "xmin"}   # giữ nguyên trên dòng cũ (định danh dòng)


def _same(a, b):
    if a in (None, "") and b in (None, ""): return True
    try:
        fa, fb = float(a), float(b)
        if not (isinstance(a, bool) or isinstance(b, bool)): return abs(fa - fb) < 1e-9 * max(1.0, abs(fa), abs(fb))
    except (TypeError, ValueError):
        pass
    if isinstance(a, (dict, list)) or isinstance(b, (dict, list)) or (isinstance(a, str) and a[:1] in "{[") or (isinstance(b, str) and b[:1] in "{["):
        pa, pb = _parse(a) if isinstance(a, str) else a, _parse(b) if isinstance(b, str) else b
        if pa is not None or pb is not None: return _canon(pa) == _canon(pb)
    return str(a) == str(b)


def _key(ns, table, r):
    sf = ns["safe_str"]
    if table == "db_customer_orders" and sf(r.get("line_key")): return ("lk", sf(r.get("line_key")))
    return ("it", ns["norm_key"](r.get("item_code")) if "norm_key" in ns else sf(r.get("item_code")).strip().upper())


def make_delta_replace(ns, stats):
    orig = ns["db_replace_rows"]
    sb = ns["supabase"]

    def delta_replace_rows(table, old_ids, new_rows):
        old_ids = [i for i in old_ids if i is not None]
        if table not in DELTA_TABLES or not old_ids:
            return orig(table, old_ids, new_rows)
        ns["period_guard"](table, "delete", ids=old_ids)       # như db_replace_rows gốc: kiểm khoá kỳ trước khi ghi
        old = ns["_raw_supabase"].table(table).select("*,xmin").in_("id", old_ids).order("id").execute().data or []
        pool = {}
        for r in old: pool.setdefault(_key(ns, table, r), []).append(r)
        upd, ins = [], []
        for n in new_rows:
            cand = pool.get(_key(ns, table, n)) or []
            if cand:
                o = cand.pop(0)
                diff = {k: v for k, v in n.items() if k not in KEEP_COLS and not _same(o.get(k), v)}
                if diff: upd.append((o, diff))
                else: stats["unchanged"] += 1
            else:
                ins.append(n)
        gone = [r["id"] for lst in pool.values() for r in lst]
        res = None
        if ins: res = ns["db_insert"](table, ins); stats["inserted"] += len(ins)
        for o, diff in upd:   # so-và-ghi nguyên tử: chỉ ghi nếu dòng vẫn đúng phiên bản (xmin) vừa đọc
            done = sb.table(table).update(diff).eq("id", o["id"]).eq("xmin", o["xmin"]).execute().data or []
            if not done:
                raise Conflict(f"Dòng {o.get('item_code') or o['id']} ({table}) vừa bị người khác sửa trong lúc lưu – chưa ghi dòng này.")
            stats["updated"] += 1
        if gone:
            sb.table(table).delete().in_("id", gone).execute(); stats["deleted"] += len(gone)
        return res

    return delta_replace_rows


@contextlib.contextmanager
def delta_writer(ns):
    stats = {"unchanged": 0, "updated": 0, "inserted": 0, "deleted": 0}
    orig = ns["db_replace_rows"]
    ns["db_replace_rows"] = make_delta_replace(ns, stats)
    try:
        yield stats
    finally:
        ns["db_replace_rows"] = orig


def _fresh(ns, *tables):
    """Đọc mới (như 1 lần chạy trang mới + bảng vừa đổi): bỏ cache lần chạy, tăng phiên bản cache dùng chung của bảng chứng từ."""
    ns["_RUN_CACHE"].clear()
    for t in tables: ns["_bump"](t)


# ------------------------------------------------------------------------------------------------------------------
# Các nút LƯU có kiểm phiên bản
# ------------------------------------------------------------------------------------------------------------------
def _po_guard(body, run):
    """Chung cho 💾 Lưu PO (full/sales/ncc) và 💾 Lưu chi phí."""
    ns = _ns()
    body = dict(body, rows=[{k: v for k, v in r.items() if k not in SKIP_KEYS} for r in body.get("rows") or []])   # bỏ khoá chỉ có trên lưới
    if "base_version" not in body:      # client cũ: như trước
        return run(body)
    import legacy_po
    legacy_po.ensure()
    base = body.get("base_version") or ""
    cust, number = body.get("customer") or "", body.get("po_no") or ""
    with LOCK:
        import legacy_save
        legacy_save._as_user(ns, body.get("user"))
        with ns["_po_save_lock"]():
            _fresh(ns, "db_customer_orders", "crm_shared_history", "db_supplier_orders", "crm_tracking")
            cur = doc_state("po", cust, number)
            merged = None
            if cur["version"] != base:
                if not base:
                    raise Conflict(f"PO {number} · {cust} vừa được tạo{_who(cur)}. Bấm 🔄 Tải dữ liệu mới nhất để mở bản đã lưu rồi sửa tiếp.", cur)
                if not cur["exists"]:
                    raise Conflict(f"PO {number} · {cust} vừa bị xoá{_who(cur)} – không lưu đè.", cur)
                ch = body.get("changes")
                if not isinstance(ch, dict):
                    raise Conflict(f"PO {number} vừa được cập nhật{_who(cur)}. Bấm 🔄 Tải dữ liệu mới nhất để đối chiếu trước khi lưu lại.", cur)
                rows, bad = _merge(cur, ch)
                if rows is None:
                    raise Conflict(f"PO {number} vừa được cập nhật{_who(cur)}" + (f" – trùng dòng bạn đang sửa: {', '.join(bad)}" if bad else "")
                                   + ". Chưa lưu gì. Bấm 🔄 Tải dữ liệu mới nhất để đối chiếu.", cur, bad)
                merged = _recalc(rows)
                body = dict(body, rows=merged)
            with delta_writer(ns) as stats:
                res = run(body)
            if isinstance(res, dict) and res.get("ok"):
                after = doc_state("po", cust, number)
                res.update(version=after["version"], row_versions=after["row_versions"], updated_at=after["updated_at"], delta=stats)
                if merged is not None:
                    res.update(merged=True, rows=merged,
                               message=(res.get("message") or "") + f" 🔀 Đã ghép với bản{_who(cur)} (khác dòng, không ghi đè).")
            return res


def po_save(body):
    import legacy_po
    return _po_guard(body, legacy_po.save)


def po_save_cost(body):
    import legacy_save
    return _po_guard(body, legacy_save.po_save_cost)


def quote_save(body):
    """💾 Lưu lịch sử / ✅ Ghi đè báo giá: so phiên bản số báo giá (khách + số) trong _quote_save_lock gốc."""
    import legacy_save
    ns = _ns()
    if "base_version" not in body:
        return legacy_save.quote_save(body)
    base = body.get("base_version") or ""
    cust, number = body.get("customer") or "", body.get("quote_no") or ""
    with LOCK:
        legacy_save._as_user(ns, body.get("user"))
        with ns["_quote_save_lock"]():
            _fresh(ns, "crm_quotations_log")
            cur = doc_state("quote", cust, number)
            if cur["version"] != base:
                if not base:
                    raise Conflict(f"Số báo giá {number} vừa được lưu{_who(cur)}. Bấm 🔄 Tải dữ liệu mới nhất để mở bản đó, hoặc lấy 🔢 Số tự động mới.", cur)
                raise Conflict(f"Báo giá {number} vừa được cập nhật{_who(cur)}. Chưa ghi gì – bấm 🔄 Tải dữ liệu mới nhất để đối chiếu.", cur)
            res = legacy_save.quote_save(body)
            if isinstance(res, dict) and res.get("ok"):
                after = doc_state("quote", cust, number)
                res.update(version=after["version"], updated_at=after["updated_at"])
            return res


def check_version(kind, customer, number, base):
    """Thao tác khác trên chứng từ đã mở (xoá PO…): lệch phiên bản -> Conflict. base None -> bỏ qua (client cũ)."""
    if base is None: return
    cur = doc_state(kind, customer, number)
    if cur["version"] != (base or ""):
        raise Conflict(f"{'PO' if kind == 'po' else 'Báo giá'} {number} vừa được cập nhật{_who(cur)}. Bấm 🔄 Tải dữ liệu mới nhất trước khi thao tác.", cur)


def confirm_ncc(po_no, user):
    """✅ Đã đặt hàng NCC (confirm_supplier_order gốc) chạy TUẦN TỰ trong khoá lưu PO gốc + đọc mới:
    2 người bấm cùng lúc -> người sau thấy ordered_at đã có -> hàm gốc trả False, không tạo lịch trả NCC lần 2."""
    import legacy_po
    ns = legacy_po.ensure()
    with LOCK:
        import legacy_save
        legacy_save._as_user(ns, user)
        with ns["_po_save_lock"]():
            _fresh(ns, "crm_tracking", "db_supplier_orders")
            done = ns["confirm_supplier_order"](po_no)
        ns["audit_flush"]()
        return {"ok": True, "message": "Đã xác nhận đặt hàng." if done is not False else "PO NCC này đã được xác nhận đặt hàng trước đó – không ghi lại."}
