"""17/11 hotfix: reload_changed_modules bỏ module khỏi sys.modules trong lúc phiên khác đang import -> KeyError (app sập sau deploy)."""
import ast, importlib, os, sys, tempfile, threading, time
from pathlib import Path


def _rcm():
    src = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "reload_changed_modules")
    ns = {}; exec(compile(ast.Module(body=[fn], type_ignores=[]), "streamlit_app.py", "exec"), ns)
    return ns["reload_changed_modules"]


def test_reload_never_breaks_concurrent_import():
    rcm = _rcm()
    with tempfile.TemporaryDirectory() as d:
        Path(d, "apl_slowmod_race.py").write_text("import time\ntime.sleep(0.02)\nX = 1\n")
        sys.path.insert(0, d)
        errs, stop = [], []
        def imp():
            while not stop:
                try: importlib.import_module("apl_slowmod_race")
                except KeyError as e: errs.append(e)
        ts = [threading.Thread(target=imp) for _ in range(3)]
        try:
            for t in ts: t.start()
            for _ in range(150):
                rcm(root=os.path.abspath(d), stamps={"apl_slowmod_race": -1}); time.sleep(0.001)
        finally:
            stop.append(1)
            for t in ts: t.join()
            sys.path.remove(d); sys.modules.pop("apl_slowmod_race", None)
        assert errs == []
