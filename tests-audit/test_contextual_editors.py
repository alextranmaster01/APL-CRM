"""Check viewing and editing as distinct Streamlit interactions, using RAM data."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def test_view_and_edit_flows():
    result = subprocess.run(
        [sys.executable, str(Path(__file__).resolve())],
        cwd=ROOT,
        capture_output=True,
        encoding="utf-8",
        env={**os.environ, "STREAMLIT_LOGGER_LEVEL": "error"},
        timeout=240,
    )
    assert result.returncode == 0, result.stdout[-4000:] + result.stderr[-8000:]


def run_app_test():
    import pandas as pd
    import supabase
    from streamlit.testing.v1 import AppTest

    import _ramdb

    sys.path.insert(0, str(ROOT))
    supabase.create_client = _ramdb.create_client
    client = _ramdb.create_client()
    db = client.db
    rpc = client.rpc
    password = "pcda-fixture"
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), b"fixture", 1).hex()
    next(user for user in db["crm_users"] if user["username"] == "audit_gd")["pw_hash"] = f"pbkdf2$1$fixture${digest}"

    class TrashRequest:
        def __init__(self, args):
            self.args = args

        def execute(self):
            args = self.args
            identity = (args["p_customer"], args["p_quote_no"], args["p_quote_date"])
            markers = db.setdefault("crm_quote_revision_trash", [])
            if args["p_trash"]:
                markers.append(dict(zip(("customer", "quote_no", "quote_date"), identity),
                                    archived_by=args["p_actor"], archived_at="2026-11-20"))
            else:
                markers.clear()
            return _ramdb.Res(True)

    client.rpc = lambda name, args=None, **kw: (
        TrashRequest(args) if name == "crm_set_quote_revision_trash" else rpc(name, args, **kw)
    )
    db["crm_customers"] = [{"id": 501, "short_name": "FIXTURE", "cust_code": "FIX"}]
    quote_no = "APL-FIXTURE-20261120-R1"
    date = "2026-11-20"
    detail = {"Item code": "PART-1", "Item name": "Part One", "Specs": "S1", "Q'ty": 2,
              "Buying price(VND)": 100, "AP price(VND)": 150, "Unit price(VND)": 200}
    db["crm_quotations_log"] = [{
        "id": 601, "winrate_row_id": 601, "history_id": "fixture", "date": date,
        "quote_no": quote_no, "customer": "FIXTURE", "item_code": "PART-1", "item_name": "Part One",
        "qty": 2, "total_price_vnd": 400,
        "config_data": json.dumps({"entity": "APL", "quote_type": "service", "params": {"end": 5}, "full_data": [detail]}),
    }]

    def start(page, role="gd"):
        app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=45)
        app.secrets["supabase"] = {"url": "http://fake", "key": "fake"}
        app.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
        app.query_params["s"] = f"tok-audit_{role}"
        app.session_state["_pending_nav"] = page
        return check(app.run())

    def check(app):
        assert not app.exception, [exc.message for exc in app.exception]
        return app

    def keys(widgets):
        return {widget.key for widget in widgets}

    quote = start("Báo giá")
    assert "q_entity" in keys(quote.selectbox)
    draft = pd.DataFrame([{"Item code": "DRAFT", "Q'ty": 1}])
    quote.session_state["quote_df"] = draft
    _ramdb.WRITES.clear()
    check(quote.button(key="tool_q_hist").click().run())
    assert {"q_entity", "q_cust", "input_vat"}.isdisjoint(keys(quote.selectbox))
    assert "q_input_source" not in keys(quote.radio)
    assert "q_no" not in keys(quote.text_input)
    assert not any(button.label == "✏️ Sửa báo giá" for button in quote.button)
    selection = f"{date} | FIXTURE | Quote: {quote_no}"
    # AppTest cannot generate a dataframe select event. Supply the state set by its callback.
    quote.session_state["qh_sel"] = selection
    check(quote.run())
    assert "q_entity" not in keys(quote.selectbox)
    assert quote.session_state["quote_df"].equals(draft)
    assert not any(table in ("crm_quotations_log", "crm_quote_drafts") for _, table, _ in _ramdb.WRITES)
    original = list(db["crm_quotations_log"])
    check(quote.button(key=f"qh_trash_{selection}").click().run())
    assert not db["crm_quote_revision_trash"]
    check(quote.text_input(key=f"qh_trash_pw_{selection}").input(password).run())
    check(quote.button(key=f"qh_trash_{selection}").click().run())
    assert "qh_edit_" + selection not in keys(quote.button)
    assert db["crm_quotations_log"] == original
    identity = ("FIXTURE", quote_no, date)
    restored = start("Báo giá")
    check(restored.button(key="tool_q_hist").click().run())
    check(restored.selectbox(key="qh_restore_selection").select(identity).run())
    check(restored.text_input(key=f"qh_restore_pw_{identity!r}").input(password).run())
    check(restored.button(key="qh_restore_confirm").click().run())
    assert not db["crm_quote_revision_trash"]
    assert db["crm_quotations_log"] == original
    quote = start("Báo giá")
    check(quote.button(key="tool_q_hist").click().run())
    quote.session_state["qh_sel"] = selection
    check(quote.run())
    po_field = f"qh_pono_{selection}"
    assert po_field not in keys(quote.text_input)
    check(quote.toggle(key=f"qh_po_actions_{selection}").set_value(True).run())
    assert po_field in keys(quote.text_input)
    check(quote.button(key=f"qh_edit_{selection}").click().run())
    assert "q_entity" in keys(quote.selectbox)
    assert quote.radio(key="quote_mode").value == "🔧 SỬA CHỮA & DỊCH VỤ"
    assert quote.text_input(key="q_no").value == quote_no
    assert quote.session_state["quote_df"]["Item code"].tolist() == ["PART-1"]
    assert "toggle_panel_q" not in keys(quote.button)

    po = start("Quản lý PO")
    assert "po_no_input_val" not in keys(po.text_input)
    check(po.button(key="open_po_editor").click().run())
    check(po.text_input(key="po_no_input_val").input("PO-DRAFT").run())
    check(po.button(key="close_po_editor").click().run())
    assert "po_no_input_val" not in keys(po.text_input)
    check(po.button(key="open_po_editor").click().run())
    assert po.text_input(key="po_no_input_val").value == "PO-DRAFT"

    for page, toggle in (("Kho hàng", "inv_edit_mode"), ("Master data", "sku_edit_mode"),
                         ("Người dùng", "users_edit_mode")):
        assert toggle in keys(start(page).toggle), page
    for page in ("Trung tâm công việc", "Việc hôm nay", "Dashboard", "Dự án", "Tracking",
                 "Giao nhận & sửa chữa", "Hóa đơn & Chứng từ", "Chi phí"):
        assert start(page).session_state["main_nav"] == page, page
    assert start("Issue", role="admin").session_state["main_nav"] == "Issue"


if __name__ == "__main__":
    run_app_test()
