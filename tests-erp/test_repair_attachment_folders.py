from types import SimpleNamespace
from erp_repair_folders import attachment_files, attachment_folders, render_attachment_menu

MIME = "application/vnd.google-apps.folder"

class Drive:
    def __init__(self, records):
        self.records = records
        self.calls = []
    def files(self):
        return self
    def get(self, fileId, **kwargs):
        self.calls.append(fileId)
        return SimpleNamespace(execute=lambda: self.records[fileId])

def file(key, parent, **kw):
    return dict(id=key, parents=[parent], mimeType="image/jpeg", **kw)

def folder(key, name, **kw):
    return dict(id=key, name=name, mimeType=MIME, **kw)

def test_legacy_json_dedups_and_rejects_urls_and_malformed_data():
    items = attachment_files('[{"file_id":"f_1","file_name":"Carry Out.jpg"},{"file_id":"f_1"},{"file_id":"https://example.org/"}]')
    assert items == [{"id":"f_1","name":"Carry Out.jpg","url":"https://drive.google.com/file/d/f_1/view"}]
    assert attachment_files('bad') == [] and attachment_files({"file_id": "x"}) == []

def test_exact_folder_for_selected_rows_multiple_parents_not_guessed():
    api = Drive({"photo":file("photo","P1"),"carry":file("carry","P2"),"second":file("second","P1"),
                 "P1":folder("P1","Repair photos"),"P2":folder("P2","Carry Out batch"),
                 "unrelated":file("unrelated","P3")})
    refs = attachment_files([{"file_id":k} for k in ("photo","carry","second")])
    found, bad = attachment_folders(api, refs)
    assert bad == 0 and [(r["id"],r["count"]) for r in found] == [("P1",2),("P2",1)]
    assert api.calls == ["photo","P1","carry","P2","second"]

def test_unverified_trashed_or_invalid_parent_is_not_linked():
    api = Drive({"gone":file("gone","P",trashed=True),"wrong":file("not-wrong","P"),
                 "multi":dict(id="multi",parents=["P","Q"]), "missing":file("missing","Q"),
                 "fake":file("fake","F"),"F":file("F","Z")})
    refs = attachment_files([{"file_id":k} for k in ("gone","wrong","multi","missing","fake","absent")])
    assert attachment_folders(api,refs) == ([],6)
    assert "P" not in api.calls

class MenuUI:
    def __init__(self):
        self.session_state={}
        self.links=[]
        self.messages=[]
        self.click=False
    def popover(self,*a,**k):
        from contextlib import nullcontext
        return nullcontext()
    def button(self,*a,**k): return self.click
    def info(self,*a): self.messages.extend(a)
    def caption(self,*a): pass
    def container(self,*a,**k):
        from contextlib import nullcontext
        return nullcontext()
    def link_button(self,label,url,**kwargs): self.links.append((label,url))

def test_menu_no_drive_before_click_and_never_reuses_other_row_or_project_link():
    ui=MenuUI()
    calls=[]
    def get():
        calls.append("get")
        return Drive({"A":file("A","PA"),"paper":file("paper","PP"),
                      "PA":folder("PA","Photos"),"PP":folder("PP","Project docs")})
    a=dict(job_key="A",images=[dict(file_id="A")])
    render_attachment_menu(ui,ui,get,a,[dict(file_id="paper")])
    assert not calls
    assert {u for _,u in ui.links} == {
        "https://drive.google.com/file/d/A/view", "https://drive.google.com/file/d/paper/view",
        "https://drive.google.com/uc?export=download&id=A",
        "https://drive.google.com/uc?export=download&id=paper",
    }
    ui.click=True
    render_attachment_menu(ui,ui,get,a,[dict(file_id="paper")])
    assert len(calls)==1 and {u.rsplit("/",1)[1] for _,u in ui.links if "/folders/" in u}=={"PA","PP"}
    ui.click=False
    ui.links=[]
    render_attachment_menu(ui,ui,get,dict(job_key="B",images=[dict(file_id="B")]),[dict(file_id="paper")])
    assert len(calls)==1 and all("/folders/" not in u for _,u in ui.links)
    render_attachment_menu(ui,ui,get,dict(job_key="C"))
    assert ui.messages and "chưa có ảnh" in ui.messages[-1]

def test_unavailable_drive_never_fakes_folder():
    ui=MenuUI()
    ui.click=True
    render_attachment_menu(ui,ui,lambda: None,dict(job_key="A",images=[dict(file_id="A")]))
    assert not any("/folders/" in u for _,u in ui.links)
    assert any("Chưa kết nối" in s for s in ui.messages)
