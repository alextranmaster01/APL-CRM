"""Execute the actual GitHub UI save/export blocks against an in-memory DB."""
import ast
import copy
import io
import json
import os
import re
import time
import unicodedata
from datetime import datetime
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import Mock
import pandas as pd
import numpy as np
import pytest

SOURCE = Path(os.environ.get('TOREX_SOURCE', str(Path(__file__).resolve().parents[1] / 'streamlit_app.py')))
TREE = ast.parse('\n'.join(_p.read_text(encoding='utf-8') for _p in [SOURCE, *sorted(SOURCE.parent.glob('streamlit_tab_*.py'))]))

def node_with(text, kind=ast.If):
    return next(n for n in ast.walk(TREE) if isinstance(n, kind) and text in ast.unparse(n.test if kind is ast.If else n))

def run(node, ns):
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(SOURCE), 'exec'), ns)

class State(dict):
    __getattr__ = dict.__getitem__
    __setattr__ = dict.__setitem__

class Rerun(BaseException):
    pass

@pytest.fixture
def flow():
    import quote_approval as QA
    ns = dict(pd=pd, np=np, re=re, json=json, io=io, time=time, datetime=datetime,
        unicodedata=unicodedata, QA=QA, CIT_DEFAULT=20., NONDEDUCT_DEFAULT=['GAP','End user','Buyer'],
        CAT_COL='Loại hàng', TAX_PCT_COL='Thuế NK %', vn_now=datetime.now)
    ns.update(_NULL_STR=frozenset(('nan','none','null','nat','')), _NORM_KEY_MEMO={})
    for node in TREE.body:
        if isinstance(node, ast.Assign):
            try:
                value = ast.literal_eval(node.value)
                for target in node.targets:
                    if isinstance(target, ast.Name): ns[target.id] = value
            except (ValueError, TypeError): pass
    selected = {'safe_str','parse_number','to_float','norm_key','safe_fname','quote_line_junk',
        'quote_ap_missing','line_param','local_parse_money','clean_number_for_db','is_true',
        'quote_base','quote_rev_num','quote_export_stem','quote_content_sig','plan_quote_save','filter_quote_hist',
        '_QuoteUnchanged','_QuoteNoTaken','quote_nego_save','quote_has_input_errors'}
    for node in ast.walk(TREE):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in selected:
            node = copy.deepcopy(node)
            node.decorator_list = []
            try: run(node, ns)
            except (NameError, AttributeError): pass
    state = State(quote_df=pd.DataFrame([{'Item code':'TOREX-TEST', 'Item name':'Test item', 'Specs':'S', "Q'ty":2,
        'Unit price(VND)':100000, 'Total price(VND)':200000, 'Buying price(VND)':50000, 'Profit(VND)':100000}]))
    db = []
    events = []
    st = Mock(session_state=state)
    st.rerun.side_effect = Rerun
    button = Mock()
    button.button.return_value = False
    def insert(table, rows):
        assert table == 'crm_quotations_log'
        db.extend(copy.deepcopy(rows)); events.append('db_saved')
    def upload(*args):
        events.append('drive_history'); return ('test-folder', None)
    ns['rerun_local'] = lambda st: st.rerun()   # 20/11: app import rerun_local trong _render(); test chạy node rời nên phải nạp
    ns.update(st=st, c_sv=button, c_exp=button, cust_name='TOREX', customer_code='TOREX',
        quote_no='QUOTE_TOREX-Panel check-R1', _q_other_cust=[], _me='test', params={}, nondeduct=[],
        is_service=False, entity='APL', warranty='', q_input_source='', _q_auto=True, _q_then_export=True,
        target_columns=("Loại giá target", "Giá target (USD)"),
        _quote_save_lock=nullcontext, _read_table=lambda t: copy.deepcopy(db), quote_log_rows=lambda q, **kw: copy.deepcopy(db), db_insert=insert,
        _bump=Mock(), clear_data_cache=Mock(),
        customs_save=Mock(), learn_aliases=Mock(return_value=0), upload_to_drive_structured=upload,
        delete_draft=Mock(), qa_cfg=lambda: {'enabled':False},
        _q_save_stock=lambda rows, qno: (0, []), _q_stock_msg=lambda n, miss: '')   # 16/11: lưu giá Kho test riêng ở e2e_luu_bg_kho
    return ns, db, events

SAVE = node_with('LƯU LỊCH SỬ (QUAN TRỌNG)')
EXPORT = node_with('XUẤT BÁO GIÁ (Excel)')
INPUT_ERRORS = node_with('quote_input_errors = quote_has_input_errors(', ast.Assign)

def run_quote_action(node, ns):
    run(INPUT_ERRORS, ns)
    run(node, ns)

def save(ns):
    try: run_quote_action(SAVE, ns)
    except Rerun: pass

def test_export_button_requests_save_before_export(flow):
    ns, db, events = flow
    ns['c_exp'].button.return_value = True
    run_quote_action(EXPORT, ns)
    state = ns['st'].session_state
    assert state['_q_autosave'] and state['_q_export_next']
    assert not state.get('_q_export_go') and not db and not events

def test_latest_invalid_grid_value_blocks_save_and_export(flow):
    ns, db, events = flow
    ns['st'].session_state.quote_df.loc[0, "Q'ty"] = 0
    ns['c_exp'].button.return_value = True
    run_quote_action(EXPORT, ns)
    save(ns)
    assert not ns['st'].session_state.get('_q_autosave')
    assert not ns['st'].session_state.get('_q_export_go')
    assert not db and not events

def test_first_export_saves_and_is_visible_in_history(flow):
    ns, db, events = flow
    save(ns)
    assert len(db) == 1, ns['st'].error.call_args_list
    assert events == ['db_saved', 'drive_history']
    assert ns['st'].session_state['_q_export_go']
    history = ns['filter_quote_hist'](pd.DataFrame(db), cust='TOREX')
    assert len(history) == 1 and history.iloc[0]['quote_no'] == ns['quote_no']

def test_export_unchanged_does_not_duplicate(flow):
    ns, db, events = flow
    save(ns)
    ns['st'].session_state.pop('_q_export_go', None)
    save(ns)
    assert len(db) == 1 and ns['st'].session_state['_q_export_go']

@pytest.mark.parametrize('field,value', [
    ('Unit price(VND)', 110000), ('Leadtime', '6WKS'), ('Loại hàng', 'Machine'),
])
def test_changed_quote_creates_next_revision(flow, field, value):
    ns, db, events = flow
    save(ns)
    assert db[0]['quote_no'] == 'QUOTE_TOREX-Panel check-R1'
    ns['st'].session_state.pop('_q_export_go')
    ns['st'].session_state.quote_df.loc[0, field] = value
    save(ns)
    assert len(db) == 2
    assert db[1]['quote_no'] == 'QUOTE_TOREX-Panel check-R2'
    assert ns['st'].session_state['_q_export_go'] == 'QUOTE_TOREX-Panel check-R2'


def test_db_failure_blocks_export(flow):
    ns, db, events = flow
    ns['db_insert'] = Mock(side_effect=ConnectionError('test DB unavailable'))
    save(ns)
    assert not db and not events
    assert not ns['st'].session_state.get('_q_export_go')
    assert 'test DB unavailable' in str(ns['st'].error.call_args_list)

def test_fresh_database_customer_conflict_blocks_export(flow):
    ns, db, events = flow
    ns['quote_log_rows'] = lambda q, **kw: [{'customer':'OTHER', 'quote_no':ns['quote_no'], 'history_id':'saved'}]
    save(ns)
    assert not db and not events and not ns['st'].session_state.get('_q_export_go')
    assert ns['st'].error.called

def test_empty_lines_cannot_be_saved_or_exported(flow):
    ns, db, events = flow
    ns['st'].session_state.quote_df = pd.DataFrame([{'Item code':'', 'Item name':'', 'Specs':'', "Q'ty":1}])
    save(ns)
    assert not db and not events and not ns['st'].session_state.get('_q_export_go')
    assert ns['st'].error.called

def test_pending_approval_still_blocks_customer_export(flow):
    ns, db, events = flow
    save(ns)
    ns.update(CURRENT_USER={'role':'Sales'}, qa_approvals=lambda: [],
        qa_cfg=lambda: {'enabled':True, 'min_pct':90, 'scope':'total'}, qa_block_msg=lambda *a:'approval required')
    ns['build_quote_workbook'] = Mock()
    run(node_with("export_number = st.session_state.pop('_q_export_go', '')", ast.Assign), ns)
    run(next(node for node in ast.walk(TREE) if isinstance(node, ast.If)
             and isinstance(node.test, ast.Name) and node.test.id == 'export_number'), ns)
    ns['build_quote_workbook'].assert_not_called()
    assert events == ['db_saved','drive_history']
    assert ns['st'].error.called

def test_next_run_exports_file_only_after_saved_history(flow):
    ns, db, events = flow
    save(ns)
    ns.update(CURRENT_USER={'role':'Admin'}, qa_approvals=lambda: [], xlsx_to_pdf=lambda data: b'pdf')
    workbook = Mock()
    workbook.save.side_effect = lambda out: out.write(b'xlsx-test')
    ns['build_quote_workbook'] = lambda df, number: (workbook, 'test template')
    ns['st'].spinner.return_value = nullcontext()
    ns['st'].columns.side_effect = lambda n, **kw: [ns['st']] * (n if isinstance(n, int) else len(n))   # 26/11 (#419-#421): 3 nút xuất chia 3 cột
    run(node_with("export_number = st.session_state.pop('_q_export_go', '')", ast.Assign), ns)
    run(next(node for node in ast.walk(TREE) if isinstance(node, ast.If)
             and isinstance(node.test, ast.Name) and node.test.id == 'export_number'), ns)
    assert events == ['db_saved', 'drive_history', 'drive_history', 'drive_history'], ns['st'].error.call_args_list
    assert [call.kwargs['file_name'] for call in ns['st'].download_button.call_args_list] == [
        'QUOTE_TOREX-Panel check-R1.xlsx', 'QUOTE_TOREX-Panel check-R1.pdf',
    ]
    assert not ns['st'].session_state.get('_q_export_go')

def test_open_history_preserves_toolbar_container():
    # 20/11 (0b44267): thanh công cụ soạn BG = popover `_q_more` ("⋯ Thao tác khác"); mở Lịch sử thì return sớm,
    # nên tên thanh không được bị gán lại (lỗi cũ: _qa = qa_cfg() đè container) và nút phải gắn đúng popover.
    tree = TREE
    header = next(n for n in ast.walk(tree) if isinstance(n, ast.Assign)
        and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute)
        and n.value.func.attr == 'popover' and any(isinstance(t, ast.Name) and t.id == '_q_more' for t in n.targets))
    assigns = [n for n in ast.walk(tree) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '_q_more' for t in n.targets)]
    assert assigns == [header], 'thanh công cụ _q_more bị gán lại'
    button = next(n for n in ast.walk(tree) if isinstance(n, ast.If)
        and isinstance(n.test, ast.Call) and isinstance(n.test.func, ast.Attribute)
        and n.test.func.attr == 'button' and n.test.args and isinstance(n.test.args[0],ast.Constant)
        and n.test.args[0].value == '🔢 Số tự động')
    assert isinstance(n := button.test.func.value, ast.Name) and n.id == '_q_more'
    toolbar = Mock(); toolbar.button.return_value = False
    ns = {'st': Mock()}
    ns['st'].popover.return_value = toolbar
    run(header,ns); run(button,ns)
    toolbar.button.assert_called_once()

@pytest.mark.parametrize('field,value', [('cust_name',''), ('customer_code',''), ('quote_no',''), ('_q_other_cust',['OTHER'])])
def test_invalid_identity_blocks_export(flow, field, value):
    ns, db, events = flow
    ns[field] = value
    save(ns)
    assert not db and not events and not ns['st'].session_state.get('_q_export_go')
    assert ns['st'].error.called

