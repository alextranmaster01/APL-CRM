"""15/11 Bảng giá khai NK: chọn PO → item → % → giá khai VND → 💾 Lưu (Net Profit dùng số đã lưu) → Excel chỉ thông tin khai HQ."""
import io, json, unittest
from openpyxl import load_workbook
import erp_customs_valuation as V, erp_customs_profit as H
from erp_expenses import cost_report

SRC = [{"id": 1, "po_number": "NCC-01", "customer_po": "KH-9", "customer": "ACME", "supplier": "SZ", "item_code": "A1", "item_name": "Motor",
        "qty": 2, "buying_price_rmb": 100, "buying_price_vnd": 350000, "exchange_rate": 3500},
       {"id": 2, "po_number": "NCC-01", "customer_po": "KH-9", "customer": "ACME", "supplier": "SZ", "item_code": "B2", "item_name": "Sensor",
        "qty": 1, "buying_price_rmb": 10.5, "buying_price_vnd": 36750},
       {"id": 3, "po_number": "NCC-02", "customer_po": "KH-7", "qty": 1, "buying_price_rmb": 5}]

class FakeDB:
    def __init__(self): self.t = {V.BATCH: [], V.LINES: [], V.AUDIT: []}; self.n = 0
    def fetch(self, t): return [dict(r) for r in self.t[t]]
    def insert(self, t, rows):
        for r in rows: self.n += 1; self.t[t].append(dict(r, id=r.get("id", f"id{self.n}")))
    def update(self, t, data, col, val):
        for r in self.t[t]:
            if r[col] == val: r.update(data)

def hist():
    it = [{'Item code': 'A1', 'Total price(VND)': 1000000, 'Total buying price(VND)': 700000, 'GAP': 0, 'End user(%)': 0, 'Buyer(%)': 0,
           'Management fee(%)': 0, 'Import tax(%)': 0, 'VAT': 0, 'Transportation': 0, 'Payback(%)': 0, 'Profit(VND)': 300000}]
    return [{'customer': 'ACME', 'quote_no': 'KH-9', 'date': '2026-11-01', 'profit_vnd': 300000, 'total_price_vnd': 1000000, 'config_data': json.dumps({'full_data': it})}]

class Quick(unittest.TestCase):
    def test_rows_vnd_only(self):
        r = V.quick_rows(SRC, "ncc-01", 95)
        self.assertEqual([x["declaration_unit"] for x in r], [332500.0, 34913.0])
        self.assertEqual({x["declaration_currency"] for x in r}, {"VND"})
        self.assertEqual(len(V.quick_rows(SRC, "kh-9", 90)), 2)

    def test_excel_has_no_buy_price(self):
        ws = load_workbook(io.BytesIO(V.customs_sheet_bytes(V.quick_rows(SRC, "ncc-01", 80))))["CUSTOMS DECLARATION"]
        hdr = [c.value for c in ws[1]]
        self.assertFalse([h for h in hdr if "buy" in h.lower() or "RMB" in h])
        self.assertEqual(ws.cell(2, hdr.index("Unit price (VND)") + 1).value, 280000)
        self.assertEqual(ws.cell(4, hdr.index("Amount (VND)") + 1).value, 280000 * 2 + 29400)

    def test_save_then_profit_uses_saved_rate_everywhere(self):
        db = FakeDB()
        rate0 = H.saved_rates(db.fetch(V.LINES))
        self.assertEqual(cost_report(hist(), [], hq_rates=rate0)['net'], 300000 + 35000)          # chưa lưu: tạm tính 95%
        V.save_quick(db.fetch, db.insert, db.update, "alex", V.quick_rows(SRC, "ncc-01", 90), 90)
        V.save_quick(db.fetch, db.insert, db.update, "alex", V.quick_rows(SRC, "ncc-01", 80), 80)  # lưu lại: ghi đè, không nhân đôi
        self.assertEqual(len(db.t[V.LINES]), 2); self.assertEqual(db.t[V.BATCH][0]["version"], 2); self.assertEqual(len(db.t[V.AUDIT]), 2)
        self.assertEqual(db.t[V.AUDIT][1]["details"]["before"][0]["declaration_unit"], 315000.0)
        rates = H.saved_rates(db.fetch(V.LINES))
        self.assertAlmostEqual(float(rates[("acme", "kh-9")]), 0.8, places=4)
        net = cost_report(hist(), [], hq_rates=rates)['net']
        dash = sum(h['profit_vnd'] for h in H.with_hq(hist(), rates=rates))
        self.assertAlmostEqual(float(net), 300000 + 140000, delta=1); self.assertAlmostEqual(dash, float(net), delta=1)

    def test_apptest_save_button(self):
        from streamlit.testing.v1 import AppTest
        def app():
            import streamlit as st, pandas as pd, erp_customs_valuation as V
            db = st.session_state["_db"]
            V.render_quick(st, pd, st.session_state["_src"], db.fetch, db.insert, db.update, "alex", hist=st.session_state["_hist"])
        db = FakeDB()
        at = AppTest.from_function(app, default_timeout=30); at.session_state["_src"] = SRC; at.session_state["_db"] = db; at.session_state["_hist"] = hist(); at.run()
        at.selectbox[0].select("ncc-01").run()
        df = at.dataframe[0].value
        self.assertNotIn("Giá khai HQ (RMB)", df.columns)
        self.assertEqual(list(df["Giá khai HQ unit (VND)"]), [332500.0, 34913.0])
        self.assertIn("Chưa lưu", " ".join(c.value for c in at.caption))
        self.assertEqual([m.value for m in at.metric][2:], ["300,000", "335,000"])      # 95%: lý thuyết vs theo HQ
        at.number_input[0].set_value(85).run()
        self.assertEqual([m.value for m in at.metric][1:], ["595,000", "300,000", "405,000"])  # đổi % -> lãi đổi ngay
        at.button(key="cv_quick_save").click().run()
        self.assertFalse(at.exception)
        self.assertEqual([l["declaration_unit"] for l in db.t[V.LINES]], [297500.0, 31238.0])
        self.assertIn("Đã lưu", " ".join(c.value for c in at.caption))
