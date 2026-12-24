"""Nạp NGUYÊN VĂN các hàm nghiệp vụ từ mã Streamlit gốc (E:\\LOCAL SERVER\\frontend) – CHỈ ĐỌC, không sửa file gốc.

Cách làm: đọc mã nguồn streamlit_app.py / streamlit_tab_*.py bằng AST, lấy đúng đoạn mã (văn bản gốc) của hàm cần dùng
cùng mọi hàm / hằng số / import mà nó phụ thuộc (dò bằng symtable), rồi exec đoạn mã gốc đó trong một namespace riêng.
Không chạy giao diện Streamlit, không viết lại công thức – chạy đúng câu lệnh Python gốc.

Hàm lồng trong _render() của tab (ví dụ recalculate_po_logic_final của Tab Quản lý PO) cũng lấy nguyên văn
(bỏ thụt lề) và chạy với cùng globals như app gốc (tab gốc chạy bằng FunctionType(_render.__code__, app_globals)).
"""
from __future__ import annotations

import ast
import builtins
import os
import symtable
import sys
import textwrap
import threading
from pathlib import Path

FRONTEND = Path(os.environ.get("APL_FRONTEND_DIR", Path(__file__).resolve().parent.parent / "frontend"))
APP_FILE = FRONTEND / "streamlit_app.py"
BUILTINS = set(dir(builtins))

# Một khoá chung: hàm gốc dùng biến toàn cục (namespace chung như app Streamlit) -> chạy tuần tự cho an toàn.
LOCK = threading.RLock()


def _defined_names(node):
    """Tên mà 1 câu lệnh cấp module định nghĩa."""
    out = set()
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        out.add(node.name)
    elif isinstance(node, (ast.Import, ast.ImportFrom)):
        for a in node.names:
            if a.name == "*": continue
            out.add((a.asname or a.name).split(".")[0])
    elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        def names(t):   # chỉ tên bị GÁN (a, (a, b), *a) – không tính tên nằm trong x[...] / x.attr (vd _qd[UNIT_COL] = …)
            if isinstance(t, ast.Name): out.add(t.id)
            elif isinstance(t, (ast.Tuple, ast.List)):
                for e in t.elts: names(e)
            elif isinstance(t, ast.Starred): names(t.value)
        for t in targets: names(t)
    elif isinstance(node, (ast.If, ast.Try, ast.With)):
        for n in ast.walk(node):
            if n is node: continue
            if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign)):
                out |= _defined_names(n)
    return out


def _globals_used(src):
    """Tên toàn cục mà đoạn mã tham chiếu (dò bằng symtable của chính Python)."""
    out = set()
    def walk(t, top):
        for s in t.get_symbols():
            if top:
                if s.is_referenced(): out.add(s.get_name())
            elif s.is_global():
                out.add(s.get_name())
        for c in t.get_children(): walk(c, False)
    try:
        walk(symtable.symtable(src, "<legacy>", "exec"), True)
    except SyntaxError:
        pass
    # tên ở decorator / giá trị mặc định nằm ở bảng module -> đã tính ở top
    return out - BUILTINS


class _Source:
    def __init__(self, path: Path, body=None, dedent=False):
        self.path = path
        self.text = path.read_text(encoding="utf-8")
        self.lines = self.text.splitlines(keepends=True)
        tree = ast.parse(self.text, filename=str(path))
        self.body = body(tree) if body else tree.body
        self.dedent = dedent
        self.index: dict[str, list] = {}
        for stmt in self.body:
            for name in _defined_names(stmt):
                self.index.setdefault(name, []).append(stmt)

    def segment(self, stmt):
        start = min([stmt.lineno] + [d.lineno for d in getattr(stmt, "decorator_list", [])])
        src = "".join(self.lines[start - 1:stmt.end_lineno])
        return textwrap.dedent(src) if self.dedent else src


def _tab_safe(stmt):
    """Trong _render của tab chỉ lấy định nghĩa hàm / lambda / hằng số – KHÔNG chạy lệnh giao diện (st.*) hay đọc DB."""
    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)): return True
    if isinstance(stmt, ast.Assign):
        return isinstance(stmt.value, ast.Lambda) or not any(isinstance(n, ast.Call) for n in ast.walk(stmt.value))
    return False


def _render_body(tree):
    """Câu lệnh của _render: cấp đầu + câu lệnh nằm trong khối if/with/for/try (vd save_cost của tab PO nằm trong khối `with`).
    Không đi vào thân hàm (hàm lồng trong hàm vẫn đi cùng hàm cha)."""
    functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    r = functions.get("_render") or functions["render"]
    out = []
    def walk(stmts):
        for s in stmts:
            out.append(s)
            if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): continue
            for field in ("body", "orelse", "finalbody"):
                walk(getattr(s, field, None) or [])
            for h in getattr(s, "handlers", None) or []: walk(h.body)
    walk(r.body)
    return out


class LegacyNamespace:
    """Namespace chứa hàm gốc đã nạp. ns[name] -> đúng đối tượng hàm gốc."""

    def __init__(self):
        if str(FRONTEND) not in sys.path:
            sys.path.insert(0, str(FRONTEND))
        self.app = _Source(APP_FILE)
        self.tabs: dict[str, _Source] = {}
        self.tab_globals: dict[str, set] = {}
        self.ns = {"__name__": "apl_legacy_app", "__file__": str(APP_FILE), "__builtins__": builtins}
        self.loaded: set[int] = set()
        self.sources: dict[str, str] = {}   # tên hàm -> file gốc:dòng
        self.executed: list = []
        self.skipped: list = []

    # ----- app-level -----
    def _closure(self, src: _Source, names, seen=None):
        seen = seen if seen is not None else set()
        todo, picked = list(names), []
        while todo:
            n = todo.pop()
            for stmt in src.index.get(n, []):
                if id(stmt) in seen: continue
                seen.add(id(stmt)); picked.append(stmt)
                if isinstance(stmt, (ast.Import, ast.ImportFrom)): continue
                todo.extend(_globals_used(src.segment(stmt)))
        return picked

    def load_app(self, *names):
        with LOCK:
            stmts = self._closure(self.app, names, set(self.loaded))
            stmts.sort(key=lambda s: s.lineno)
            for s in stmts:
                self._exec(self.app, s, self.ns)
            missing = [n for n in names if n not in self.ns]
            if missing: raise NameError(f"Không tìm thấy trong {APP_FILE.name}: {missing}")
            return [self.ns[n] for n in names]

    def _exec(self, src, stmt, ns):
        if id(stmt) in self.loaded: return
        self.loaded.add(id(stmt))
        start = min([stmt.lineno] + [d.lineno for d in getattr(stmt, "decorator_list", [])])
        text = "\n" * (start - 1) + src.segment(stmt)          # giữ đúng số dòng gốc trong traceback
        try:
            exec(compile(text, str(src.path), "exec"), ns)
        except BaseException as e:   # câu lệnh giao diện / phiên đăng nhập cấp module (như bộ nạp kiểm toán tests-audit/_load.py)
            if isinstance(e, (KeyboardInterrupt, SystemExit)) and not type(e).__name__.startswith("Stop"): raise
            self.skipped.append((src.path.name, stmt.lineno, type(e).__name__, str(e)[:160]))
            return
        self.executed.append((src.path.name, stmt.lineno, type(stmt).__name__, sorted(_defined_names(stmt))))
        for n in _defined_names(stmt):
            self.sources.setdefault(n, f"{src.path.name}:{stmt.lineno}")

    # ----- tab nested (_render) -----
    def load_tab(self, tab_file: str, *names):
        with LOCK:
            if tab_file not in self.tabs:
                src = _Source(FRONTEND / tab_file, body=_render_body, dedent=True)
                self.tabs[tab_file] = src
                g = set()
                for s in src.body:
                    if isinstance(s, ast.Global): g |= set(s.names)
                self.tab_globals[tab_file] = g
            src = self.tabs[tab_file]
            # phụ thuộc: ưu tiên định nghĩa trong _render của tab, phần còn lại lấy từ app
            todo, picked, app_need, seen = list(names), [], set(), set()
            while todo:
                n = todo.pop()
                safe = [s for s in src.index.get(n, []) if _tab_safe(s)]
                if safe:
                    for stmt in safe:
                        if id(stmt) in seen: continue
                        seen.add(id(stmt)); picked.append(stmt)
                        todo.extend(_globals_used(src.segment(stmt)))
                else:   # tab chỉ gán tên này bằng lệnh giao diện (hoặc không có) -> lấy định nghĩa ở streamlit_app.py
                    app_need.add(n)
            app_need = {n for n in app_need if n in self.app.index}
            if app_need: self.load_app(*sorted(app_need))
            picked.sort(key=lambda s: s.lineno)
            for s in picked:
                self._exec(src, s, self.ns)
            return [self.ns[n] for n in names]

    def set_globals(self, **values):
        """Biến trạng thái mà hàm tab gốc đọc từ globals (tab gốc khai báo `global ...`)."""
        self.ns.update(values)


_NS: LegacyNamespace | None = None


def legacy() -> LegacyNamespace:
    global _NS
    with LOCK:
        if _NS is None: _NS = LegacyNamespace()
        return _NS
