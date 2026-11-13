"""13/11: không đọc cả bảng lặp lại theo TỪNG DÒNG ở trang Báo giá / Tracking (giữ nguyên kết quả)."""
import ast
from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf-8")


def _calls(node, name):
    return [c for c in ast.walk(node) if isinstance(c, ast.Call) and getattr(c.func, "id", getattr(c.func, "attr", None)) == name]


def test_history_text_never_reads_tables_per_line():
    for c in _calls(ast.parse(SRC), "quote_sales_history_text"):
        for a in c.args[1:]:
            assert not _calls(a, "fetch_all_rows") and not _calls(a, "load_data"), f"dòng {c.lineno}: đọc bảng trong vòng lặp"


def test_tracking_history_state_uses_one_children_map():
    comps = [n for n in ast.walk(ast.parse(SRC)) if isinstance(n, ast.ListComp)]
    for c in (c for n in comps for c in _calls(n.elt, "po_state_vi")):   # gọi theo từng dòng bảng
        assert len(c.args) == 4, f"dòng {c.lineno}: po_state_vi không có kids_map -> đọc lại bảng mỗi dòng"


def test_po_state_vi_same_with_precomputed_children(A):
    ns = A._ns
    trk = [{"po_no": "PO1-A", "order_type": "NCC", "status": "Delivered"}, {"po_no": "PO1", "order_type": "KH", "status": "Ordered"},
           {"po_no": "PO2", "order_type": "KH", "status": "Ordered"}, {"po_no": "PO1-B", "order_type": "NCC", "status": "Ordered"}]
    sup = [{"po_number": "X-9", "customer_po": "PO2"}]
    ns["fetch_all_rows"], old = (lambda t: [dict(r) for r in (trk if t == "crm_tracking" else sup)]), ns["fetch_all_rows"]
    try:
        kids = ns["ncc_children"](trk, ns["ncc_links"](sup))
        for r in trk:
            assert ns["po_state_vi"](r["po_no"], r["order_type"], r["status"], kids) == ns["po_state_vi"](r["po_no"], r["order_type"], r["status"])
    finally:
        ns["fetch_all_rows"] = old
