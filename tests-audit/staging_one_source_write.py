"""OSW-xxx: GHI THẬT trên STAGING cho 'một dữ liệu gốc' sau khi chạy sql/20261106_mot_du_lieu_goc.sql.
Dữ liệu tiền tố AUDIT, tự dọn sạch. Chạy: python tests-audit/staging_one_source_write.py"""
import os, sys, json, time, urllib.parse
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import _load
A = _load.app()
assert urllib.parse.urlparse(A.SUPABASE_URL).hostname == "qxmmqwrnbfibhvdimusl.supabase.co", "CHỈ chạy trên staging"
for f in ("notify", "urgent_release"): A._ns[f] = lambda *a, **k: None
A._ns["CURRENT_USER"] = {"username": "audit"}
db = A._raw_supabase
R = []
rec = lambda cid, goal, ok, detail="": R.append({"id": cid, "goal": goal, "status": "PASS" if ok else "FAIL", "detail": str(detail)[:300]})
rows = lambda t, c, v: db.table(t).select("*").eq(c, v).execute().data or []
SPO, CPO, DNO, PAYPO = "AUDIT-NCC-0611", "AUDIT-PO-0611B", "999000000002", "AUDIT-PAY-0611"
T0 = time.strftime("%Y-%m-%d %H:%M:%S")
try:
    for t, c in (("db_customer_orders", "line_key"), ("db_supplier_orders", "line_key"), ("crm_customs_lines", "supplier_line_key"),
                 ("crm_audit", "before_data")):
        rec("OSW-001", f"Cột mới có trên staging: {t}.{c}", A.table_has_col(t, c))
    sup = A.with_line_keys([{"po_number": SPO, "customer_po": CPO, "customer": "AUDIT-CUST", "supplier": "AUDIT-S", "item_code": "AUDCODE1",
                             "item_name": "Van A", "qty": 2, "total_vnd": 600},
                            {"po_number": SPO, "customer_po": CPO, "customer": "AUDIT-CUST", "supplier": "AUDIT-S", "item_code": "AUDCODE2",
                             "item_name": "Van B", "qty": 1, "total_vnd": 400}], "db_supplier_orders")
    A.db_insert("db_supplier_orders", sup)
    got = rows("db_supplier_orders", "po_number", SPO)
    rec("OSW-002", "Lưu PO NCC ghi line_key vào DB, khớp khóa tính lại", sorted(r["line_key"] for r in got) == sorted(A.line_keys_of(got)) and all(r["line_key"] for r in got))
    h = {"decl_no": DNO, "kind": "IMP", "import_tax": 50, "vat": 0, "fx_rate": 1, "gross_kg": 2, "invoice_value": 1000, "customs_value_vnd": 1000,
         "currency": "VND", "reg_date": "2026-11-06"}
    L = [{"line_no": 1, "description": "AUDCODE1 van", "qty": 2, "customs_value_vnd": 600, "import_tax": 50, "vat": 0, "est_kg": 1, "freight_vnd": 0},
         {"line_no": 2, "description": "AUDCODE2 van", "qty": 1, "customs_value_vnd": 400, "import_tax": 0, "vat": 0, "est_kg": 1, "freight_vnd": 0}]
    A.suggest_decl_links(L, got, [SPO])
    rec("OSW-003", "Tự gợi ý nối đủ 2 dòng tờ khai ↔ dòng PO NCC", all(l["supplier_ref"] for l in L), [l["supplier_ref"] for l in L])
    A.save_declaration(h, L, [SPO], 0)
    ln = rows(A.DECL_LINE_TABLE, "decl_no", DNO)
    rec("OSW-004", "Lưu tờ khai ghi supplier_po + supplier_line_key từng dòng", len(ln) == 2 and all(r["supplier_po"] == SPO and r["supplier_line_key"] for r in ln))
    items = A.item_landed_cost(CPO, "AUDIT-CUST", got, [], rows(A.DECL_TABLE, "decl_no", DNO), ln)
    tax = {i["Mã hàng"]: round(i["Thuế NK"]) for i in items}
    rec("OSW-005", "Giá vốn item: thuế 50 vào đúng dòng AUDCODE1 (theo dòng, không chia 30/20 theo trị giá)", tax == {"AUDCODE1": 50, "AUDCODE2": 0} and all(i["_by_line"] for i in items), tax)
    rec("OSW-006", "Kiểm tra liên kết: dữ liệu AUDIT không bị báo mồ côi dòng tờ khai",
        not [o for o in A.data_orphans([{"po_number": CPO, "customer": "AUDIT-CUST"}], got, [], [], rows(A.DECL_TABLE, "decl_no", DNO), ln, [], [])])
    A.db_insert("crm_payments", [{"po_no": PAYPO, "partner": "AUDIT-CUST", "amount": 1000, "invoice_no": "AUD-HD"}])
    pid = rows("crm_payments", "po_no", PAYPO)[0]["id"]
    A._ns["st"].session_state["auth_user"] = {"username": "audit", "role": "Admin"}
    A.db_update("crm_payments", {"amount": 900}, "id", pid)
    A.audit_flush(); time.sleep(3); A.audit_flush()
    logs = [r for r in db.table("crm_audit").select("*").eq("tbl", "crm_payments").gte("ts", T0).execute().data or [] if r.get("before_data")]
    hit = [r for r in logs if any(b.get("id") == pid for b in (r["before_data"] or []))]
    rec("OSW-007", "Sửa số tiền công nợ: crm_audit có before_data (1000) và after_data (900)",
        bool(hit) and float(hit[-1]["before_data"][0]["amount"]) == 1000 and float(hit[-1]["after_data"]["amount"]) == 900, hit[-1:] and {"b": hit[-1]["before_data"], "a": hit[-1]["after_data"]})
finally:
    for t, c, v in ((A.DECL_LINE_TABLE, "decl_no", DNO), (A.DECL_TABLE, "decl_no", DNO), ("db_supplier_orders", "po_number", SPO), ("crm_payments", "po_no", PAYPO)):
        db.table(t).delete().eq(c, v).execute()
    left = sum(len(rows(t, c, v)) for t, c, v in ((A.DECL_LINE_TABLE, "decl_no", DNO), (A.DECL_TABLE, "decl_no", DNO), ("db_supplier_orders", "po_number", SPO), ("crm_payments", "po_no", PAYPO)))
    rec("OSW-008", "Dọn sạch dữ liệu AUDIT", left == 0, left)
print(json.dumps(R, ensure_ascii=False, indent=1))
