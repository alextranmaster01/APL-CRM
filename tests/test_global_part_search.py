import ast
from pathlib import Path
from types import SimpleNamespace

APP = Path(__file__).resolve().parents[1] / 'streamlit_app.py'

def functions(*names):
    nodes = [n for n in ast.parse(APP.read_text(encoding='utf-8')).body
             if isinstance(n, ast.FunctionDef) and n.name in names]
    st = SimpleNamespace(session_state={}, button=lambda *a, **k: None)
    ns = {'st': st, 'safe_str': lambda v: '' if v is None else str(v)}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(APP), 'exec'), ns)
    return st.session_state, ns

def test_part_search_before_opening_quote_history():
    state, ns = functions('search_box', '_gsearch_go', 'search_clear')
    state.update(main_nav='Báo giá', gsearch='CYLINDER')
    ns['_gsearch_go']()
    assert ns['search_box']('qh_qno', 'Số báo giá, item, specs…') == 'CYLINDER'

def test_part_search_replaces_stale_filter_when_reopening_history():
    state, ns = functions('search_box', '_gsearch_go', 'search_clear')
    state.update(main_nav='Báo giá', gsearch='CYLINDER', qh_qno='OLD')
    ns['_gsearch_go']()
    assert ns['search_box']('qh_qno') == 'CYLINDER'
    ns['search_clear']('qh_qno')
    assert ns['search_box']('qh_qno') == ''


def test_search_does_not_override_later_selection_or_other_page():
    state, ns = functions('search_box', '_gsearch_go', 'search_clear')
    state.update(main_nav='Báo giá', gsearch='CYLINDER')
    ns['_gsearch_go']()
    ns['search_box']('qh_qno')
    state['qh_qno'] = 'SELECTED-QUOTE'
    assert ns['search_box']('qh_qno') == 'SELECTED-QUOTE'
    state['main_nav'] = 'Kho hàng'
    assert ns['search_box']('search_pur') == ''
