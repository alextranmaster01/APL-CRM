"""Offline regression checks; no real Supabase or CRM data are touched."""
from __future__ import annotations
import ast
from pathlib import Path
from datetime import date
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from erp_workflow import (
    action_queue, cross_customer_conflicts, po_customers_for_number, follow_delivery_alerts, WORKFLOW_STEPS,
)
from erp_control_center import QUICK_ACTIONS, _navigate, GROUPS, render_control_center

PAGES = {"Trung tâm công việc", "Quản lý PO", "Tracking", "Hóa đơn & Chứng từ", "Báo giá", "Kho hàng"}


class WorkflowTests(unittest.TestCase):
    def test_real_schema_alerts_are_sorted_and_routed(self):
        alerts = {
            "not_ordered": [{"PO": "NCC-11", "Đối tác": "SUP A", "Hạn": "32h", "__target_kind": "tracking", "__target_id": 91}],
            "ready": [{"PO": "KH-22", "Khách hàng": "KH B", "Hạn": "hôm nay", "__target_kind": "tracking", "__target_id": 92}],
            "pay_overdue": [{"PO": "KH-33", "Khách hàng": "KH C", "Hạn": "quá hạn", "__target_kind": "payment", "__target_id": 93}],
            "pay_soon": [],
        }
        actions = action_queue(alerts, PAGES)
        self.assertEqual([x["Mức"] for x in actions], ["Nghiêm trọng", "Nghiêm trọng", "Cao"])
        self.assertEqual(len(actions), 3)
        self.assertEqual(next(x for x in actions if x["PO"] == "NCC-11")["_target_id"], 91)
        self.assertEqual(next(x for x in actions if x["PO"] == "KH-33")["Trang xử lý"], "Hóa đơn & Chứng từ")

    def test_duplicates_by_item_are_not_duplicate_customers(self):
        same = [{"po_number": "PO 1", "customer": "ABC", "item_code": "A"},
                {"po_number": "PO 1", "customer": "ABC", "item_code": "B"}]
        self.assertEqual(cross_customer_conflicts(same), [])
        other = same + [{"po_number": "ＰＯ １ ", "customer": "XYZ"}]
        self.assertEqual(po_customers_for_number(other, "PO 1", "ABC"), ["XYZ"])
        self.assertEqual(cross_customer_conflicts(other)[0]["Số khách"], 2)

    def test_read_only_alerts_deduplicate_and_respect_pages(self):
        items = [{"PO": "PO-01", "Đối tác": "NCC A", "__target_id": 4}]*2
        self.assertEqual(len(action_queue({"not_ordered": items}, PAGES)), 1)
        self.assertEqual(action_queue({"not_ordered": items}, {"Báo giá"}), [])
        self.assertEqual(action_queue({"pay_overdue": items}, {"Tracking"}), [])

    def test_workflow_all_13_steps_and_quick_actions_exist(self):
        self.assertEqual(len(WORKFLOW_STEPS), 13)
        self.assertEqual(WORKFLOW_STEPS[0][0], "01")
        self.assertEqual(WORKFLOW_STEPS[-1][0], "13")
        self.assertEqual({x[0] for x in QUICK_ACTIONS}, {"Báo giá", "Quản lý PO", "Tracking", "Hóa đơn & Chứng từ", "Kho hàng"})
        self.assertEqual(len(GROUPS), 5)

    def test_deeplink_to_track_and_accounting(self):
        class St:
            def __init__(self): self.session_state = {"_progress_base": "old", "_progress_group": "old"}; self.reran = False
            def rerun(self): self.reran = True
        st = St()
        _navigate(st, "Tracking", {"_target_id": 55, "_target_kind": "tracking", "_group": "ready"})
        self.assertNotIn("_progress_target", st.session_state)
        self.assertNotIn("_progress_group", st.session_state)
        self.assertEqual(st.session_state["_workflow_focus"]["kind"], "tracking")
        self.assertEqual(st.session_state["_pending_nav"], "Tracking")
        self.assertTrue(st.reran)
        _navigate(st, "Hóa đơn & Chứng từ", {"PO": "KH-33", "Đối tác": "KH C", "_target_id": 3, "_target_kind": "payment"})
        self.assertEqual(st.session_state["_workflow_focus"]["kind"], "payment")
        self.assertEqual(st.session_state["_workflow_focus"]["po"], "KH-33")
        self.assertEqual(st.session_state["_pending_nav"], "Hóa đơn & Chứng từ")

    def test_center_renders_and_opens_one_click_task_without_streamlit_runtime(self):
        class FakeStreamlit:
            def __init__(self):
                self.session_state = {}
                self.calls = []
            def __enter__(self): return self
            def __exit__(self, *exc): return False
            def container(self, **kwargs): return self
            def columns(self, sizes, **kwargs): return [self for _ in (range(sizes) if isinstance(sizes, int) else sizes)]
            def metric(self, *args, **kwargs): self.calls.append(("metric", args))
            def markdown(self, text, **kwargs): self.calls.append(("markdown", text))
            def caption(self, text, **kwargs): pass
            def write(self, text, **kwargs): self.calls.append(("write", text))
            def info(self, text, **kwargs): pass
            def success(self, text, **kwargs): pass
            def warning(self, text, **kwargs): pass
            def error(self, text, **kwargs): pass
            def segmented_control(self, label, options, **kwargs): return kwargs.get("default")
            def text_input(self, label, **kwargs): return ""
            def button(self, label, **kwargs): return kwargs.get("key") == "erp_fix_0"
            def expander(self, *args, **kwargs): return self
            def rerun(self): self.calls.append(("rerun", True))
        st = FakeStreamlit()
        alert = {"not_ordered": [{"PO": "NCC-333", "Đối tác": "SUP", "Hạn": "quá 24h",
                                  "__target_kind": "tracking", "__target_id": 444}]}
        render_control_center(st, {"role": "Giám đốc"}, PAGES, alert, [])
        self.assertEqual(st.session_state["_pending_nav"], "Tracking")
        self.assertEqual(st.session_state["_workflow_focus"]["po"], "NCC-333")
        self.assertTrue(any(t[0] == "rerun" for t in st.calls))
        self.assertTrue(any("Hôm nay cần làm gì" in t[1] for t in st.calls if t[0] == "markdown"))

    def test_file_follow_alerts_group_items_per_po(self):
        rows = [
            {"id": 1, "customer": "KH A", "po_no": "A-100", "deadline": "2026-10-30", "status": "open"},
            {"id": 2, "customer": "KH A", "po_no": "A-100", "deadline": "2026-11-05", "status": "delivered"},
            {"id": 3, "customer": "KH B", "po_no": "B-100", "deadline": "02/11/2026", "status": "open"},
            {"id": 4, "customer": "KH C", "po_no": "C-100", "deadline": "06/11/2026", "status": "open"},
            {"id": 5, "customer": "KH D", "po_no": "D-100", "deadline": "2026-12-31", "status": "open"},
        ]
        found = follow_delivery_alerts(rows, date(2026, 11, 2))
        self.assertEqual([len(found[k]) for k in ("follow_overdue", "follow_today", "follow_soon")], [1, 1, 1])
        self.assertEqual(found["follow_overdue"][0]["PO"], "A-100")
        self.assertEqual(found["follow_overdue"][0]["__target_id"], 1)
        self.assertEqual(found["follow_today"][0]["__target_kind"], "follow")
        self.assertEqual(len(action_queue(found, PAGES)), 3)

    def test_follow_does_not_duplicate_tracking_delivery_alert(self):
        alerts = {
            "overdue": [{"PO": "A-100", "Đối tác": "KH A", "__target_id": 10, "__target_kind": "tracking"}],
            "follow_overdue": [{"PO": "A-100", "Đối tác": "KH A", "__target_id": 11, "__target_kind": "follow"}],
            "follow_today": [{"PO": "B-100", "Đối tác": "KH B", "__target_id": 12, "__target_kind": "follow"}],
        }
        result = action_queue(alerts, PAGES)
        self.assertEqual(len(result), 2)
        self.assertEqual({r["PO"] for r in result}, {"A-100", "B-100"})
        self.assertEqual(next(r for r in result if r["PO"] == "A-100")["_target_kind"], "tracking")

    def test_workflow_restricted_actions_are_not_available_in_two_app_frontends(self):
        repo = Path(__file__).resolve().parents[1]
        py = (repo / "streamlit_app.py").read_text(encoding="utf8")
        ts = (repo / "web/lib/progress.ts").read_text(encoding="utf8")
        self.assertIn('if action != "reschedule":', py)
        self.assertIn('if (action !== "reschedule")', ts)
        self.assertIn('return { reschedule: "Hẹn lại / cập nhật hạn mới" }', ts)
        self.assertNotIn('key="btn_del_act"', py)
        self.assertNotIn('key="btn_del_pay_hist"', py)
        self.assertNotIn('key="dash_po_delete"', py)
        self.assertNotIn('render_dashboard_po_manager(sales_rows,', py)

    def test_navigation_and_mobile_layout_regression(self):
        py = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text()
        self.assertIn('"⋯ Báo cáo, dữ liệu và chức năng khác"', py)
        self.assertIn('workflow_focus_selection("follow",', py)
        self.assertIn('workflow_focus_selection("tracking",', py)
        self.assertIn('workflow_focus_selection("payment",', py)
        self.assertNotIn('edit, track, left, right, manage = st.columns(5)', py)

    def test_navigation_policy_is_role_limited_in_main_source(self):
        path = Path(__file__).resolve().parents[1] / "streamlit_app.py"
        source = path.read_text(encoding="utf8")
        ast.parse(source)
        self.assertIn('"Trung tâm công việc"', source)
        self.assertIn('if _nav == "Trung tâm công việc":', source)
        self.assertIn('st.secrets.get("environment", "production")', source)
        self.assertNotIn('insecure_auto_login_role', source)
        self.assertNotIn('pw == ADMIN_PASS', source)
        self.assertNotIn('Admin (tạm)', source)
        self.assertIn('Không có dữ liệu nào được tự ý bỏ qua', source)
        self.assertIn('po_customers_for_number(', source)


if __name__ == "__main__": unittest.main()
