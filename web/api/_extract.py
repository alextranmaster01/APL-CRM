import ast, sys, builtins
src = open(sys.argv[1], encoding="utf8").read(); tree = ast.parse(src)
defs = {}
for n in tree.body:
    if isinstance(n, (ast.FunctionDef, ast.ClassDef)): defs[n.name] = n
    elif isinstance(n, ast.Assign):
        for t in n.targets:
            if isinstance(t, ast.Name): defs[t.id] = n
need, order, todo = set(), [], list(sys.argv[2:])
while todo:
    k = todo.pop()
    if k in need or k not in defs: continue
    need.add(k); node = defs[k]
    for x in ast.walk(node):
        if isinstance(x, ast.Name) and x.id in defs and x.id not in need: todo.append(x.id)
nodes = sorted({id(defs[k]): defs[k] for k in need}.values(), key=lambda n: n.lineno)
print("\n".join(sorted(need)), file=sys.stderr)
print("import re, io, math\nfrom datetime import datetime, date, timedelta\nfrom openpyxl import load_workbook\nclass np:  # không cần numpy trên Vercel\n    integer = floating = ()\n")
for n in nodes: print(ast.get_source_segment(src, n)); print()
