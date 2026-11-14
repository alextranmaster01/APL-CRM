"""Server giả cho e2e "Sửa PO khách thấy/sửa được End user, Buyer…": như e2e_tu_an_sau_xong_viec/serve.py + bản PO đã lưu (full_data) cho AN-1.
Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_sua_po_chi_phi/serve.py --server.port 8598 --server.headless true  (APP=<bản backup> để so trước/sau)."""
import os, sys, json, runpy
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]
import _ramdb as fake
c = fake.create_client(); db = c.db
if not getattr(c, "_seeded_cp", False):
    c._seeded_cp = True
    cfg = {"end": 5.0, "buy": 8.0, "pay": 50.0, "mgmt": 10.0, "tax": 0.0, "vat": 0.0, "round_step": 0.0}
    full = [{"✅": False, "No": i + 1, "Item code": f"IT{i}", "Item name": f"Hàng {i}", "SPECS": "", "Q'ty": 1.0, "Exchange rate": 4000.0,
             "Buying price(RMB)": 100.0, "Buying price(VND)": 400000.0, "AP price(VND)": 900000.0, "Unit price(VND)": 1000000.0,
             "End user(%)": 45000.0 + i, "Buyer(%)": 80000.0 + i, "Management fee(%)": 100000.0, "Transportation": 0.0, "Import tax(%)": 0.0,
             "VAT": 0.0, "Payback(%)": 50000.0, "Supplier": "NCC AN", "Leadtime": "", "_hidden_cfg": json.dumps(cfg), "__formulas": "{}", "_manual": "[]"}
            for i in range(2)]
    db.setdefault("crm_shared_history", []).append({"id": 9901, "history_id": "PO_AN-1_1_0", "customer": "KH AN", "quote_no": "AN-1",
                                                    "config_data": json.dumps({"full_data": full})})
runpy.run_path(R + "/tests-audit/e2e_tu_an_sau_xong_viec/serve.py", run_name="__main__")
