"""12/12: phần riêng bản ERP Offline (LOCAL SERVER) đưa lên Main/Staging."""
import ast, datetime as dt
from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf-8")


def _fn(name):
    tree = ast.parse(SRC)
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    ns = {"safe_str": lambda v: "" if v is None else str(v)}
    exec(compile(ast.Module([node], []), "x", "exec"), ns)
    return ns[name]


def test_bbgh_number_uses_max_suffix_not_count():
    f = _fn("bbgh_number")
    day = dt.date(2026, 12, 12)
    docs = [{"doc_no": "BBGH-APL-20261212-01"}, {"doc_no": "BBGH-APL-20261212-03"}, {"doc_no": "BBGH-APL-20261211-07"}, {"doc_no": None}]
    assert f("APL", day, docs) == "BBGH-APL-20261212-04"   # bản 02 đã xoá: không cấp lại 03
    assert f("APL", day, []) == "BBGH-APL-20261212-01"


def test_bbgh_create_takes_the_number_lock():
    i = SRC.index("no = bbgh_number(bb_ent, bb_date, _read_table(DOC_TABLE))")
    assert "with handover_number_lock():" in SRC[i - 200:i]


def test_local_tool_paths_first():
    assert '"tools", "LibreOffice", "program", "soffice.exe"' in SRC
    assert '"tools", "Tesseract-OCR", "tesseract.exe"' in SRC
