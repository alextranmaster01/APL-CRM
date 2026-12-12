from erp_document_dossier import SHORTCUT_MIME, ensure_drive_shortcut, find_drive_folder, document_po_folder

class Request:
    def __init__(self, value): self.value = value
    def execute(self): return self.value

class Drive:
    def __init__(self): self.created = []; self.parent = {"original":["folder-A"]}; self.members={}
    def files(self): return self
    def list(self, q, **kwargs):
        parent = q.split("'")[1]
        if SHORTCUT_MIME in q:
            return Request({"files":self.members.get(parent,[])})
        name = q.split("name='")[1].split("'")[0]
        return Request({"files":[{"id":f"folder-{name}"}] if name in {"A","B"} else []})
    def create(self, body, **kwargs):
        self.created.append(body)
        row={"id":"short-1","shortcutDetails":body["shortcutDetails"]}
        self.members.setdefault(body["parents"][0],[]).append(row)
        return Request(row)
    def get(self,fileId,**kwargs):
        return Request({"id":fileId,"parents":self.parent.get(fileId,[]),"trashed":False})

def test_retry_does_not_duplicate_or_use_shortcut_to_other_file():
    drive=Drive()
    drive.members["folder-B"]=[dict(id="wrong",shortcutDetails=dict(targetId="other"))]
    assert ensure_drive_shortcut(drive,"folder-B","original","Invoice.pdf")=="short-1"
    assert ensure_drive_shortcut(drive,"folder-B","original","Renamed.pdf")=="short-1"
    assert len(drive.created)==1
    assert drive.created[0]==dict(name="Invoice.pdf",mimeType=SHORTCUT_MIME,parents=["folder-B"],
                                  shortcutDetails={"targetId":"original"})

def test_dossier_link_checks_folder_membership_without_writes():
    drive=Drive();q=lambda s:s
    assert document_po_folder(drive,"ROOT",["A"],"original",q)=="folder-A"
    assert document_po_folder(drive,"ROOT",["B"],"original",q)==""
    assert document_po_folder(drive,"ROOT",["MISSING"],"original",q)==""
    assert not drive.created
    ensure_drive_shortcut(drive,"folder-B","original","Invoice.pdf")
    assert document_po_folder(drive,"ROOT",["B"],"original",q)=="folder-B"

def test_one_original_two_po_shortcut_failure_is_retryable(monkeypatch):
    import ast
    from datetime import date, datetime
    from pathlib import Path
    from types import SimpleNamespace
    import erp_document_dossier as dm
    src = next(p/"streamlit_app.py" for p in Path(__file__).resolve().parents if (p/"streamlit_app.py").exists())
    tree=ast.parse(src.read_text())
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "doc_link_po")
    uploads, aliases, docs = [], [], []
    def save(files, meta, existing):
        if existing: return [], [("one.pdf","dup")], []
        uploads.append(meta["po_no"])
        row = dict(meta, sha256="hash", folder_id="original-folder", file_id="original", file_name="one.pdf")
        docs.append(dict(row,id=9))
        return [row], [], []
    def shortcut_layout(srv, root, row, positions, *args):
        aliases.append((row["file_id"], positions))
        if len(aliases) == 1: raise RuntimeError("Drive temporarily unavailable")
    monkeypatch.setattr(dm, "ensure_document_po_folders", shortcut_layout)
    def update(t, data, field, value):
        assert (field,value) == ("id",9)
        docs[0].update(data)
    ns = dict(safe_str=lambda v:str(v or ""), po_key=lambda v:str(v or "").strip().upper(), is_true=bool,
              _read_table=lambda t:[dict(x) for x in docs], DOC_TABLE="docs", ENTITIES=["A"], ROOT_FOLDER_ID="root",
              fetch_all_rows=lambda t:[dict(po_number=p,customer="K",quote_ref="A-Q") for p in ("PO1","PO2")],
              vn_now=lambda:datetime(2026,12,8), doc_sha=lambda _: "hash", doc_save=save, db_update=update,
              audit=lambda *a:None, drive_q=lambda x:x, doc_folder=lambda *a:list(a),
              get_drive_service=lambda:object(), get_or_create_folder_hierarchy=lambda *a,**k:"folder", re=__import__("re"))
    exec(compile(ast.Module([fn], []), str(src), "exec"), ns)
    f=SimpleNamespace(name="one.pdf",getvalue=lambda:b"file")
    link=ns["doc_link_po"]
    assert not link(["PO1","PO2"],[f],"Hóa đơn GTGT","K","HD1",date(2026,12,8))[0]
    assert uploads == ["PO1"] and docs[0]["po_no"] == "PO1"
    assert link(["PO1","PO2"],[f],"Hóa đơn GTGT","K","HD1",date(2026,12,8))[0]
    assert uploads == ["PO1"] and docs[0]["po_no"] == "PO1; PO2"
    assert aliases == [("original",["PO1","PO2"])]*2

def test_original_is_not_linked_from_an_unrelated_drive_path():
    import pytest
    from erp_document_dossier import ensure_document_po_folders
    d=Drive()
    row=dict(file_id="original",folder_id="folder-A",file_name="one.pdf",po_no="A")
    with pytest.raises(ValueError,match="outside"):
        ensure_document_po_folders(d, "ROOT", row, ["A","B"], lambda po:[po], lambda p:"folder-B",lambda s:s)
    assert not d.created
