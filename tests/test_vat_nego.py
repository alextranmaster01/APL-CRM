"""17/11 anh Alex: Báo giá – khu ③ VAT & Nego (nút gạt, mặc định tắt). Bật Nego: cột Nego price sau Unit price, thành tiền/lãi theo Nego,
lưu Unit price = giá thực (PO dùng như cũ), mở lại trả về; bật VAT: file xuất có dòng VAT x% + TOTAL (INCL. VAT)."""
import ast, io, re, unittest, pandas as pd, numpy as np
from openpyxl import Workbook, load_workbook
SRC = "\n".join(_p.read_text(encoding="utf-8") for _p in [__import__("pathlib").Path(".") / "streamlit_app.py", *sorted((__import__("pathlib").Path(".")).glob("streamlit_tab_*.py"))])
g = {"pd": pd, "np": np, "re": re, "io": io, "load_workbook": load_workbook}
exec("import json, math, datetime\nfrom datetime import datetime, timedelta", g)
for n in ast.parse(SRC).body:     # nạp mọi hàm/hằng cấp cao chạy được độc lập (bỏ qua phần cần Streamlit/DB)
    if isinstance(n, (ast.FunctionDef, ast.Assign)):
        try: exec(compile(ast.Module([n], []), "x", "exec"), g)
        except Exception: pass
P = {"end": 0, "buy": 0, "tax": 0, "vat": 0, "pay": 0, "mgmt": 0, "trans": 0}

def row(unit, nego=0, qty=2, buy=50):
    return {"Item code": "A1", "Item name": "X", "Q'ty": qty, "Buying price(VND)": buy, "AP price(VND)": 80, "Unit price(VND)": unit, "Nego price(VND)": nego}

class T(unittest.TestCase):
    def test_nego_tat_nhu_cu(self):
        r = g["quote_calculate"](pd.DataFrame([row(100, 90)]), P).iloc[0]
        self.assertEqual(r["Total price(VND)"], 200); self.assertEqual(r["Profit(VND)"], 60)
    def test_nego_bat_thanh_tien_lai_theo_nego(self):
        r = g["quote_calculate"](pd.DataFrame([row(100, 90), row(100, 0)]), dict(P, nego=True))
        self.assertEqual(r["Total price(VND)"].tolist(), [180, 200])   # dòng trống Nego = theo Unit price
        self.assertEqual(r["Profit(VND)"].tolist(), [60, 60]); self.assertEqual(r["GAP"].tolist(), [20, 40])   # GAP/lãi theo giá sau Nego
    def test_cong_thuc_nego(self):
        q = row(100); q["__formulas"] = {"Nego price(VND)": "=UNIT*0.95"}
        r = g["quote_calculate"](pd.DataFrame([q]), dict(P, nego=True)).iloc[0]
        self.assertEqual(r["Nego price(VND)"], 95); self.assertEqual(r["Total price(VND)"], 190)
    def test_luu_va_mo_lai(self):
        saved = g["quote_nego_save"]([row(100, 90), row(100, 0)], {"nego": True})
        self.assertEqual([s["Unit price(VND)"] for s in saved], [90, 100])   # PO/Lịch sử dùng giá thực
        self.assertEqual(saved[0]["List price(VND)"], 100)
        back = g["quote_nego_load"](pd.DataFrame(saved))
        self.assertEqual(back["Unit price(VND)"].tolist(), [100, 100]); self.assertEqual(back["Nego price(VND)"].tolist()[0], 90)
        self.assertNotIn("List price(VND)", back.columns)
        off = g["quote_nego_save"]([row(100, 90)], {"nego": False})
        self.assertEqual(off[0]["Unit price(VND)"], 100); self.assertNotIn("Nego price(VND)", off[0])
    def test_sua_gia_o_ban_xem_truoc(self):
        saved = g["quote_nego_save"]([row(100, 90)], {"nego": True}); saved[0]["Unit price(VND)"] = 85
        back = g["quote_nego_load"](pd.DataFrame(saved)); self.assertEqual((back.at[0, "Unit price(VND)"], back.at[0, "Nego price(VND)"]), (100, 85))

    def _form(self, vat_row=False):
        wb = Workbook(); ws = wb.active
        ws.append(["No", "Item name", "Q'ty", "Unit price", "Amount", "Note"]); ws.merge_cells("A1:A1")
        ws.append([1, "S", 1, 1, "=C2*D2"]); ws.append([None, "TOTAL", None, None, "=SUM(E2:E2)"])
        if vat_row: ws.append([None, "VAT 10%", None, None, 0]); ws.append([None, "GRAND TOTAL", None, None, 0])
        ws.append([]); ws.merge_cells("A6:F6"); ws["A6"] = "Điều khoản"
        b = io.BytesIO(); wb.save(b); return b.getvalue()
    def _fill(self, data, info):
        lines = [{"name": "A", "qty": 2, "price": 100, "nego": 90}, {"name": "B", "qty": 1, "price": 50, "nego": 0}]
        return load_workbook(io.BytesIO(g["fill_entity_quote"](data, "APL", dict({"quote_no": "T"}, **info), lines))).active
    def test_file_tat_ca_hai_nhu_cu(self):
        ws = self._fill(self._form(), {})
        hdr = [c.value for c in ws[1]]; self.assertNotIn("Nego price", hdr)
        self.assertFalse(any("VAT" in str(c.value or "") for r in ws.iter_rows() for c in r))
    def test_file_nego_va_vat(self):
        ws = self._fill(self._form(), {"nego": True, "vat_out": 8})
        hdr = [c.value for c in ws[1]]
        self.assertEqual(hdr[3:6], ["Unit price", "Nego price", "Amount"])
        self.assertEqual([ws.cell(r, 5).value for r in (2, 3)], [90, 50])     # dòng không giảm: Nego = Unit
        self.assertEqual(ws["F2"].value, "=C2*E2")
        labels = [ws.cell(r, 2).value for r in range(4, 7)]
        self.assertEqual(labels, ["TOTAL", "VAT 8%", "TOTAL (INCL. VAT)"])
        self.assertEqual(ws["F5"].value, "=F4*0.08"); self.assertEqual(ws["F6"].value, "=F4+F5")
        self.assertIn("A9:G9", [str(m) for m in ws.merged_cells.ranges])     # ô gộp điều khoản dời xuống + nới theo cột mới
    def test_form_co_san_dong_vat(self):
        ws = self._fill(self._form(vat_row=True), {"vat_out": 8})
        vals = {ws.cell(r, 2).value: ws.cell(r, 5).value for r in range(4, 7)}
        self.assertEqual(vals["VAT 8%"], "=E4*0.08"); self.assertEqual(vals["GRAND TOTAL"], "=E4+E5")
    def test_tat_nego_an_cot_trong_bang(self):
        # 17/11 lỗi: lọc cột Nego TRƯỚC khi xếp 'hand' -> cột bị thêm lại. Lọc phải nằm SAU dòng xếp thứ tự.
        i_order = SRC.index("visible = quote_first + hand + [c for c in visible")
        i_hide = SRC.index('visible = [c for c in visible if c not in _off]')
        self.assertGreater(i_hide, i_order)
    def test_file_remark(self):
        lines = [{"name": "A", "qty": 1, "price": 100, "note": "Hàng có sẵn"}]
        fill = lambda data, info, ln: load_workbook(io.BytesIO(g["fill_entity_quote"](data, "APL", dict({"quote_no": "T"}, **info), ln))).active
        ws = fill(self._form(), {"remark": True}, lines); hdr = [c.value for c in ws[1]]
        self.assertEqual(ws.cell(2, hdr.index("Note") + 1).value, "Hàng có sẵn")   # form có sẵn cột Note/Remark -> ghi vào đó
        wb = Workbook(); w = wb.active; w.append(["No", "Item name", "Q'ty", "Unit price", "Amount"]); w.append([1, "S", 1, 1, "=C2*D2"]); w.append([None, "TOTAL", None, None, "=SUM(E2:E2)"])
        b = io.BytesIO(); wb.save(b)
        ws = fill(b.getvalue(), {"remark": True}, lines); hdr = [c.value for c in ws[1]]
        self.assertEqual(hdr[-1], "Remark"); self.assertEqual(ws.cell(2, len(hdr)).value, "Hàng có sẵn")   # không có -> thêm cột Remark cuối
        ws = fill(b.getvalue(), {}, [dict(lines[0], note="")]); self.assertNotIn("Remark", [c.value for c in ws[1]])   # tắt: không thêm
    def test_ui_chi_phi_va_cac_tuy_chon_mac_dinh_tat(self):
        self.assertIn('st.expander(f"⚙️ Cấu hình chi phí & Công thức giá · {_cost_summary}", expanded=False)', SRC)
        for label, key in (("VAT", "q_vat_on"), ("Nego", "q_nego_on"), ("Remark", "q_remark_on")):
            toggles = [node for node in ast.walk(ast.parse(SRC)) if isinstance(node, ast.Call)
                       and isinstance(node.func, ast.Attribute) and node.func.attr == "toggle"
                       and any(kw.arg == "key" and isinstance(kw.value, ast.Constant) and kw.value.value == key
                               for kw in node.keywords)]
            self.assertEqual(len(toggles), 1)
            self.assertEqual(toggles[0].args[0].value, label)
            value = toggles[0].args[1] if len(toggles[0].args) > 1 else next(
                (kw.value for kw in toggles[0].keywords if kw.arg == "value"), None)
            if value is not None:
                self.assertIsInstance(value, ast.Constant)
                self.assertIs(value.value, False)
    def test_luu_lon_full_data_1_dong(self):
        """17/11: >200 item timeout – full_data chỉ ghi dòng đầu; chữ ký bản cũ (mọi dòng có full_data) = bản mới."""
        import json
        fd = [{"Item code": f"A{i}", "__formulas": {"Unit price(VND)": "=AP*1.1"} if i == 0 else {}} for i in range(3)]
        full, light = json.dumps({"params": {"end": 1}, "full_data": fd}), json.dumps({"params": {"end": 1}})
        base = [{"history_id": "H", "item_code": f"A{i}", "qty": 1, "unit_price": 10 + i} for i in range(3)]
        new = [dict(r, config_data=full if i == 0 else light) for i, r in enumerate(base)]
        old = [dict(r, history_id="OLD", config_data=full) for r in base]
        self.assertEqual(g["quote_content_sig"](new), g["quote_content_sig"](old))
        self.assertIn('config_light if recs else config_json', SRC)
        self.assertIn('_fresh = quote_log_rows(quote_no, exact=True)', SRC)
        self.assertNotIn('_fresh = _read_table("crm_quotations_log")', SRC)

if __name__ == "__main__": unittest.main()
