"""16/11 Gợi ý mã HS + thuế NK: lịch sử DB ưu tiên, Gemini chỉ khi bấm, hỏi lại khi thiếu, xác nhận rồi lưu theo mã hàng."""
import json, unittest
from unittest import mock
import erp_hs_suggest as HS

DECL = [{"hs_code": "8501.10.90", "description": "Động cơ điện một chiều DC motor 24V", "import_tax_rate": 5}]
LIB = [{"hscode": "40103900", "clearance_custom_info": "Dây curoa cao su rubber belt", "name_in_forwarder": "belt", "import_tax_percent": "3"},
       {"hscode": "85011090", "clearance_custom_info": "motor dc nho", "import_tax_percent": "5"}]
SRC = [{"item_code": "M-24", "item_name": "DC motor 24V", "specs": "24V 50W", "brand": "ABC"},
       {"item_code": "M-24", "item_name": "DC motor 24V"}, {"item_code": "", "item_name": "Rubber belt"}]


def gem(*replies):
    """Giả Gemini: mỗi lần gọi trả 1 JSON; ghi lại body đã gửi."""
    sent = []
    def post(key, model, body, timeout):
        sent.append(body); return json.dumps(replies[min(len(sent) - 1, len(replies) - 1)])
    return post, sent


class Logic(unittest.TestCase):
    def test_hs_clean_pct(self):
        self.assertEqual(HS.hs_clean("8501.10-90"), "85011090"); self.assertEqual(HS.hs_clean("85"), ""); self.assertEqual(HS.hs_clean(None), "")
        self.assertEqual(HS.pct("5%"), 5.0); self.assertIsNone(HS.pct("abc")); self.assertIsNone(HS.pct(150))

    def test_candidates_priority_and_dedupe(self):
        c = HS.candidates("DC motor 24V", {"hs_code": "85013140", "import_tax_pct": "0"}, DECL, LIB)
        self.assertEqual(c[0]["hs_code"], "85013140"); self.assertEqual(c[0]["src"], "Đã lưu cho mã hàng này")
        self.assertEqual([x["hs_code"] for x in c].count("85011090"), 1)          # tờ khai + IMPORT DATA cùng HS → 1 dòng
        self.assertEqual(c[1]["src"], "Tờ khai ECUS đã khai"); self.assertEqual(c[1]["tax_pct"], 5.0)
        self.assertEqual(HS.candidates("rubber belt", None, DECL, LIB)[0]["hs_code"], "40103900")
        self.assertEqual(HS.candidates("bàn phím", None, DECL, LIB), [])

    def test_body_has_no_customer_po_price(self):
        b = json.dumps(HS.build_body({"name": "DC motor", "specs": "24V", "origin": "China"}, [("Có hộp số?", "Không")], HS.candidates("dc motor", None, DECL)), ensure_ascii=False)
        for bad in ("ACME", "KH-9", "350000", "customer", "giá"): self.assertNotIn(bad, b)
        self.assertIn("Có hộp số?", b); self.assertIn("85011090", b)

    def test_parse(self):
        r = HS.parse('```json\n{"hs_code":"8501.10.90","tax_pct":"5","confidence":"cao","reason":"Chương 85","questions":[" ", "a","b","c","d"]}\n```')
        self.assertEqual((r["hs_code"], r["tax_pct"], len(r["questions"])), ("85011090", 5.0, 3))
        with self.assertRaises(Exception): HS.parse("không có json")

    def test_ask_no_key_and_cache(self):
        with mock.patch("erp_help_ai._secret", return_value=""):
            r, err = HS.ask({"name": "x"}); self.assertIsNone(r); self.assertIn("GEMINI_API_KEY", err)
        post, sent = gem({"hs_code": "85011090", "tax_pct": 5, "questions": []})
        HS._ask_cached.clear()
        with mock.patch("erp_help_ai._secret", side_effect=lambda n: "k" if n == "GEMINI_API_KEY" else ""), mock.patch("erp_help_ai._post", post):
            self.assertEqual(HS.ask({"name": "motor"})[0]["hs_code"], "85011090")
            HS.ask({"name": "motor"}); self.assertEqual(len(sent), 1)                  # hỏi lại y hệt → cache, không gọi API

    def test_save_record_and_missing_column(self):
        got = []
        rec = HS.save(got.append, "c:m24", "M-24", "DC motor", "8501.10.90", 5, "ok", "alex", "DC motor")
        self.assertEqual((got[0]["hs_code"], got[0]["import_tax_pct"], got[0]["customs_name"]), ("85011090", 5.0, "DC motor"))
        self.assertNotIn("vat_name", rec)                                             # không đè Tên VAT
        with self.assertRaises(ValueError): HS.save(got.append, "c:m24", "", "", "12", 0, "", "a")
        def bad(r): raise Exception("Could not find the 'hs_code' column of 'crm_customs_names'")
        with self.assertRaisesRegex(RuntimeError, "20261116_customs_hs.sql"): HS.save(bad, "c:x", "", "", "85011090", 0, "", "a")


HSV = lambda at: next(t.value for t in at.text_input if t.label == "Mã HS ✎")


def _app():
    import streamlit as st, erp_hs_suggest as HS
    db = st.session_state["_db"]
    HS.render(st, st.session_state["_src"], lambda t: {"crm_customs_lines": st.session_state["_decl"], "crm_import_data": []}[t],
              lambda: db, lambda c, n: "c:" + (c or n).lower().replace("-", ""), lambda r: db.setdefault(r["item_key"], {}).update(r), "alex")


class UI(unittest.TestCase):
    def run_app(self, post):
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_function(_app, default_timeout=30)
        at.session_state["_src"] = SRC; at.session_state["_decl"] = DECL; at.session_state["_db"] = {}
        self.p = [mock.patch("erp_help_ai._secret", side_effect=lambda n: "k" if n == "GEMINI_API_KEY" else ""), mock.patch("erp_help_ai._post", post)]
        for p in self.p: p.start()
        self.addCleanup(lambda: [p.stop() for p in self.p]); HS._ask_cached.clear()
        return at.run()

    def test_history_then_ask_back_then_save(self):
        post, sent = gem({"hs_code": "", "confidence": "thấp", "reason": "Chưa rõ", "questions": ["Có hộp số không?"]},
                         {"hs_code": "85014019", "tax_pct": 3, "tax_form_e_pct": 0, "confidence": "cao", "reason": "Động cơ có hộp số", "questions": []})
        at = self.run_app(post)
        self.assertEqual(len(sent), 0)                                               # chưa bấm → không gọi API
        at.selectbox(key="hs_item").set_value("m-24").run()
        self.assertEqual(at.dataframe[0].value["Mã HS"].tolist()[0], "85011090")      # lịch sử tờ khai hiện ngay, không gọi API
        self.assertEqual(HSV(at), "85011090")
        self.assertEqual(len(sent), 0)
        at.button(key="hs_ask_c:m24").click().run()
        self.assertEqual(len(sent), 1); self.assertFalse(at.exception)
        at.text_input(key="hs_ans_c:m24_0_0").input("Có, hộp số giảm tốc").run()
        at.button(key="hs_ask_c:m24").click().run()
        self.assertEqual(len(sent), 2); self.assertIn("hộp số giảm tốc", json.dumps(sent[1], ensure_ascii=False))
        self.assertIn("85014019", " ".join(i.value for i in at.info))
        self.assertEqual(HSV(at), "85014019")
        self.assertEqual(at.session_state["_db"], {})                                 # chưa bấm Lưu → chưa ghi
        at.button(key="hs_save_c:m24").click().run()
        self.assertFalse(at.exception)
        saved = at.session_state["_db"]["c:m24"]
        self.assertEqual((saved["hs_code"], saved["import_tax_pct"], saved["item_code"]), ("85014019", 3.0, "M-24"))
        self.assertIn("hộp số", saved["hs_note"])                                     # ghi chú = lý do AI (ô điền lại theo gợi ý mới)

    def test_ai_error_falls_back(self):
        def post(*a): raise RuntimeError("429 quota")
        at = self.run_app(post)
        at.selectbox(key="hs_item").set_value("m-24").run()
        at.button(key="hs_ask_c:m24").click().run()
        self.assertFalse(at.exception); self.assertIn("hết hạn mức", " ".join(w.value for w in at.warning))
        self.assertEqual(HSV(at), "85011090")   # vẫn dùng mã đã khai


if __name__ == "__main__": unittest.main()


class QuickTableHS(unittest.TestCase):
    def test_hs_column_and_excel(self):
        import io
        from openpyxl import load_workbook
        from streamlit.testing.v1 import AppTest
        import erp_customs_valuation as V
        def app():
            import streamlit as st, pandas as pd, erp_customs_valuation as V
            src = [{"id": 1, "po_number": "NCC-01", "customer_po": "KH-9", "item_code": "A1", "item_name": "Motor", "qty": 1, "buying_price_rmb": 1}]
            V.render_quick(st, pd, src, hs_of=lambda c, n: {"A1": "85014019"}.get(c, ""))
        at = AppTest.from_function(app, default_timeout=30).run(); at.selectbox[0].select("ncc-01").run()
        self.assertEqual(at.dataframe[0].value["Mã HS"].tolist(), ["85014019"])
        ws = load_workbook(io.BytesIO(V.customs_sheet_bytes([{"item_code": "A1", "hs_code": "85014019", "qty": 1, "declaration_unit": 1}]))).active
        self.assertIn("85014019", [c.value for c in ws[2]])
