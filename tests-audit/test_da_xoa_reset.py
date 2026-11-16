"""16/11: Đã xoá phải hiện cả bản chụp 'Reset tab PO' (scope po) kèm số PO/khách, và bản chụp Xoá PO có số PO (identity)."""
import ast, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R, R + "/tests-audit"]
import _ramdb as fake


def _load():
    src = open(R + "/streamlit_app.py", encoding="utf-8").read()
    mod = ast.parse(src); keep = [n for n in mod.body if isinstance(n, ast.FunctionDef) and n.name in ("_list_backups", "deleted_po_rows")]
    c = fake.create_client(); c.db["crm_data_backups"] = [
        {"id": "r1", "created_at": "2026-11-10T07:42", "actor": "alex", "scope": "po", "restored_at": None,
         "plan": {"identity": {}, "deletes": {"db_customer_orders": [{"customer": "CHEMTRO", "po_number": "CHEM-1"}, {"customer": "HAENGSUNG", "po_number": "20261030"}]}}},
        {"id": "d1", "created_at": "2026-11-12T01:00", "actor": "alex", "scope": "customer_po", "restored_at": None,
         "plan": {"identity": {"customer": "AJAX", "po_number": "VTN-9"}, "deletes": {}}},
        {"id": "q1", "created_at": "2026-11-12T02:00", "actor": "alex", "scope": "quotes", "restored_at": None, "plan": {"identity": {}}},
        {"id": "r0", "created_at": "2026-11-01T00:00", "actor": "alex", "scope": "po", "restored_at": "2026-11-16", "plan": {"deletes": {"db_customer_orders": [{"customer": "X", "po_number": "OLD"}]}}}]
    g = {"_raw_supabase": c, "cached_query": lambda k, t, fn: fn(), "fetch_all_rows": lambda t: [],
         "safe_str": lambda v: "" if v is None else str(v).strip()}
    exec(compile(ast.Module(body=keep, type_ignores=[]), "x", "exec"), g)
    return g["deleted_po_rows"]()


def test_reset_va_xoa_deu_hien():
    rows = _load(); by = {r["_id"][1]: r for r in rows}
    assert set(by) == {"r1", "d1"}                      # bỏ báo giá + bản đã khôi phục
    assert by["r1"]["Loại"] == "Reset tab PO" and by["r1"]["Số PO"] == "CHEM-1, 20261030" and "CHEMTRO" in by["r1"]["Khách hàng"]
    assert by["d1"]["Số PO"] == "VTN-9" and by["d1"]["Khách hàng"] == "AJAX" and by["d1"]["Loại"] == "PO khách"
