"""17/11 anh Alex – CÔNG THỨC NET PROFIT: D = P(1−M)/(1+T), Duty = D·T, VAT = (D+Duty)·V, VAT_Cost = VAT(1−R),
Profit = P − (C + Duty + VAT_Cost + P·K + E). Parity: hàm gốc = Báo giá/PO (quote_calculate) = Chi phí/Dashboard (with_hq) đúng ví dụ của anh."""
import ast, io, json, re, unittest, pandas as pd, numpy as np
from decimal import Decimal as D
import erp_customs_profit as H
from erp_expenses import cost_report
SRC = open("streamlit_app.py", encoding="utf-8").read()
g = {"pd": pd, "np": np, "re": re, "io": io}
exec("import json, math, datetime\nfrom datetime import datetime, timedelta", g)
for n in ast.parse(SRC).body:
    if isinstance(n, (ast.FunctionDef, ast.Assign)):
        try: exec(compile(ast.Module([n], []), "x", "exec"), g)
        except Exception: pass
# Ví dụ anh Alex: mua 10.000, bán 20.000, thuế NK 10%, M 5%, K 10% (End user 10% × AP = giá bán), R 0, E 0
P0 = {"end": 10, "buy": 0, "tax": 10, "vat": 8, "pay": 0, "mgmt": 0, "trans": 0, "hqm": 5, "vatr": 0}
ROW = {"Item code": "A1", "Item name": "X", "Q'ty": 1, "Buying price(VND)": 10_000, "AP price(VND)": 20_000, "Unit price(VND)": 20_000}
CASES = [(8, 1520.0, 4752.73, "23.76%"), (10, 1900.0, 4372.73, "21.86%")]


class NetProfit(unittest.TestCase):
    def test_bao_gia_dung_vi_du(self):
        for v, vat, profit, pct in CASES:
            r = g["quote_calculate"](pd.DataFrame([ROW]), dict(P0, vat=v)).iloc[0]
            self.assertAlmostEqual(r["Import tax(%)"], 1727.2727, places=3); self.assertAlmostEqual(r["VAT"], vat, places=6)
            self.assertAlmostEqual(r["End user(%)"], 2000); self.assertAlmostEqual(r["Profit(VND)"], profit, places=2)
            self.assertEqual(r["Profit(%)"], pct)
            self.assertEqual((r[g["HQ_M_COL"]], r[g["HQ_R_COL"]]), (5.0, 0.0))   # lưu M, R vào dòng -> full_data

    def test_vat_khau_tru_het(self):
        r = g["quote_calculate"](pd.DataFrame([ROW]), dict(P0, vatr=100)).iloc[0]
        self.assertEqual(r["VAT"], 0); self.assertAlmostEqual(r["Profit(VND)"], 20_000 - 10_000 - 1727.2727 - 2000, places=3)

    def test_sua_bien_cap_nhat_lien_dong(self):
        """Đổi M từng dòng -> thuế NK đổi theo; Nego -> P = giá sau Nego."""
        r = g["quote_calculate"](pd.DataFrame([dict(ROW, **{g["HQ_M_COL"]: 10})]), P0).iloc[0]
        self.assertAlmostEqual(r["Import tax(%)"], 20_000 * .9 / 1.1 * .1, places=6)
        n = g["quote_calculate"](pd.DataFrame([dict(ROW, **{"Nego price(VND)": 18_000})]), dict(P0, nego=True)).iloc[0]
        self.assertAlmostEqual(n["Import tax(%)"], 18_000 * .95 / 1.1 * .1, places=6)

    def test_bao_gia_luu_roi_chi_phi_dashboard_cung_so(self):
        """Dòng đã tính theo công thức mới: Chi phí = Dashboard = Báo giá (không lệch, không trừ 2 lần)."""
        r = g["quote_calculate"](pd.DataFrame([ROW]), P0).iloc[0].to_dict()
        item = {k: (float(v) if isinstance(v, (int, float, np.floating)) else v) for k, v in r.items() if not str(k).startswith("__")}
        hist = [{"customer": "ACME", "quote_no": "KH-1", "date": "2026-11-17", "profit_vnd": item["Profit(VND)"], "total_price_vnd": 20_000,
                 "config_data": json.dumps({"full_data": [item]})}]
        rep = cost_report(hist, [])
        dash = H.with_hq(hist)[0]["profit_vnd"]
        self.assertAlmostEqual(float(rep["net"]), 4752.73, places=2); self.assertAlmostEqual(dash, 4752.73, places=2)
        self.assertAlmostEqual(float(rep["total"]["Thuế NK"]), 1727.27, places=2); self.assertAlmostEqual(float(rep["total"]["VAT NK"]), 1520, places=6)

    def test_po_cu_tinh_lai_theo_cong_thuc_moi(self):
        """PO cũ (thuế/VAT tính trên giá mua) -> Net Profit mọi tab tự tính lại: 20.000 − 10.000 − 1.727,27 − 1.520 − 2.000."""
        old = {"Item code": "A1", "Total price(VND)": 20_000, "Total buying price(VND)": 10_000, "GAP": 0, "End user(%)": 2000, "Buyer(%)": 0,
               "Management fee(%)": 0, "Import tax(%)": 1000, "VAT": 800, "Transportation": 0, "Payback(%)": 0, "Profit(VND)": 6200}
        hist = [{"customer": "ACME", "quote_no": "KH-2", "date": "2026-11-17", "profit_vnd": 6200, "total_price_vnd": 20_000, "config_data": json.dumps({"full_data": [old]})}]
        self.assertAlmostEqual(H.with_hq(hist)[0]["profit_vnd"], 4752.73, places=2)
        self.assertAlmostEqual(float(cost_report(hist, [])["net"]), 4752.73, places=2)

    def test_ham_goc_lam_tron_khi_hien_thi(self):
        r = H.net_profit(20_000, 10_000, D("0.1"), V=D("0.08"))
        self.assertNotEqual(r["D"], round(r["D"], 2))   # không làm tròn trong tính toán
        self.assertEqual(f"{r['Profit']:,.2f}", "4,752.73")

    def test_to_khai_that_thay_gia_dinh(self):
        """Có tờ khai HQ hợp lệ: dùng trị giá + thuế trên tờ khai thay D giả định."""
        r = H.net_profit(20_000, 10_000, D("0.1"), V=D("0.08"), D=18_000, duty=1_800)
        self.assertEqual((r["D"], r["Duty"], r["VAT"]), (18_000, 1_800, D("1584.00")))
        self.assertEqual(r["Profit"], 20_000 - 10_000 - 1_800 - D("1584") - 2_000)


if __name__ == "__main__": unittest.main()
