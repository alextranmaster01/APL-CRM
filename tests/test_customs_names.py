"""16/11 English name for customs: 1 bảng gốc theo mã hàng – tự điền, chỉ ghi dòng đổi, bảng chưa tạo không chặn lưu."""
import ast, re, time, unittest, pandas as pd
SRC = open("streamlit_app.py", encoding="utf-8").read()
NAMES = ("customs_key", "customs_names", "customs_name_of", "vat_name_of", "customs_fill", "customs_save")

def load(rows, fail=False):
    tree = ast.parse(SRC); g = {"pd": pd, "time": time, "CUSTOMS_EN_COL": "English name for customs", "VAT_NAME_COL": "Tên VAT", "CUSTOMS_TABLE": "crm_customs_names", "CACHE_TTL": 0,
                               "ITEM_NAME_FIELDS": {"English name for customs": "customs_name", "Tên VAT": "vat_name"}, "_missing_column": lambda e: None}
    g["safe_str"] = lambda v: "" if v is None else str(v).strip()
    g["norm_key"] = lambda v: re.sub(r"[^a-z0-9]", "", g["safe_str"](v).lower())
    memo = {}; g["_app_memo"] = lambda n: memo.setdefault(n, {})
    ver = {"crm_customs_names": 0}; g["_shared"] = lambda: {"ver": ver}
    def bump(t): ver[t] += 1
    g["_bump"] = bump
    def read(t):
        if fail: raise Exception("PGRST205 table not found")
        return [dict(r) for r in rows]
    g["_read_table"] = read; g["CURRENT_USER"] = {"username": "alex"}
    from datetime import datetime; g["datetime"] = datetime
    writes = []
    class Q:
        def upsert(self, recs, on_conflict=None):
            if fail: raise Exception("PGRST205")
            writes.extend(recs); [rows.append(r) for r in recs]; return self
        def execute(self): return self
    g["supabase"] = type("S", (), {"table": lambda self, t: Q()})()
    warns = []; g["st"] = type("ST", (), {"warning": lambda self, m: warns.append(m)})()
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and n.name in NAMES: exec(compile(ast.Module([n], []), "x", "exec"), g)
    return g, writes, warns

class T(unittest.TestCase):
    def test_fill_and_save_only_changed(self):
        g, w, _ = load([{"item_key": "c:abc1", "customs_name": "Proximity sensor"}])
        df = g["customs_fill"](pd.DataFrame([{"Item code": "ABC-1", "Item name": "x"}, {"Item code": "XYZ", "Item name": "y"}]))
        self.assertEqual(df["English name for customs"].tolist(), ["Proximity sensor", ""])
        df.loc[1, "English name for customs"] = "Rubber belt"
        self.assertEqual(g["customs_save"](df.to_dict("records")), 1)          # chỉ dòng mới/đổi
        self.assertEqual(w[0]["item_key"], "c:xyz"); self.assertEqual(g["customs_name_of"]("xyz"), "Rubber belt")   # đọc lại ngay sau ghi

    def test_vat_name_kept_when_only_english_typed(self):
        g, w, _ = load([{"item_key": "c:abc1", "customs_name": "Sensor", "vat_name": "Cảm biến tiệm cận"}])
        df = g["customs_fill"](pd.DataFrame([{"Item code": "ABC-1", "Item name": "x"}]))
        self.assertEqual(df["Tên VAT"].tolist(), ["Cảm biến tiệm cận"])
        self.assertEqual(g["customs_save"]([{"Item code": "ABC-1", "English name for customs": "Proximity sensor"}]), 1)
        self.assertEqual(w[0]["vat_name"], "Cảm biến tiệm cận")                  # gõ English không xoá Tên VAT đã có
        self.assertEqual(g["vat_name_of"]("abc-1"), "Cảm biến tiệm cận")

    def test_missing_table_does_not_block(self):
        g, w, warns = load([], fail=True)
        self.assertEqual(g["customs_name_of"]("ABC-1"), "")
        self.assertEqual(g["customs_save"]([{"Item code": "A", "English name for customs": "Belt"}]), 0); self.assertTrue(warns)

if __name__ == "__main__": unittest.main()
