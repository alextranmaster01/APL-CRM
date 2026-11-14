"""15/11: deploy mới -> module phụ đổi file phải được bỏ khỏi sys.modules để nạp bản mới (không cần Reboot app)."""
import ast, importlib, os, sys, pathlib

SRC = pathlib.Path(__file__).resolve().parents[1].joinpath("streamlit_app.py").read_text(encoding="utf-8")
fn = next(n for n in ast.parse(SRC).body if isinstance(n, ast.FunctionDef) and n.name == "reload_changed_modules")
ns = {"_module_stamps": dict}; exec(compile(ast.Module([fn], []), "x", "exec"), ns)
reload_changed_modules = ns["reload_changed_modules"]


def test_changed_file_drops_all_local_modules(tmp_path):
    (tmp_path / "mod_a_tmp.py").write_text("X = 1\n"); (tmp_path / "mod_b_tmp.py").write_text("Y = 1\n")
    sys.path.insert(0, str(tmp_path))
    try:
        import mod_a_tmp, mod_b_tmp  # noqa: F401
        stamps = {}
        assert reload_changed_modules(str(tmp_path), stamps) is False          # lần đầu: chỉ ghi mốc
        assert reload_changed_modules(str(tmp_path), stamps) is False          # không đổi: không đụng gì
        assert "mod_a_tmp" in sys.modules
        (tmp_path / "mod_a_tmp.py").write_text("X = 2\n")
        st = os.stat(tmp_path / "mod_a_tmp.py"); os.utime(tmp_path / "mod_a_tmp.py", ns=(st.st_atime_ns, st.st_mtime_ns + 10**9))
        assert reload_changed_modules(str(tmp_path), stamps) is True
        assert "mod_a_tmp" not in sys.modules and "mod_b_tmp" not in sys.modules   # bỏ hết -> nạp lại đồng bộ
        importlib.invalidate_caches()
        assert importlib.import_module("mod_a_tmp").X == 2
        assert reload_changed_modules(str(tmp_path), stamps) is False
    finally:
        sys.path.remove(str(tmp_path)); sys.modules.pop("mod_a_tmp", None); sys.modules.pop("mod_b_tmp", None)


def test_runs_before_local_imports():
    assert SRC.index("reload_changed_modules()\n") < SRC.index('import_module("erp_po_hub")') < SRC.index("import erp_period_lock")
