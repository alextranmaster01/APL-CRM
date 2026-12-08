"""17/11 anh Alex – CÔNG THỨC NET PROFIT: D = P(1−M)/(1+T), Duty = D·T, VAT = (D+Duty)·V, VAT_Cost = VAT(1−R),
Profit = P − (C + Duty + VAT_Cost + P·K + E). Parity: hàm gốc = Báo giá/PO (quote_calculate) = Chi phí/Dashboard (with_hq) đúng ví dụ của anh."""
import ast, io, json, os, re, sys, unittest, pandas as pd, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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


# ---- 18/11 anh Alex: Profit thực tab Hải quan = P1 − C − Duty − VAT − (P1−P0)G − P0·U − P1·B ----
def item18(vat=8):
    return {"Item code": "VD-2", "Item name": "VD", "Q'ty": 1, "Total price(VND)": 30_000, "AP total price(VND)": 20_000, "Total buying price(VND)": 10_000,
            "GAP": 10_000, "Payback(%)": 5_000, "Payback %": 50, "End user(%)": 1_000, "End user %": 5, "Buyer(%)": 1_500, "Buyer %": 5,
            "Thuế NK %": 10, "VAT %": vat, "Import tax(%)": 0, "VAT": 0, "Management fee(%)": 0, "Transportation": 0, "Profit(VND)": 12_500}   # lãi báo giá (thuế/VAT 0)


class NetProfit18(unittest.TestCase):
    def test_vi_du_18_11(self):
        for v, vat, profit, mg in ((8, "2280.00", "7629.09", "25.43"), (10, "2850.00", "7059.09", "23.53")):
            d = H.item_detail(item18(v))
            q = lambda x: str(D(x).quantize(D("0.01")))
            self.assertEqual((q(d["Duty"]), q(d["VAT"]), q(d["GAP"]), q(d["EU"]), q(d["BY"])), ("2590.91", vat, "5000.00", "1000.00", "1500.00"))
            self.assertEqual((q(d["Profit"]), q(d["Profit"] / 30_000 * 100)), (profit, mg))

    def test_cong_thuc_rut_gon_khop(self):
        P1, P0, C, T, M, V, G, U, B = (D(x) for x in ("30000", "20000", "10000", "0.1", "0.05", "0.08", "0.5", "0.05", "0.05"))
        rg = P1 - C - P1 * (1 - M) * T / (1 + T) - P1 * (1 - M) * V - (P1 - P0) * G - P0 * U - P1 * B
        self.assertAlmostEqual(float(H.item_detail(item18())["Profit"]), float(rg), places=6)

    def test_sua_o_hai_quan_cap_nhat_net(self):
        """Khai HQ đổi tình hình: GAP 40%, End user 3%, Buyer 4%, thuế 5%, VAT 10% -> Net đổi đúng công thức, Chi phí/Dashboard cùng số."""
        ov = {"t": D("0.05"), "v": D("0.10"), "g": D("0.4"), "u": D("0.03"), "b": D("0.04")}
        P1, P0 = 30_000, 20_000; Dv = D(P1) * D("0.95") / D("1.05")
        exp = D(P1) - 10_000 - Dv * D("0.05") - Dv * D("1.05") * D("0.10") - (P1 - P0) * D("0.4") - P0 * D("0.03") - P1 * D("0.04")
        self.assertAlmostEqual(float(H.item_detail(item18(), t=ov)["Profit"]), float(exp), places=6)
        line = {"customer": "ACME", "customer_po": "KH-3", "item_code": "VD-2", "formula": "=SALE*(1-5%)/(1+5%);V=10%;G=40%;U=3%;B=4%"}
        rates = H.saved_rates([line])
        hist = [{"customer": "ACME", "quote_no": "KH-3", "date": "2026-11-18", "profit_vnd": 12_500, "total_price_vnd": P1, "config_data": json.dumps({"full_data": [item18()]})}]
        self.assertAlmostEqual(H.with_hq(hist, rates=rates)[0]["profit_vnd"], float(exp), places=4)
        self.assertAlmostEqual(float(cost_report(hist, [], hq_rates=rates)["net"]), float(exp), places=4)

    def test_khong_sua_giu_dung_tien_bao_gia(self):
        """Ô không sửa: GAP/End user/Buyer = đúng số tiền báo giá (số chuẩn)."""
        it = dict(item18(), **{"End user %": None, "Buyer %": None, "Payback %": None})
        d = H.item_detail(it)
        self.assertEqual((d["GAP"], d["EU"], d["BY"]), (5_000, 1_000, 1_500))
        self.assertEqual({k: round(float(v), 4) for k, v in H.item_rates(it).items()}, {"t": 0.1, "v": 0.08, "g": 0.5, "u": 0.05, "b": 0.05})


class HaiQuanApp(unittest.TestCase):
    def test_tab_hai_quan_sua_o_net_doi_ngay_roi_luu(self):
        """Như người dùng: chọn PO → bảng % lấy từ báo giá (10/8/50/5/5) → Net 7.629 (25,43%) → sửa VAT 10% → 7.059 → 💾 Lưu → formula giữ đủ % → Chi phí = số đã sửa."""
        from streamlit.testing.v1 import AppTest
        import erp_customs_valuation as V
        from test_customs_quick import FakeDB
        src = [{"id": 9, "po_number": "NCC-VD", "customer_po": "KH-VD", "customer": "ACME", "supplier": "SZ", "item_code": "VD-2", "item_name": "VD",
                "qty": 1, "buying_price_rmb": 2, "buying_price_vnd": 10_000, "exchange_rate": 5000}]
        hist = [{"customer": "ACME", "quote_no": "KH-VD", "date": "2026-11-18", "profit_vnd": 12_500, "total_price_vnd": 30_000, "config_data": json.dumps({"full_data": [item18()]})}]
        def app():
            import streamlit as st, pandas as pd, erp_customs_valuation as V
            db = st.session_state["_db"]
            V.render_quick(st, pd, st.session_state["_src"], db.fetch, db.insert, db.update, "alex", hist=st.session_state["_hist"])
        db = FakeDB()
        at = AppTest.from_function(app, default_timeout=30); at.session_state["_src"] = src; at.session_state["_db"] = db; at.session_state["_hist"] = hist; at.run()
        at.selectbox[0].select("ncc-vd").run()
        ed = at.dataframe[1].value
        self.assertEqual([ed.iloc[0][c] for c in ("Thuế NK %", "VAT %", "GAP trả %", "End user %", "Buyer %")], [10, 8, 50, 5, 5])
        net = lambda: next(m.value for m in at.metric if m.label == "Net Profit")
        self.assertEqual(net(), "7,629")
        self.assertIn("(25.43%)", " ".join(c.value for c in at.caption))
        at.session_state[f"cv_quick_ed_ncc-vd"] = {"edited_rows": {0: {"VAT %": 10.0}}, "added_rows": [], "deleted_rows": []}
        at.run()
        self.assertEqual(net(), "7,059"); self.assertFalse(at.exception)
        at.session_state[f"cv_quick_ed_ncc-vd"] = {"edited_rows": {0: {"VAT %": 10.0}}, "added_rows": [], "deleted_rows": []}   # AppTest: giữ ô đã sửa khi bấm
        at.button(key="cv_quick_save").click().run()
        self.assertEqual(db.t[V.LINES][0]["formula"], "=SALE*(1-5%)/(1+10%);V=10%;G=50%;U=5%;B=5%")
        rates = H.saved_rates(db.t[V.LINES])
        self.assertAlmostEqual(float(cost_report(hist, [], hq_rates=rates)["net"]), 7059.09, places=2)

def test_hang_g_changes_only_the_selected_lines_purchase_cost():
    row = dict(ROW, **{"Q'ty": 2, "Buying price(VND)": 60_000,
                       "AP price(VND)": 150_000, "Unit price(VND)": 200_000})
    other = dict(row, **{"Item code": "OTHER"})
    calc = g["quote_calculate"]
    params = dict(P0, buy=3, tax=10, vat=8, pay=20, mgmt=10, trans=1250)
    baseline = calc(pd.DataFrame([row, other]), params)
    original_purchase = float(baseline.iloc[0]["Total buying price(VND)"])
    assert original_purchase == 120_000
    untouched = ["Buying price(VND)", "Total buying price(VND)", "AP price(VND)",
                 "Total price(VND)", "GAP", "End user(%)", "Buyer(%)", "Management fee(%)",
                 "Import tax(%)", "VAT", "Transportation", "Payback(%)"]
    for amount in (0, "10.000"):
        actual = calc(pd.DataFrame([dict(row, __hang_g=True, __hang_g_amt=amount,
                                         __hang_g_reason="TEST"), other]), params)
        assert actual[untouched].equals(baseline[untouched])
        replacement = 0 if amount == 0 else 10_000
        assert round(float(actual.iloc[0]["Profit(VND)"] - baseline.iloc[0]["Profit(VND)"]), 6) == original_purchase - replacement
        assert actual.iloc[1]["Profit(VND)"] == baseline.iloc[1]["Profit(VND)"]
    off = calc(pd.DataFrame([dict(row, __hang_g=False, __hang_g_amt=0), other]), params)
    assert off["Profit(VND)"].equals(baseline["Profit(VND)"])
    invalid = calc(pd.DataFrame([dict(row, __hang_g=True, __hang_g_amt=""), other]), params)
    assert "chưa nhập tiền mua điều chỉnh" in invalid.iloc[0]["Cảnh báo"]
    assert invalid["Profit(VND)"].equals(baseline["Profit(VND)"])
