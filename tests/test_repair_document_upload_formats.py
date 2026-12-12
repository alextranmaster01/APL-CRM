"""Exercise the real Repair dossier form and submit handler with private fake storage."""
import ast
import hashlib
import io
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

_TREE = ast.parse((Path(__file__).resolve().parents[1] / "streamlit_tab_repair.py").read_text(encoding="utf-8"))
_FORM = next(node for node in ast.walk(_TREE) if isinstance(node, ast.With)
             and "repair_project_docs_" in ast.unparse(node.items[0].context_expr))
_SAVE = next(node for node in ast.walk(_TREE) if isinstance(node, ast.If)
             and ast.unparse(node.test) == "do_upload"
             and "remember_repair_saved_files" in ast.unparse(node))


class FakeSt:
    def __init__(self, files):
        self.files, self.errors, self.toasts = files, [], []

    def form(self, _key):
        return nullcontext()

    def file_uploader(self, label, type, accept_multiple_files):
        assert accept_multiple_files
        assert all(f.name.rsplit(".", 1)[-1] in type for f in self.files)
        return self.files

    def form_submit_button(self, _label, disabled):
        return not disabled

    def toast(self, message):
        self.toasts.append(message)

    def error(self, message):
        self.errors.append(message)


class ProjectStore:
    def __init__(self):
        self.filters = []
        self.payload = None

    def table(self, name):
        assert name == "crm_repair_projects"
        return self

    def update(self, payload):
        self.payload = payload
        return self

    def eq(self, field, value):
        self.filters.append((field, value))
        return self

    def execute(self):
        return SimpleNamespace(data=[self.payload])


@pytest.mark.parametrize("name", ["anh.png", "bien-ban.pdf", "bao-cao.docx", "phieu.doc", "so-lieu.xlsx", "bang-cu.xls"])
def test_existing_project_accepts_standard_attachment_and_preserves_bytes(name):
    payload = b"synthetic attachment payload " + name.encode()
    raw = SimpleNamespace(name=name, size=len(payload), getvalue=lambda: payload)
    st = FakeSt([raw, raw])
    db = ProjectStore()
    uploads, refreshed = [], []
    def drive(buf, path, stored_name, public):
        uploads.append((buf.read(), path, stored_name, public))
        return "", "qa-file-id"

    env = dict(st=st, project_key="QA-REPAIR-ATTACHMENT", project={"updated_at": "old"},
               qa_status="ok", docs=[], known={}, datetime=datetime, io=io, hashlib=hashlib,
               supabase=db, upload_to_drive_structured=drive, _RUN_CACHE={},
               CURRENT_USER={"username": "qa"}, remember_repair_saved_files=lambda *_: None,
               bump_table=refreshed.append, rerun_local=lambda _st: refreshed.append("rerun"))
    exec(compile(ast.Module([_FORM, _SAVE], []), "<repair attachment form>", "exec"), env)
    h = hashlib.sha256(payload).hexdigest()
    assert st.errors == [] and st.toasts == ["Đã lưu chứng từ."]
    assert refreshed == ["crm_repair_projects", "rerun"]
    assert uploads == [(payload, ["GIAO_NHAN", "PROJECTS", "QA-REPAIR-ATTACHMENT"],
                        h[:20] + "." + name.rsplit(".", 1)[-1], False)]
    assert db.filters == [("project_key", "QA-REPAIR-ATTACHMENT"), ("updated_at", "old")]
    assert db.payload["documents"] == [{"file_id":"qa-file-id", "file_name":name, "sha256":h}]
