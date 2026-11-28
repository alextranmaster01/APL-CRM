"""28/11 anh Alex: đổi thứ tự item (vd No 6 lên 2) ở Báo giá + PO – 1 hàm chung move_rows, nút ↕ Kéo thả (crm_sortable) + ↕ Vị trí khi tick dòng."""
import ast, pathlib, unittest
import pandas as pd
APP = pathlib.Path("streamlit_app.py").read_text(encoding="utf-8")
_fn = next(n for n in ast.parse(APP).body if isinstance(n, ast.FunctionDef) and n.name == "move_rows")
ns = {"pd": pd, "is_true": lambda v: v is True or str(v).lower() in ("true", "1")}
exec(compile(ast.Module([_fn], []), "move_rows", "exec"), ns)
move_rows = ns["move_rows"]

def df(n=8): return pd.DataFrame({"No": range(1, n + 1), "Item": [f"I{i}" for i in range(1, n + 1)], "Select": False})

class T(unittest.TestCase):
    def test_6_len_2(self):
        d = df(); m = d["Item"].eq("I6")
        out = move_rows(d, m, to=2)
        self.assertEqual(list(out["Item"]), ["I1", "I6", "I2", "I3", "I4", "I5", "I7", "I8"])
        self.assertEqual(list(out["No"]), list(range(1, 9)))
    def test_len_xuong_1_bac_va_bien(self):
        d = df(4)
        self.assertEqual(list(move_rows(d, d["Item"].eq("I3"), step=-1)["Item"]), ["I1", "I3", "I2", "I4"])
        self.assertEqual(list(move_rows(d, d["Item"].eq("I3"), step=1)["Item"]), ["I1", "I2", "I4", "I3"])
        self.assertEqual(list(move_rows(d, d["Item"].eq("I1"), step=-1)["Item"]), ["I1", "I2", "I3", "I4"])
        self.assertEqual(list(move_rows(d, d["Item"].eq("I4"), to=99)["Item"]), ["I1", "I2", "I3", "I4"])
    def test_nhieu_dong_giu_thu_tu(self):
        d = df(6); m = d["Item"].isin(["I4", "I6"])
        self.assertEqual(list(move_rows(d, m.values, to=1)["Item"]), ["I4", "I6", "I1", "I2", "I3", "I5"])
    def test_noi_vao_bao_gia_va_po(self):
        q = pathlib.Path("streamlit_tab_quote.py").read_text(encoding="utf-8")
        p = pathlib.Path("streamlit_tab_po.py").read_text(encoding="utf-8")
        self.assertIn("on_move=_q_move", q); self.assertIn("move_rows(st.session_state.quote_df", q)
        self.assertIn("on_move=_po_move", p); self.assertIn("move_rows(_po", p)
        self.assertIn("move_tools(key", APP)
        self.assertIn('drag_sort_box(lambda: st.session_state.quote_df', q); self.assertIn('drag_sort_box(lambda: st.session_state.po_main_df', p)
    def test_component_keo_tha(self):
        js = pathlib.Path("crm_sortable/index.html").read_text(encoding="utf-8")
        self.assertIn("pointerdown", js); self.assertIn("touch-action:none", js)   # chuột + điện thoại
        self.assertIn("setComponentValue", js)
    def test_khung_vua_du_rong(self):   # 28/11 anh Alex: rộng đủ đọc, không quá rộng; điện thoại gộp 1 ô
        self.assertIn('st-key-crmdrag_"]) { width: min(960px, 96vw)', APP)
        js = pathlib.Path("crm_sortable/index.html").read_text(encoding="utf-8")
        self.assertIn("overflow-wrap:anywhere", js); self.assertIn("narrow()", js)

if __name__ == "__main__": unittest.main()
