"""15/11 Bảng giá khai nhập khẩu: chọn PO → item tự hiện → % → giá khai → Excel (không cần tạo lô)."""
import io, unittest
from openpyxl import load_workbook
import erp_customs_valuation as V

SRC = [{"id": 1, "po_number": "NCC-01", "customer_po": "KH-9", "customer": "ACME", "supplier": "SZ", "item_code": "A1", "item_name": "Motor",
        "qty": 2, "buying_price_rmb": 100, "buying_price_vnd": 350000},
       {"id": 2, "po_number": "NCC-01", "customer_po": "KH-9", "customer": "ACME", "supplier": "SZ", "item_code": "B2", "item_name": "Sensor",
        "qty": 1, "buying_price_rmb": 10.5, "buying_price_vnd": 36750},
       {"id": 3, "po_number": "NCC-02", "customer_po": "KH-7", "qty": 1, "buying_price_rmb": 5}]

class Quick(unittest.TestCase):
    def test_rows_pct_and_customer_po(self):
        r = V.quick_rows(SRC, "ncc-01", 95)
        self.assertEqual([(x["declaration_unit"], x["declaration_vnd"]) for x in r], [(95.0, 332500.0), (9.98, 34913.0)])
        self.assertEqual(len(V.quick_rows(SRC, "kh-9", 90)), 2)

    def test_apptest_flow_and_excel(self):
        from streamlit.testing.v1 import AppTest
        def app():
            import streamlit as st, pandas as pd, erp_customs_valuation as V
            V.render_quick(st, pd, st.session_state["_src"])
        at = AppTest.from_function(app, default_timeout=30); at.session_state["_src"] = SRC; at.run()
        self.assertEqual(len(at.dataframe), 0)
        at.selectbox[0].select("ncc-01").run()
        df = at.dataframe[0].value
        self.assertEqual(list(df["Giá khai HQ (RMB)"]), [95.0, 9.98])
        at.number_input[0].set_value(80).run()
        self.assertEqual(list(at.dataframe[0].value["Giá khai HQ (RMB)"]), [80.0, 8.4])
        self.assertFalse(at.exception)
        x = V.spreadsheet_bytes({"batch_code": "NCC-01"}, V.quick_rows(SRC, "ncc-01", 80))
        ws = load_workbook(io.BytesIO(x))["CUSTOMS DATA"]
        hdr = [c.value for c in ws[1]]
        self.assertEqual(ws.cell(2, hdr.index("Proposed declaration unit value") + 1).value, 80)
        self.assertEqual(ws.cell(2, hdr.index("Declaration total") + 1).value, 160)
