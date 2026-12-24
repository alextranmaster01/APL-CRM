"""Chạy NGUYÊN VĂN một khối lệnh viết thẳng trong giao diện tab gốc (không phải hàm), không chép tay.

Cách làm: đọc đúng các dòng của khối trong file tab gốc, bỏ thụt lề, bọc thành 1 hàm có khai báo `global` đúng danh sách biến mà
`_render()` của tab gốc đã khai báo `global` (nên mọi phép gán trong khối ghi vào cùng globals như khi chạy trong Streamlit).
Lệnh giao diện (st.error / st.warning / st.toast / st.spinner / st.rerun) được thu lại thành thông báo.
Khối được tìm theo AST bằng một đoạn chữ nằm trong dòng điều kiện của nó -> code gốc đổi số dòng vẫn tìm đúng.
"""
import ast
import textwrap

from legacy_loader import FRONTEND, LOCK, legacy

_cache = {}


def _render(tree):
    return next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_render")


def tab_globals(tab_file):
    src = (FRONTEND / tab_file).read_text(encoding="utf-8")
    g = set()
    for n in _render(ast.parse(src)).body:
        if isinstance(n, ast.Global): g |= set(n.names)
    return g


def find_if_body(tab_file, marker):
    """(dòng đầu, dòng cuối) phần THÂN của câu lệnh `if` có điều kiện chứa `marker` trong _render của tab."""
    src = (FRONTEND / tab_file).read_text(encoding="utf-8")
    tree = ast.parse(src)
    for n in ast.walk(_render(tree)):
        if isinstance(n, ast.If) and marker in (ast.get_source_segment(src, n.test) or ""):
            return n.body[0].lineno, n.body[-1].end_lineno
    raise LookupError(f"Không thấy khối có '{marker}' trong {tab_file}")


def find_stmt_range(tab_file, first_marker, last_marker):
    """(dòng đầu, dòng cuối) dãy câu lệnh cấp _render từ câu chứa first_marker tới câu chứa last_marker (gồm cả 2)."""
    src = (FRONTEND / tab_file).read_text(encoding="utf-8")
    body = _render(ast.parse(src)).body
    seg = lambda n: ast.get_source_segment(src, n) or ""
    i = next(k for k, n in enumerate(body) if first_marker in seg(n))
    j = next(k for k, n in enumerate(body) if k >= i and last_marker in seg(n))
    return body[i].lineno, body[j].end_lineno


def compile_block(tab_file, start, end, name):
    """Bọc dòng [start, end] của tab thành hàm `name()` trong namespace gốc. Trả hàm."""
    key = (tab_file, start, end, name)
    ns = legacy().ns
    with LOCK:
        if key in _cache: return _cache[key]
        lines = (FRONTEND / tab_file).read_text(encoding="utf-8").splitlines(keepends=True)[start - 1:end]
        body = textwrap.dedent("".join(lines))
        g = sorted(tab_globals(tab_file))
        code = f"def {name}():\n" + (f"    global {', '.join(g)}\n" if g else "") + textwrap.indent(body, "    ")
        # nạp nguyên văn mọi hàm / hằng số gốc mà khối dùng tới (hàm lồng của tab trước, rồi streamlit_app.py)
        from legacy_loader import _globals_used
        lg = legacy()
        need = sorted(n for n in _globals_used(code) if n not in ns)
        lg.load_tab(tab_file)   # tạo chỉ mục tab
        tab_idx = lg.tabs[tab_file].index
        for n in need:
            try:
                if n in tab_idx: lg.load_tab(tab_file, n)
                elif n in lg.app.index: lg.load_app(n)
            except Exception:
                pass   # biến trạng thái giao diện (gán bằng lệnh gọi) – nơi gọi khối phải đặt sẵn vào globals
        # giữ số dòng gốc để traceback chỉ đúng dòng trong file tab
        code = "\n" * max(start - 3, 0) + code
        exec(compile(code, str(FRONTEND / tab_file), "exec"), ns)
        _cache[key] = ns[name]
        return ns[name]
