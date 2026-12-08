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
    ns = {"collections": collections, "ORDER_WAIT": "Chờ đặt hàng", "safe_str": lambda v: "" if v is None else str(v).strip(),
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


def test_mw04_unordered_ncc_past_eta_is_order_task_not_ask_supplier():
    """PO NCC còn 'Chờ đặt hàng' mà đã quá ETA: việc là ĐẶT NCC (chưa đặt thì không thể hỏi NCC giao), 1 dòng."""
    al = {"late_ncc": [{"PO": "TRNA-5", "Loại": "NCC", "Đối tác": "NCC A", "Trạng thái": "Chờ đặt hàng", "Hạn": "🔴 Quá hạn 1 ngày"}],
          "due_soon": [{"PO": "TRNB-6", "Loại": "NCC", "Đối tác": "NCC B", "Trạng thái": "Chờ đặt hàng", "Hạn": "🟠 Còn 2 ngày"}]}
    rows = _items(al)
    assert {(r["PO"], r["Làm"], r["lv"]) for r in rows} == {("TRNA-5", "Đặt NCC", "bad"), ("TRNB-6", "Đặt NCC", "bad")}


def test_mw05_same_invoice_file_for_second_po_links_po_not_silently_skipped(monkeypatch):
    """HĐ đã lưu cho PO A, xuất HĐ cùng số + cùng file cho PO B: chứng từ gắn thêm PO B (trước: bỏ qua -> thu tiền PO B đòi file lại)."""
    fn = next(n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name == "doc_link_po")
    import erp_document_dossier as dossiers
    ns, upd, verified = {}, [], []
    monkeypatch.setattr(dossiers, "ensure_document_po_folders",
                        lambda srv, root, row, positions, *args: verified.append((row["file_id"], positions)))
    old = {"id": 7, "sha256": "H", "doc_type": "Hóa đơn GTGT", "doc_no": "HD1", "po_no": "PO-A", "customer": "K", "deleted": False, "file_name": "f",
           "entity": "STI", "doc_date": "08/12/2026", "file_id": "file-1", "folder_id": "folder-1"}
    from datetime import datetime
    class _F:
        name = "HD1.pdf"
        def getvalue(self): return b"x"
    ns.update(safe_str=lambda v: "" if v is None else str(v).strip(), po_key=lambda v: str(v).strip().upper(), is_true=lambda v: v is True,
              _read_table=lambda t: [old], DOC_TABLE="crm_documents", ENTITIES=["STI"], vn_now=lambda: datetime(2026, 12, 8),
              fetch_all_rows=lambda t: [{"po_number":"PO-B", "customer":"K", "quote_ref":"STI-Q2"}],
              get_drive_service=lambda: object(), drive_q=lambda s:s, ROOT_FOLDER_ID="root", re=__import__("re"),
              doc_folder=lambda *args:list(args), get_or_create_folder_hierarchy=lambda *args, **kw:"folder",
              doc_save=lambda files, meta, ex: ([], [("HD1.pdf", "dup")], []), doc_sha=lambda d: "H",
              db_update=lambda t, d, c, v: upd.append((d, v)), audit=lambda *a: None)
    exec(compile(ast.Module([fn], []), "x", "exec"), ns)
    ok, err = ns["doc_link_po"](["PO-B"], [_F()], "Hóa đơn GTGT", "K", "HD1")
    assert ok and upd == [({"po_no": "PO-A; PO-B"}, 7)]
    assert verified == [("file-1", ["PO-A", "PO-B"])]
    upd.clear(); ok, err = ns["doc_link_po"](["PO-B"], [_F()], "Biên bản giao hàng", "K", "BB1")   # file trùng nhưng là chứng từ khác
    assert not ok and "không tự liên kết" in err and not upd
