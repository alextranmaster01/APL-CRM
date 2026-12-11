"""21/11 anh Alex (tab Báo giá main): (1) Review thiếu Item code / Specs, TOTAL hiện "None"; (2) Matching Nozzle 2.0/4.5, 2.4/5.0
không ra giá đã mua / đã báo. Dữ liệu = đúng các dòng thật trên Supabase main (Kho, PO NCC, Lịch sử BG) của 2 item này.
DB giả trong RAM. Chạy: TZ=ICT-7 python3 tests-audit/e2e_matching_nozzle/apptest_matching_nozzle.py"""
import os, sys, json
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase
supabase.create_client = fake.create_client
db = fake.create_client().db
db.setdefault("crm_customers", []).append({"id": 601, "short_name": "AJAX", "cust_code": "AJX", "eng_name": "NEXGA AJAX"})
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
import io, openpyxl
SAVED = []                                   # bắt file Excel báo giá khi XUẤT (không cần Drive)
_save = openpyxl.Workbook.save
def _cap(self, f):
    _save(self, f)
    if isinstance(f, io.BytesIO): SAVED.append(f.getvalue())
openpyxl.Workbook.save = _cap
from streamlit.testing.v1 import AppTest
from streamlit.testing.v1 import element_tree as _et
_gws = _et.get_widget_state
def _safe_gws(node):                         # 12/2026: màn Review xoá key widget đang ẩn (q_line_costs, q_paste_c) -> AppTest bỏ qua, trình duyệt thật không ảnh hưởng
    try: return _gws(node)
    except KeyError: return None
_et.get_widget_state = _safe_gws
res = {}
a = AppTest.from_file("streamlit_app.py", default_timeout=300)
a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = "Báo giá"; a.session_state["q_cust"] = "AJAX"
a.session_state["_pending_q_no"] = "NEXGA-ERSA NOZZLE-20261121"
a.run()
# 12/2026 Báo giá mở ở màn hub: + Tạo mới → Báo giá hàng mới (Nhập tay) mới có bảng + nút Matching
for _k in (("quote_hub_create", "hub_quote_new"), ("quote_new_type",)): next(b for b in a.button if b.key in _k).click(); a.run()   # main | staging
a.session_state["q_cust"] = "AJAX"; a.session_state["q_no"] = "NEXGA-ERSA NOZZLE-20261121"
a.session_state["quote_df"] = pd.DataFrame([{"Select": False, "No": i + 1, "Item code": n, "Item name": n, "Specs": n, "Q'ty": q}
                                            for i, (n, q) in enumerate([("Nozzle 2.0/4.5", 3), ("Nozzle 2.4/5.0", 1)])])
a.run()
btn = lambda *lb: next(b for b in a.button if any(str(b.label).startswith(x) or b.key == x for x in lb))   # nhiều nhãn: main | staging
btn("btn_q_man_add").click(); a.run()
q = a.session_state["quote_df"].to_dict("records")
print([(r["Item code"], r["Buying price(RMB)"], r["Buying price(VND)"], r["Supplier"], r["Unit price(VND)"], r["Cảnh báo"]) for r in q])
# 12/2026 (Codex): giá mua từ lịch sử KHÔNG tự điền khi không khớp tuyệt đối – hiện tham khảo 330 RMB + ⚖️ cần xác nhận
res["2_gia_mua_330_tham_khao"] = all("Giá mua tham khảo 330.00 RMB" in r["Cảnh báo"] and "⚖️" in r["Cảnh báo"] for r in q)
res["2_khong_tu_dien_gia_mua"] = all(not float(r["Buying price(RMB)"] or 0) for r in q)
res["2_gia_da_bao_3tr5"] = all(round(float(r["Unit price(VND)"])) == 3500000 for r in q)
res["2_ghi_nguon"] = all("💡 Giá mua" in r["Cảnh báo"] and "01/11/2026" in r["Cảnh báo"] and "💬 Đã báo 3,500,000" in r["Cảnh báo"] for r in q)
res["2_khong_lan_size"] = "2.4/5.0" not in q[0]["Cảnh báo"]
btn("🔍 REVIEW BÁO GIÁ", "q_btn_review").click(); a.run()
rv = next(d.value for d in a.dataframe if "Total price(VND)" in d.value.columns and "Buying price(RMB)" not in d.value.columns)
print(rv.to_string())
res["1_item_code_specs"] = list(rv["Item code"][:2]) == ["Nozzle 2.0/4.5", "Nozzle 2.4/5.0"] and list(rv["Specs"][:2]) == ["Nozzle 2.0/4.5", "Nozzle 2.4/5.0"]
res["1_total_khong_none"] = "None" not in rv.iloc[-1].astype(str).tolist() and not rv.iloc[-1].isna().any()
# 3) XUẤT BÁO GIÁ: file Excel hiện đủ như bảng review (Item code + Specs)
btn("q_close_review").click(); a.run()      # 12/2026: đang Review chỉ còn Review -> quay lại mới có nút Xuất
btn("📤 XUẤT BÁO GIÁ", "q_btn_export").click(); a.run()
if not SAVED: a.run()
ws = openpyxl.load_workbook(io.BytesIO(SAVED[-1])).active if SAVED else None
rows = [[c for c in r if c is not None] for r in ws.iter_rows(values_only=True)] if ws else []
print([r for r in rows if any("Nozzle" in str(c) for c in r)])
hdr = next((r for r in ws.iter_rows(values_only=True) if "Specs" in [str(c) for c in r]), None) if ws else None
res["3_xuat_file"] = bool(SAVED)
if hdr:
    ci, si = [str(c) for c in hdr].index("Item code"), [str(c) for c in hdr].index("Specs")
    lines = [r for r in ws.iter_rows(values_only=True) if any("Nozzle" in str(c) for c in r)]
    res["3_file_du_code_specs"] = [(r[ci], r[si]) for r in lines] == [("Nozzle 2.0/4.5", "Nozzle 2.0/4.5"), ("Nozzle 2.4/5.0", "Nozzle 2.4/5.0")]
else: res["3_file_du_code_specs"] = False
# 4) Ca thật 21/11: LƯU BG hôm nay tự thêm dòng Kho "Nozzle 2.0/4.5" (khớp tuyệt đối) -> khung ⚖️ vẫn phải hiện giá cũ + lịch sử PO/BG
for n, i in (("Nozzle 2.0/4.5", 21999), ("Nozzle 2.4/5.0", 22000)):
    db["crm_purchases"].append({"id": i, "item_code": n, "item_name": n, "specs": n, "buying_price_rmb": 330.0, "exchange_rate": 4000.0, "buying_price_vnd": 1320000.0,
                                "supplier_name": "01 AP TC SOURCE", "customer": "AJAX", "po_no": "", "created_at": "2026-11-21T08:30:20",
                                "note": "Giá NCC mới 21/11/2026 – BG NEXGA-ERSA NOZZLE-20261121 (alex)"})
import streamlit as _st; _st.cache_data.clear()      # DB giả sửa thẳng (không qua app) -> xoá cache như sau khi LƯU thật
a.session_state["quote_df"] = pd.DataFrame([{"Select": False, "No": i + 1, "Item code": n, "Item name": n, "Specs": n, "Q'ty": q}
                                            for i, (n, q) in enumerate([("Nozzle 2.0/4.5", 3), ("Nozzle 2.4/5.0", 1)])])
for j, r in enumerate(db.get("crm_quotations_log", [])): r.setdefault("winrate_row_id", 10000 + j)   # RAM DB: dòng XUẤT vừa lưu chưa có cột này
a.session_state["_q_buyopt"] = {}; a.session_state["_buyopt_decided"] = set()
a.run(); btn("btn_q_man_add").click(); a.run()
opt = next((d.value for d in a.get("arrow_data_frame") if "Nguồn" in getattr(d.value, "columns", [])), None)
if opt is None:
    eds = [e for e in a.get("data_editor")] if hasattr(a, "get") else []
opt_txt = opt.to_string() if opt is not None else " ".join(str(getattr(e, "value", "")) for e in a.get("data_editor"))
print(opt_txt)
res["4_co_khung_chon_gia"] = any(b.key == "btn_buyopt_yes" for b in a.button)
res["4_hien_gia_cu_po_ncc_bg_kho"] = all(t in opt_txt for t in ("PO NCC 01APTC-KCHE4-1-1", "Kho 23/09/2026", "21/11/2026"))
res["4_lich_su_po_bg"] = "PO VTN00001451" in opt_txt and "BG NEXGA-BG261101-01-20261101-R1" in opt_txt
res["4_don_gia_da_bao"] = all(round(float(r["Unit price(VND)"])) == 3500000 for r in a.session_state["quote_df"].to_dict("records"))
res["khong_loi"] = not a.exception
print(json.dumps(res, ensure_ascii=False, indent=1)); print("errors:", [str(e.value)[:200] for e in a.error], [str(e.message)[:300] for e in a.exception])
sys.exit(0 if all(res.values()) else 1)
