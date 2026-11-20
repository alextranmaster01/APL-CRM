"""17/11 anh Alex: cột chọn (NCC, Loại hàng, ĐVT, Logo, Khai báo…) DÁN ĐƯỢC cả cột từ Excel – tự khớp tên, báo 1 lần cho cả lô."""
import ast, re, unicodedata, unittest, pandas as pd
SRC = "\n".join(_p.read_text(encoding="utf-8") for _p in [__import__("pathlib").Path(".") / "streamlit_app.py", *sorted((__import__("pathlib").Path(".")).glob("streamlit_tab_*.py"))])
g = {"pd": pd}
g["safe_str"] = lambda v: "" if v is None or (isinstance(v, float) and v != v) else str(v)
def nk(v):
    s = g["safe_str"](v).lower().replace("đ", "d")
    s = "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s)
g["norm_key"] = nk
warns = []; g["st"] = type("ST", (), {"warning": lambda self, m, icon=None: warns.append(m)})()
for n in ast.parse(SRC).body:
    if isinstance(n, ast.FunctionDef) and n.name in ("pick_index", "pick_match", "paste_pick", "paste_pick_note"):
        exec(compile(ast.Module([n], []), "x", "exec"), g)
SUP = ["HUAWEI TECH", "SHENZHEN ABC", "OMRON VN", "01 AP TC SOURCE"]

class T(unittest.TestCase):
    def test_100_dong_dan_tu_excel(self):
        raw = (["huawei tech", "  Shenzhen  ABC ", "OMRON-VN", "hua", "01 ap tc source", "NCC MOI", "", None, "ncc moi"] * 12)[:100]
        df = pd.DataFrame({"No": list(range(1, 101)), "Supplier": raw, "ĐVT": ["pcs", "Set", "cái", "ea"] * 25})
        out, unk = g["paste_pick"](df, {"Supplier": SUP, "ĐVT": ["EA", "PCS", "SET"]})
        self.assertEqual(out["Supplier"].tolist()[:9], ["HUAWEI TECH", "SHENZHEN ABC", "OMRON VN", "HUAWEI TECH", "01 AP TC SOURCE", "NCC MOI", "", "", "ncc moi"])
        self.assertEqual(unk["Supplier"], ["NCC MOI", "ncc moi"])           # NCC mới giữ nguyên chữ đã dán, báo 1 lần cho cả lô
        self.assertEqual(out["ĐVT"].tolist()[:4], ["PCS", "SET", "cái", "EA"]); self.assertEqual(unk["ĐVT"], ["cái"])
        self.assertEqual(len(out), 100)
    def test_khong_doan_bua(self):
        self.assertEqual(g["pick_match"]("s", SUP), ("s", False))         # 1 chữ cái → không tự chọn (tránh đoán bừa)
        self.assertEqual(g["pick_match"]("TECH", SUP), ("TECH", False))  # chỉ khớp chữ đầu, không khớp giữa tên
    def test_dong_total_giu_nguyen(self):
        out, _ = g["paste_pick"](pd.DataFrame({"Supplier": ["TOTAL", "hua"]}), {"Supplier": SUP})
        self.assertEqual(out["Supplier"].tolist(), ["TOTAL", "HUAWEI TECH"])
    def test_bao_1_dong(self):
        warns.clear(); g["paste_pick_note"]({"Supplier": ["A", "B"]}, {"Supplier": "NCC"}); self.assertEqual(len(warns), 1); self.assertIn("2 NCC mới", warns[0])
    def test_cot_chon_giu_o_chon_va_co_nut_dan_ca_cot(self):
        # 17/11 lần 2: anh Alex muốn GIỮ ô chọn danh sách (dán/kéo góc như Excel) + nút 📋 Dán cả cột cho tên lệch hoa thường / NCC mới
        self.assertIn("return st.column_config.SelectboxColumn(label", SRC)
        for c in ('col_cfg["Supplier"] = pick_col(', "col_cfg[CAT_COL] = pick_col(", "col_cfg[UNIT_COL] = pick_col(", '"Supplier": pick_col(',
                  "LOGO_COL: pick_col(", "DECL_COL: pick_col(", '"q_paste"', '"po_paste"'):
            self.assertIn(c, SRC)
if __name__ == "__main__": unittest.main()
