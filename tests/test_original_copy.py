"""23/12 anh Alex: hàng Original và hàng Copy cùng thông số, giá khác nhau nhiều – không được lẫn / ghi đè giá; nhãn không in cho khách."""
import ast, re, sys, unittest
from datetime import date
from pathlib import Path
import pandas as pd
sys.path.insert(0, ".")
import erp_origin as ORG, erp_price_history as PH
from po_quote_identity import match_quote_line, match_stock_line


def load(*names):
    """Lấy đúng các hàm (và hàm/hằng chúng gọi) từ streamlit_app.py, không chạy cả app."""
    tree = ast.parse(Path("streamlit_app.py").read_text(encoding="utf-8")); defs = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)): defs[n.name] = n
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                for x in ast.walk(t):
                    if isinstance(x, ast.Name): defs.setdefault(x.id, n)
    need, todo = set(), list(names)
    while todo:
        k = todo.pop()
        if k in need or k not in defs or k in ("st", "supabase"): continue
        need.add(k); todo += [x.id for x in ast.walk(defs[k]) if isinstance(x, ast.Name)]
    g = {"re": re, "pd": pd, "ORG": ORG, "PH": PH, "match_stock_line": match_stock_line, "match_quote_line": match_quote_line, "__file__": "streamlit_app.py"}
    exec("import numpy as np\nimport io, json, math, time, collections, difflib, unicodedata, threading, os\nfrom datetime import datetime, date, timedelta, timezone", g)
    for n in sorted({id(defs[k]): defs[k] for k in need}.values(), key=lambda n: n.lineno):
        if isinstance(n, ast.FunctionDef): n.decorator_list = []
        try: exec(compile(ast.Module([n], []), "streamlit_app.py", "exec"), g)
        except Exception:
            if isinstance(n, ast.FunctionDef) and n.name in names: raise
    return g

H = lambda s, p, d, hid, q="Q1": {"item_code": "V-2045", "item_name": "Nozzle", "specs": s, "unit_price": p, "date": d, "history_id": hid, "quote_no": q}


class Label(unittest.TestCase):
    def test_doc_va_ghi(self):
        self.assertEqual(ORG.label("Nozzle", "DN20 [Copy]"), "Copy")
        self.assertEqual(ORG.label("COPY PART valve", "DN20"), "")          # chữ copy trong tên không phải nhãn
        self.assertEqual(ORG.put("DN20 [Copy]", "Original"), "DN20 [Original]")
        self.assertEqual(ORG.printed("DN20 [original] "), "DN20")
        self.assertEqual([ORG.parse(x) for x in ("copy", "Chính hãng", "ORIGINAL", "", None, "abc")], ["Copy", "Original", "Original", "", "", None])

    def test_sua_bang(self):
        self.assertEqual(ORG.edited_specs("DN20 [Copy]", "DN25", "Copy"), "DN25 [Copy]")        # gõ lại Specs không mất nhãn
        self.assertEqual(ORG.edited_specs("DN20 [Copy]", "DN20 [Copy]", ""), "DN20")            # xoá nhãn ở cột
        self.assertEqual(ORG.edited_specs("DN20 [Copy]", "DN20 [Original]", "Copy"), "DN20 [Original]")
        self.assertEqual(ORG.edited_specs("", "DN20 [Copy]", None), "DN20 [Copy]")              # dán từ Excel
        self.assertEqual(ORG.edited_specs("DN20 [Copy]", "DN20 [Copy]", "xyz"), "DN20 [Copy]")  # chữ lạ: giữ nguyên


class POMatch(unittest.TestCase):
    def test_po_khach_khong_co_nhan_van_khop_bao_gia(self):
        r, s = match_quote_line([H("DN20 [Copy]", 100, "2026-12-01", 1)], "V-2045", "Nozzle", "DN20")
        self.assertEqual((s, r["specs"]), ("matched", "DN20 [Copy]"))
        r, s = match_quote_line([dict(H("DN20 [Copy]", 100, "2026-12-01", 1), item_code="")], "", "Nozzle", "DN20")
        self.assertEqual(s, "matched")

    def test_da_bao_ca_hai_loai(self):
        rows = [H("DN20 [Copy]", 100, "2026-12-01", 2, "Q2"), H("DN20 [Original]", 900, "2026-11-01", 1)]
        unit = lambda r: r["unit_price"]
        self.assertEqual(match_quote_line(rows, "V-2045", "Nozzle", "DN20"), (None, "ambiguous"))
        r, s = match_quote_line(rows, "V-2045", "Nozzle", "DN20", price=900, unit_price=unit)   # giá trên PO phân biệt được
        self.assertEqual((s, r["unit_price"]), ("matched", 900))
        self.assertEqual(match_quote_line(rows, "V-2045", "Nozzle", "DN20 [Original]")[0]["unit_price"], 900)
        self.assertIsNone(match_quote_line(rows[:1], "V-2045", "Nozzle", "DN20 [Original]")[0])
        self.assertEqual(match_stock_line(rows, "V-2045", "Nozzle", "DN20")[1], "ambiguous")


class PriceHistory(unittest.TestCase):
    rows = [dict(src="PO NCC", ref="A1", id=1, date=date(2026, 12, 1), texts=["V-2045", "Nozzle", "2.0/4.5 [Copy]"], buy_rmb=0, rate=0, buy_vnd=100, supplier="S", sell=0, customer="K"),
            dict(src="PO NCC", ref="A2", id=2, date=date(2026, 11, 1), texts=["V-2045", "Nozzle", "2.0/4.5 [Original]"], buy_rmb=0, rate=0, buy_vnd=900, supplier="S", sell=0, customer="K")]

    def test_khong_lay_gia_loai_kia(self):
        self.assertEqual(PH.price_history("V-2045", "Nozzle", "2.0/4.5 [Original]", self.rows)["buy"]["buy_vnd"], 900)
        self.assertIsNone(PH.price_history("V-2045", "Nozzle", "2.0/4.5", self.rows)["buy"])      # chưa ghi nhãn: không tự lấy
        self.assertEqual([r["id"] for r in PH.reference_candidates("V-2045", "Nozzle", "2.0/4.5 [Original]", self.rows)], [2])

    def test_dong_po_chua_co_nhan_thay_ca_hai_gia(self):
        hits = PH.history("V-2045", "Nozzle", "2.0/4.5", self.rows, PH.row_tokens(self.rows), loose=True)
        self.assertEqual([PH.source_label(r) for r in hits], ["PO NCC A1 01/12/2026 [Copy]", "PO NCC A2 01/11/2026 [Original]"])
        self.assertEqual([r["id"] for r in PH.history("V-2045", "Nozzle", "2.0/4.5 [Copy]", self.rows, loose=True)], [1])


class App(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = load("price_history_index", "find_old_price", "quote_item_key", "quote_item_fields", "po_stock_match", "quote_same_stock_rows")

    def test_gia_da_bao_theo_nhan(self):
        g = self.g
        logs = [{"customer": "K", "item_code": "V-2045", "item_name": "Nozzle", "specs": "DN20 [Copy]", "unit_price": 100, "quote_no": "Q1", "date": "2026-12-01"},
                {"customer": "K", "item_code": "V-2045", "item_name": "Nozzle", "specs": "DN20 [Original]", "unit_price": 900, "quote_no": "Q0", "date": "2026-11-01"}]
        idx = g["price_history_index"](logs, "K")
        old = lambda s: [h["price"] for h in g["find_old_price"](idx, {"Item code": "V-2045", "Item name": "Nozzle", "Specs": s})[1]]
        self.assertEqual((old("DN20 [Copy]"), old("DN20 [Original]"), old("DN20")), ([100], [900], []))
        self.assertNotEqual(g["quote_item_key"]("V-2045", "", "DN20 [Copy]"), g["quote_item_key"]("V-2045", "", "DN20 [Original]"))

    def test_khong_in_nhan_cho_khach(self):
        self.assertEqual(self.g["quote_item_fields"]("Nozzle", "V-2045", "DN20 [Copy]"), ("Nozzle", "V-2045", "DN20"))

    def test_remark_tu_dien(self):
        row = lambda rid, specs, remark="": {"__row_id": rid, "Item name": "Nozzle", "Specs": specs, "Remark": remark}
        rows = [row("a", "DN20 [Copy]"), row("b", "DN20 [Original]", "Giao gấp"), row("c", "DN20"), row("d", "DN20 [Copy]", float("nan"))]
        self.assertEqual(ORG.fill_remarks(rows, None)[0], {})                       # mở báo giá cũ: không đổi gì
        fill, seen = ORG.fill_remarks(rows, None, True)                             # vừa bật nút
        self.assertEqual(fill, {0: "Copy", 3: "Copy"})
        rows[0]["Remark"] = ""; rows[3]["Remark"] = "Copy"
        self.assertEqual(ORG.fill_remarks(rows, seen)[0], {})                       # cố ý xoá trống thì để trống
        rows[2]["Specs"], rows[3]["Specs"] = "DN20 [Original]", "DN20 [Original]"   # chọn nhãn sau: điền, và đổi theo nhãn
        rows.append(row("e", "DN25 [Copy]"))
        fill, seen = ORG.fill_remarks(rows, seen)
        self.assertEqual(fill, {2: "Original", 3: "Original", 4: "Copy"})
        rows[3].update(Specs="DN20", Remark="Original")
        self.assertEqual(ORG.fill_remarks(rows, seen)[0].get(3), "")                # bỏ nhãn: bỏ chữ tự điền

    def test_kho_khac_loai(self):
        m = self.g["po_stock_match"]
        row = lambda s, i: {"id": i, "item_code": "V-2045", "item_name": "Nozzle", "specs": s, "po_date": f"2026-12-0{i}"}
        both = [row("DN20 [Copy]", 1), row("DN20 [Original]", 2)]
        self.assertEqual(m(both, "V-2045", "Nozzle", "DN20 [Copy]")["id"], 1)
        self.assertIsNone(m(both, "V-2045", "Nozzle", "DN20"))
        self.assertIsNone(m(both[:1], "V-2045", "Nozzle", "DN20 [Original]"))
        self.assertIsNone(m([row("DN20", 1)], "V-2045", "Nozzle", "DN20 [Original]"))
        self.assertEqual(m([row("DN20", 1)], "V-2045", "Nozzle", "DN20")["id"], 1)


if __name__ == "__main__": unittest.main()
