"""Nạp streamlit_app.py KHÔNG chạy giao diện: exec từng câu lệnh top-level (def/class/hằng số),
bỏ qua câu lệnh lỗi (UI/DB). Hàm thật được gọi trực tiếp; không sao chép công thức."""
import ast, sys, types, logging, pathlib, os
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
logging.getLogger("streamlit").setLevel(logging.ERROR)
_NS = None
SKIPPED = []
def app():
    global _NS
    if _NS is not None: return _NS
    src = (ROOT / os.environ.get("AUDIT_SOURCE", "streamlit_app.py")).read_text(encoding="utf-8")
    tree = ast.parse(src)
    ns = {"__name__": "streamlit_app_audit", "__file__": str(ROOT / "streamlit_app.py")}
    for node in tree.body:
        if isinstance(node, (ast.If, ast.With, ast.For, ast.While, ast.Try)) and not isinstance(node, ast.Try):
            pass
        mod = ast.Module(body=[node], type_ignores=[])
        try:
            exec(compile(mod, "streamlit_app.py", "exec"), ns)
        except BaseException as e:   # st.stop / thiếu secrets / UI
            SKIPPED.append((node.lineno, type(e).__name__))
    try:   # form đăng nhập cấp module dừng giữa chừng (st.stop) → main còn ngữ cảnh form → AppTest chạy sau trong cùng bộ lỗi "button can't be used in st.form"
        import streamlit as _st
        if getattr(_st._main, "_form_data", None): _st._main._form_data = None
    except Exception: pass
    ns.setdefault("supabase", None)
    ns.setdefault("CURRENT_USER", None)  # no authenticated UI is executed by this loader
    class _App(types.SimpleNamespace):
        def __repr__(self): return "<streamlit_app>"
    _NS = _App(**{k: v for k, v in ns.items() if not k.startswith("__")})
    _NS._ns = ns
    return _NS


