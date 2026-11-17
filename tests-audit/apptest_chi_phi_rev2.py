"""Chạy: python tests-audit/apptest_chi_phi_rev2.py — mở APP THẬT (Supabase giả RAM), vào tab Chi phí như người dùng:
GĐ thấy tổng chi phí phải trả + Net Profit đúng công thức; bật lọc khách → chọn từ danh sách; không còn ô tìm PO/NCC/mã;
Kế toán không thấy lãi. REAL_HIST=1: nạp crm_shared_history thật của STAGING (chỉ đọc) để kiểm không crash trên dữ liệu thật."""
import os, sys, json
S = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(S); sys.path.insert(0, S); sys.path.insert(0, R); os.chdir(R)
import _ramdb as realfake, supabase
from erp_expenses import normalize, ADDITIONAL, PENDING, ACTUAL_SHIP, cost_report
from erp_customs_profit import saved_rates
NET = "Net Profit (giá khai HQ)"   # 15–16/11 anh Alex: Net Profit theo giá mua khai HQ; số "lý thuyết" (bảng chi phí PO) hiện ở dòng phụ của thẻ
real_create = supabase.create_client
supabase.create_client = realfake.create_client
from streamlit.testing.v1 import AppTest
c = realfake.create_client(); db = c.db
def it(t, b, g, e, u, m, s=0):
    return {'Total price(VND)': t, 'Total buying price(VND)': b, 'GAP': g, 'End user(%)': e, 'Buyer(%)': u, 'Management fee(%)': m,
            'Import tax(%)': 0, 'VAT': 0, 'Transportation': s, 'Payback(%)': 0, 'Profit(VND)': t - b - g - e - u - m - s}
I1, I2 = it(10_000_000, 6_000_000, 500_000, 300_000, 200_000, 100_000, 400_000), it(20_000_000, 15_000_000, 0, 0, 0, 200_000)
db["crm_shared_history"] = [
    {"id": 1, "customer": "ACME", "quote_no": "PO-A1", "date": "2026-11-01", "profit_vnd": I1["Profit(VND)"], "total_price_vnd": I1["Total price(VND)"], "config_data": json.dumps({"full_data": [I1]})},
    {"id": 2, "customer": "BETA", "quote_no": "PO-B1", "date": "2026-10-03", "profit_vnd": I2["Profit(VND)"], "total_price_vnd": I2["Total price(VND)"], "config_data": json.dumps({"full_data": [I2]})}]
exp = normalize([{'Ngày chi': '2026-11-05', 'Tên khách hàng': 'ACME', 'Nhóm khoản chi': 'Đi lại', 'Phân loại': 'Taxi', 'Chi tiết': 'taxi giao hàng', 'Số lượng': 1, 'Số tiền': 150_000, 'Hạch toán': ADDITIONAL, 'Tham chiếu PO/bill': '', 'PO khách': ''},
                 {'Ngày chi': '2026-11-06', 'Tên khách hàng': 'ACME', 'Nhóm khoản chi': 'Vận chuyển', 'Phân loại': 'Vận chuyển', 'Chi tiết': 'bill xe', 'Số lượng': 1, 'Số tiền': 500_000, 'Hạch toán': ACTUAL_SHIP, 'Tham chiếu PO/bill': 'B9', 'PO khách': 'PO-A1'}])
for i, r in enumerate(exp, 1): r["id"] = i
if os.environ.get("REAL_HIST"):
    import tomllib
    sec = tomllib.load(open(".streamlit/secrets.toml", "rb"))["supabase"]; assert "qxmmqwrnbfibhvdimusl" in sec["url"]   # chỉ STAGING
    real = real_create(sec["url"], sec["key"])
    db["crm_shared_history"] = real.table("crm_shared_history").select("*").execute().data
    exp = real.rpc("crm_company_expense_snapshot", {}).execute().data
CALLS = []
class RPC(realfake.RPC):
    def execute(self):
        CALLS.append(self.name)
        if self.name == "crm_company_expense_snapshot": return realfake.Res(exp)
        if self.name == "crm_recovery_generation": return realfake.Res("g-test")
        return super().execute()
realfake.Client.rpc = lambda self, name, args=None, **k: RPC(name, args)
out, bad = {}, []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info); (None if ok else bad.append(name))
def open_page(user):
    at = AppTest.from_file(os.path.join(R, "streamlit_app.py"), default_timeout=300)
    at.query_params["s"] = f"tok-{user}"; at.session_state["main_nav"] = "Chi phí"
    return at.run(timeout=300)
at = open_page("audit_gd")
check("GĐ mở Chi phí không lỗi", not at.exception, [str(e.message)[:300] for e in at.exception])
check("Chỉ còn 1 ô 🔍 chung thanh đầu (15/11), không ô tìm PO/NCC/mã riêng", [t.key for t in at.text_input if t.key == "gsearch"] == ["gsearch"], [t.key for t in at.text_input])
m = {x.label: x.value for x in at.metric}; d = {x.label: x.delta for x in at.metric}; print(m, d)
print("nav", at.session_state["main_nav"] if "main_nav" in at.session_state else None, "auth", "auth_user" in at.session_state,
      "headers", [h.value for h in at.header][:4], "errors", [str(e.value)[:200] for e in at.error][:4])
hq = saved_rates(db.get("crm_customs_valuation_lines", []))
want = cost_report(db["crm_shared_history"], exp, hq_rates=hq)
check("Net Profit = báo cáo chung (cost_report, giá khai HQ)", m.get(NET) in (f"{float(want['net']):,.0f} VND", "Chưa đủ"), (m, want['net']))
if not os.environ.get("REAL_HIST"):
    # ACME: 10tr − (6tr+0.5+0.3+0.2+0.1+cước thực 0.5 thay 0.4) − taxi 0.15 = 2.25tr ; BETA: 4.8tr
    check("Net Profit lý thuyết toàn công ty đúng tay", d.get(NET) == "Lý thuyết 7,050,000 VND", d)
    check("Tổng chi phí phải trả = báo cáo chung", m.get("Tổng chi phí phải trả") == f"{float(want['cost']):,.0f} VND", (m, want['cost']))
    at.toggle(key="expense_cus_on").set_value(True).run(timeout=300)
    ms = at.multiselect(key="expense_cus")
    check("Bật lọc → hiện danh sách khách", ms.options == ["ACME", "BETA"], ms.options)
    ms.set_value(["ACME"]).run(timeout=300)
    m = {x.label: x.value for x in at.metric}; d = {x.label: x.delta for x in at.metric}
    acme = cost_report(db["crm_shared_history"], exp, ["ACME"], hq_rates=hq)
    check("Lọc ACME: Net lý thuyết 2.250.000 (đúng tay)", d.get(NET) == "Lý thuyết 2,250,000 VND", d)
    check("Lọc ACME: Net = báo cáo chung", m.get(NET) == f"{float(acme['net']):,.0f} VND", (m, acme['net']))
    lines = next(df.value for df in at.dataframe if "Khoản" in df.value.columns); print(lines.to_string())
    check("Có đủ GAP/End user/Buyer/Quản lý/Tiền mua NCC", {"Tiền mua NCC (giá khai HQ)", "GAP", "End user", "Buyer", "Quản lý"} <= set(lines["Khoản"]), list(lines["Khoản"]))
    at.toggle(key="expense_cus_on").set_value(False).run(timeout=300)
    check("Tắt lọc → về toàn công ty", {x.label: x.value for x in at.metric}.get(NET) == f"{float(want['net']):,.0f} VND")
    check("Không lỗi sau thao tác", not at.exception, [str(e.message)[:300] for e in at.exception])
    # 13/11 audit: đổi hạch toán / phân loại dòng ĐÃ LƯU không được làm trừ trùng vận chuyển (cùng quy tắc lúc nhập)
    def saved_action(button, **pick):
        at.multiselect(key=next(w.key for w in at.multiselect if w.label == "Chọn dòng cần xử lý")).set_value([2])
        for label, val in pick.items(): next(w for w in at.selectbox if w.label == label).set_value(val)
        CALLS.clear(); next(b for b in at.button if b.label == button).click().run(timeout=300)
        return [str(e.value) for e in at.error]
    errs = saved_action("Ghi nhận đối soát", **{"Hạch toán sau đối soát": ADDITIONAL})
    check("Đối soát: vận chuyển gắn PO không đổi sang Chi bổ sung", any("Vận chuyển gắn PO" in e for e in errs)
          and "crm_reconcile_company_expenses" not in CALLS, (errs, CALLS))
    errs = saved_action("Lưu phân loại", **{"Phân loại khoản đã lưu": "Taxi"})
    check("Phân loại: vận chuyển thực tế không đổi sang Taxi", any("Vận chuyển thực tế cần" in e for e in errs)
          and "crm_classify_company_expenses" not in CALLS, (errs, CALLS))
    errs = saved_action("Ghi nhận đối soát", **{"Hạch toán sau đối soát": PENDING})
    check("Đối soát hợp lệ vẫn gọi RPC (DB giả không có RPC này)", "crm_reconcile_company_expenses" in CALLS
          and not any("Vận chuyển" in e for e in errs), (errs, CALLS))
    kt = open_page("audit_kt")
    check("Kế toán mở không lỗi", not kt.exception, [str(e.message)[:300] for e in kt.exception])
    check("Kế toán không thấy Net Profit", not [x for x in kt.metric if x.label in (NET, "Tổng chi phí phải trả")])
    check("Kế toán vẫn nhập chi phí", "Nhập chi phí" in [t.label for t in kt.tabs])
print("FAIL", len(bad), bad)
sys.exit(1 if bad else 0)
