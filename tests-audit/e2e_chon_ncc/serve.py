"""Server giả cho e2e ô NCC Báo giá (bấm chọn / gõ lọc). Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_chon_ncc/serve.py --server.port 8598 --server.headless true"""
import os, sys, runpy, hashlib
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); S = R + "/tests-audit"; sys.path[:0] = [R, S]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db
if not getattr(c, "_seeded", False):
    c._seeded = True
    def rpc(self):
        if self.name == "crm_recovery_generation": return fake.Res("ram-0")
        if self.name in ("crm_recovery_locked_documents", "crm_company_expense_snapshot"): return fake.Res([])
        raise Exception(f"rpc {self.name} không có trong bản giả")
    fake.RPC.execute = rpc
    db["crm_suppliers"] = [{"id": 1 + i, "supp_code": f"S{i}", "short_name": n} for i, n in enumerate(("HUAWEI TECH", "SHENZHEN ABC", "OMRON VN"))]
    db["crm_customs_names"] = [{"item_key": "c:abc1", "item_code": "ABC-1", "item_name": "Cảm biến", "customs_name": "Proximity sensor", "vat_name": "Cảm biến tiệm cận"}]
    db.setdefault("db_customer_orders", []).append({"id": 801, "customer": "KH AN", "po_number": "AN-1", "order_date": "2026-11-10", "item_code": "ABC-1",
                                                    "item_name": "Cảm biến", "qty": 2, "unit_price": 500000, "total_price": 1000000})
    db.setdefault("crm_payments", []).append({"id": 901, "partner": "KH AN", "po_no": "AN-1", "type": "KH", "payment_status": "Đợi xuất hóa đơn",
                                              "amount": 1000000, "delivered_date": "2026-11-12"})
    db.setdefault("crm_purchases", []).append({"id": 99, "no": "1", "item_code": "ABC-1", "item_name": "Cảm biến", "specs": "X1", "qty": 1, "buying_price_rmb": 10, "exchange_rate": 3500, "buying_price_vnd": 35000, "supplier_name": "Keyence Kho"})
runpy.run_path(os.environ.get("APP", R + "/streamlit_app.py"), run_name="__main__")
