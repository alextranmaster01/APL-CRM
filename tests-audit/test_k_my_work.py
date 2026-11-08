"""08/11 tab Việc của tôi (test bằng dữ liệu, chạy đúng hàm my_work_items của app):
MW01 1 PO NCC có nhiều đợt trả NCC tới hạn -> 1 dòng "Trả NCC (n đợt)", không lặp dòng giống hệt.
MW02 PO NCC sắp đến hạn NCC giao về -> "NCC sắp đến hạn giao về" + Hỏi NCC (không phải "Chuẩn bị giao" cho khách),
     và gộp với "PO NCC chưa đặt hàng" của cùng PO NCC (1 việc gấp nhất).
MW03 PO khách sắp đến hạn giao vẫn là "Chuẩn bị giao"."""
import ast, collections
from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf-8")
TREE = ast.parse(SRC)


def _items(al, late=(), near=()):
    keep = [n for n in TREE.body if (isinstance(n, ast.FunctionDef) and n.name == "my_work_items")
            or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "_AL_TXT")]
    ns = {"collections": collections, "safe_str": lambda v: "" if v is None else str(v).strip(),
          "po_key": lambda v: ("" if v is None else str(v)).strip().upper(), "cached_alerts": lambda: al,
          "NAV_PAGES": ["Tracking"], "can": lambda p: True, "supplier_pay_rows": lambda: [1],
          "supplier_pay_due": lambda rows: (list(late), list(near)), "deadline_badge": lambda d: f"hạn {d}",
          "queue_extra": lambda qk: {}, "CURRENT_USER": {"role": "Giám đốc"}, "MY_CUSTOMERS": []}
    exec(compile(ast.Module(keep, []), "x", "exec"), ns)
    return ns["my_work_items"](None)


def test_mw01_supplier_payment_installments_one_row():
    late = [{"supplier_po": "TRNA-1", "supplier": "NCC A", "due_date": "01/11/2026"},
            {"supplier_po": "TRNA-1", "supplier": "NCC A", "due_date": "05/11/2026"}]
    near = [{"supplier_po": "TRNA-1", "supplier": "NCC A", "due_date": "10/11/2026"},
            {"supplier_po": "TRNB-2", "supplier": "NCC B", "due_date": "09/11/2026"}]
    rows = [r for r in _items({}, late, near) if r["Làm"] == "Trả NCC"]
    assert sorted(r["PO"] for r in rows) == ["TRNA-1", "TRNB-2"]
    a = next(r for r in rows if r["PO"] == "TRNA-1")
    assert a["lv"] == "bad" and "(3 đợt)" in a["Việc"] and "01/11/2026" in a["Việc"]
    assert "đợt" not in next(r for r in rows if r["PO"] == "TRNB-2")["Việc"]


def test_mw02_ncc_due_soon_is_ncc_followup_and_merges_with_not_ordered():
    al = {"not_ordered": [{"PO": "TRNA-9", "Loại": "NCC", "Đối tác": "NCC A", "Hạn": "🔴 Chưa đặt hàng 30 giờ"}],
          "due_soon": [{"PO": "TRNA-9", "Loại": "NCC", "Đối tác": "NCC A", "Hạn": "🟠 Còn 2 ngày"},
                       {"PO": "TRNC-7", "Loại": "NCC", "Đối tác": "NCC C", "Hạn": "🟠 Còn 3 ngày"}]}
    rows = _items(al)
    assert [r["Làm"] for r in rows if r["PO"] == "TRNA-9"] == ["Đặt NCC"]          # 1 việc gấp nhất
    c = next(r for r in rows if r["PO"] == "TRNC-7")
    assert c["Làm"] == "Hỏi NCC" and c["Việc"].startswith("NCC sắp đến hạn giao về")
    assert not any(r["Làm"] == "Chuẩn bị giao" for r in rows)


def test_mw03_customer_due_soon_still_prepare_delivery():
    rows = _items({"due_soon": [{"PO": "PO-K1", "Loại": "KH", "Đối tác": "Khách 1", "Hạn": "🟠 Còn 1 ngày"}]})
    assert rows[0]["Làm"] == "Chuẩn bị giao" and rows[0]["Việc"].startswith("Sắp đến hạn giao")
