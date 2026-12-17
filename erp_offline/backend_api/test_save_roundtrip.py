"""Ghi thử 1 báo giá nháp + 1 bộ chi phí PO nháp qua API (cổng 8010/8000), kiểm tra DB rồi XOÁ bản ghi test.
Chạy: E:\LOCAL SERVER\venv\Scripts\python.exe test_save_roundtrip.py [port]"""
import json, sys, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding="utf-8")
API = f"http://127.0.0.1:{sys.argv[1] if len(sys.argv) > 1 else 8000}"
PGR = "http://127.0.0.1:3000"
QNO, PONO, CUS = "TEST-WEBGRID-XOA", "TEST-WEBGRID-PO-XOA", "4P"

def post(p, b):
    req = urllib.request.Request(API + p, json.dumps(b).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r: return json.loads(r.read())
def pg(method, table, q):
    req = urllib.request.Request(f"{PGR}/{table}?{urllib.parse.urlencode(q)}", method=method, headers={"Prefer": "return=representation"})
    with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read() or b"[]")

def cleanup():
    """Xoá bản ghi test bằng client DB của app gốc (DB có trigger chặn ghi/xoá không qua RecoveryClient)."""
    import logging; logging.disable(logging.WARNING)
    from streamlit import config
    config.set_option("secrets.files", [str(__import__("pathlib").Path(__file__).resolve().parent.parent / "frontend" / ".streamlit" / "secrets.toml")])
    import legacy_save
    ns = legacy_save.ensure()
    d1 = ns["supabase"].table("crm_quotations_log").delete().eq("quote_no", QNO).eq("customer", CUS).execute().data or []
    d2 = ns["supabase"].table("crm_shared_history").delete().eq("quote_no", PONO).eq("customer", CUS).execute().data or []
    return d1, d2

if len(sys.argv) > 2 and sys.argv[2] == "cleanup":
    a, b = cleanup(); print("cleanup:", len(a), len(b)); sys.exit()

params = {"end": 5, "buy": 3, "pay": 30, "mgmt": 2, "tax": 5, "vat": 10, "trans": 0, "rate": 0, "cit": 20, "round_step": 0, "hqm": 5, "vatr": 0}
rows = [{"No": 1, "Item code": "TEST-ITEM-1", "Item name": "Hang test Web Grid", "Specs": "xoa sau khi test", "Q'ty": 2,
         "AP price(VND)": 100000, "Unit price(VND)": 120000, "Loại hàng": "Spare part", "ĐVT": "EA"}]
assert not pg("GET", "crm_quotations_log", {"quote_no": f"eq.{QNO}"}), "đã có bản test cũ"
calc = post("/api/quote/calculate", {"rows": rows, "params": params})
res = post("/api/quote/save", {"user": "webgrid-test", "customer": CUS, "quote_no": QNO, "quote_type": "new", "entity": "APL",
                               "params": params, "nondeduct": ["GAP", "End user", "Buyer"], "rows": calc["rows"], "skip_drive": True})
print("LƯU BÁO GIÁ:", res)
saved = pg("GET", "crm_quotations_log", {"quote_no": f"eq.{QNO}"})
r0 = saved[0]; cfg = json.loads(r0["config_data"])
print(f"  DB: {len(saved)} dòng · profit_vnd={r0['profit_vnd']} (lưới {calc['rows'][0]['Profit(VND)']}) · total={r0['total_price_vnd']} · "
      f"end_user_pct={r0['end_user_pct']} · created_by={r0['created_by']} · full_data={len(cfg.get('full_data', []))} dòng")
assert abs(r0["profit_vnd"] - calc["rows"][0]["Profit(VND)"]) < 1e-6
res2 = post("/api/quote/save", {"user": "webgrid-test", "customer": CUS, "quote_no": QNO, "quote_type": "new", "entity": "APL",
                                "params": params, "nondeduct": ["GAP", "End user", "Buyer"], "rows": calc["rows"], "skip_drive": True})
print("LƯU LẠI Y HỆT:", res2.get("status"), "-", res2.get("message"))

po_calc = post("/api/po/calculate", {"rows": [dict(No=1, **{"Item code": "TEST-ITEM-1", "Item name": "Hang test", "Q'ty": 2,
                                                           "Buying price(VND)": 60000, "AP price(VND)": 100000, "Unit price(VND)": 120000, **{c: 0 for c in ("End user(%)", "Buyer(%)", "Import tax(%)", "VAT", "Management fee(%)", "Transportation", "Payback(%)")}})]})
res3 = post("/api/po/save-cost", {"user": "webgrid-test", "customer": CUS, "po_no": PONO, "po_date": "29/11/2026", "rows": po_calc["rows"], "skip_drive": True})
print("LƯU CHI PHÍ PO:", res3); assert res3.get("ok"), res3
hist = pg("GET", "crm_shared_history", {"quote_no": f"eq.{PONO}"})
print(f"  DB: {len(hist)} dòng · profit_vnd={hist[0]['profit_vnd']} (lưới {po_calc['rows'][0]['Profit(VND)']}) · full_data={len(json.loads(hist[0]['config_data'])['full_data'])} dòng")
assert abs(hist[0]["profit_vnd"] - po_calc["rows"][0]["Profit(VND)"]) < 1e-6

d1, d2 = cleanup()
print(f"ĐÃ XOÁ bản ghi test: {len(d1)} dòng báo giá, {len(d2)} dòng chi phí PO. Còn lại:",
      len(pg("GET", "crm_quotations_log", {"quote_no": f"eq.{QNO}"})), len(pg("GET", "crm_shared_history", {"quote_no": f"eq.{PONO}"})))
