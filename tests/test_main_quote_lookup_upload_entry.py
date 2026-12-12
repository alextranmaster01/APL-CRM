import ast
from pathlib import Path

def _lookup():
    tree = ast.parse(Path('streamlit_tab_quote.py').read_text(encoding='utf-8'))
    return next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == '_render_history_search')

def test_uses_multiformat_dispatch_at_the_real_lookup_entry():
    fn = _lookup()
    uploader = next(node for node in ast.walk(fn) if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute) and node.func.attr == 'file_uploader')
    kw = {item.arg: item.value for item in uploader.keywords}
    assert isinstance(kw['type'], ast.Name) and kw['type'].id == 'UPLOAD_TYPES'
    calls = {node.func.id for node in ast.walk(fn) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}
    assert {'read_lookup_file', 'apply_ocr_review', 'quote_lookup_results'} <= calls

def test_changing_input_clears_pending_ocr_as_well_as_results():
    fn = _lookup()
    clear = next(node for node in ast.walk(fn) if isinstance(node, ast.FunctionDef) and node.name == 'clear_excel_lookup')
    keys = {node.value for node in ast.walk(clear) if isinstance(node, ast.Constant) and isinstance(node.value, str)}
    assert {'_quote_excel_lookup', '_quote_ocr_review'} <= keys
