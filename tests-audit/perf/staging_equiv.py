"""So kết quả hàm cũ (backup) vs mới trên dữ liệu staging thật: kho_sales_orders (2 kiểu đầu vào), kho_sales_customers, link_cust_info, po_register_groups."""
import ast, sys, os, copy, tomllib, logging
logging.getLogger("streamlit").setLevel(logging.ERROR)
def load(path):
    ns = {"__name__": "x", "__file__": path}
    sys.path.insert(0, os.path.dirname(path))
    for node in ast.parse(open(path, encoding="utf-8").read()).body:
        try: exec(compile(ast.Module(body=[node], type_ignores=[]), path, "exec"), ns)
        except BaseException: pass
    return ns
OLD = load(sys.argv[1]); NEW = load(sys.argv[2])
s = tomllib.load(open(os.path.expanduser("~/.streamlit/secrets.toml"), "rb"))["supabase"]
from supabase import create_client
c = create_client(s["url"], s["key"])
def rd(t):
    rows, a = [], 0
    while True:
        b = c.table(t).select("*").range(a, a + 999).execute().data or []; rows += b
        if len(b) < 1000: return rows
        a += 1000
T = {t: rd(t) for t in ["crm_purchases", "db_customer_orders", "crm_customers", "crm_po_archive", "db_supplier_orders", "crm_tracking", "crm_po_follow", "crm_payments", "crm_shared_history"]}
# thêm khách giả để thử nhánh DRT / nhiều xưởng / HEV / IMV
T["crm_customers"] += [{"short_name": "DRT-VINA", "eng_name": "Dreamtech Vina"}, {"short_name": "DRT HN", "eng_name": "x"}, {"short_name": "", "eng_name": "Hansol Electronics"},
                       {"short_name": "SEMV", "eng_name": "Samsung"}, {"short_name": "SEMV-2", "eng_name": "Samsung 2"}]
extra = [{"customer": x, "hev_code": h, "imv_code": i, "item_code": "", "po_date": "16/9", "po_no": "P1", "qty": 2, "po_unit_price_vnd": 1000}
         for x in ["DRT", "OLP-DRT", "CSG - SEMV", "IMV-HSL", "HSL-IMV", "Dreamtech", "semv", "", "NEXGA-AJAX", "Dây quay"] for h in ["", "02006-NOZZL-002"] for i in ["", "X1"]]
P = T["crm_purchases"] + extra
ok = True
def chk(name, a, b):
    global ok
    same = a == b
    ok &= same
    print(("OK  " if same else "SAI ") + name, len(a) if hasattr(a, "__len__") else a)
for r in P:
    a, b = OLD["kho_sales_customers"](r, T["crm_customers"]), NEW["kho_sales_customers"](r, T["crm_customers"])
    if a != b: print("lech", r.get("customer"), a, b); ok = False
print("kho_sales_customers", len(P), "dòng")
a = OLD["kho_sales_orders"](copy.deepcopy(P), T["db_customer_orders"], T["crm_customers"], T["crm_po_archive"]); da = OLD["kho_sales_orders"].dups
b = NEW["kho_sales_orders"](copy.deepcopy(P), T["db_customer_orders"], T["crm_customers"], T["crm_po_archive"]); db = NEW["kho_sales_orders"].dups
chk("kho_sales_orders (fetch)", a, b); chk("dups", da, db)
import pandas as pd
items = pd.DataFrame(copy.deepcopy(P)).drop(columns=["id"]).to_dict("records")
a = OLD["kho_sales_orders"](items, T["db_customer_orders"], T["crm_customers"], T["crm_po_archive"])
b = NEW["kho_sales_orders"](items, T["db_customer_orders"], T["crm_customers"], T["crm_po_archive"]); chk("kho_sales_orders (dashboard)", a, b)
for v in ["16/9", "1/10/26", "2026-10-02", "2026-10-02 10:00", "3/9", "", None, "abc", 45000, 3.5, "  1/2 "]:
    for ym in (None, (2026, 9), (2026, 1)):
        x, y = OLD["parse_po_date"](v, ym), NEW["parse_po_date"](v, ym); y2 = NEW["parse_po_date"](v, ym)
        if not (x == y == y2): print("lech parse_po_date", v, ym, x, y); ok = False
for v in ["Dây quay-01", " ABC ", "none", "None", "NaN", 12, 1.5, None, "Đường", "x" * 50]:
    for _ in range(2):
        if OLD["norm_key"](v) != NEW["norm_key"](v): print("lech norm_key", v); ok = False
lines = [{"Item code": r.get("hev_code") or r.get("item_code"), "Item code 2": "", "SKU": "", "Supplier": ""} for r in T["crm_purchases"][:300]]
for cust in ["SEMV", "HANSOL", "IMARKET", "DRT-VINA"]:
    l1, l2 = copy.deepcopy(lines), copy.deepcopy(lines)
    n1 = OLD["link_cust_info"](l1, cust, T["crm_purchases"], (), T["crm_customers"]); n2 = NEW["link_cust_info"](l2, cust, T["crm_purchases"], (), T["crm_customers"])
    chk(f"link_cust_info {cust}", (n1, l1), (n2, l2))
print("KẾT QUẢ:", "GIỐNG HỆT" if ok else "CÓ LỆCH")
