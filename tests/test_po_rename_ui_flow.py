"""Offline interaction contract against the *actual* Streamlit PO rename branch.

The test extracts that branch rather than reimplementing UI decision logic.
It deliberately does not claim to test the deployed Streamlit browser.
"""
from pathlib import Path
import textwrap
import unittest

SOURCE = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf-8")
START = '    elif mode == "rename":\n'
END = "\n# Dashboard PO editor đã loại bỏ"
assert SOURCE.count(START) == 1 and SOURCE.count(END) >= 1
part = SOURCE.split(START, 1)[1].split(END, 1)[0]
render_source = "def render_po_rename(customer_rename_only=None):\n" + textwrap.indent(textwrap.dedent(part), "    ")
compile(render_source, "<po-rename-streamlit-branch>", "exec")


class FakeStreamlit:
    def __init__(self):
        self.session_state = {}
        self.inputs = {"po_final_number": "NEW", "po_rename_password": "correct"}
        self.clicks = set()
        self.confirm = True
        self.errors, self.infos, self.successes = [], [], []
        self.reruns = 0

    def text_input(self, label, **kwargs):
        return self.inputs.get(kwargs.get("key"), "")

    text_area = text_input

    def warning(self, value, **kwargs):
        self.infos.append(value)

    def checkbox(self, label, **kwargs):
        return self.confirm

    def button(self, label, **kwargs):
        return kwargs.get("key") in self.clicks

    def caption(self, *args, **kwargs):
        return None

    def info(self, value, **kwargs):
        self.infos.append(value)

    def error(self, value, **kwargs):
        self.errors.append(value)

    def toast(self, value, **kwargs):
        self.successes.append(value)

    def json(self, *args, **kwargs):
        return None

    def expander(self, *args, **kwargs):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def rerun(self):
        self.reruns += 1


class PORenameUiFlowTests(unittest.TestCase):
    def setUp(self):
        self.st = FakeStreamlit()
        self.preview_calls = []
        self.commit_calls = []
        self.routes = []
        self.preview_error = None
        self.allow_danger = True
        self.director = True
        self.served = False

        def preview(c, o, n):
            self.preview_calls.append((c, o, n))
            if self.preview_error is not None:
                raise ValueError(self.preview_error)
            return {"dry_run": True, "rows": 3, "served": self.served, "tables": {"db_customer_orders": 1, "crm_po_follow": 2}}

        def commit(c, o, n, reason=None, stock_only=None):
            self.routes.append(stock_only)
            self.commit_calls.append((c, o, n) if reason is None else (c, o, n, reason))
            return {"dry_run": False, "rows": 3}

        env = {
            "st": self.st,
            "fetch_all_rows": lambda table: [{"customer": "4P HP", "po_number": "OLD"}],
            "fetch_rows": lambda table, cols=None, filters=None: [{"customer": "4P HP", "po_number": "OLD"}],
            "safe_str": str,
            "po_pick_one": lambda *args, **kwargs: ("4P HP", "OLD"),
            "po_related_index": lambda pairs, fetch: {},
            "preview_rename_customer_po": preview,
            "rename_customer_po": commit,
            "rename_err": lambda e: str(getattr(e, "message", None) or e),
            "verify_password": lambda value: value == "correct",
            "can": lambda perm: perm == "danger" and self.allow_danger,
            "can_rename_po": lambda customer, old: self.allow_danger,
            "is_director": lambda: self.director,
            "ihint": lambda st, text: st.caption(text),
        }
        exec(render_source, env)
        self.render = env["render_po_rename"]

    def _preview(self):
        self.st.clicks = {"po_rename_preview"}
        self.render()
        self.st.clicks = set()

    def test_preview_is_read_only(self):
        self._preview()
        self.assertEqual(self.preview_calls, [("4P HP", "OLD", "NEW")])
        self.assertEqual(self.commit_calls, [])
        self.assertEqual(self.st.session_state["_po_rename_review"][3]["rows"], 3)

    def test_save_without_preflight_is_blocked(self):
        self.st.clicks = {"po_rename_save"}
        self.render()
        self.assertEqual(self.commit_calls, [])
        self.assertTrue(any("Cần chạy kiểm tra" in x for x in self.st.errors))

    def test_invalid_password_does_not_commit(self):
        self._preview()
        self.st.inputs["po_rename_password"] = "wrong"
        self.st.clicks = {"po_rename_save"}
        self.render()
        self.assertEqual(self.commit_calls, [])
        self.assertTrue(self.st.errors)

    def test_unchecked_confirmation_does_not_commit(self):
        self._preview()
        self.st.confirm = False
        self.st.clicks = {"po_rename_save"}
        self.render()
        self.assertEqual(self.commit_calls, [])

    def test_new_number_after_preview_requires_new_preflight(self):
        self._preview()
        self.st.inputs["po_final_number"] = "ANOTHER"
        self.st.clicks = {"po_rename_save"}
        self.render()
        self.assertEqual(self.commit_calls, [])
        self.assertTrue(self.st.errors)

    def test_preview_failure_erases_previous_preview(self):
        self._preview()
        self.preview_error = "Ambiguous references"
        self.st.clicks = {"po_rename_preview"}
        self.render()
        self.assertNotIn("_po_rename_review", self.st.session_state)
        self.assertTrue(any("Ambiguous" in x for x in self.st.errors))

    def test_unauthorized_user_blocked_before_preview(self):
        self.allow_danger = False
        self.st.clicks = {"po_rename_preview", "po_rename_save"}
        self.render()
        self.assertEqual(self.preview_calls, [])
        self.assertEqual(self.commit_calls, [])
        self.assertTrue(any("Admin/Giám đốc" in x for x in self.st.errors))

    def test_successful_preflight_and_save_refresh_state(self):
        self._preview()
        self.st.session_state["_po_edit_identity"] = ("4P HP", "OLD")
        self.st.session_state["po_no_input"] = "OLD"
        self.st.clicks = {"po_rename_save"}
        self.render()
        self.assertEqual(self.commit_calls, [("4P HP", "OLD", "NEW")])
        # 13/11: đổi xong tự ẩn bảng/form do rename_customer_po → po_close_done lo (e2e: tests-audit/e2e_tu_an_sau_xong_viec/)
        self.assertEqual(self.st.reruns, 1)
        self.assertEqual(self.st.errors, [])


    def test_editor_uses_saved_identity_not_register_selection_and_forces_linked_route(self):
        self.st.session_state["_po_ctx_pair"] = ("OTHER", "OTHER-PO")
        self.st.session_state["_po_editor_rename_target"] = ("4P HP", "OLD")
        self.st.clicks = {"po_rename_preview"}
        self.render(("4P HP", "OLD"))
        self.st.clicks = {"po_rename_save"}
        self.render(("4P HP", "OLD"))
        self.assertEqual(self.preview_calls, [("4P HP", "OLD", "NEW")])
        self.assertEqual(self.commit_calls, [("4P HP", "OLD", "NEW")])
        self.assertEqual(self.routes, [False])
        self.assertNotIn("_po_editor_rename_target", self.st.session_state)

    def test_editor_missing_saved_identity_fails_closed(self):
        self.st.clicks = {"po_rename_preview", "po_rename_save"}
        self.render(("OTHER", "MISSING"))
        self.assertFalse(self.preview_calls or self.commit_calls)
        self.assertTrue(any("không còn tồn tại" in x for x in self.st.errors))

    def test_served_po_non_director_cannot_save(self):
        self.served = True; self.director = False
        self._preview()
        self.st.clicks = {"po_rename_save"}
        self.render()
        self.assertEqual(self.commit_calls, [])
        self.assertTrue(any("không phải Giám đốc" in x for x in self.st.errors))

    def test_served_po_requires_reason(self):
        self.served = True
        self._preview()
        self.st.inputs["po_rename_reason"] = "ngắn"
        self.st.clicks = {"po_rename_save"}
        self.render()
        self.assertEqual(self.commit_calls, [])
        self.assertTrue(any("lý do duyệt" in x for x in self.st.errors))

    def test_served_po_director_with_reason_commits(self):
        self.served = True
        self._preview()
        self.st.inputs["po_rename_reason"] = "Khách gửi lại PO đúng số"
        self.st.clicks = {"po_rename_save"}
        self.render()
        self.assertEqual(self.commit_calls, [("4P HP", "OLD", "NEW", "Khách gửi lại PO đúng số")])


if __name__ == "__main__":
    unittest.main()
