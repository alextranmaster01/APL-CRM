"""V4 Smart Command Center: read-only financial and workflow regression tests.
No browser E2E or database access is implied by these tests.
"""
import pytest
from erp_v4_home import monthly_totals, profit_kpi, actual_target, task_groups, unique_customer_pos
from erp_workflow import action_queue


@pytest.mark.parametrize("case", range(100))
def test_actual_revenue_uses_real_order_month_not_today(case):
    month = case % 12 + 1
    rows = [
        {"order_date": f"2026-{month:02d}-15", "total_price": case + 100},
        {"order_date": None, "total_price": 100000000},
        {"order_date": "2025-01-01", "total_price": 99},
    ]
    months, unknown = monthly_totals(rows, "order_date", "total_price", 2026)
    assert months[month] == case + 100
    assert sum(months.values()) == case + 100
    assert unknown == 1


@pytest.mark.parametrize("case", range(100))
def test_profit_margin_same_evidence_scope(case):
    price = 1000 + case
    profit = 250 + case
    rows = [
        {"date": "2026-11-03", "profit_vnd": profit, "total_price_vnd": price},
        {"date": None, "profit_vnd": 9000, "total_price_vnd": 10000},
        {"date": "2026-11-03", "profit_vnd": 9999, "total_price_vnd": 0},
        {"date": "2026-11-03", "profit_vnd": None, "total_price_vnd": 999},
    ]
    found, margin, n = profit_kpi(rows, 2026, 11)
    assert n == 1 and found == profit
    assert abs(margin - (profit / price * 100)) < 1e-12


@pytest.mark.parametrize("case", range(100))
def test_target_is_only_explicit_month_not_forecast(case):
    month = case % 12 + 1
    rows = [{"year": 2026, "month": 0, "target_vnd": 120000},
            {"year": 2026, "month": month, "target_vnd": 1000 + case},
            {"year": 2025, "month": month, "target_vnd": 5000}]
    target = actual_target(rows, 2026)
    assert target == {month: 1000 + case}


@pytest.mark.parametrize("case", range(100))
def test_customer_po_identity_is_composite(case):
    po = f"PO-{case:05d}"
    rows = [{"customer": "A", "po_number": po, "item_code": "1"},
            {"customer": "A", "po_number": po, "item_code": "2"},
            {"customer": "B", "po_number": po, "item_code": "3"},
            {"customer": "", "po_number": po, "item_code": "4"}]
    assert unique_customer_pos(rows) == 2


@pytest.mark.parametrize("case", range(100))
def test_priority_groups_preserve_action_identity(case):
    po = f"PO-{case}"
    alerts = {"follow_today": [{"PO": po, "Đối tác": "A"}],
              "follow_overdue": [{"PO": po, "Đối tác": "B"}],
              "due_soon": [{"PO": po + "X", "Đối tác": "A"}]}
    actions = action_queue(alerts, {"Tracking", "Hóa đơn & Chứng từ"})
    groups = task_groups(actions)
    assert len(groups["Hôm nay"]) == 1
    assert len(groups["Quá hạn / khẩn"]) == 1
    assert len(groups["Sắp đến hạn"]) == 1
    assert sorted((a["PO"], a["Đối tác"]) for a in actions) == sorted(
        [(po, "A"), (po, "B"), (po+"X", "A")])


def test_v4_is_read_only_and_does_not_invent_forecast():
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "erp_v4_home.py").read_text(encoding="utf-8")
    for operation in ("db_insert(", "db_update(", "db_delete(", ".insert(", ".update(", ".delete(", ".rpc("):
        assert operation not in src
    assert "Forecast" not in src.split("def render_v4_home(", 1)[1]   # 14/11: không bịa Forecast, bỏ cả chú thích thừa
    assert "Cash Gap 30 ngày" in src
    assert "cash_flow" not in src


def test_v4_paint_must_resolve_from_original_zip_only():
    """V4 may change geometry but must not invent a new theme or chart color."""
    import re
    from pathlib import Path
    from streamlit_glass_theme import STAGING_GLASS_CSS
    from erp_v4_home import _approved_color
    root = Path(__file__).resolve().parents[1]
    style = (root / "erp_v4_style.py").read_text(encoding="utf-8")
    from test_v4_concept_fidelity import _strip_approved
    r1 = _strip_approved(style.split("R1 / HARMONIZED OVERVIEW", 1)[1])
    assert not re.findall(r"#[0-9A-Fa-f]{3,8}\b", r1)
    tokens = set(re.findall(r"var\((--sti-[a-z-]+)\)", style))
    source_tokens = set(re.findall(r"(--sti-[a-z-]+):", STAGING_GLASS_CSS))
    assert tokens and tokens.issubset(source_tokens)
    assert _approved_color("cyan") == "#58D5FF"
    assert _approved_color("electric") == "#2F9BFF"
    assert _approved_color("gold") == "#F4C46A"
    assert "st.html(STAGING_GLASS_CSS)" in (root / "streamlit_app.py").read_text(encoding="utf-8")


@pytest.mark.parametrize("case", range(100))
def test_click_v4_alert_opens_exact_po_on_correct_paginated_page(case):
    from erp_v4_home import _open_detail
    from erp_alert_ui import identity, PAGE_SIZE
    from erp_workflow import action_queue
    customer = "CUSTOMER-" + str(case)
    alerts = {"follow_overdue": [
        {"PO": f"PO-{i:04d}", "Đối tác": customer, "__target_kind": "follow", "__target_id": i}
        for i in range(30)]}
    actions = action_queue(alerts, {"Tracking"})
    item = actions[case % 30]
    class Fake:
        def __init__(self):
            self.session_state = {"erp_find_task": "old-filter"}
            self.reruns = 0
        def rerun(self):
            self.reruns += 1
    st = Fake()
    _open_detail(st, item, actions)
    # An alert must open the exact owner with the same immutable PO identity.
    assert st.session_state["_pending_nav"] == "Tracking"
    assert st.session_state["_workflow_focus"]["po"] == item["PO"]
    assert st.session_state["_workflow_focus"]["customer"] == item["Đối tác"]
    assert st.session_state["_workflow_focus"]["kind"] == "follow"
    assert st.session_state["_workflow_focus"]["group"] == "follow_overdue"
    assert "_v4_drill" not in st.session_state
    assert st.reruns == 1
