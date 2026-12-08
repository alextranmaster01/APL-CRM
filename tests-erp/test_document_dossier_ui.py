from streamlit.testing.v1 import AppTest

APP = """
import inspect
from contextlib import nullcontext
import pandas as pd
import streamlit as st
from streamlit_tab_documents import render
DATA = [
    dict(id=1, po_no="P-001", customer="A", entity="X", doc_no="HD-01",
         doc_type="Hóa đơn GTGT", doc_date="08/12/2026", file_name="a.pdf", file_id="file-A", folder_id="folder-A"),
    dict(id=2, po_no="P-001", customer="B", entity="X", doc_no="HD-02",
         doc_type="Hóa đơn GTGT", doc_date="08/12/2026", file_name="b.pdf", file_id="file-B", folder_id="folder-B"),
    dict(id=3, po_no="P-001", customer="A", entity="X", doc_no="HD-03",
         doc_type="Hóa đơn GTGT", doc_date="08/12/2026", file_name="c.pdf", file_id="file-C", folder_id="folder-A"),
]
def empty(*args, **kwargs):
    return []
opts = dict(DOC_MOVE_COLS=(), DOC_ROOT="CRM_CHUNG_TU", DOC_TABLE="crm_documents",
    DOC_TYPES={"Hóa đơn GTGT":"HD"}, ENTITIES=["X"], _drive_err="", _recovery_generation=0,
    _app_memo=lambda n:{}, can=lambda flag:False, read_table_cached=lambda t:DATA,
    fetch_all_rows=empty, po_key=lambda v:str(v or "").strip().upper(),
    safe_str=lambda v:str(v) if v is not None else "", to_float=lambda v:float(v or 0),
    is_true=bool, doc_filter=lambda rows, *args, **kw:rows, parse_date=lambda d:None,
    toolbar=nullcontext, load_data=lambda name:pd.DataFrame(),
    search_box=lambda key, label, **kw:st.text_input(label, key=key),
    recovery_locked_doc_ids=empty, st=st, pd=pd,
    render_payments=lambda section:st.text(section))
raw = inspect.unwrap(render)
raw(**{name:opts.get(name, empty) for name in inspect.signature(raw).parameters})
"""

def test_dossier_ui_same_po_two_customers_and_folder_links():
    at = AppTest.from_string(APP).run()
    assert not at.exception
    assert not any(b.key == "dossier_supplier" for b in at.button)
    assert len([b for b in at.button if b.label == "Mở hồ sơ"]) == 2
    at.text_input(key="doc_q").set_value("HD-01").run()
    buttons = [b for b in at.button if b.label == "Mở hồ sơ"]
    assert len(buttons) == 1
    buttons[0].click().run()
    assert not at.exception
    links = [x.proto.url for x in at.get("link_button")]
    assert links == ["https://drive.google.com/drive/folders/folder-A"] * 2
    assert not any(getattr(x, "value", "") == "b.pdf" for x in at.text)

def test_invoice_and_collections_have_distinct_routes():
    for key, section in (("dossier_invoice", "invoice"), ("dossier_collect", "collect")):
        at = AppTest.from_string(APP).run()
        at.button(key=key).click().run()
        assert not at.exception
        assert section in [t.value for t in at.text]

def test_supplier_receipt_rerun_state_only_links_confirmed_saved_doc():
    import ast
    from datetime import datetime
    from pathlib import Path
    from types import SimpleNamespace

    app = Path(__file__).resolve().parents[1] / "streamlit_app.py"
    module = ast.parse(app.read_text(encoding="utf-8"))
    render = next(node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "render_supplier_payments")
    # Execute the exact post-payment UI block without hitting the payment DB or Drive.
    block = next(nodes[i-1:i+1] for parent in ast.walk(render)
                 if isinstance(nodes := getattr(parent, "body", None), list)
                 for i, node in enumerate(nodes) if i and isinstance(node, ast.If)
                 and ast.unparse(node.test) == "pay_clicked and unc_files")
    code = compile(ast.Module(body=block, type_ignores=[]), str(app), "exec")
    good = dict(po_no="P-001", customer="A", entity="X", doc_no="REF", doc_type="Ủy nhiệm chi (trả NCC)",
                doc_date="08/12/2026", note="PO NCC: SUP-1", sha256="hash", file_id="file-A", folder_id="folder-A")
    for files, saves, stored, expect_link in (
        ([], True, [good], False),
        ([SimpleNamespace(getvalue=lambda:b"demo")], False, [good], False),
        ([SimpleNamespace(getvalue=lambda:b"demo")], True, [{**good,"customer":"B"}], False),
        ([SimpleNamespace(getvalue=lambda:b"demo")], True, [good], True),
    ):
        state = {"_suppay_doc_folders":["stale"]}  # A later failure must clear the previous success.
        calls = []
        def persist(*a, **kw):
            calls.append(kw)
            return saves, "" if saves else "Drive offline"
        scope = dict(
            pay_clicked=True, unc_files=files, st=SimpleNamespace(session_state=state), ref="REF", actual=100,
            selected={"customer_po":"P-001","supplier_po":"SUP-1"}, safe_str=lambda v:str(v or ""),
            fetch_all_rows=lambda table:[{"po_number":"P-001","customer":"A","quote_ref":"X-Q-1"}],
            po_key=lambda s:s.upper(), norm_key=lambda s:s.lower(), vn_now=lambda:datetime(2026,12,8),
            doc_link_po=persist, ENTITIES=["X"], _read_table=lambda table:stored,
            DOC_TABLE="crm_documents", doc_sha=lambda data:"hash",
        )
        exec(code, scope)
        assert len(calls) == bool(files)
        assert bool(state.get("_suppay_doc_folders")) is expect_link
        if expect_link:
            assert state["_suppay_doc_folders"] == ["https://drive.google.com/drive/folders/folder-A"]
        else:
            assert "_msg_suppay_doc" in state
