"""Chạy: python tests-audit/e2e_lich_su_item/apptest_lich_su_item.py [snapshot.json] — APP THẬT (Supabase giả RAM), như người dùng:
gõ 1 mã hàng ở 🔍 → thấy ngay giá mua gần nhất + NCC, đã bán cho khách nào/giá/PO, bấm 📄 Mở PO → hồ sơ PO; Sales không thấy giá mua;
gõ KHÔNG thêm lần gọi DB. snapshot.json = {bảng: [dòng]} (dữ liệu thật chỉ đọc, KHÔNG commit); không có thì dùng mẫu dưới."""
import os, sys, json
S = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(S)); sys.path[:0] = [os.path.dirname(S), R]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
from streamlit.testing.v1 import AppTest
c = fake.create_client(); db = c.db
snap = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else {
    "db_customer_orders": [{"id": 1, "customer": "ACME", "po_number": "PO-IH-1", "order_date": "22/10/2026", "item_code": "258787", "item_name": "Chổi vệ sinh 2.5mm", "qty": 2, "unit_price": 560000, "total_price": 1120000},
                           {"id": 2, "customer": "ACME", "po_number": "PO-IH-2", "order_date": "03/11/2026", "item_code": "N/A", "item_name": "Wiper roll", "qty": 100, "unit_price": 648000, "total_price": 64800000}],
    "db_supplier_orders": [{"id": 1, "customer": "ACME", "customer_po": "PO-IH-1", "po_number": "NCC-IH-1", "supplier": "AP TC", "order_date": "22/10/2026", "item_code": "258787", "qty": 2, "buying_price_vnd": 60000}],
    "crm_purchases": [{"id": 1, "item_code": "258787", "item_name": "Chổi vệ sinh 2.5mm", "supplier_name": "AP TC", "buying_price_rmb": 15, "exchange_rate": 4000, "created_at": "2026-11-10T04:06:38"}]}
for t, rows in snap.items(): db[t] = [dict(r) for r in rows]
CODE = os.environ.get("IH_CODE", "258787"); PO1 = next(r["po_number"] for r in db["db_customer_orders"] if r["item_code"] == CODE)
# thêm 1 lần bán item đó cho khách thứ 2 (TEST) để kiểm "bán cho nhiều khách", mới nhất lên đầu
db["db_customer_orders"].append({"id": 9999, "customer": "TEST-IH KHACH 2", "po_number": "TEST-IH-PO9", "order_date": "15/11/2026", "item_code": CODE,
                                 "item_name": "x", "qty": 1, "unit_price": 777000, "total_price": 777000})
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
def new(page, user="audit_gd"):
    at = AppTest.from_file(os.path.join(R, "streamlit_app.py"), default_timeout=300)
    at.query_params["s"] = f"tok-{user}"; at.session_state["main_nav"] = page
    return at.run(timeout=300)
txt = lambda at: "\n".join(m.value for m in at.markdown)
dfs = lambda at: [d.value for d in at.dataframe]
at = new("Việc hôm nay"); at.run(timeout=300); print("EXC", [str(e.message)[:400] for e in at.exception], [t.key for t in at.text_input][:5], [m.value[:80] for m in at.markdown][:5])
n0 = N[0]; at.run(timeout=300); base = N[0] - n0
at.text_input(key="gsearch").set_value(CODE).run(timeout=300)
n1 = N[0]; at.run(timeout=300); typed = N[0] - n1
check("Không lỗi", not at.exception, [str(e.message)[:300] for e in at.exception])
check("Gõ mã hàng ở 🔍 không thêm lần gọi DB", typed <= base, f"trước {base} · sau {typed}")
t = txt(at); print(t[:600])
check("Có khối 📦 Lịch sử mua bán", "Lịch sử mua bán" in t)
check("Có giá mua gần nhất + NCC", "Giá mua gần nhất" in t)
check("Đã bán cho 2 khách", "cho **2** khách" in t, t)
check("Giá bán gần nhất = lần bán mới nhất 777,000", "777,000" in t)
sell = next((d for d in dfs(at) if "Khách" in d.columns), None)
check("Bảng đã bán có Khách/PO/Đơn giá, mới nhất trước", sell is not None and list(sell["PO khách"])[:2] == ["TEST-IH-PO9", PO1] and "Đơn giá" in sell.columns, sell)
buy = next((d for d in dfs(at) if "Giá mua" in d.columns), None)
check("Bảng giá mua có NCC + PO NCC", buy is not None and {"NCC", "PO NCC"} <= set(buy.columns) and len(buy) >= 1, buy)
b = next((b for b in at.button if b.key == "gs_ih_1"), None)
check(f"Có nút 📄 Mở PO {PO1}", b is not None and PO1 in b.label, [x.label for x in at.button if (x.key or "").startswith("gs_ih")])
if b:
    b.click().run(timeout=300)
    check("Bấm → mở hồ sơ PO đúng PO", not at.exception and any(f"### {PO1}" in m.value for m in at.markdown), [str(e.message)[:200] for e in at.exception])
# mã 'N/A' không gộp nhầm các item khác nhau: gõ tên hàng ra đúng item
at = new("Việc hôm nay"); at.text_input(key="gsearch").set_value("Wiper").run(timeout=300)
check("Mã N/A: tìm theo tên vẫn ra lịch sử", not at.exception and "Lịch sử mua bán" in txt(at), [str(e.message)[:200] for e in at.exception])
# Kế toán (không có quyền see_cost): thấy giá bán, không thấy giá mua. Sales có see_cost theo PERMS (làm báo giá) -> chỉ kiểm không lỗi
at = new("Việc hôm nay", "audit_sales"); at.text_input(key="gsearch").set_value(CODE).run(timeout=300)
check("Sales không lỗi", not at.exception and "Lịch sử mua bán" in txt(at), [str(e.message)[:200] for e in at.exception])
at = new("Việc hôm nay", "audit_kt"); at.text_input(key="gsearch").set_value(CODE).run(timeout=300)
check("Kế toán không thấy giá mua", not at.exception and "Giá mua" not in txt(at) and not any("Giá mua" in d.columns for d in dfs(at)), [str(e.message)[:200] for e in at.exception])
# gõ 2 ký tự: không hiện khối
at = new("Việc hôm nay"); at.text_input(key="gsearch").set_value("25").run(timeout=300)
check("Gõ <3 ký tự không hiện khối", "Lịch sử mua bán" not in txt(at))
print("\nKẾT QUẢ:", "ĐẠT HẾT" if not bad else f"{len(bad)} LỖI: {bad}")
