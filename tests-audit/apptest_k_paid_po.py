"""Chạy: python tests-audit/apptest_k_paid_po.py  (P=400000 để thử nhánh tăng giá: lưu được + cảnh báo lịch trả).
Người dùng mở PO đã lưu có PO NCC ĐÃ TRẢ 3tr, hạ giá mua xuống 2tr, bấm XÁC NHẬN PO (ghi đè) -> phải bị chặn, KHÔNG ghi gì."""
import os, sys, json
S = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(S); sys.path.insert(0, S); sys.path.insert(0, R); os.chdir(R)
import _ramdb as realfake, supabase
supabase.create_client = realfake.create_client
from streamlit.testing.v1 import AppTest
c = realfake.create_client(); db = c.db
db["crm_customers"] = [{"id": 1, "short_name": "ACME", "eng_name": "ACME CO", "cust_code": "AC"}]
db["crm_suppliers"] = [{"id": 1, "short_name": "ABC", "supp_code": "ABC", "payment_term": "100% NET 30"}]
db["db_customer_orders"] = [{"id": 1, "po_number": "PO-PAID", "customer": "ACME", "order_date": "2026-11-01", "item_code": "A1", "item_name": "Valve", "specs": "",
                             "qty": 10, "unit_price": 500000, "total_price": 5000000, "has_logo": "Không", "customs_method": "Không"}]
db["db_supplier_orders"] = [{"id": 1, "po_number": "ABC-X1-1-1", "customer_po": "PO-PAID", "customer": "ACME", "supplier": "ABC", "order_date": "2026-11-01",
                             "item_code": "A1", "item_name": "Valve", "qty": 10, "buying_price_vnd": 300000, "total_vnd": 3000000, "total_rmb": 0}]
db["crm_supplier_payments"] = [{"id": 1, "supplier_po": "ABC-X1-1-1", "supplier": "ABC", "customer": "ACME", "customer_po": "PO-PAID", "stage": "100%", "percent": 100,
                                "currency": "VND", "amount_fc": 0, "amount_vnd_est": 3000000, "amount_vnd_paid": 3000000, "status": "Đã trả", "due_date": "01/12/2026"}]
if os.environ.get("UNPAID"): db["crm_supplier_payments"][0].update(status="Chờ trả", amount_vnd_paid=0)   # UNPAID=1 P=400000: lịch tự chia lại 4tr
out = {}
at = AppTest.from_file("streamlit_app.py", default_timeout=300)
at.query_params["s"] = "tok-audit_gd"; at.session_state["main_nav"] = "Quản lý PO"
for k, v in dict(_pending_po_no="PO-PAID", _pending_po_cust="ACME").items(): at.session_state[k] = v
at.session_state["_po_from_quote"] = dict(customer="ACME", po_no="PO-PAID", quote_no="", lines=[dict(code="A1", name="Valve", specs="", qty=10, unit_price=500000,
    leadtime="", po_no="PO-PAID", customer="ACME", logo="Không", customs="Không")])
at.run(timeout=300)
df = at.session_state["po_main_df"]
out["loaded_rows"] = len(df); out["exc0"] = [str(e.message)[:200] for e in at.exception]
df = df.copy(); df["Supplier"] = "ABC"; P = float(os.environ.get("P", "200000")); df["Buying price(VND)"] = P; df["Total buying price(VND)"] = P * 10
df["Logo"] = "Không logo"; df["Khai báo"] = "DHL"
at.session_state["po_main_df"] = df
at.run(timeout=300)
ow = [x for x in at.checkbox if x.key == "po_overwrite"]
if ow: ow[0].check(); at.run(timeout=300)
before = json.dumps({t: db.get(t) for t in ("db_customer_orders", "db_supplier_orders", "crm_supplier_payments")}, default=str, sort_keys=True)
realfake.WRITES.clear()
b = [x for x in at.button if x.key == "btn_confirm_po"]; out["has_btn"] = bool(b)
if b: b[0].click(); at.run(timeout=300)
out["errors"] = [str(e.value)[:300] for e in at.error]
out["exc"] = [str(e.message)[:300] for e in at.exception]
out["writes"] = [w for w in realfake.WRITES if w[1] in ("db_customer_orders", "db_supplier_orders", "crm_supplier_payments", "crm_tracking")]
after = json.dumps({t: db.get(t) for t in ("db_customer_orders", "db_supplier_orders", "crm_supplier_payments")}, default=str, sort_keys=True)
out["db_unchanged"] = before == after
out["warnings"] = [str(w.value)[:200] for w in at.warning]; out["success"] = [str(x.value)[:160] for x in at.success]; out["sup_after"] = [(r["po_number"], r["total_vnd"]) for r in db["db_supplier_orders"]]
out["pays_after"] = [(r["status"], r["amount_vnd_est"]) for r in db["crm_supplier_payments"]]
print(json.dumps(out, ensure_ascii=False, indent=1))
