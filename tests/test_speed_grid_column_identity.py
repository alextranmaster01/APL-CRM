"""An in-flight quote edit must not land in a different column after a rerender."""
import shutil
import subprocess
import pytest

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(not NODE, reason="Node required for Speed Grid JS")


@pytest.mark.parametrize("case", ["inserted", "hidden", "undo", "composition"])
def test_speed_grid_binds_edit_to_column_key(case):
    script = r"""
const assert = require('node:assert/strict');
const Grid = require('./crm_speed_grid_ui/grid.js');
const col = key => ({key, editable:true});
const shape = keys => keys.map(col);
const status = [];
const rows = [{'Item name':'Air valve', 'Specs':'ORIG', 'Tên VAT':'OLD'}];
const g = Object.assign(Object.create(Grid.prototype), {
    o:{rowNumWidth:40, onStatus:m=>status.push(m)}, pool:[], _schedule(){}, _renderHeader(){},
    rows, formulas:{}, pending:new Set(), cols:shape(['Item name','Tên VAT']),
    root:{focus(){}, classList:{remove(){}}}, sel:{r:0,c:1,r2:0,c2:1},
    editor:{r:0,c:1,input:{value:'Van khí nén QA'},caretMode:false},
    undo:[], redo:[], _emitSelect(){}, _reveal(){},
});
const test = process.argv[1];
if (test === 'inserted') {
    g.setColumns(shape(['Item name','Specs','Tên VAT']));
    assert.equal(g.cols[g.sel.c].key, 'Tên VAT');
    g.commitEdit();
    assert.equal(rows[0]['Tên VAT'], 'Van khí nén QA');
    assert.equal(rows[0].Specs, 'ORIG');
} else if (test === 'hidden') {
    g.setColumns(shape(['Item name','Specs']));
    assert.equal(g.editor, null);
    g.commitEdit();
    assert.equal(rows[0].Specs, 'ORIG');
    assert.equal(rows[0]['Tên VAT'], 'OLD');
    assert.ok(status.length);
} else if (test === 'undo') {
    g.commitEdit();
    g.setColumns(shape(['Item name','Specs','Tên VAT']));
    g.doUndo();
    assert.equal(rows[0]['Tên VAT'], 'OLD');
    assert.equal(rows[0].Specs, 'ORIG');
    g.doRedo();
    assert.equal(rows[0]['Tên VAT'], 'Van khí nén QA');
    assert.equal(rows[0].Specs, 'ORIG');
} else {
    for (const key of ['Enter','ArrowRight','Tab']) {
        g._onEditKey({key,isComposing:true,preventDefault(){throw Error('IME key intercepted');}});
        assert.equal(rows[0]['Tên VAT'], 'OLD');
        assert.equal(g.sel.c, 1);
    }
}
"""
    subprocess.run([NODE, "-e", script, case], check=True, timeout=10)
