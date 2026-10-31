# Streamlit (nguồn chuẩn) cho test so khớp web: sinh ngẫu nhiên báo giá -> quote_calculate + dòng ghi crm_quotations_log
# (chép đúng khối nút "LƯU LỊCH SỬ") + plan_quote_save. In JSON cho run.mjs so với web (quoteCalc.ts / quoteRecs.ts).
# Chạy: python3 tests-parity/py_side.py <file_trich.py> <số_ca> > cases.json   (run.sh lo phần trích hàm)
import importlib.util, json, random, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "web", "api"))
spec = importlib.util.spec_from_file_location("sq", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
import pandas as pd
N = int(sys.argv[2]) if len(sys.argv) > 2 else 400
R = random.Random(20261101)
PRICE = {"qty": "Q'ty", "rmb": "Buying price(RMB)", "rate": "Exchange rate", "buyVnd": "Buying price(VND)", "ap": "AP price(VND)", "price": "Unit price(VND)"}
PCT = {"tax": m.TAX_PCT_COL, "vatPct": "VAT %", "end": "End user %", "buyer": "Buyer %", "mgmt": "Quản lý %", "pay": "Payback %"}
POOL = {"qty": ["", "1", "2", "3", "3,5", "10", "0", "1.000"], "rmb": ["", "", "120", "85,5", "1.200", "12.5"], "rate": ["", "", "3600", "3.650", "3500,5"],
        "buyVnd": ["", "500000", "1.200.000", "750.000", "=RMB*RATE*1.05", "800000", ""], "ap": ["", "700000", "=BUY*1.2", "", "=BUY/0.85", "650.000"],
        "price": ["", "1.000.000", "=AP*1.25", "=BUY/0.7", "1,5tr", "915.333", "=AP+50.000", "2000000"], "pct": ["", "", "", "5", "10", "2,5", "0"]}
def gen_line(i):
    l = {k: R.choice(POOL[k]) for k in PRICE}
    l.update({k: R.choice(POOL["pct"]) for k in PCT})
    if R.random() < .08: l[R.choice(["buyVnd", "ap", "price"])] = R.choice(["=1000+", "=BUY*2", "=UNIT*0.9", "=GIA*2", "=AP*1,1"])   # công thức lỗi / vòng / tự tham chiếu
    l.update(code=R.choice(["", f"KHD-{i}", f"A{i}B"]), code2=R.choice(["", f"HEV{i}"]), name=R.choice(["Valve", "Cylinder SMC", "", "Sensor"]),
             specs=R.choice(["DN15", "", "24V"]), unit="pcs", supplier=R.choice(["", "SKM"]), leadtime="2-4WKS", category=R.choice(["", "Spare part"]))
    return l
def gen_params():
    return {"end": R.choice([0, 5]), "buy": R.choice([0, 3]), "tax": R.choice([0, 5]), "vat": R.choice([0, 8, 10]), "pay": R.choice([0, 30]), "mgmt": R.choice([0, 2]),
            "trans": R.choice([0, 50000]), "rate": R.choice([0, 0, 3600]), "cit": 20, "round_step": R.choice([0, 0, 1000, 10000])}
def to_row(l, cust_code):
    """quote_sync_editor: ô công thức -> __formulas (số giữ 0), ô số -> parse_number, SL trống = 1."""
    row = {"Item code": l["code"], "Item code 2": l["code2"], "Item name": l["name"], "Specs": l["specs"], "ĐVT": l["unit"], "Supplier": l["supplier"],
           "Leadtime": l["leadtime"], m.CAT_COL: l["category"], "Mã khách hàng": cust_code, "SKU": "", "__formulas": {}}
    for k, col in PRICE.items():
        v = l[k]
        if m.is_cell_formula(v):
            row["__formulas"][col] = v.strip(); row[col] = 0.0
            if col == "Unit price(VND)": row["__explicit_unit_formula"] = True
        else: row[col] = 1.0 if (k == "qty" and not v.strip()) else m.parse_number(v, 0)
    for k, col in PCT.items(): row[col] = l[k]
    return row
def active(l):   # quote_row_active
    return any(l[k].strip() for k in ("code", "name", "specs", "supplier")) or any(m.is_cell_formula(l[k]) or m.parse_number(l[k], 0) != 0 for k in PRICE if k != "qty")
def save_recs(df, params, cust, hid, today, user="demo"):
    """Chép đúng khối LƯU LỊCH SỬ (streamlit_app.py ~11205-11250)."""
    full = json.loads(df.to_json(orient="records"))
    config_json = json.dumps({"params": params, "quote_type": "new", "vat_mode": "buy", "entity": "", "warranty": "", "code_labels": [], "nondeduct": list(m.NONDEDUCT_DEFAULT),
                              "input_source": "web", "full_data": full}, ensure_ascii=False)
    out = []
    for r in df.to_dict("records"):
        g = lambda k: m.parse_number(r.get(k, 0), 0.0)
        out.append({"history_id": hid, "date": today, "quote_no": "Q", "customer": cust, "item_code": str(r.get("Item code", "")), "item_name": str(r.get("Item name", "")),
            "specs": str(r.get("Specs", "")), "qty": g("Q'ty"), "unit_price": g("Unit price(VND)"), "total_price_vnd": g("Total price(VND)"), "profit_vnd": g("Profit(VND)"),
            "buying_price_rmb": g("Buying price(RMB)"), "total_buying_price_rmb": g("Total buying price(rmb)"), "exchange_rate": g("Exchange rate"), "buying_price_vnd": g("Buying price(VND)"),
            "total_buying_price_vnd": g("Total buying price(VND)"), "ap_price_vnd": g("AP price(VND)"), "ap_total_price_vnd": g("AP total price(VND)"), "gap": g("GAP"),
            "end_user_pct": m.line_param(r, "end", params), "buyer_pct": m.line_param(r, "buy", params), "import_tax_pct": g(m.TAX_PCT_COL), "vat_pct": g("VAT %"),
            "vat_money": g("VAT"), "transportation": g("Transportation"), "management_fee_pct": m.line_param(r, "mgmt", params), "payback_pct": m.line_param(r, "pay", params),
            "profit_pct_display": str(r.get("Profit(%)", "")), "total_cogs_vnd": g("Total price(VND)") - g("Profit(VND)"), "supplier_name": str(r.get("Supplier", "") or ""),
            "leadtime": str(r.get("Leadtime", "") or ""), "sku": m.safe_str(r.get("SKU")).upper(), "cust_item_code": m.safe_str(r.get("Item code 2")), "vat_in_pct": g("VAT %"),
            "category": m.safe_str(r.get(m.CAT_COL)), "created_by": user, "config_data": config_json})
    return out
cases = []
for n in range(N):
    params = gen_params(); lines = [gen_line(i) for i in range(R.randint(1, 4))]
    act = [l for l in lines if active(l)]
    if not act: continue
    df = m.quote_calculate(pd.DataFrame([to_row(l, "KH01") for l in act]), dict(params))
    rows = json.loads(df.to_json(orient="records", default_handler=str))
    recs = save_recs(df, params, "ACME", "h1", "2026-11-01")
    # Bản đã lưu trước đó: giống hệt / đổi 1 giá -> plan_quote_save phải ra cùng kết quả ở 2 app
    prev = [dict(r, quote_no="Q") for r in recs]
    changed = [dict(r) for r in recs]; changed[0]["unit_price"] = changed[0]["unit_price"] + 1000
    cases.append({"params": params, "lines": lines, "rows": rows, "recs": recs,
                  "plan_same": m.plan_quote_save("Q", "ACME", recs, prev), "plan_rev": m.plan_quote_save("Q", "ACME", changed, prev),
                  "plan_new": m.plan_quote_save("Q", "ACME", recs, [])})
json.dump(cases, sys.stdout, ensure_ascii=False, default=str)
