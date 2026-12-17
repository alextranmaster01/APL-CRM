"""Ghi thử 1 PO nháp bằng nút '💾 Lưu PO (đầy đủ)' gốc (qua legacy_po), kiểm tra DB rồi XOÁ toàn bộ bản ghi test.
Để test không làm phiền bên ngoài: TẠM tắt Telegram, Google Drive, kho chứng từ (chỉ trong tiến trình test này).
Chạy: E:\\LOCAL SERVER\\venv\\Scripts\\python.exe test_po_save.py"""
import json, logging, sys
sys.stdout.reconfigure(encoding="utf-8"); logging.disable(logging.WARNING)
from pathlib import Path
from streamlit import config
config.set_option("secrets.files", [str(Path(__file__).resolve().parent.parent / "frontend" / ".streamlit" / "secrets.toml")])
import legacy_po

PO, CUS, SUP = "TEST-WEBGRID-990001", "4P", "01 AP TC SOURCE"
ns = legacy_po.ensure()
for n in ("upload_to_drive_structured",): ns[n] = lambda *a, **k: ("", "")
for n in ("upload_to_drive_simple",): ns[n] = lambda *a, **k: ("", "")
ns["store_supplier_po_file"] = lambda *a, **k: ""
ns["tg_event"] = lambda *a, **k: None
ns["doc_link_po"] = lambda *a, **k: (True, "")
sb = ns["supabase"]

TABLES = [("db_customer_orders", "po_number"), ("db_supplier_orders", "customer_po"), ("crm_shared_history", "quote_no"),
          ("crm_tracking", "po_no"), ("crm_po_follow", "po_no")]


def snapshot():
    out = {}
    for t, c in TABLES:
        try: out[t] = sb.table(t).select("*").eq(c, PO).execute().data or []
        except Exception as e: out[t] = f"ERR {e}"
    sup = [r.get("po_number") for r in (out.get("db_supplier_orders") or []) if isinstance(r, dict)]
    out["crm_tracking_ncc"] = [r for p in set(sup) for r in (sb.table("crm_tracking").select("*").eq("po_no", p).execute().data or [])]
    return out


def cleanup():
    snap = snapshot(); n = 0
    for p in {r["po_no"] for r in snap["crm_tracking_ncc"]}:
        n += len(sb.table("crm_tracking").delete().eq("po_no", p).execute().data or [])
    for t, c in TABLES:
        try: n += len(sb.table(t).delete().eq(c, PO).execute().data or [])
        except Exception: pass
    return n


if __name__ == "__main__":
    if "cleanup" in sys.argv: print("cleanup:", cleanup()); sys.exit()
    assert not snapshot()["db_customer_orders"], "đã có bản test cũ – chạy: test_po_save.py cleanup"
    import urllib.request
    calc = lambda rows: json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8010/api/po/calculate",
                         json.dumps({"rows": rows}).encode(), {"Content-Type": "application/json"}), timeout=120).read())["rows"]
    rows = calc([{"No": 1, "Item code": "TEST-ITEM-PO", "Item name": "Hang test PO", "SPECS": "xoa sau test", "Q'ty": 2,
                  "Buying price(RMB)": 10, "Exchange rate": 3600, "Buying price(VND)": 36000, "AP price(VND)": 50000, "Unit price(VND)": 60000,
                  "Supplier": SUP, "Leadtime": "2-4WKS", "Logo": "Không logo", "Khai báo": "DHL", "Loại hàng": "Spare part",
                  **{c: 0 for c in ("End user(%)", "Buyer(%)", "Import tax(%)", "VAT", "Management fee(%)", "Transportation", "Payback(%)")}}])
    try:
        r = legacy_po.save({"mode": "full", "user": "webgrid-test", "customer": CUS, "po_no": PO, "po_date": "29/11/2026", "rows": rows})
        print("LƯU PO ĐẦY ĐỦ:", {k: r[k] for k in ("ok", "message", "error") if k in r}, "| PO NCC:", [o.get("po") for o in r["ncc_out"]])
        s = snapshot()
        print("DB:", {t: (len(v) if isinstance(v, list) else v) for t, v in s.items()})
        if s["db_customer_orders"]:
            o = s["db_customer_orders"][0]; print("  PO khách:", o["qty"], o["unit_price"], o["total_price"], o["created_by"], o.get("has_logo"), o.get("customs_method"))
        if s["db_supplier_orders"]:
            o = s["db_supplier_orders"][0]; print("  PO NCC:", o.get("po_number"), o.get("supplier"), o.get("buying_price_vnd"), o.get("qty"))
        if s["crm_shared_history"]:
            print("  Chi phí:", s["crm_shared_history"][0]["profit_vnd"], "(lưới", rows[0]["Profit(VND)"], ")")
        r2 = legacy_po.save({"mode": "sales", "user": "webgrid-test", "customer": CUS, "po_no": PO, "po_date": "29/11/2026", "rows": rows})
        print("LƯU LẠI (không tick Ghi đè):", r2.get("ok"), r2.get("error"))
    finally:
        print("ĐÃ XOÁ bản ghi test:", cleanup(), "dòng · còn lại:", {t: len(v) for t, v in snapshot().items() if isinstance(v, list)})
