#!/bin/sh
# Test so khớp web ↔ Streamlit (công thức giá + dòng lưu crm_quotations_log + số -R). Cần: python3 pandas, web/node_modules (npm ci).
set -e; cd "$(dirname "$0")/.."; T=$(mktemp -d)
python3 web/api/_extract_q.py streamlit_app.py --stub st,fetch_all_rows,load_data,np,pd,quote_no quote_calculate plan_quote_save quote_content_sig line_param parse_number eval_cell_formula TAX_PCT_COL LINE_PARAM_COLS CAT_COL > "$T/sq.py" 2>/dev/null
python3 tests-parity/py_side.py "$T/sq.py" "${N:-400}" > "$T/cases.json"
node tests-parity/run.mjs "$T/cases.json" "$T/web.json"
python3 tests-parity/py_check.py "$T/sq.py" "$T/cases.json" "$T/web.json"
