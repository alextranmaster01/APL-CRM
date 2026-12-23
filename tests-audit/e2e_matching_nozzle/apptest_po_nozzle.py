"""21/11 anh Alex (tab Quản lý PO main): tải PO NEXGA mã khách 000200118 "Nozzle 2.0/4.5 Vòi phun 3510", 000200119 "Nozzle 2.4/5.0 Vòi phun 6767"
-> phải ra giá mua/NCC/giá đã báo từ Kho + PO NCC + Lịch sử BG (dữ liệu thật main), không báo New Item.
DB giả trong RAM. Chạy: TZ=ICT-7 python3 tests-audit/e2e_matching_nozzle/apptest_po_nozzle.py"""
import os, sys, json, io
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase
supabase.create_client = fake.create_client
db = fake.create_client().db
db.setdefault("crm_customers", []).append({"id": 601, "short_name": "NEXGA", "cust_code": "NXG", "eng_name": "NEXGA"})
db.setdefault("crm_purchases", []).extend([
    {"id": 21882, "item_code": "", "item_name": "Nozzle 2.0/4.5 (213510) Carbon steel material", "specs": "Nozzle 2.0/4.5 (213510) Carbon steel material",
     "buying_price_rmb": 330.0, "buying_price_vnd": 1320000.0, "po_date": "PO NEX-AJ-Sep 23th 2026", "created_at": "2026-09-23T08:00:00"},
    {"id": 21883, "item_code": "", "item_name": "Nozzle 2.4/5.0 (296767)  Carbon steel material", "specs": "Nozzle 2.4/5.0 (296767)  Carbon steel material",
     "buying_price_rmb": 330.0, "buying_price_vnd": 1320000.0, "po_date": "PO NEX-AJ-Sep 23th 2026", "created_at": "2026-09-23T08:00:00"},
    {"id": 21885, "item_code": "", "item_name": "Nozzle 4.0/8.0 (114611)  Carbon steel material", "specs": "Nozzle 4.0/8.0 (114611)  Carbon steel material",
     "buying_price_rmb": 280.0, "buying_price_vnd": 1120000.0, "po_date": "PO NEX-AJ-Sep 23th 2026", "created_at": "2026-09-23T08:00:00"}])
db.setdefault("db_supplier_orders", []).extend([
    {"id": 129, "po_number": "01APTC-KCHE4-1-1", "supplier": "01 AP TC SOURCE", "order_date": "01/11/2026", "customer": "NEXGA-AJAX", "customer_po": "VTN00001451",
     "item_code": "213510\n (Vòi phun 3510)", "item_name": "213510\n (Vòi phun 3510)", "specs": "Nozzle 2.0/4.5", "buying_price_rmb": 330, "buying_price_vnd": 1320000, "exchange_rate": 4000},
    {"id": 134, "po_number": "01APTC-KCHE4-1-1", "supplier": "01 AP TC SOURCE", "order_date": "01/11/2026", "customer": "NEXGA-AJAX", "customer_po": "VTN00001451",
     "item_code": "296767\n (Vòi phun 6767)", "item_name": "296767\n (Vòi phun 6767)", "specs": "Nozzle 2.4/5.0", "buying_price_rmb": 330, "buying_price_vnd": 1320000, "exchange_rate": 4000}])
db.setdefault("crm_quotations_log", []).extend([
    {"id": 9001, "winrate_row_id": 9001, "history_id": "NEXGA-AJAX_1793552168_0a44aa", "date": "2026-11-01", "quote_no": "NEXGA-BG261101-01-20261101-R1", "customer": "NEXGA-AJAX",
     "item_code": "213510\n (Vòi phun 3510)", "item_name": "213510\n (Vòi phun 3510)", "specs": "Nozzle 2.0/4.5", "unit_price": 3500000, "qty": 1,
     "buying_price_rmb": 330, "buying_price_vnd": 1320000, "exchange_rate": 4000, "supplier_name": "01 AP TC SOURCE"},
    {"id": 9002, "winrate_row_id": 9002, "history_id": "NEXGA-AJAX_1793552168_0a44aa", "date": "2026-11-01", "quote_no": "NEXGA-BG261101-01-20261101-R1", "customer": "NEXGA-AJAX",
     "item_code": "296767\n (Vòi phun 6767)", "item_name": "296767\n (Vòi phun 6767)", "specs": "Nozzle 2.4/5.0", "unit_price": 3500000, "qty": 1,
     "buying_price_rmb": 330, "buying_price_vnd": 1320000, "exchange_rate": 4000, "supplier_name": "01 AP TC SOURCE"}])
db.setdefault("db_customer_orders", []).append({"id": 7001, "po_number": "VTN00001451", "customer": "NEXGA", "order_date": "01/11/2026", "item_code": "000200118",
    "item_name": "Nozzle 2.0/4.5 Vòi phun 3510", "specs": "", "qty": 1, "unit_price": 3400000, "total_price": 3400000})
from streamlit.testing.v1 import AppTest
from streamlit.delta_generator import DeltaGenerator
UP = []
_orig_up = DeltaGenerator.file_uploader
DeltaGenerator.file_uploader = lambda self, label, *a, **k: list(UP) if str(label).startswith("Upload PO") else _orig_up(self, label, *a, **k)
a = AppTest.from_file("streamlit_app.py", default_timeout=300)
a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = "Quản lý PO"; a.run()
buf = io.BytesIO(); pd.DataFrame([[1, "000200118", "Nozzle 2.0/4.5\nVòi phun 3510", "", 3, 3500000], [2, "000200119", "Nozzle 2.4/5.0\nVòi phun 6767", "", 3, 3500000]],
                                 columns=["No", "Item code", "Item name", "Specs", "Q'ty", "Unit price"]).to_excel(buf, index=False)
buf.seek(0); buf.name = "PO-NEXGA-NOZZLE.xlsx"; UP[:] = [buf]
a.session_state["_pending_po_no"] = "PO-NEXGA-NOZZLE"; a.session_state["_pending_po_cust"] = "NEXGA"; a.run()
next(b for b in a.button if b.key == "btn_load_po_action").click(); a.run()
before = a.session_state["po_main_df"].to_dict("records")
for r in before: print("trước khi áp:", r.get("Item code"), r.get("Buying price(VND)"), r.get("Supplier"), "|", r.get("Cảnh báo"))
next(b for b in a.button if b.key == "btn_po_priceref_apply").click(); a.run()   # 25/11: giá vốn chỉ ghi khi người dùng bấm áp
rows = a.session_state["po_main_df"].to_dict("records")
for r in rows: print(r.get("Item code"), r.get("Buying price(RMB)"), r.get("Exchange rate"), r.get("Buying price(VND)"), r.get("Supplier"), r.get("Unit price(VND)"), "|", r.get("Cảnh báo"))
res = {"po_2_dong": len(rows) == 2,
       "khong_new_item": all("New Item" not in str(r.get("Cảnh báo")) for r in rows),
       "gia_mua_330_rmb": all(round(float(r.get("Buying price(RMB)") or 0)) == 330 and round(float(r.get("Buying price(VND)") or 0)) == 1320000 for r in rows),
       "ncc": all(r.get("Supplier") == "01 AP TC SOURCE" for r in rows),
       "ghi_nguon": all("💡 Giá mua tham khảo" in str(r.get("Cảnh báo")) and "💬 Đã báo" in str(r.get("Cảnh báo")) for r in before),
       "chua_bam_chua_ghi_gia_von": all(not float(r.get("Buying price(VND)") or 0) and not r.get("Supplier") for r in before),
       "da_ban": "🧾 Đã bán 3,400,000 – PO VTN00001451" in str(before[0].get("Cảnh báo")) and "Đã bán" not in str(before[1].get("Cảnh báo")),
       "ap_xong_het_canh_bao_thieu": all("Chưa có giá vốn" not in str(r.get("Cảnh báo")) and "Chưa xác định NCC" not in str(r.get("Cảnh báo")) for r in rows),
       "gia_ban_ap_giu_nguyen": all(r.get(c) == b.get(c) for r, b in zip(rows, before) for c in ("Unit price(VND)", "AP price(VND)")),
       "khong_lan_size": "2.4/5.0" not in str(rows[0].get("Cảnh báo")) if rows else False,
       "khong_loi": not a.exception}
print(json.dumps(res, ensure_ascii=False, indent=1)); print("errors:", [str(e.value)[:200] for e in a.error], [str(e.message)[:500] for e in a.exception])
sys.exit(0 if all(res.values()) else 1)
