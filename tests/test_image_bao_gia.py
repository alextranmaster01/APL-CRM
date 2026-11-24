"""18/11 anh Alex: Báo giá – cột Image (nút gạt). Upload tay lưu Drive + gắn vào Kho dòng chưa có ảnh; tải ảnh xuất file: link trùng tải 1 lần."""
import ast, io, re, unittest, pandas as pd, numpy as np
from PIL import Image
from openpyxl import Workbook
SRC = "\n".join(_p.read_text(encoding="utf-8") for _p in [__import__("pathlib").Path(".") / "streamlit_app.py", *sorted((__import__("pathlib").Path(".")).glob("streamlit_tab_*.py"))])
g = {"pd": pd, "np": np, "re": re, "io": io}
exec("import json, math, datetime\nfrom datetime import datetime, timedelta", g)
for n in ast.parse(SRC).body:
    if isinstance(n, (ast.FunctionDef, ast.Assign)):
        try: exec(compile(ast.Module([n], []), "x", "exec"), g)
        except Exception: pass
_b = io.BytesIO(); Image.new("RGB", (50, 40), (0, 90, 200)).save(_b, "PNG"); PNG = _b.getvalue()
KHO = [{"id": 1, "item_code": "A1", "item_name": "X", "specs": "", "image_path": ""},
       {"id": 2, "item_code": "A1", "item_name": "X", "specs": "", "image_path": "https://drive.google.com/thumbnail?id=OLDOLDOLDOLDOLDOLDOLD1&sz=w1000"},
       {"id": 3, "item_code": "B9", "item_name": "Y", "specs": "", "image_path": ""}]

class T(unittest.TestCase):
    def setUp(self):
        self.upd = []
        g["fetch_all_rows"] = lambda t: [dict(r) for r in KHO]
        g["db_update"] = lambda t, p, c, v: self.upd.append((v, p["image_path"]))
        g["upload_to_drive_simple"] = lambda f, d, name: ("https://drive.google.com/thumbnail?id=NEWNEWNEWNEWNEWNEWNEW1&sz=w1000", "NEWNEWNEWNEWNEWNEWNEW1")
    def test_upload_gan_kho_dong_chua_anh(self):
        link, n = g["quote_image_upload"](PNG, [{"Item code": "A1", "Item name": "X", "Specs": ""}])
        self.assertIn("NEWNEW", link); self.assertEqual(n, 1); self.assertEqual([u[0] for u in self.upd], [1])   # dòng 2 đã có ảnh: giữ, dòng 3 khác item
    def test_upload_ghi_de_khi_dong_y(self):
        link, n = g["quote_image_upload"](PNG, [{"Item code": "A1", "Item name": "X", "Specs": ""}], overwrite=True)
        self.assertEqual(n, 2); self.assertEqual(sorted(u[0] for u in self.upd), [1, 2])   # đồng ý ghi đè: cả dòng Kho đã có ảnh
    def test_hoi_ghi_de(self):
        for t in ('"✅ Ghi đè"', '"Không"', '"🖼 Thêm ảnh"', "overwrite=over"): self.assertIn(t, SRC)
    def test_lay_tu_kho(self):
        df, n = g["quote_fill_images"](pd.DataFrame([{"Item code": "A1", "Item name": "X", "Specs": ""}, {"Item code": "ZZ", "Item name": "Q", "Specs": ""}]))
        self.assertEqual(n, 1); self.assertIn("OLDOLD", df.loc[0, "Image"]); self.assertFalse(df.loc[1, "Image"])
    def test_link_trung_tai_1_lan(self):
        calls = []
        g["quote_image_fetch"] = lambda l, cache=None, drive=True: (calls.append(l), PNG)[1]
        L = "https://drive.google.com/thumbnail?id=SAMESAMESAMESAMESAME1&sz=w1000"
        out = g["quote_line_images"](pd.DataFrame([{"Image": L}, {"Image": L}, {"Image": ""}]))
        self.assertEqual(sorted(out), [0, 1]); self.assertEqual(len(calls), 1)
    def test_chen_anh_excel(self):
        ws = Workbook().active
        self.assertTrue(g["xl_put_image"](ws, 5, 3, PNG)); self.assertEqual(len(ws._images), 1); self.assertGreaterEqual(ws.row_dimensions[5].height, 64)
        self.assertFalse(g["xl_put_image"](ws, 6, 3, b"khong-phai-anh"))
    def test_nut_gat_image(self):
        for t in ('key="q_image_on"', '(IMAGE_COL, "image")', '"remark", "image",'): self.assertIn(t, SRC)
        self.assertNotIn('key="q_add_img"', SRC)

if __name__ == "__main__": unittest.main()
