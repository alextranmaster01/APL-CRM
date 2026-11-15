"""Server giả cho e2e tab Chi phí: 5 PO THẬT của main (chụp 14/11, chỉ các cột chi phí) + vài khoản chi mẫu.
Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_chi_phi/serve.py --server.port 8597 --server.headless true  (APP=<bản backup> để so)."""
import os, sys, json, runpy
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]
import _ramdb as fake
c = fake.create_client(); db = c.db
K = ['Total price(VND)', 'Total buying price(VND)', 'GAP', 'End user(%)', 'Buyer(%)', 'Management fee(%)', 'Import tax(%)', 'VAT', 'Transportation', 'Payback(%)', 'Profit(VND)']
PO = {("4P HP", "HP-APOLLO-2611-59", "2026-11-11"): [(1065000, 600000, 0, 53250, 53250, 106500, 60000, 0, 0, 0, 192000), (4750000, 2600000, 0, 237500, 237500, 475000, 260000, 0, 0, 0, 940000)],
      ("AJAX", "VTN00001854", "2026-11-03"): [(64800000, 9800000, 0, 3240000, 5184000, 6480000, 0, 784000, 0, 0, 39312000)],
      ("LOTES", "9000264522", "2026-11-11"): [(7700000, 3840000, 0, 385000, 385000, 770000, 384000, 307200, 0, 0, 1628800)],
      ("AJAX", "VTN00001722", "2026-10-22"): [(1120000, 120000, 0, 56000, 56000, 112000, 12000, 9600, 0, 0, 754400), (560000, 360000, 0, 28000, 28000, 56000, 36000, 28800, 0, 0, 23200),
                                              (640000, 280000, 0, 32000, 32000, 64000, 28000, 22400, 0, 0, 181600), (1600000, 600000, 0, 80000, 80000, 160000, 60000, 48000, 0, 0, 572000),
                                              (240000, 96000, 0, 12000, 12000, 24000, 9600, 7680, 0, 0, 78720), (256000, 120000, 0, 12800, 12800, 25600, 12000, 9600, 0, 0, 63200)],
      ("4P HP", "HP-APOLLO-2611-38", "2026-11-11"): [(6000000, 1920000, 0, 300000, 300000, 600000, 192000, 153600, 0, 0, 2534400)]}
for k in range(int(os.environ.get("MANY", 0))):   # MANY=n: thêm n khách nhỏ (1 PO) để kiểm bảng nhiều khách cuộn dọc
    PO[(f"KHACH {k+1:02d}", f"PO-MANY-{k+1:02d}", "2026-11-05")] = [(1000000 + k * 1000, 500000, 0, 0, 0, 0, 0, 0, 0, 0, 500000 + k * 1000)]
if not getattr(c, "_seeded_chi_phi", False):
    c._seeded_chi_phi = True; hid = 660
    for (cus, po, d), items in PO.items():
        full = [dict(zip(K, map(float, v)), **{"No": i + 1, "Item code": f"{po}-{i+1}", "Q'ty": 1.0}) for i, v in enumerate(items)]
        for i, v in enumerate(items):
            hid += 1
            db.setdefault("crm_shared_history", []).append({"id": hid, "history_id": f"PO_{po}_{i}", "customer": cus, "quote_no": po, "date": d,
                "item_code": f"{po}-{i+1}", "qty": 1, "total_price_vnd": v[0], "profit_vnd": v[-1],
                "config_data": json.dumps({"full_data": full}) if i == 0 else "{}"})
    from erp_expenses import normalize, ADDITIONAL, PENDING
    EXP = normalize([{'Ngày chi': '2026-11-12', 'Tên khách hàng': 'AJAX', 'Nhóm khoản chi': 'Đi lại', 'Phân loại': 'Taxi', 'Chi tiết': 'taxi giao hàng VTN00001854', 'Số lượng': 1, 'Số tiền': 250000, 'Hạch toán': ADDITIONAL, 'Tham chiếu PO/bill': '', 'PO khách': 'VTN00001854'},
                     {'Ngày chi': '2026-11-13', 'Tên khách hàng': 'LOTES', 'Nhóm khoản chi': 'Tiếp khách', 'Phân loại': 'Ăn uống', 'Chi tiết': 'ăn trưa', 'Số lượng': 1, 'Số tiền': 600000, 'Hạch toán': PENDING, 'Tham chiếu PO/bill': '', 'PO khách': ''}])
    for i, r in enumerate(EXP, 1): r.update(id=i, batch_key="b1", line_no=i)
    db["crm_company_expenses"] = EXP
if os.environ.get("TRACK") and not db.get("crm_tracking"):   # TRACK=1: 3 PO đang theo dõi (Tracking ACTIVE) cho robot "chỉ còn dòng đã chọn"
    db["crm_tracking"] = [{"id": 900 + i, "po_no": po, "partner": cus, "order_type": "KH", "status": "Ordered", "eta": "2026-12-01"}
                          for i, ((cus, po, _), _) in enumerate(list(PO.items())[:3])]
    db["crm_quotations_log"] = [{"id": 950 + i, "date": f"2026-11-0{i+1}", "customer": c, "quote_no": f"BG-E2E-0{i+1}", "item_code": f"IT{i}",
                                 "item_name": "Cảm biến", "specs": "", "qty": 1, "total_price_vnd": 1000000 * (i + 1), "config_data": "{}"}
                                for i, c in enumerate(["AJAX", "LOTES", "4P HP"])]
_old = fake.RPC.execute
def rpc(self):
    if self.name == "crm_company_expense_snapshot":
        rows = db.get("crm_company_expenses", [])
        for i, r in enumerate(rows, 1):
            r.setdefault("id", i); r["amount"] = str(round(float(r["quantity"]) * float(r["unit_amount"])))
        return fake.Res([{k: v for k, v in r.items() if k != "bill_image"} for r in rows])
    if self.name == "crm_recovery_generation": return fake.Res("ram-0")
    if self.name == "crm_recovery_locked_documents": return fake.Res([])
    return _old(self)
fake.RPC.execute = rpc
runpy.run_path(R + "/tests-audit/e2e_tu_an_sau_xong_viec/serve.py", run_name="__main__")
