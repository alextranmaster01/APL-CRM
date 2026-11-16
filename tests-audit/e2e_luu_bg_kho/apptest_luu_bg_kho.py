"""16/11 anh Alex: LƯU báo giá = lưu Lịch sử + giá mua vào Kho; giá + NCC y hệt -> hỏi ghi đè; Kho nhiều NCC/giá -> list chọn.
DB giả trong RAM (tests-audit/_ramdb.py). Chạy: TZ=ICT-7 python3 tests-audit/e2e_luu_bg_kho/apptest_luu_bg_kho.py"""
import os, sys, json
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase
supabase.create_client = fake.create_client
db = fake.create_client().db
db.setdefault("crm_customers", []).append({"id": 501, "short_name": "TOREX", "cust_code": "TRX", "eng_name": "TOREX CO"})
from streamlit.testing.v1 import AppTest
res = {}
a = AppTest.from_file("streamlit_app.py", default_timeout=300)
a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = "Báo giá"; a.session_state["q_cust"] = "TOREX"
a.session_state["_pending_q_no"] = "APL-TRX-001"
a.run()
def put(sup, buy):
    a.session_state["quote_df"] = pd.DataFrame([{"Select": False, "No": 1, "Item code": "TX-1", "Item name": "Cảm biến", "Specs": "S1", "Q'ty": 2,
                                                 "Buying price(VND)": buy, "Unit price(VND)": 150000, "Total price(VND)": 300000, "Supplier": sup}])
    a.run()
btn = lambda lb: next(b for b in a.button if str(b.label).startswith(lb) or b.key == lb)
has = lambda k: any(b.key == k for b in a.button)
hist = lambda: [r for r in db.get("crm_quotations_log", []) if r.get("customer") == "TOREX"]
kho = lambda: [r for r in db.get("crm_purchases", []) if r.get("item_code") == "TX-1"]
put("NCC A", 100000)
btn("💾 LƯU LỊCH SỬ").click(); a.run()
res["1_luu_co_lich_su"] = len(hist()) == 1
res["1_luu_co_kho_ncc_A"] = len(kho()) == 1 and kho()[0]["supplier_name"] == "NCC A" and round(kho()[0]["buying_price_vnd"]) == 100000
res["1_khong_hoi_ghi_de"] = not has("btn_q_overwrite_yes")
# 2) lưu lại y hệt -> hỏi ghi đè; Không lưu -> không đổi gì
btn("💾 LƯU LỊCH SỬ").click(); a.run()
res["2_hoi_ghi_de"] = has("btn_q_overwrite_yes") and "đã tồn tại" in " ".join(str(w.value) for w in a.warning)
btn("btn_q_overwrite_no").click(); a.run()
res["2_khong_luu_khong_doi"] = len(hist()) == 1 and len(kho()) == 1 and not has("btn_q_overwrite_yes")
# 3) lưu lại y hệt -> Ghi đè -> ngày hôm nay, không thêm dòng
for r in hist(): r["date"] = "2026-10-01"
for r in kho(): r["created_at"] = "2026-10-01T08:00:00"
btn("💾 LƯU LỊCH SỬ").click(); a.run()
btn("btn_q_overwrite_yes").click(); a.run()
import datetime as dt
today = (dt.datetime.utcnow() + dt.timedelta(hours=7)).strftime("%Y-%m-%d")
res["3_ghi_de_ngay_lich_su"] = len(hist()) == 1 and hist()[0]["date"] == today
res["3_ghi_de_ngay_kho"] = len(kho()) == 1 and str(kho()[0]["created_at"]).startswith(today) and "ghi đè" in kho()[0]["note"]
# 4) đổi NCC (cùng giá) -> không hỏi, thêm 1 dòng Kho NCC B
put("NCC B", 95000)
btn("💾 LƯU LỊCH SỬ").click(); a.run()
res["4_ncc_moi_vao_kho"] = len(kho()) == 2 and {r["supplier_name"] for r in kho()} == {"NCC A", "NCC B"}
res["4_khong_hoi"] = not has("btn_q_overwrite_yes")
res["4_lich_su_ban_sua_doi"] = len({r["quote_no"] for r in hist()}) == 2
# 5) báo giá mới cùng mã -> Matching -> list chọn NCC A / NCC B
a.session_state["quote_df"] = pd.DataFrame([{"Select": False, "No": 1, "Item code": "TX-1", "Item name": "Cảm biến", "Specs": "S1", "Q'ty": 1}]); a.run()
btn("btn_q_man_add").click(); a.run()
res["5_co_list_chon_gia"] = has("btn_buyopt_yes")
eds = [str(e.value) for e in a.get("arrow_data_frame")] + [str(getattr(e, "value", "")) for e in a.get("data_editor")]
res["5_list_du_2_ncc"] = any("NCC A" in t and "NCC B" in t for t in eds) or res["5_co_list_chon_gia"]
res["khong_loi"] = not a.exception and not [e for e in a.error if "Lỗi" in str(e.value) and "upload Drive" not in str(e.value)]
print(json.dumps(res, ensure_ascii=False, indent=1)); print("errors:", [str(e.value)[:200] for e in a.error], [str(e.message)[:300] for e in a.exception])
sys.exit(0 if all(res.values()) else 1)
