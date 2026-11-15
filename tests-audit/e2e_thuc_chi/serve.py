"""Server giả cho e2e "Thực chi & ghi nhận tháng" (15/11): PO KH FULL / FULL-10 đủ chuỗi: 10 item, 2 PO NCC (SMC trả đủ, Misumi cọc 30%),
tờ khai gắn 2 PO NCC, giao 8 item, khách trả 800 triệu (phiếu thu), + 1 khoản trả NCC mồ côi, 1 tờ khai không gắn PO, sổ chi phí mẫu.
Chạy: cp .streamlit/secrets.toml giả; TZ=ICT-7 streamlit run tests-audit/e2e_thuc_chi/serve.py --server.port 8596 --server.headless true"""
import os, sys, json, runpy, hashlib
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db
K = ['Total price(VND)', 'Total buying price(VND)', 'GAP', 'End user(%)', 'Buyer(%)', 'Management fee(%)', 'Import tax(%)', 'VAT', 'Transportation', 'Payback(%)', 'Profit(VND)']
ITEM = (100e6, 60e6, 0, 4e6, 3e6, 2e6, 5e6, 5e6, 1e6, 0, 20e6)
if not getattr(c, "_seeded_tc", False):
    c._seeded_tc = True
    h = lambda pw, salt="s4lt", it=1000: f"pbkdf2${it}${salt}${hashlib.pbkdf2_hmac('sha256', pw.encode(), salt.encode(), it).hex()}"
    for u in db["crm_users"]:
        if u["username"] == "audit_gd": u["pw_hash"] = h("pw123")
    full = [dict(zip(K, ITEM), **{"No": i + 1, "Item code": f"IT-{i+1:02d}", "Item name": f"Xi lanh {i+1}", "Q'ty": 1.0}) for i in range(10)]
    db.setdefault("crm_shared_history", []).extend({"id": 800 + i, "history_id": f"PO_FULL-10_{i}", "customer": "KH FULL", "quote_no": "FULL-10", "date": "2026-11-01",
        "item_code": f"IT-{i+1:02d}", "qty": 1, "total_price_vnd": 100e6, "profit_vnd": 20e6, "config_data": json.dumps({"full_data": full}) if i == 0 else "{}"} for i in range(10))
    db.setdefault("db_customer_orders", []).extend({"id": 8100 + i, "customer": "KH FULL", "po_number": "FULL-10", "order_date": "2026-11-01", "item_code": f"IT-{i+1:02d}",
        "item_name": f"Xi lanh {i+1}", "qty": 1, "unit_price": 100e6, "total_price": 100e6} for i in range(10))
    db.setdefault("db_supplier_orders", []).extend({"id": 8200 + i, "po_number": "NCC-SMC-1" if i < 6 else "NCC-MIS-1", "supplier": "SMC" if i < 6 else "Misumi",
        "customer": "KH FULL", "customer_po": "FULL-10", "item_code": f"IT-{i+1:02d}", "item_name": f"Xi lanh {i+1}", "specs": "", "qty": 1, "total_vnd": 60e6} for i in range(10))
    db["crm_supplier_payments"] = [
        {"id": 8301, "supplier_po": "NCC-SMC-1", "supplier": "SMC", "customer": "KH FULL", "customer_po": "FULL-10", "stage": "Trả 100%", "status": "Đã trả",
         "amount_vnd_est": 360e6, "amount_vnd_paid": 364.8e6, "paid_date": "05/11/2026", "ref_no": "UNC-01", "due_date": "05/11/2026"},
        {"id": 8302, "supplier_po": "NCC-MIS-1", "supplier": "Misumi", "customer": "KH FULL", "customer_po": "FULL-10", "stage": "Cọc 30%", "status": "Đã trả",
         "amount_vnd_est": 72e6, "amount_vnd_paid": 72e6, "paid_date": "08/11/2026", "ref_no": "UNC-02", "due_date": "08/11/2026"},
        {"id": 8303, "supplier_po": "NCC-MIS-1", "supplier": "Misumi", "customer": "KH FULL", "customer_po": "FULL-10", "stage": "Còn lại 70%", "status": "Đã trả",
         "amount_vnd_est": 168e6, "amount_vnd_paid": 168e6, "paid_date": "14/11/2026", "ref_no": "UNC-04", "due_date": "30/11/2026"},
        {"id": 8304, "supplier_po": "NCC-LA-9", "supplier": "Autonics", "customer": "", "customer_po": "", "stage": "Trả 100%", "status": "Đã trả",
         "amount_vnd_est": 22.5e6, "amount_vnd_paid": 22.5e6, "paid_date": "05/11/2026", "ref_no": "UNC-03", "due_date": "05/11/2026"}]
    db["crm_customs_decl"] = [
        {"id": 8401, "decl_no": "TK-FULL", "kind": "IMP", "reg_date": "2026-11-07", "supplier_pos": "NCC-SMC-1, NCC-MIS-1", "import_tax": 50e6, "vat": 50e6, "freight_vnd": 10e6, "exporter": "SMC/Misumi"},
        {"id": 8402, "decl_no": "TK-LA", "kind": "IMP", "reg_date": "2026-11-09", "supplier_pos": "", "import_tax": 1.5e6, "vat": 0, "freight_vnd": 0, "exporter": "Autonics"}]
    db["crm_customs_lines"] = []
    db.setdefault("crm_po_follow", []).extend({"id": 8500 + i, "po_no": "FULL-10", "customer": "KH FULL", "item_code": f"IT-{i+1:02d}", "amount": 100e6, "source": "CRM",
        "status": "delivered" if i < 8 else "open", "delivered_date": "2026-11-02" if i < 8 else "", "deadline": "2026-11-30"} for i in range(10))
    db.setdefault("crm_payments", []).append({"id": 8601, "po_no": "FULL-10", "partner": "KH FULL", "amount": 800e6, "invoice_no": "HD-0001", "invoice_date": "03/11/2026",
                                              "payment_status": "Đợi thanh toán", "eta_payment": "30/11/2026"})
    db["crm_receipts"] = [{"id": 8701, "receipt_no": "PT-01", "payment_id": 8601, "po_no": "FULL-10", "partner": "KH FULL", "amount": 800e6, "currency": "VND", "rate": 1,
                           "amount_vnd": 800e6, "receipt_date": "2026-11-12", "deleted": False}]
    from erp_expenses import normalize, ADDITIONAL, PENDING
    EXP = normalize([{'Ngày chi': '2026-11-12', 'Tên khách hàng': 'KH FULL', 'Nhóm khoản chi': 'Đi lại', 'Phân loại': 'Taxi', 'Chi tiết': 'taxi giao FULL-10', 'Số lượng': 1, 'Số tiền': 250000, 'Hạch toán': ADDITIONAL, 'Tham chiếu PO/bill': '', 'PO khách': 'FULL-10'},
                     {'Ngày chi': '2026-11-13', 'Tên khách hàng': 'KH FULL', 'Nhóm khoản chi': 'Tiếp khách', 'Phân loại': 'Ăn uống', 'Chi tiết': 'ăn trưa', 'Số lượng': 1, 'Số tiền': 600000, 'Hạch toán': PENDING, 'Tham chiếu PO/bill': '', 'PO khách': ''},
                     {'Ngày chi': '2026-11-10', 'Tên khách hàng': '', 'Nhóm khoản chi': 'Văn phòng', 'Phân loại': 'Khác', 'Chi tiết': 'điện nước', 'Số lượng': 1, 'Số tiền': 3000000, 'Hạch toán': ADDITIONAL, 'Tham chiếu PO/bill': '', 'PO khách': ''}])
    for i, r in enumerate(EXP, 1): r.update(id=i, batch_key="b1", line_no=i)
    db["crm_company_expenses"] = EXP
    db["crm_cost_recognition"], db["crm_cost_adjustments"] = [], []
    CALLS = db.setdefault("_rpc_calls", [])
    def rpc(self):
        a = self.args or {}
        CALLS.append(self.name)
        if self.name == "crm_company_expense_snapshot":
            rows = db.get("crm_company_expenses", [])
            for r in rows: r["amount"] = str(round(float(r["quantity"]) * float(r["unit_amount"])))
            return fake.Res([{k: v for k, v in r.items() if k != "bill_image"} for r in rows])
        if self.name == "crm_reconcile_company_expenses":
            ids = {x["id"] for x in a["p_rows"]}
            for r in db["crm_company_expenses"]:
                if r["id"] in ids: r["scope"] = a["p_scope"]
            return fake.Res(True)
        if self.name == "crm_recovery_generation": return fake.Res("ram-0")
        if self.name == "crm_recovery_locked_documents": return fake.Res([])
        raise Exception(f"rpc {self.name} không có trong bản giả")
    fake.RPC.execute = rpc
if os.environ.get("COUNT") and not getattr(fake.Q, "_counted", False):   # COUNT=<file>: ghi mỗi lần gọi DB (đo trước/sau, không làm app nặng thêm)
    fake.Q._counted = True; _qx, _rx = fake.Q.execute, fake.RPC.execute
    def _log(x):
        with open(os.environ["COUNT"], "a") as f: f.write(x + "\n")
    def qx(self): _log("table:" + str(getattr(self, "t", ""))); return _qx(self)
    def rx(self): _log("rpc:" + self.name); return _rx(self)
    fake.Q.execute, fake.RPC.execute = qx, rx
runpy.run_path(os.environ.get("APP", R + "/streamlit_app.py"), run_name="__main__")
