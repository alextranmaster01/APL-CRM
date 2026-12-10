"""A real Streamlit editor event must outlive a re-created grid."""
import json
from pathlib import Path
import textwrap

from streamlit.proto.WidgetStates_pb2 import WidgetStates
from streamlit.testing.v1 import AppTest


SOURCE = Path(__file__).resolve().parents[1].joinpath('streamlit_tab_po.py').read_text(encoding='utf-8')


def editor_fixture():
    source = SOURCE.splitlines()
    start = next(i for i, line in enumerate(source) if 'if _ec: st.markdown' in line)
    stop = next(i for i, line in enumerate(source) if '# Sync Logic' in line)
    editor = textwrap.dedent('\n'.join(source[start + 1:stop]))
    # Test the native editor lifecycle with synthetic PO data. The app wrapper
    # accepts extra presentation keywords, not part of Streamlit itself.
    return '''
import pandas as pd
import streamlit as st
CUSTOMS_EN_COL = 'English name for customs'
VAT_NAME_COL = 'Tên VAT'
safe_str = lambda v: '' if pd.isna(v) else str(v)
cust_name = 'QA'
if 'po_main_df' not in st.session_state:
    st.session_state.po_main_df = pd.DataFrame([{'No': 1, 'Item code': 'QA-1', 'Item name': 'Fixture', 'SPECS': '1', CUSTOMS_EN_COL: 'Tên cũ', VAT_NAME_COL: 'Tên VAT cũ', "Q'ty": '2'}])
st.toggle('Change editor width', key='change_width')
st.toggle('Switch PO', key='switch_po')
st.session_state.po_no_input = 'QA-B' if st.session_state.switch_po else 'QA-A'
df_show = st.session_state.po_main_df.copy()
# Change the rendered frame as well as the width so the native widget
# re-registers even in suites that stub column configuration.
if st.session_state.change_width:
    df_show["Layout fixture"] = "second render"
col_cfg = {CUSTOMS_EN_COL: st.column_config.TextColumn(width=250 if st.session_state.change_width else 180)}
g_end = g_buy = g_tax = g_vat = g_mgmt = g_pay = 0
native = st.data_editor
def adapter(data, **kw):
    for k in ('_crm_edit_costs', '_crm_cost_pct'): kw.pop(k, None)
    return native(data, **kw)
st.data_editor = adapter
def render_editor():
''' + textwrap.indent(editor, '    ') + '''
    return edited_po
try:
    edited_po = render_editor()
finally:
    st.data_editor = native
st.session_state.po_main_df = edited_po.copy()
st.write(edited_po.iloc[0][CUSTOMS_EN_COL])
'''


def submit_edit(at, **toggle):
    grid = at.get('arrow_data_frame')[0].proto.id
    ws = WidgetStates()
    ws.widgets.add(id=grid, string_value=json.dumps({
        'edited_rows': {0: {'English name for customs': 'Nozzle QA', 'Tên VAT': 'Vòi phun QA', "Q'ty": '3'}},
        'added_rows': [], 'deleted_rows': [],
    }))
    for key, value in toggle.items():
        ws.widgets.add(id=at.toggle(key=key).id, bool_value=value)
    at._run(ws)
    assert not at.exception
    return grid


def test_enter_keeps_customs_name_when_editor_identity_changes():
    at = AppTest.from_string(editor_fixture()).run()
    assert not at.exception
    grid = submit_edit(at, change_width=True)
    assert at.get('arrow_data_frame')[0].proto.id != grid
    row = at.session_state.po_main_df.iloc[0]
    assert row['English name for customs'] == 'Nozzle QA'
    assert row['Tên VAT'] == 'Vòi phun QA'
    assert row["Q'ty"] == '3'
    at.run()
    assert at.session_state.po_main_df.iloc[0]['English name for customs'] == 'Nozzle QA'


def test_enter_accepts_native_result_without_remounting():
    at = AppTest.from_string(editor_fixture()).run()
    grid = submit_edit(at)
    assert at.get('arrow_data_frame')[0].proto.id == grid
    assert at.session_state.po_main_df.iloc[0]['English name for customs'] == 'Nozzle QA'


def test_stale_edit_does_not_move_to_another_po():
    at = AppTest.from_string(editor_fixture()).run()
    submit_edit(at, change_width=True, switch_po=True)
    assert at.session_state.po_main_df.iloc[0]['English name for customs'] == 'Tên cũ'
