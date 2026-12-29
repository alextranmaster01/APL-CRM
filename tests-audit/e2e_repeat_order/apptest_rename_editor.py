"""Real Streamlit editor entry for the existing atomic customer-PO rename (RAM DB only)."""
import os, sys, copy
from pathlib import Path
H = Path(__file__).resolve().parent
R = H.parent.parent
sys.path[:0] = [str(H), str(R), str(R / "tests-audit")]
os.chdir(R)
import _ramdb as fake, supabase, seed as SD, rpc_doi_so
supabase.create_client = fake.create_client
client = fake.create_client()
db = client.db
SD.seed(db)
rpc_doi_so.password(db, "qa-only")
from streamlit.testing.v1 import AppTest
from streamlit.proto.WidgetStates_pb2 import WidgetStates
def run_live(a, event):
    # AppTest 1.52 retains stale widgets after st.rerun across fragments.
    # Submit the actual event plus current rename form values, not orphaned widgets.
    states = {event.id: event._widget_state}
    for widgets in (a.text_input, a.checkbox, a.text_area):
        for widget in widgets:
            if widget.key in {"po_final_number", "po_rename_password", "po_rename_confirm", "po_rename_reason"}:
                if widget.id in states:
                    continue
                try:
                    states[widget.id] = widget._widget_state
                except KeyError:
                    pass
    return a._run(WidgetStates(widgets=list(states.values())))
def press(a, key):
    return run_live(a, a.button(key=key).click())
old = "TAM-20261229-A1B2C3"
for r in db["db_customer_orders"]:
    if r["po_number"] == "PO-CU-11": r["po_number"] = old
for r in db["crm_shared_history"]:
    if r["quote_no"] == "PO-CU-11": r["quote_no"] = old
# Only the existing SQL RPC is simulated. All actual UI checks, role checks,
# password validation, preflight, and routing run from the real app source.
calls = []
previous_rpc = client.rpc
columns = (("db_customer_orders", "po_number"), ("crm_shared_history", "quote_no"))
class Rename:
    def __init__(self, args):
        self.args = args
    def execute(self):
        args = self.args
        assert (args["p_customer"], args["p_old"]) == ("KH1", old)
        matches = [(r, col) for table, col in columns for r in db[table]
                   if r.get("customer") == "KH1" and r.get(col) == old]
        assert len(matches) == 6
        calls.append((args["p_dry_run"], args["p_new"]))
        if not args["p_dry_run"]:
            for row, col in matches:
                row[col] = args["p_new"]
        return fake.Res(dict(dry_run=args["p_dry_run"], rows=len(matches), served=False,
                             tables={"db_customer_orders": 3, "crm_shared_history": 3}))

def rpc(name, args=None, **kwargs):
    assert name != "crm_rename_unlinked_stock_po", "Must never rename stock-only"
    return Rename(args) if name == "crm_rename_linked_customer_po_v8" else previous_rpc(name, args, **kwargs)
client.rpc = rpc
before = copy.deepcopy(db["db_customer_orders"])
a = AppTest.from_file("streamlit_app.py", default_timeout=90)
a.secrets["supabase"] = {"url":"http://fake","key":"fake"}
a.secrets["google_oauth"] = {"client_id":"x","client_secret":"x","refresh_token":"x"}
a.query_params["s"] = "tok-audit_gd"
a.session_state["_pending_nav"] = "Quản lý PO"
a.session_state["_po_mode_next"] = "PO khách"
a.session_state["_po_focus_select"] = old
a.run()
assert not a.exception, [str(x.message) for x in a.exception]
press(a, "po_register_edit")
assert not a.exception, [str(x.message) for x in a.exception]
assert tuple(a.session_state["_po_edit_identity"]) == ("KH1", old)
assert any(b.key == "po_editor_rename" for b in a.button), "No direct rename control in saved PO editor"
assert a.selectbox(key="_po_load_entity_sel").value == "OLP"
press(a, "po_editor_rename")
assert not a.exception, [str(x.message) for x in a.exception]
assert any(t.key == "po_final_number" for t in a.text_input)
assert not any(t.key == "po_no_input_val" for t in a.text_input)
assert not any(b.key == "po_make_temporary" for b in a.button)
# A real browser removes the old selectbox while this screen is open.
# Simulate an empty widget on return; the independent snapshot must win.
a.session_state["_po_load_entity_sel"] = ""
a.session_state["_po_load_entity_keep"] = ""
run_live(a, a.text_input(key="po_final_number").set_value("PO-NEW-2912"))
press(a, "po_editor_rename_back")
assert not a.exception, [str(x.message) for x in a.exception]
assert tuple(a.session_state["_po_edit_identity"]) == ("KH1", old)
assert a.text_input(key="po_no_input_val").value == old
assert a.selectbox(key="_po_load_entity_sel").value == "OLP", ("Selected legal entity lost on Back", a.selectbox(key="_po_load_entity_sel").value)
assert all(r["po_number"] != "PO-NEW-2912" for r in db["db_customer_orders"])
print("EDITOR_RENAME_ENTRY_AND_BACK_PASS")
def set_value(key, value, kind="text_input"):
    run_live(a, getattr(a, kind)(key=key).set_value(value))
press(a, "po_editor_rename")
set_value("po_final_number", "PO-DS")
press(a, "po_rename_preview")
assert any("đã là một PO khác" in str(e.value) for e in a.error), ([str(e.value) for e in a.error], calls, a.text_input(key="po_final_number").value)
assert not calls
set_value("po_final_number", "PO-NEW-2912")
press(a, "po_rename_preview")
assert calls == [(True, "PO-NEW-2912")]
set_value("po_rename_password", "wrong")
set_value("po_rename_confirm", True, "checkbox")
press(a, "po_rename_save")
assert any("mật khẩu đúng" in str(e.value) for e in a.error)
assert calls == [(True, "PO-NEW-2912")]
set_value("po_rename_password", "qa-only")
press(a, "po_rename_save")
assert not a.exception, [str(x.message) for x in a.exception]
assert calls == [(True, "PO-NEW-2912"), (False, "PO-NEW-2912")]
expected = copy.deepcopy(before)
for r in expected:
    if r.get("customer") == "KH1" and r.get("po_number") == old:
        r["po_number"] = "PO-NEW-2912"
assert db["db_customer_orders"] == expected, "Only the selected saved PO number may change"
assert not any(r.get("quote_no") == old for r in db["crm_shared_history"])
assert not any(t.key == "po_final_number" for t in a.text_input)
assert any("Đã đổi số PO khách" in str(x.value) and "PO-NEW-2912" in str(x.value) for x in a.success)
print("EDITOR_RENAME_PREVIEW_DUPLICATE_PASSWORD_COMMIT_AND_READBACK_PASS")
