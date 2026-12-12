from erp_document_dossier import resolve_document_entity, supplier_document_orders, same_document_scope

def order(po,customer,quote):
    return dict(po_number=po,customer=customer,quote_ref=quote)

def test_duplicate_po_number_uses_exact_customer_and_never_first_entity():
    rows=[order("A-1","B","Y-Q"),order("A-1","A","X-Q")]
    assert resolve_document_entity(["a-1"],"A","",rows,["X","Y"])=="X"
    assert resolve_document_entity(["A-1"],"A","Y",rows,["X","Y"])==""
    assert resolve_document_entity(["A-1"],"C","X",rows,["X","Y"])==""

def test_joint_documents_require_known_unambiguous_entity():
    rows=[order("A-1","A","X-Q"),order("A-2","A","Y-Q"),order("A-3","A","X-Q")]
    assert resolve_document_entity(["A-1","A-2"],"A","X",rows,["X","Y"])==""
    assert resolve_document_entity(["A-1","A-3"],"A","",rows,["X","Y"])=="X"
    assert resolve_document_entity(["A-1","MISSING"],"A","",rows,["X","Y"])==""
    assert resolve_document_entity([],"A","X",rows,["X","Y"])=="X"

def test_supplier_declaration_uses_parent_of_exact_customer():
    customer=[order("P","B","Y-Q"),order("P","A","X-Q")]
    supplier=[dict(po_number="NCC-1",customer="A",customer_po="P")]
    links=supplier_document_orders(supplier,customer)
    assert resolve_document_entity(["NCC-1"],"A","",links,["X","Y"])=="X"
    assert resolve_document_entity(["NCC-1"],"B","",links,["X","Y"])==""

def test_dedup_only_reuses_private_record_in_same_customer_entity_and_year():
    saved=dict(customer="A",entity="X",doc_date="08/12/2026",file_id="file-1",folder_id="folder-1")
    assert same_document_scope(saved, dict(customer="a",entity="X",doc_date="01/12/2026"))
    for scope in [dict(customer="B"),dict(entity="Y"),dict(doc_date="01/01/2027")]:
        assert not same_document_scope(saved,{**saved,**scope})
    assert not same_document_scope({**saved,"folder_id":""},saved)

def test_exact_link_po_writes_canonical_private_path_and_blocks_bad_scope():
    import ast
    from datetime import date, datetime
    from io import BytesIO
    from pathlib import Path
    from types import SimpleNamespace
    import pandas as pd
    app = next(p/"streamlit_app.py" for p in Path(__file__).resolve().parents if (p/"streamlit_app.py").exists())
    tree = ast.parse(app.read_text(encoding="utf-8"))
    names = {"doc_link_po", "doc_save", "doc_sha", "doc_folder", "doc_file_name"}
    code = compile(ast.Module([n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names], []), str(app), "exec")
    uploaded, inserted, existing = [], [], []
    def upload(data,path,name):
        uploaded.append((path,name))
        return "file-1","folder-1"
    rows = [order("P","B","Y-Q"), order("P","A","X-Q")]
    scope = dict(st=SimpleNamespace(session_state={}), pd=pd, DOC_TYPES={"Hóa đơn GTGT":"HD"}, DOC_TABLE="docs",
                 DOC_ROOT="CRM_CHUNG_TU", ENTITIES=["X","Y"], vn_now=lambda:datetime(2026,12,8),
                 po_key=lambda s:str(s or "").strip().upper(), safe_str=lambda s:str(s or ""), is_true=bool,
                 safe_fname=lambda s:s, parse_date=lambda s:datetime.strptime(s,"%d/%m/%Y"),
                 _read_table=lambda t:existing, fetch_all_rows=lambda t:rows, drive_upload_private=upload,
                 db_insert=lambda t, rr: inserted.extend(rr), db_update=lambda *a:(_ for _ in ()).throw(AssertionError("must not relink")),
                 audit=lambda *a:None)
    exec(code,scope)
    f=BytesIO(b"fake invoice");f.name="fake.pdf"
    link=scope["doc_link_po"]
    assert not link(["P"],[f],"Hóa đơn GTGT","C","HD-01",date(2026,12,8),entity="X")[0]
    assert uploaded==inserted==[]
    assert link(["P"],[f],"Hóa đơn GTGT","A","HD-01",date(2026,8,20))[0]
    assert uploaded[0][0]==["CRM_CHUNG_TU","X","2026","08","A","P"]
    assert inserted[0]["folder_id"]=="folder-1"
    existing.append({**inserted[0],"customer":"B","entity":"Y"})
    assert not link(["P"],[f],"Hóa đơn GTGT","A","HD-01",date(2026,8,20))[0]
    assert len(uploaded)==len(inserted)==1
