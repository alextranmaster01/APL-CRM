"""24/12: Kho hàng › Hồ sơ PO lỗi TypeError vì def po_dossier(g, key) ghi đè alias erp_po_hub.dossier."""
import ast, pathlib

SRC = ast.parse(pathlib.Path(__file__).resolve().parents[1].joinpath("streamlit_app.py").read_text(encoding="utf-8"))


def test_module_alias_not_shadowed_by_def():
    aliases = {t.id for n in SRC.body if isinstance(n, ast.Assign) for t in n.targets
               if isinstance(t, ast.Name) and isinstance(n.value, ast.Attribute)
               and getattr(n.value.value, "id", "") == "_po_hub_module"}
    defs = {n.name for n in SRC.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "po_hub_dossier" in aliases
    assert not aliases & defs, aliases & defs


def test_hub_calls_module_dossier():
    calls = [n for n in ast.walk(SRC) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "po_dossier" and len(n.args) == 3]
    assert not calls
