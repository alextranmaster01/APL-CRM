"""23/12 anh Alex: nhập liệu bị nhảy sang ô khác. Gõ / dán / bảng vẽ lại giữa chừng: dữ liệu phải ở đúng ô, đúng dòng."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(not NODE, reason="Node required for Speed Grid JS")

GRID = r"""
const assert = require('node:assert/strict');
const Grid = require('./crm_speed_grid_ui/grid.js');
const COLS = ['Item code','Item name','Specs','Original / Copy','Supplier','English','Qty'];
function make(rows, sel) {
  return Object.assign(Object.create(Grid.prototype), {
    o:{rowNumWidth:40, headerHeight:36, dynamic:true}, pool:[], _schedule(){}, _emitSelect(){}, _reveal(){}, _flash(m){ this.msg = m; },
    rows, live:{}, formulas:{}, pending:new Set(), undo:[], redo:[], editor:null, copyRange:null,
    cols:COLS.map(key => ({key, type:'text', editable:true, aux:key === 'Original / Copy'})),
    root:{focus(){}, classList:{remove(){}, add(){}}}, sel:{r:0,c:0,r2:0,c2:0,...sel},
  });
}
const paste = (g, t) => g._onPaste({preventDefault(){}, clipboardData:{getData:() => t}});
const vals = r => COLS.map(k => r[k] ?? '');
"""


def node(script):
    subprocess.run([NODE, "-e", GRID + script], cwd=ROOT, check=True, timeout=20)


def test_excel_cell_with_line_break_stays_in_one_cell():
    node(r"""
const g = make([{},{},{}]);
paste(g, 'A1\t"O-Ring\nVòng đệm"\tDN20\r\nA2\t"Ống 3/4""\nđen"\t3/4"\r\nA3\t"DN20"\tx\r\n');
assert.equal(g.rows.length, 3);
assert.deepEqual(g.rows.map(r => vals(r).slice(0, 3)),
  [['A1','O-Ring\nVòng đệm','DN20'], ['A2','Ống 3/4"\nđen','3/4"'], ['A3','"DN20"','x']]);
assert.deepEqual(Grid.parseTsv('a\t\r\n\tb'), [['a',''],['','b']]);
assert.deepEqual(Grid.parseTsv('a\r\n\r\nb\r\n'), [['a'],[''],['b']]);
""")


def test_external_block_skips_origin_column():
    node(r"""
let g = make([{},{}]);
paste(g, 'A1\tVan\tDN20\tSMC\tValve\t5\r\nA2\tVan2\tDN25\t\tValve2\t6\r\n');
assert.deepEqual(g.rows.map(vals), [['A1','Van','DN20','','SMC','Valve','5'], ['A2','Van2','DN25','','','Valve2','6']]);
assert.equal(g.sel.c2, 6);
g = make([{},{}]);                                        // file có cột nhãn: giữ nguyên
paste(g, 'A1\tVan\tDN20\tCopy\tSMC\r\nA2\tVan2\tDN25\tHàng hãng\tOMRON\r\n');
assert.deepEqual(g.rows.map(r => vals(r).slice(3, 5)), [['Copy','SMC'], ['Hàng hãng','OMRON']]);
g = make([{},{}], {c:3, c2:3});                            // dán thẳng vào cột nhãn
paste(g, 'Copy\r\nOriginal\r\n');
assert.deepEqual(g.rows.map(r => r['Original / Copy']), ['Copy','Original']);
""")


def test_copy_inside_grid_keeps_columns_and_line_breaks():
    node(r"""
const g = make([{'Item name':'O-Ring\nVòng đệm', Specs:'DN20', Supplier:'SMC'}, {}], {c:1, c2:4});
let text; g._onCopy({preventDefault(){}, clipboardData:{setData:(_, t) => { text = t; }}}, false);
g.sel = {r:1, c:1, r2:1, c2:1}; paste(g, text);
assert.equal(g.rows.length, 2);
assert.deepEqual(vals(g.rows[1]).slice(1, 5), ['O-Ring\nVòng đệm','DN20','','SMC']);
""")


def test_open_editor_follows_its_row():
    node(r"""
const A = {__row_id:'a','Item code':'A'}, B = {__row_id:'b','Item code':'B'}, C = {__row_id:'c','Item code':'C'};
const edit = g => { g.editor = {r:1, c:1, input:{value:'tên của B', isConnected:false}}; };
let g = make([A, B, C], {r:1, r2:1, c:1, c2:1}); edit(g);
let next = [{...B}, {...C}];                               // dòng A vừa bị xoá
g.setRows(next, null, null, r => ({1:0, 2:1})[r]); g.commitEdit();
assert.deepEqual(next.map(r => r['Item name']), ['tên của B', undefined]);
assert.equal(g.sel.r, 0);
g = make([A, B, C], {r:1, r2:1, c:1, c2:1}); edit(g);
next = [{...A}, {...C}];                                   // chính dòng đang sửa bị xoá: không ghi sang dòng khác
g.setRows(next, null, null, r => ({0:0, 2:1})[r]);
assert.equal(g.editor, null); assert.ok(g.msg);
assert.deepEqual(next.map(r => r['Item name']), [undefined, undefined]);
""")


def new_base(body):
    html = (ROOT / "crm_speed_grid_ui/index.html").read_text(encoding="utf-8")
    fn = re.search(r"^function newBase\(\) \{[\s\S]+?^\}", html, re.M).group(0)
    node("""
let args, widget, baseLen, edited, added, log, liveSig, saved = 0, grid;
const saveLog = () => { saved++; }, restoreCursor = () => {};
""" + fn + body)


def test_rebuild_keeps_typed_cells_and_cursor_on_the_same_row():
    new_base(r"""
// 3 dòng trống; gõ dòng 2 (server đã nhận mã hàng, bỏ dòng trống 1) rồi gõ tiếp Specs trước khi bảng vẽ lại
grid = make([{}, {'Item code':'BB', Specs:'DN50'}, {}], {r:1, r2:1, c:4, c2:4});
widget = 'w0'; log = [{seq:1,w:'w0',p:1,rid:null,key:'Item code',v:'BB'}, {seq:2,w:'w0',p:1,rid:null,key:'Specs',v:'DN50'}];
args = {widget:'w1', ack:1, dynamic:true, rows:[{__row_id:'x','Item code':'BB'}, {}, {}], prev:{widget:'w0', ids:{1:'x'}}};
newBase();
assert.deepEqual(grid.rows.map(r => [r['Item code'], r.Specs]), [['BB','DN50'], [undefined,undefined], [undefined,undefined]]);
assert.equal(grid.sel.r, 0);
""")


def test_rebuild_puts_fast_typed_new_rows_without_gaps():
    new_base(r"""
const mk = c => ({'Item code':c});
grid = make([mk('C0'), mk('C1'), mk('C2'), mk('C3'), mk('C4')], {r:5, r2:5});
grid.editor = {r:5, c:0, input:{value:'C5', isConnected:false}};
widget = 'w0'; log = [1,2,3,4].map(i => ({seq:i+1,w:'w0',p:i,rid:null,key:'Item code',v:'C'+i}));
args = {widget:'w1', ack:1, dynamic:true, rows:[{__row_id:'x','Item code':'C0'}, {}, {}], prev:{widget:'w0', ids:{0:'x'}}};
newBase(); grid.commitEdit();
assert.deepEqual(grid.rows.map(r => r['Item code']), ['C0','C1','C2','C3','C4','C5']);
""")


def test_log_of_another_session_is_not_replayed():
    html = (ROOT / "crm_speed_grid_ui/index.html").read_text(encoding="utf-8")
    fn = re.search(r"^function loadLog\(\) \{[\s\S]+?^\}", html, re.M).group(0)
    node("""
let args = {editor:{writer:'moi'}}, log = [], seq = 0;
const LOG_KEY = () => 'k', sessionStorage = {getItem:() => JSON.stringify([{seq:5,s:'cu',key:'a'},{seq:7,s:'moi',key:'b'}])};
""" + fn + """
loadLog(); assert.deepEqual(log.map(e => e.key), ['b']); assert.equal(seq, 7);
""")
