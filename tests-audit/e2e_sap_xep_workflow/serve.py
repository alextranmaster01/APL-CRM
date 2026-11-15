"""15/11 sắp xếp workflow: thêm PO AN-2 đã giao đủ + thu đủ (Closed) để test ✅ Hoàn tất / ✅ Đã thu xong.
Server giả (DB trong RAM, có dữ liệu mẫu KH AN / AN-1, AN-2 / 3 đợt trả NCC) cho e2e "xong việc tự ẩn".
Chạy: cp .streamlit/secrets.toml giả; TZ=ICT-7 streamlit run tests-audit/e2e_tu_an_sau_xong_viec/serve.py --server.port 8599 --server.headless true
APP=<đường dẫn bản backup> để so trước/sau sửa."""
import os, sys, runpy, hashlib
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); S = R + "/tests-audit"; sys.path[:0] = [R, S]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db
if not getattr(c, "_seeded", False):
    c._seeded = True
    h = lambda pw, salt="s4lt", it=1000: f"pbkdf2${it}${salt}${hashlib.pbkdf2_hmac('sha256', pw.encode(), salt.encode(), it).hex()}"
    for u in db["crm_users"]:
        if u["username"] == "audit_gd": u["pw_hash"] = h("pw123")
    for po in ("AN-1", "AN-2", "4500123456-HANSOL-VINA-2026-PO-0001-REV2"):
        db.setdefault("db_customer_orders", []).extend({"id": 7000 + len(db["db_customer_orders"]), "customer": "KH AN", "po_number": po,
            "order_date": "2026-11-11", "item_code": f"IT{i}", "item_name": f"Hàng {i}", "qty": 1, "unit_price": 1000000} for i in range(2))
    def rpc(self):
        if self.name == "crm_recovery_generation": return fake.Res("ram-0")
        if self.name in ("crm_recovery_locked_documents", "crm_company_expense_snapshot"): return fake.Res([])
        a = self.args or {}
        if self.name == "crm_rename_linked_customer_po_v8":
            if a.get("p_dry_run"): return fake.Res({"dry_run": True, "rows": 2, "tables": {"db_customer_orders": 2}, "served": False})
            for r in db["db_customer_orders"]:
                if r["customer"] == a["p_customer"] and r["po_number"] == a["p_old"]: r["po_number"] = a["p_new"]
            return fake.Res({"dry_run": False, "rows": 2})
        raise Exception(f"rpc {self.name} không có trong bản giả")
    fake.RPC.execute = rpc
    _exec = fake.Q.execute
    def execute(self):   # crm_settings.key là khoá chính trên DB thật: upsert = thay dòng cùng key (bản giả mặc định chỉ thêm dòng)
        if self.op == "upsert" and self.t == "crm_settings":
            keys = {r.get("key") for r in (self.payload if isinstance(self.payload, list) else [self.payload])}
            db["crm_settings"] = [r for r in db.get("crm_settings", []) if r.get("key") not in keys]
        return _exec(self)
    fake.Q.execute = execute
    db["crm_supplier_payments"] = [{"id": 501 + i, "supplier_po": f"NCC-AN-{i+1}", "supplier": "NCC AN", "customer": "KH AN", "customer_po": "AN-1",
        "stage": "Đợt 1", "due_date": f"2026-11-{20+i}", "amount_vnd_est": 1000000 * (i + 1), "amount_fc": 0, "currency": "", "status": "Chờ trả"} for i in range(3)]
    # AN-3: đã đặt đủ NCC nhập khẩu (RMB), chưa có tờ khai → thuộc công đoạn Tracking, mặc định ẩn ở Quản lý PO
    db["db_customer_orders"].extend({"id": 7100 + i, "customer": "KH AN", "po_number": "AN-3", "order_date": "2026-11-12", "item_code": f"IT{i}",
        "item_name": f"Hàng {i}", "qty": 1, "unit_price": 1000000} for i in range(2))
    db.setdefault("db_supplier_orders", []).extend({"id": 7200 + i, "customer": "KH AN", "customer_po": "AN-3", "supplier": "NCC TQ", "po_number": "NCC-AN3",
        "order_date": "2026-11-12", "item_code": f"IT{i}", "item_name": f"Hàng {i}", "qty": 1, "total_rmb": 100, "total_vnd": 350000} for i in range(2))
    db.setdefault("crm_tracking", []).append({"id": 9102, "order_type": "NCC", "partner": "NCC TQ", "po_no": "NCC-AN3", "status": "Ordered",
        "ordered_at": "2026-11-12T09:00:00", "eta": "2026-11-25"})
    for r in db["db_customer_orders"]: r["total_price"] = r["unit_price"] * r["qty"]
    db.setdefault("crm_tracking", []).append({"id": 9101, "order_type": "KH", "partner": "KH AN", "po_no": "AN-2", "status": "Delivered", "eta": "2026-11-12"})
    db.setdefault("crm_payments", []).append({"id": 9201, "po_no": "AN-2", "partner": "KH AN", "amount": 2000000, "invoice_no": "HD-0099",
        "invoice_date": "13/11/2026", "payment_status": "Đã nhận thanh toán", "payment_date": "14/11/2026", "eta_payment": "13/12/2026", "delivered_date": "12/11/2026"})
runpy.run_path(os.environ.get("APP", R + "/streamlit_app.py"), run_name="__main__")
