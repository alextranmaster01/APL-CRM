"""Changing quotation view must commit the active cell in the same message."""
from pathlib import Path
import shutil
import subprocess

import pytest

NODE = shutil.which("node")
ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not NODE, reason="Node required for Speed Grid JS")
def test_quote_view_and_pending_edit_are_one_message():
    script = r"""
const fs = require("node:fs"), vm = require("node:vm"), assert = require("node:assert/strict");
const html = fs.readFileSync("crm_speed_grid_ui/index.html", "utf8");
const logic = html.match(/^function requestQuoteView\(mode\) \{[\s\S]+?^\}/m);
assert.ok(logic, "quotation view must have an atomic commit handler");
const posts = [], notices = [];
let edits = {};
const sender = {
  editor: {composing: false},
  commitEdit() {
    edits["0"] = {"Tên VAT":"Van khí nén thử"};
    if (!ctx.switchingView) posts.push({delta: edits});
    this.editor = null;
  },
};
const ctx = vm.createContext({
  args:{quote_view:"Gọn"}, grid:sender, switchingView:false,
  widget:"w0", quoteViewScope:()=>"", setPendingView:()=>{},
  post:mode=>posts.push({mode,delta:structuredClone(edits)}),
  flash:m=>notices.push(m),
});
vm.runInContext(logic[0], ctx);
ctx.requestQuoteView("Đủ cột");
assert.deepEqual(posts, [{mode:"Đủ cột", delta:{"0":{"Tên VAT":"Van khí nén thử"}}}]);
assert.equal(ctx.switchingView, false);
sender.editor={composing:true};
ctx.requestQuoteView("Chi phí");
assert.equal(posts.length, 1);
assert.ok(notices.length);
sender.editor={composing:false};
sender.commitEdit=()=>false;
ctx.requestQuoteView("Chi phí");
assert.equal(posts.length, 1);
assert.equal(ctx.switchingView, false);
sender.editor=null;
ctx.requestQuoteView("Gọn");
ctx.requestQuoteView("Unknown");
assert.equal(posts.length, 1);
ctx.requestQuoteView("Chi phí");
assert.equal(posts.length, 2);
assert.equal(posts[1].mode, "Chi phí");
"""
    subprocess.run([NODE, "-e", script], cwd=ROOT, check=True, timeout=10)


def test_server_applies_pending_delta_before_rebuilding_columns():
    import ast
    from types import SimpleNamespace

    path = ROOT / "streamlit_tab_quote.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    fn = next((n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "on_speed_change"), None)
    assert fn is not None
    from hashlib import sha256

    class EmptyFrame:
        columns = ()

        def __contains__(self, key):
            return key in self.columns

        def __len__(self):
            return 0

    class State(dict):
        __getattr__ = dict.__getitem__
        __setattr__ = dict.__setitem__

    delta = {"edited_rows": {"0": {"Tên VAT": "Van khí nén thử"}}, "added_rows": []}
    state = State(quote_df=EmptyFrame(), q_view_mode="Gọn", q_full_cols=False, q_line_costs=False)
    seen = []
    env = {
        "st": SimpleNamespace(session_state=state),
        "speed_key": "speed",
        "grid_widget": "current",
        "grid_base": EmptyFrame(),
        "on_grid_change": lambda: seen.append((state["current"], state.q_full_cols)),
        "_q_view_modes": {"Gọn": (False, False), "Chi phí": (False, True), "Đủ cột": (True, True)},
        "safe_str": str,
        "sha256": sha256,
    }
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(path), "exec"), env)
    state["speed"] = {"widget": "stale", "delta": delta, "seq": 17, "quote_view": "Đủ cột"}
    env["on_speed_change"]()
    assert seen == [] and not state.q_full_cols
    state["speed"]["widget"] = "current"
    env["on_speed_change"]()
    assert seen == [(delta, False)]
    assert state.q_full_cols and state.q_line_costs
    assert state["_quote_grid_refresh"] and state["_quote_speed_ack"] == 17
    assert "current" not in state


@pytest.mark.skipif(not NODE, reason="Node required for Speed Grid JS")
def test_retry_view_once_only_in_the_same_draft_after_rebuild():
    script = r"""
const fs=require("node:fs"), vm=require("node:vm"), assert=require("node:assert/strict");
const source=fs.readFileSync("crm_speed_grid_ui/index.html","utf8");
const helpers=source.match(/^const VIEW_PENDING_KEY = [\s\S]+?(?=^function requestQuoteView)/m);
assert.ok(helpers, "pending mode must survive a widget rebuild");
let value=null;
const storage={getItem(){return value;},setItem(_,v){value=v;},removeItem(){value=null;}};
const ctx=vm.createContext({sessionStorage:storage,args:{scope:"user-a",editor:{draft:"draft-a"},widget:"w0",quote_view:"Gọn"}});
vm.runInContext(helpers[0],ctx);
const original={scope:ctx.quoteViewScope(),mode:"Đủ cột",widget:"w0",retries:1,until:Date.now()+10000};
ctx.setPendingView(original);
assert.equal(ctx.pendingViewForRender(),null);
ctx.args.widget="w1";
assert.equal(ctx.pendingViewForRender().mode,"Đủ cột");
ctx.setPendingView({...original,widget:"w1",retries:0});
ctx.args.widget="w2";
assert.equal(ctx.pendingViewForRender(),null);
ctx.setPendingView(original);
ctx.args.editor={draft:"draft-b"};
assert.equal(ctx.pendingViewForRender(),null);
assert.equal(value,null);
ctx.args.editor={draft:"draft-a"};
ctx.setPendingView({...original,until:Date.now()-1});
assert.equal(ctx.pendingViewForRender(),null);
assert.equal(value,null);
ctx.setPendingView(original);
ctx.args.quote_view="Đủ cột";
assert.equal(ctx.pendingViewForRender(),null);
assert.equal(value,null);
"""
    subprocess.run([NODE, "-e", script], cwd=ROOT, check=True, timeout=10)
