"""28/11 anh Alex: xoá PO khách phải xoá sạch dữ liệu liên quan, rồi xoá được báo giá đã Trúng. CHỈ STAGING.
Chạy: python -I tests-audit/e2e_xoa_po_lien_doi_20261128/staging_chuoi_xoa_po.py  (key staging ở ~/.streamlit/secrets.toml)
Tạo đủ chuỗi BG(2 bản) → Trúng → PO khách → PO NCC → Kho → Tracking → Công nợ + phiếu thu → Trả NCC → Chi phí gắn PO → Trả hàng
→ 🗑 Xoá PO (cùng planner/RPC như app) → không còn dòng sống nào → xoá được cả 2 bản BG → khôi phục PO đủ lại → xoá lại, dọn sạch."""
import os, sys, uuid, tomllib
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, R)
from supabase import create_client
from crm_recovery import plan_delete
from crm_recovery_ui import fresh_reader
from crm_recovery_transport import RecoveryClient
sec = tomllib.load(open(os.path.expanduser("~/.streamlit/secrets.toml"), "rb")); sec = sec.get("supabase", sec)
assert "qxmmqwrnbfibhvdimusl" in sec["url"], "CHỈ CHẠY STAGING"
c = RecoveryClient(create_client(sec["url"], sec["key"]), lambda: None)
A = "claude_test"; K = "TEST-R-KH1"; N = "TEST-NCC-XP"; T = uuid.uuid4().hex[:6].upper()
Q = f"TEST-CLAUDE-BG-{T}"; PO = f"TEST-CLAUDE-PO-{T}"; SPO = f"{PO}-N"
bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, "" if ok else info); (None if ok else bad.append(name))
def ins(t, r): return c.table(t).insert(r).execute().data[0]
def rpc(action, **kw): return c.rpc("crm_recover_data", dict(p_action=action, p_actor=A, **kw)).execute().data
def delete(scope, ident):
    p = plan_delete(fresh_reader(c), scope, ident, actor=A); r = rpc("delete", p_id=str(uuid.uuid4()), p_plan=p); return p, r
# --- Seed đủ chuỗi
for q, h in ((Q, f"TCL{T}A"), (Q + "-R1", f"TCL{T}B")):
    ins("crm_quotations_log", dict(customer=K, quote_no=q, history_id=h, date="2026-11-28", created_by=A, item_code="", item_name="LUB OIL"))
ins("db_customer_orders", dict(customer=K, po_number=PO, item_code="LUB-1", qty=8))
ins("db_supplier_orders", dict(customer=K, customer_po=PO, supplier=N, po_number=SPO, item_code="LUB-1", qty=8))
ins("crm_quote_outcomes", dict(customer=K, quote_no=Q, quote_rev=Q, status="won", po_no=PO, item_key="lub-1"))
ins("crm_purchases", dict(customer=K, po_no=PO, supplier_name=N, item_code="LUB-1", qty=8))
ins("crm_tracking", dict(partner=K, po_no=PO, order_type="KH")); ins("crm_tracking", dict(partner=N, po_no=SPO, order_type="NCC"))
pay = ins("crm_payments", dict(partner=K, po_no=PO))
ins("crm_receipts", dict(receipt_no=f"PT-{T}", payment_id=pay["id"], po_no=PO, partner=K, amount=1000, amount_vnd=1000, receipt_date="2026-11-28", created_by=A))
ins("crm_supplier_payments", dict(supplier_po=SPO, supplier=N, customer=K, customer_po=PO, stage="Cọc", percent=50))
ins("crm_company_expenses", dict(expense_date="2026-11-28", customer=K, customer_po=PO, cost_group="PO", category="Vận chuyển", detail=f"test xoá PO {T}",
                                 quantity=1, unit_amount=500000, batch_key=f"TB{T}", line_no=1, created_by=A))
ins("crm_returns", dict(kind="sale", po_no=PO, customer_po=PO, customer=K, item_code="LUB-1", qty=1, unit_price=1000, amount=1000, doc_date="2026-11-28", created_by=A))
ins("crm_shared_history", dict(customer=K, quote_no=PO))
# --- BG đang Trúng: planner phải chặn
try: plan_delete(fresh_reader(c), "quote", {"quotes": [{"customer": K, "quote_no": Q, "date": "2026-11-28"}]}); check("BG Trúng bị khoá trước khi xoá PO", False)
except ValueError as e: check("BG Trúng bị khoá trước khi xoá PO", "TRÚNG" in str(e), str(e))
# --- Xoá PO khách
p, r = delete("customer_po", {"orders": [{"customer": K, "po_number": PO}]})
print("  xoá:", p["counts"], "| đánh dấu:", p["updated_counts"])
check("RPC xoá PO OK", bool(r and r.get("id")), r); bid = r["id"]
LIVE = [("db_customer_orders", "po_number", PO), ("db_supplier_orders", "customer_po", PO), ("crm_quote_outcomes", "po_no", PO), ("crm_purchases", "po_no", PO),
        ("crm_tracking", "po_no", PO), ("crm_tracking", "po_no", SPO), ("crm_payments", "po_no", PO), ("crm_supplier_payments", "customer_po", PO),
        ("crm_company_expenses", "customer_po", PO), ("crm_shared_history", "quote_no", PO)]
def live_rows():
    out = {f"{t}.{f}": len(c.table(t).select("*").eq(f, v).execute().data) for t, f, v in LIVE}
    out["crm_receipts(sống)"] = len([x for x in c.table("crm_receipts").select("*").eq("po_no", PO).execute().data if not x.get("deleted")])
    out["crm_returns(sống)"] = len([x for x in c.table("crm_returns").select("*").eq("customer_po", PO).execute().data if not x.get("deleted")])
    return out
left = {k: v for k, v in live_rows().items() if v}
check("Không còn dòng sống nào của PO ở mọi bảng", not left, left)
# --- Xoá được cả 2 bản BG
for q in (Q, Q + "-R1"):
    try: _, rq = delete("quote", {"quotes": [{"customer": K, "quote_no": q, "date": "2026-11-28"}]}); check(f"Xoá được BG {q[-3:]}", bool(rq and rq.get("id")), rq)
    except Exception as e: check(f"Xoá được BG {q[-3:]}", False, str(e)[:200])
check("BG không còn", not c.table("crm_quotations_log").select("history_id").like("quote_no", Q + "%").execute().data)
if os.environ.get("NO_RESTORE"): print("BACKUP_ID", bid); print("KẾT QUẢ:", "OK" if not bad else f"{len(bad)} FAIL"); sys.exit(1 if bad else 0)
# --- Khôi phục bản chụp PO -> đủ lại (kể cả Chi phí, phiếu thu, trả hàng)
rr = rpc("restore", p_id=bid); check("Khôi phục PO OK", bool(rr and rr.get("restored")), rr)
back = live_rows(); check("Khôi phục đủ mọi bảng", all(back.values()), back)
# --- Dọn: xoá lại PO (bản chụp test) 
p2, r2 = delete("customer_po", {"orders": [{"customer": K, "po_number": PO}]}); check("Dọn: xoá lại PO", bool(r2 and r2.get("id")))
print("KẾT QUẢ:", "OK" if not bad else f"{len(bad)} FAIL"); sys.exit(1 if bad else 0)
