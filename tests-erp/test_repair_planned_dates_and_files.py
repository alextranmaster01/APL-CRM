"""Regression checks for independent Repair schedules and saved-file actions."""
import ast
import importlib.util
from contextlib import nullcontext
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def repair_functions():
    source = ast.parse((ROOT / "streamlit_tab_repair.py").read_text(encoding="utf-8-sig"))
    funcs = [node for node in ast.walk(source) if isinstance(node, ast.FunctionDef)
             and node.name in {"repair_stage", "validate_repair"}]
    env = dict(parse_date=lambda value: date.fromisoformat(value) if value else None,
               safe_str=lambda value: str(value or ""), to_float=lambda value: float(value or 0),
               is_true=bool)
    exec(compile(ast.Module(body=funcs, type_ignores=[]), "<repair>", "exec"), env)
    return env["validate_repair"], env["repair_stage"]


def test_repair_plan_can_be_saved_and_does_not_create_actual_events():
    validate, stage = repair_functions()
    row = dict(item_name="Test", customer="QA", qty=1, received_on="2026-12-09",
               planned_sent_on="2026-12-12", expected_return_on="2026-12-22")
    assert validate(row, date(2026, 12, 9)) == []
    assert stage(row) == "Đã nhận từ khách"
    assert validate(dict(row, planned_sent_on="2026-12-08"), date(2026, 12, 9))
    assert validate(dict(row, expected_return_on="2026-12-11"), date(2026, 12, 9))
    assert validate(dict(row, sent_on="2026-12-12", supplier="QA"), date(2026, 12, 9))
    # The plan is not rewritten just because the supplier receives it later.
    actual = dict(row, sent_on="2026-12-23", supplier="QA")
    assert validate(actual, date(2026, 12, 23)) == []
    assert stage(actual) == "Đang sửa tại NCC"
    assert validate(dict(actual, returned_on="2026-12-24"), date(2026, 12, 23))
    assert stage(dict(actual, returned_on="2026-12-24")) == "Đã nhận về"


def attachment_module():
    spec = importlib.util.spec_from_file_location("repair_folder_test", ROOT / "erp_repair_folders.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class UI:
    def __init__(self):
        self.session_state = {}
        self.links = []
        self.messages = []

    def container(self, **kwargs):
        return nullcontext()

    def link_button(self, label, url, **kwargs):
        self.links.append((label, url))

    def success(self, text):
        self.messages.append(text)

    def caption(self, text):
        self.messages.append(text)


class Drive:
    rows = {
        "JustSaved": dict(id="JustSaved", parents=["Parent"]),
        "Parent": dict(id="Parent", name="QA", mimeType="application/vnd.google-apps.folder"),
    }

    def __init__(self):
        self.calls = []

    def files(self):
        return self

    def get(self, fileId, **kwargs):
        self.calls.append(fileId)
        return type("Reply", (), {"execute": lambda _: self.rows[fileId]})()


def test_repair_receipt_links_only_exact_saved_attachment():
    module = attachment_module()
    ui = UI()
    drive = Drive()
    files = [dict(file_id="JustSaved", file_name="photo.heic")]
    p = dict(project_key="P", documents=files + [dict(file_id="OldFile")])
    module.remember_repair_saved_files(ui, "P", "sales", files)
    for project, actor, selected in [(dict(p, project_key="Other"), "sales", None),
                                     (p, "other-user", None), (p, "sales", "DifferentJob")]:
        module.render_repair_saved_files(ui, lambda: drive, project, [], actor, selected)
    assert ui.links == [] and drive.calls == []
    module.render_repair_saved_files(ui, lambda: drive, p, [], "sales", None)
    assert ui.links == [
        ("Mở thư mục", "https://drive.google.com/drive/folders/Parent"),
        ("Mở tệp · photo.heic", "https://drive.google.com/file/d/JustSaved/view"),
        ("Tải xuống", "https://drive.google.com/uc?export=download&id=JustSaved"),
    ]
    module.render_repair_saved_files(ui, lambda: drive, p, [], "sales", None)
    assert drive.calls == ["JustSaved", "Parent"]


def test_repair_receipt_fails_closed_for_unverified_folder():
    module = attachment_module()
    ui = UI()
    files = [dict(file_id="JustSaved"), dict(file_id="https://other.example/file")]
    p = dict(project_key="P")
    jobs = [dict(project_key="P", job_key="J", images=files),
            dict(project_key="Other", job_key="J", images=[dict(file_id="NotInProject")])]
    module.remember_repair_saved_files(ui, "P", "sales", files, ["J"])
    module.render_repair_saved_files(ui, lambda: None, p, jobs, "sales", "J")
    assert [label for label, _ in ui.links] == ["Mở tệp · JustSaved", "Tải xuống"]
    assert any("chưa xác minh" in text for text in ui.messages)
