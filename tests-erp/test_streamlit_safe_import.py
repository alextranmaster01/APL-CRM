"""ERP-V2 staging regression guard for the Streamlit warehouse import route.

No DB writes. SQL transaction correctness is verified separately on staging.
"""
from pathlib import Path
import ast
import unittest

SOURCE = "\n".join(_p.read_text(encoding="utf-8") for _p in [Path(__file__).resolve().parents[1] / "streamlit_app.py", *sorted((Path(__file__).resolve().parents[1]).glob("streamlit_tab_*.py"))])


class StreamlitSafeImportTests(unittest.TestCase):
    def test_streamlit_source_compiles(self):
        ast.parse(SOURCE)

    def test_import_does_not_delete_stock_before_insert(self):
        body = SOURCE.split('elif step == "executing":', 1)[1].split(
            '# --- BẢNG KHO (rộng hết màn hình) ---', 1)[0]
        self.assertNotIn('supabase.table("crm_purchases").delete()', body)
        self.assertNotIn('db_insert_each("crm_purchases", final_list)', body)
        self.assertIn('"crm_import_kho_safe"', body)

    def test_import_is_restricted_to_staging_database(self):
        body = SOURCE.split('elif step == "executing":', 1)[1].split(
            '# --- BẢNG KHO (rộng hết màn hình) ---', 1)[0]
        self.assertIn('urlparse(SUPABASE_URL).hostname != "qxmmqwrnbfibhvdimusl.supabase.co"', body)

    def test_import_preserves_existing_rows_on_duplicate(self):
        body = SOURCE.split('elif step == "executing":', 1)[1].split(
            '# --- BẢNG KHO (rộng hết màn hình) ---', 1)[0]
        self.assertIn('"expected"', body)
        # 06/11: 'Chỉ import dòng mới' -> RPC chỉ điền ô trống; 'GHI ĐÈ' (mật khẩu) -> kho_overwrite_rows (nhật ký trước/sau, lỗi thì trả lại)
        self.assertIn('"p_existing": rpc_existing', body)
        self.assertIn('n_over = kho_overwrite_rows(pairs)', body)
        self.assertIn('planned_dup_ids', body)
        self.assertNotIn('.delete()', body)   # không bao giờ xóa dòng kho khi import

if __name__ == "__main__":
    unittest.main()
