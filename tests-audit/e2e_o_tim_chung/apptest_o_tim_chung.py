"""Chạy: python tests-audit/e2e_o_tim_chung/apptest_o_tim_chung.py — APP THẬT (Supabase giả RAM), như người dùng:
mọi tab không còn ô tìm riêng; 1 ô 🔍 chung thanh đầu: gõ → tab đang mở lọc ngay + chip ✕; kết quả chia nhóm, bấm → đúng tab/PO (cập nhật 28/11 theo #471: màn chọn Quản lý PO, kết quả nhóm + Mở danh sách);
↻ chung; gõ ở 🔍 KHÔNG thêm lần gọi DB (đếm truy vấn trước/sau)."""
import os, sys
S = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(S)); sys.path[:0] = [os.path.dirname(S), R]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
from streamlit.testing.v1 import AppTest
c = fake.create_client(); db = c.db
db["db_customer_orders"] = [{"id": i, "customer": cu, "po_number": po, "order_date": "2026-11-0%d" % i, "item_code": code, "item_name": nm, "qty": 1,
                             "unit_price": 100, "total_price": 100} for i, (cu, po, code, nm) in enumerate(
    [("ACME", "PO-TIM-001", "SKU-AAA", "Van khí nén"), ("BETA", "PO-TIM-002", "SKU-BBB", "Cảm biến"), ("GAMMA", "PO-KHAC-9", "SKU-CCC", "Xi lanh")], 1)]
db["db_supplier_orders"] = [{"id": 1, "customer": "ACME", "customer_po": "PO-TIM-001", "po_number": "NCC-TIM-77", "supplier": "SMC", "item_code": "SKU-AAA", "qty": 1}]
db["crm_payments"] = [{"id": 1, "po_no": "PO-TIM-002", "partner": "BETA", "invoice_no": "HD-TIM-55"}]
db["crm_purchases"] = [{"id": 1, "item_code": "SKU-AAA", "item_name": "Van khí nén", "qty": 3}]
db["crm_repair_jobs"] = [{"id": 1, "job_key": "SC-1", "serial_no": "SER-TIM-1", "item_name": "Bơm", "customer": "ACME"}]
class RPC(fake.RPC):
    def execute(self):
        if self.name == "crm_company_expense_snapshot": return fake.Res([])
        if self.name == "crm_recovery_generation": return fake.Res("g-test")
        return super().execute()
fake.Client.rpc = lambda self, name, args=None, **k: RPC(name, args)
N = [0]; _ex = fake.Q.execute
def _count(self): N[0] += 1; return _ex(self)
fake.Q.execute = _count
bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info if not ok else ""); (None if ok else bad.append(name))
OLD = {"po_search_kw", "pf_q", "suppay_q", "doc_q", "erp_find_task", "pt_q", "search_pur", "q_sku", "aud_q", "qh_qno", "search_import_master", "gsearch_x"}
PAGES = ["Trung tâm công việc", "Việc hôm nay", "Dashboard", "Báo giá", "Quản lý PO", "Dự án", "Tracking", "Giao nhận & sửa chữa",
         "Hóa đơn & Chứng từ", "Chi phí", "Kho hàng", "Master data", "Người dùng"]
def new(page, user="audit_gd"):
    at = AppTest.from_file(os.path.join(R, "streamlit_app.py"), default_timeout=300)
    at.query_params["s"] = f"tok-{user}"; at.session_state["main_nav"] = page
    return at.run(timeout=300)
def btn(at, key): return next((b for b in at.button if b.key == key), None)
# 1) Mọi tab: không lỗi, không còn ô tìm riêng, ô 🔍 chung + ↻ luôn có
for pg in PAGES:
    at = new(pg)
    keys = [t.key for t in at.text_input]
    check(f"{pg}: mở không lỗi", not at.exception, [str(e.message)[:200] for e in at.exception])
    check(f"{pg}: có 🔍 chung + ↻", "gsearch" in keys and btn(at, "hdr_refresh") is not None, keys)
    check(f"{pg}: không còn ô tìm riêng", not (set(keys) & OLD), set(keys) & OLD)
# 2) Quản lý PO (28/11: trang chính là màn chọn chức năng → vào danh sách PO khách như người dùng) → gõ 🔍 lọc ngay danh sách, không thêm lần gọi DB
at = new("Quản lý PO"); btn(at, "po_hub_customer").click().run(timeout=300); at.run(timeout=300)
n0 = N[0]; at.run(timeout=300); base = N[0] - n0
at.text_input(key="gsearch").set_value("TIM").run(timeout=300)
n1 = N[0]; at.run(timeout=300); typed = N[0] - n1
check("Gõ 🔍 không thêm lần gọi DB mỗi lần bấm", typed <= base, f"trước {base} · sau {typed}")
check("Quản lý PO lọc theo chữ ở 🔍", at.session_state["po_search_kw"] == "TIM" if "po_search_kw" in at.session_state else False,
      at.session_state["po_search_kw"] if "po_search_kw" in at.session_state else None)
shown = "\n".join(d.value.to_string() for d in at.dataframe)
check("Danh sách có PO khớp, không có PO không khớp", "PO-TIM-001" in shown and "PO-KHAC-9" not in shown, shown[:300])
check("Có chip 🔍 TIM ✕", btn(at, "po_search_kw__x") is not None, [x.key for x in at.button][:40])
if btn(at, "po_search_kw__x"):
    btn(at, "po_search_kw__x").click().run(timeout=300)
    check("Bấm ✕ bỏ lọc + xoá 🔍", not at.session_state["po_search_kw"] and not at.session_state["gsearch"])
# 3) Ở trang không có danh sách: gõ → màn kết quả. PO NCC khớp chính xác lên đầu → bấm Mở → hồ sơ PO khách gốc; mã hàng → 'Mở danh sách' Kho lọc sẵn
at = new("Việc hôm nay")
at.text_input(key="gsearch").set_value("NCC-TIM-77").run(timeout=300)
check("PO NCC khớp chính xác lên đầu (nút Mở)", btn(at, "gs_exact_0") is not None and "NCC-TIM-77" in btn(at, "gs_exact_0").label)
if btn(at, "gs_exact_0"): btn(at, "gs_exact_0").click().run(timeout=300)
check("Bấm Mở → hồ sơ PO khách gốc", not at.exception and any("PO-TIM-001" in m.value for m in at.markdown), [str(e.message)[:200] for e in at.exception])
for q, page, key in (("SKU-AAA", "Kho hàng", "search_pur"), ("SER-TIM-1", "Giao nhận & sửa chữa", "repair_search")):
    at = new("Việc hôm nay")
    at.text_input(key="gsearch").set_value(q).run(timeout=300)
    more = [b for b in at.button if (b.key or "").startswith(("gs_more_", "gs_exact_"))]
    check(f"{q}: có kết quả để mở", bool(more), [x.key for x in at.button if (x.key or "").startswith("gs_")])
    m = next((b for b in more if (b.key or "").startswith("gs_more_")), None) or (more[0] if more else None)
    if not m: continue
    m.click().run(timeout=300)
    check(f"{q} → mở {page}", at.session_state["main_nav"] == page, at.session_state["main_nav"])
    check(f"{page} đã lọc sẵn {q}", key in at.session_state and at.session_state[key] == q, at.session_state[key] if key in at.session_state else None)
    check(f"{page}: không lỗi", not at.exception, [str(e.message)[:200] for e in at.exception])
# 4) Sales chỉ thấy khách của mình (không lộ PO khách khác qua 🔍) – audit_sales không gán khách thì thấy hết: chỉ kiểm không lỗi
at = new("Quản lý PO", "audit_sales"); at.text_input(key="gsearch").set_value("TIM").run(timeout=300)
check("Sales gõ 🔍 không lỗi", not at.exception, [str(e.message)[:200] for e in at.exception])
# 5) ↻ chung
at.button(key="hdr_refresh").click().run(timeout=300)
check("↻ làm mới không lỗi", not at.exception)
print("\nKẾT QUẢ:", "ĐẠT HẾT" if not bad else f"{len(bad)} LỖI: {bad}")
sys.exit(1 if bad else 0)
