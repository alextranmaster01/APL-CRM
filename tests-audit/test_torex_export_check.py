"""Execute the actual GitHub UI save/export blocks against an in-memory DB."""
import ast
import copy
import io
import json
import os
import re
import time
import unicodedata
from datetime import date, datetime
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
    from crm_quote_business_date import parse_quote_business_date, quote_history_path
    from quote_revision_choice import bind_save_confirmation, check_save_confirmation, quote_revision_choice, overwrite_rows
    ns = dict(pd=pd, np=np, re=re, json=json, io=io, time=time, datetime=datetime,
        unicodedata=unicodedata, QA=QA, CIT_DEFAULT=20., NONDEDUCT_DEFAULT=['GAP','End user','Buyer'],
        CAT_COL='Loại hàng', TAX_PCT_COL='Thuế NK %', vn_now=lambda: datetime(2026, 12, 10, 23, 30),
        quote_day=date(2026, 12, 10), parse_quote_business_date=parse_quote_business_date,
        quote_history_path=quote_history_path, quote_revision_choice=quote_revision_choice,
        bind_save_confirmation=bind_save_confirmation, check_save_confirmation=check_save_confirmation,
        overwrite_rows=overwrite_rows, _q_save_choice=None, _q_pending=None)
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
        '_QuoteSaveNeedsDecision','quote_nego_save','quote_has_input_errors'}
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
    uploads = []
    ns['test_uploads'] = uploads
    st = Mock(session_state=state)
    st.rerun.side_effect = Rerun
    button = Mock()
    button.button.return_value = False
    def insert(table, rows):
        assert table == 'crm_quotations_log'
        db.extend(copy.deepcopy(rows)); events.append('db_saved')
    def upload(*args):
        uploads.append((args[1], args[2]))
        events.append('drive_history'); return ('test-folder', None)
    ns['rerun_local'] = lambda st: st.rerun()   # 20/11: app import rerun_local trong _render(); test chạy node rời nên phải nạp
    ns.update(st=st, c_sv=button, c_exp=button, cust_name='TOREX', customer_code='TOREX',
        quote_no='QUOTE_TOREX-Panel check-R1', _q_other_cust=[], _me='test', params={}, nondeduct=[],
        is_service=False, entity='APL', warranty='', q_input_source='', _q_auto=True, _q_then_export=True,
        can=lambda _: False, audit=Mock(), _q_block_msg="", HANG_G_ON="__hang_g", HANG_G_AMT="__hang_g_amt", HANG_G_REASON="__hang_g_reason",
        target_columns=("Loại giá target", "Giá target (USD)"),
        _quote_save_lock=nullcontext, _read_table=lambda t: copy.deepcopy(db), quote_log_rows=lambda q, **kw: copy.deepcopy(db), db_insert=insert,
        _bump=Mock(), clear_data_cache=Mock(),
        customs_save=Mock(), learn_aliases=Mock(return_value=0), upload_to_drive_structured=upload,
        delete_draft=Mock(), qa_cfg=lambda: {'enabled':False},
        _q_save_stock=lambda rows, qno: (0, []), _q_stock_msg=lambda n, miss: '')   # 16/11: lưu giá Kho test riêng ở e2e_luu_bg_kho
    return ns, db, events

SAVE = node_with("key='q_btn_save'")
EXPORT = node_with("key='q_btn_export'")
INPUT_ERRORS = node_with('quote_input_errors = quote_has_input_errors(', ast.Assign)

def run_quote_action(node, ns):
    run(INPUT_ERRORS, ns)
    run(node, ns)

def save(ns):
    try: run_quote_action(SAVE, ns)
    except Rerun: pass

def choose_version(ns):
    state = ns["st"].session_state
    ns["_q_pending"] = state.pop("_q_confirm_save")
    ns["_q_save_choice"] = "version"
    save(ns)
    ns["_q_save_choice"] = None
    ns["_q_pending"] = None


def run_export(ns):
    for text in ("export_number = st.session_state.pop('_q_export_go', '')",
                 "_q_export_day_value = st.session_state.pop('_q_export_date', None)",
                 "_q_export_snapshot = st.session_state.pop('_q_export_snapshot', None)"):
        run(node_with(text, ast.Assign), ns)
    run(next(node for node in ast.walk(TREE) if isinstance(node, ast.If)
             and isinstance(node.test, ast.Name) and node.test.id == 'export_number'), ns)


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
    assert len(db) == 1 and not ns['st'].session_state.get('_q_export_go')
    assert ns["st"].session_state["_q_confirm_save"].decision.quote_no == ns["quote_no"]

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
    assert len(db) == 1 and not ns["st"].session_state.get("_q_export_go")
    choose_version(ns)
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
    run_export(ns)
    ns['build_quote_workbook'].assert_not_called()
    assert events == ['db_saved','drive_history']
    assert ns['st'].error.called

def test_next_run_exports_file_only_after_saved_history(flow):
    ns, db, events = flow
    save(ns)
    ns.update(CURRENT_USER={'role':'Admin'}, qa_approvals=lambda: [], xlsx_to_pdf=lambda data: b'pdf')
    workbook = Mock()
    workbook.save.side_effect = lambda out: out.write(b'xlsx-test')
    ns['build_quote_workbook'] = lambda df, number, day=None: (workbook, 'test template')
    ns['st'].spinner.return_value = nullcontext()
    ns['st'].columns.side_effect = lambda n, **kw: [ns['st']] * (n if isinstance(n, int) else len(n))   # 26/11 (#419-#421): 3 nút xuất chia 3 cột
    run_export(ns)
    assert events == ['db_saved', 'drive_history', 'drive_history', 'drive_history'], ns['st'].error.call_args_list
    assert [call.kwargs['file_name'] for call in ns['st'].download_button.call_args_list] == [
        'QUOTE_TOREX-Panel check-R1.xlsx', 'QUOTE_TOREX-Panel check-R1.pdf',
    ]
    assert not ns['st'].session_state.get('_q_export_go')

def test_open_history_preserves_toolbar_container():
    def binds(node, name):
        return isinstance(node, ast.Assign) and any(isinstance(x, ast.Name) and isinstance(x.ctx,ast.Store) and x.id==name
                                                  for target in node.targets for x in ast.walk(target))
    headers=[n for n in ast.walk(TREE) if binds(n,"_q_more")]
    assert len(headers)==1
    header=headers[0]
    assert isinstance(header.value,ast.Tuple)
    toolbar=Mock()
    toolbar.button.return_value=False
    menu=Mock()
    menu.container.return_value=toolbar
    button=next(n for n in ast.walk(TREE) if isinstance(n,ast.If) and isinstance(n.test,ast.Call)
                and isinstance(n.test.func,ast.Attribute) and n.test.func.attr=="button"
                and isinstance(n.test.func.value,ast.Name) and n.test.func.value.id=="_q_more"
                and n.test.args and isinstance(n.test.args[0],ast.Constant) and "Số tự động" in n.test.args[0].value)
    ns={"_q_menu":menu}
    run(header,ns); run(button,ns)
    toolbar.button.assert_called_once()

@pytest.mark.parametrize('field,value', [('cust_name',''), ('customer_code',''), ('quote_no',''), ('_q_other_cust',['OTHER'])])
def test_invalid_identity_blocks_export(flow, field, value):
    ns, db, events = flow
    ns[field] = value
    save(ns)
    assert not db and not events and not ns['st'].session_state.get('_q_export_go')
    assert ns['st'].error.called



def test_selected_august_date_used_in_history_and_all_exports(flow):
    ns, db, events = flow
    ns["quote_day"] = date(2026, 8, 20)
    save(ns)
    assert db[0]["date"] == "2026-08-20"
    assert json.loads(db[0]["config_data"])["quote_saved_at"].startswith("2026-12-10")
    # Mimic browser crossing a rerun before file export; exports must use the saved date.
    ns["quote_day"] = date(2026, 12, 11)
    ns.update(CURRENT_USER={"role": "Admin"}, qa_approvals=lambda: [], xlsx_to_pdf=lambda data: b"pdf")
    workbook = Mock()
    workbook.save.side_effect = lambda out: out.write(b"xlsx-test")
    days = []
    def build(df, number, day):
        days.append(day)
        return workbook, "test template"
    ns["build_quote_workbook"] = build
    ns["st"].spinner.return_value = nullcontext()
    ns["st"].columns.side_effect = lambda n, **kw: [ns["st"]] * (n if isinstance(n, int) else len(n))
    run_export(ns)
    assert days == [date(2026, 8, 20)]
    uploads = ns["test_uploads"]
    assert len(uploads) == 3
    assert all(path == ["QUOTATION_HISTORY", "TOREX", "2026", "AUG", "QUOTE_TOREX-Panel check-R1"] for path, _ in uploads)


def test_date_only_change_is_not_treated_as_unchanged(flow):
    ns, db, _ = flow
    save(ns)
    ns["quote_day"] = date(2026, 8, 20)
    save(ns)
    assert len(db) == 1
    choose_version(ns)
    assert [(row["date"], row["quote_no"]) for row in db] == [
        ("2026-12-10", "QUOTE_TOREX-Panel check-R1"), ("2026-08-20", "QUOTE_TOREX-Panel check-R2")]


@pytest.mark.parametrize("second_save", [False, True])
def test_overwrite_exports_committed_snapshot_not_reloaded_editor(flow, second_save):
    from crm_quote_overwrite_drive import confirm_overwrite_export
    ns, db, _ = flow
    save(ns)
    number = ns["st"].session_state["_q_export_go"]
    saved_at = json.loads(db[0]["config_data"])["quote_saved_at"]
    committed = ns["st"].session_state.quote_df.copy()
    committed.loc[0, "Unit price(VND)"] = 2800000
    ns["st"].session_state.quote_df.loc[0, "Unit price(VND)"] = 3500000  # old editor after rerun
    ns["st"].session_state["_q_export_snapshot"] = dict(
        rows=committed.to_dict("records"), customer=ns["cust_name"], entity=ns["entity"],
        warranty=ns["warranty"], params=ns["params"], history_id=db[0]["history_id"], saved_at=saved_at,
    )
    if second_save:
        db[0]["config_data"] = json.dumps({"quote_saved_at": "2026-12-10T23:31:00"})
    exporter = Mock()
    exporter.folder_id = "same-folder"
    exporter.publish_pair.return_value = ("xlsx", "pdf")
    def book(df, quote_no, day):
        assert quote_no == number
        assert df.loc[0, "Unit price(VND)"] == 2800000
        wb = Mock()
        wb.save.side_effect = lambda out: out.write(b"fresh xlsx")
        return wb, "test template"
    ns.update(CURRENT_USER={"role":"Admin"}, qa_approvals=lambda: [], xlsx_to_pdf=lambda _: b"fresh pdf",
              build_quote_workbook=book, _q_existing_drive_writer=lambda _: exporter,
              confirm_overwrite_export=confirm_overwrite_export)
    ns["st"].spinner.return_value = nullcontext()
    ns["st"].columns.side_effect = lambda n, **kw: [ns["st"]] * n
    run_export(ns)
    if second_save:
        exporter.publish_pair.assert_not_called()
        assert "mới hơn" in str(ns["st"].error.call_args_list)
        assert not ns["st"].download_button.called
    else:
        exporter.publish_pair.assert_called_once_with(number+".xlsx",b"fresh xlsx",number+".pdf",b"fresh pdf")
        assert ns["st"].success.called
        assert len(ns["st"].download_button.call_args_list) == 2
