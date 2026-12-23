# Như _extract.py nhưng lấy cả hàm định nghĩa trong khối if cấp 1 (trang Báo giá) và bỏ qua tên đã có stub (--stub a,b).
# python web/api/_extract_q.py streamlit_app.py --stub st,fetch_all_rows,load_data find_in_master ... > web/api/_qm.py
import ast, sys, textwrap
src = open(sys.argv[1], encoding="utf8").read(); tree = ast.parse(src); lines = src.splitlines()
args = sys.argv[2:]; stub = set()
if args and args[0] == "--stub": stub = set(args[1].split(",")); args = args[2:]
defs = {}
def add(n, nested=False):
    if isinstance(n, (ast.FunctionDef, ast.ClassDef)): defs.setdefault(n.name, (n, nested))
    elif isinstance(n, ast.Assign):
        for t in n.targets:
            if isinstance(t, ast.Name): defs.setdefault(t.id, (n, nested))
for n in tree.body: add(n)
for n in tree.body:
    if isinstance(n, ast.If):
        for m in n.body: add(m, True)
need, todo = set(), list(args)
while todo:
    k = todo.pop()
    if k in need or k not in defs or k in stub: continue
    need.add(k); node = defs[k][0]
    for x in ast.walk(node):
        if isinstance(x, ast.Name) and x.id in defs and x.id not in need and x.id not in stub: todo.append(x.id)
nodes = sorted({id(defs[k][0]): defs[k] for k in need}.values(), key=lambda d: d[0].lineno)
print("\n".join(sorted(need)), file=sys.stderr)
print("# TỰ SINH: python web/api/_extract_q.py streamlit_app.py --stub " + ",".join(sorted(stub)) + " " + " ".join(args) + " > web/api/_qm.py – KHÔNG sửa tay.")
print("import re, io, math, json\nfrom datetime import datetime, date, timedelta\nfrom _qm_stub import *\n")
# PO helpers use the same read-only matcher on Streamlit and Vercel.
# Keep the import in regenerated _po.py instead of silently losing the bug fix.
if {'get_history_line', 'match_triple_then_code'} & need:
    print('from _po_quote_identity import match_quote_line\n')
for n, nested in nodes:
    seg = "\n".join(lines[(n.decorator_list[0].lineno if getattr(n, "decorator_list", None) else n.lineno) - 1:n.end_lineno])
    seg = seg.replace('import erp_origin as ORG', 'import _erp_origin as ORG')   # bản chép nguyên của erp_origin.py
    print(textwrap.dedent(seg) if nested else seg); print()
