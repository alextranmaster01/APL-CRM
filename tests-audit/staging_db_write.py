"""DBW-xxx: kiểm thử GHI THẬT trên Supabase STAGING bằng hàm thật của app (dữ liệu tiền tố AUDIT, tự dọn sạch).
Chạy: python tests-audit/staging_db_write.py  (cần ~/.streamlit/secrets.toml trỏ staging, environment="staging")."""
import os, sys, json, threading, urllib.parse
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import _load
A = _load.app()
host = urllib.parse.urlparse(A.SUPABASE_URL).hostname
assert host == "qxmmqwrnbfibhvdimusl.supabase.co", "CHỈ chạy trên staging"
for f in ("audit", "notify", "urgent_release"): A._ns[f] = lambda *a, **k: None
A._ns["CURRENT_USER"] = {"username": "audit"}
db = A._raw_supabase
R = []


def rec(cid, goal, ok, detail=""):
    R.append({"id": cid, "goal": goal, "status": "PASS" if ok else "FAIL", "detail": str(detail)[:300]})


def rows(t, col, val): return db.table(t).select("*").eq(col, val).execute().data or []


DNO, PO, CUST = "999000000001", "AUDIT-PO-0611", "AUDIT-CUST"
try:
    h = {"decl_no": DNO, "kind": "IMP", "import_tax": 10, "vat": 5, "fx_rate": 1, "gross_kg": 2, "invoice_value": 100,
         "customs_value_vnd": 100, "currency": "USD", "reg_date": "2026-11-06"}
    L = [{"line_no": 1, "hs_code": "8481", "description": "AUDIT valve", "qty": 1, "customs_value_vnd": 100, "import_tax": 10, "vat": 5,
          "est_kg": 2, "freight_vnd": 0, "import_tax_rate": 10, "vat_rate": 10}]
    A.save_declaration(h, L, [], 0)
    rec("DBW-001", "Lưu tờ khai mới (thật)", len(rows(A.DECL_TABLE, "decl_no", DNO)) == 1 and len(rows(A.DECL_LINE_TABLE, "decl_no", DNO)) == 1)
    A.save_declaration(dict(h, import_tax=99), L + [dict(L[0], line_no=2)], [], 0)
    hd, ln = rows(A.DECL_TABLE, "decl_no", DNO), rows(A.DECL_LINE_TABLE, "decl_no", DNO)
    rec("DBW-002", "Lưu lại tờ khai: 1 header cập nhật, dòng thay đúng, không trùng", len(hd) == 1 and float(hd[0]["import_tax"]) == 99 and sorted(r["line_no"] for r in ln) == [1, 2], (len(hd), [r["line_no"] for r in ln]))
    try:
        db.table(A.DECL_TABLE).insert({"decl_no": DNO, "kind": "IMP"}).execute(); dup = True
    except Exception as e: dup = False
    rec("DBW-003", "DB có ràng buộc UNIQUE số tờ khai (chặn trùng ở tầng DB)", not dup)
    A.save_declaration(dict(h, import_tax=99), L + [dict(L[0], line_no=2)], [], 0)
    rec("DBW-004", "Bấm lưu 2 lần cùng nội dung: không nhân đôi", len(rows(A.DECL_LINE_TABLE, "decl_no", DNO)) == 2)

    base = {"po_number": PO, "customer": CUST, "item_code": "AUDIT-A", "qty": 1, "unit_price": 1000, "total_price": 1000}
    A.db_replace_rows("db_customer_orders", [], [base])
    ids = [r["id"] for r in rows("db_customer_orders", "po_number", PO)]
    A.db_replace_rows("db_customer_orders", ids, [dict(base, item_code="AUDIT-B"), dict(base, item_code="AUDIT-C")])
    got = sorted(r["item_code"] for r in rows("db_customer_orders", "po_number", PO))
    rec("DBW-005", "Sửa PO khách: ghi mới rồi xóa cũ, kết quả đúng 2 dòng mới", got == ["AUDIT-B", "AUDIT-C"], got)
    ids = [r["id"] for r in rows("db_customer_orders", "po_number", PO)]
    try:
        A.db_replace_rows("db_customer_orders", ids, [dict(base, item_code="AUDIT-X", khong_co_cot="x")])
        failed = False
    except Exception: failed = True
    got = sorted(r["item_code"] for r in rows("db_customer_orders", "po_number", PO))
    rec("DBW-006", "Lưu PO lỗi (cột sai) -> bản cũ còn nguyên, không mất dòng", failed and got == ["AUDIT-B", "AUDIT-C"], got)

    # Đồng thời: 2 người cùng lưu lại 1 PO cùng lúc (cùng đọc bản cũ rồi cùng ghi)
    ids = [r["id"] for r in rows("db_customer_orders", "po_number", PO)]
    bar = threading.Barrier(2)
    def worker(code):
        bar.wait(); A.db_replace_rows("db_customer_orders", ids, [dict(base, item_code=code)])
    ts = [threading.Thread(target=worker, args=(c,)) for c in ("AUDIT-U1", "AUDIT-U2")]
    [t.start() for t in ts]; [t.join() for t in ts]
    got = sorted(r["item_code"] for r in rows("db_customer_orders", "po_number", PO))
    rec("DBW-007", "2 người lưu cùng PO cùng lúc -> chỉ còn 1 bộ dòng (không có khóa/transaction thì FAIL = rủi ro còn lại)", len(got) == 1, got)
    # Như app sau sửa: mỗi người vào khóa _po_save_lock, đọc thẳng DB rồi mới thay
    def worker2(code):
        bar.wait()
        with A._po_save_lock():
            old = [r["id"] for r in A._read_table("db_customer_orders") if r.get("po_number") == PO]
            A.db_replace_rows("db_customer_orders", old, [dict(base, item_code=code)])
    bar = threading.Barrier(2)
    ts = [threading.Thread(target=worker2, args=(c,)) for c in ("AUDIT-L1", "AUDIT-L2")]
    [t.start() for t in ts]; [t.join() for t in ts]
    got = sorted(r["item_code"] for r in rows("db_customer_orders", "po_number", PO))
    rec("DBW-009", "2 người lưu cùng PO cùng lúc QUA KHÓA LƯU PO (sau sửa) -> đúng 1 bộ dòng", len(got) == 1, got)
finally:
    for t, c, v in ((A.DECL_LINE_TABLE, "decl_no", DNO), (A.DECL_TABLE, "decl_no", DNO), ("db_customer_orders", "po_number", PO)):
        db.table(t).delete().eq(c, v).execute()
    left = sum(len(rows(t, c, v)) for t, c, v in ((A.DECL_LINE_TABLE, "decl_no", DNO), (A.DECL_TABLE, "decl_no", DNO), ("db_customer_orders", "po_number", PO)))
    rec("DBW-008", "Dọn sạch dữ liệu AUDIT trên staging", left == 0, left)
print(json.dumps(R, ensure_ascii=False, indent=1))
