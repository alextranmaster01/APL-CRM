"""20/11 anh Alex: Quản lý PO – đang nhập/upload PO mới thì ẨN HẲN danh sách PO + thanh lọc, chỉ còn nút ← Quay lại danh sách PO
(bấm = huỷ bản nháp). Upload PO vẫn lấy giá mua từ báo giá / Kho. DB RAM, bấm nút thật.
Chạy: TZ=ICT-7 python3 tests-audit/e2e_an_ds_po_khi_nhap/apptest_an_ds_po.py"""
import os, sys, json, io
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase
supabase.create_client = fake.create_client
db = fake.create_client().db
db.setdefault("crm_customers", []).append({"id": 701, "short_name": "NOZCO", "cust_code": "NOZ", "eng_name": "NOZ CO"})
db.setdefault("db_customer_orders", []).extend({"id": 71000 + i, "po_number": f"PO-OLD-{i:02d}", "customer": "NOZCO", "po_date": "2026-10-01",
    "item_code": f"OLD{i}", "item_name": f"Hàng cũ {i}", "qty": 1, "unit_price": 100000, "total_price": 100000} for i in range(1, 11))
db.setdefault("crm_purchases", []).append({"id": 72001, "item_code": "NZ-20", "item_name": "Nozzle 2.0/4.5", "specs": "2.0/4.5", "buying_price_rmb": 40,
    "exchange_rate": 3600, "buying_price_vnd": 144000, "supplier_name": "NCC NOZZLE", "created_at": "2026-11-01T00:00:00"})
from streamlit.testing.v1 import AppTest
from streamlit.delta_generator import DeltaGenerator
UP = []
_orig_up = DeltaGenerator.file_uploader
DeltaGenerator.file_uploader = lambda self, label, *a, **k: list(UP) if str(label).startswith("Upload PO") else _orig_up(self, label, *a, **k)
a = AppTest.from_file("streamlit_app.py", default_timeout=300)
a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = "Quản lý PO"
reg = lambda: any("Số PO" in list(getattr(d.value, "columns", [])) and len(d.value) >= 10 for d in a.get("arrow_data_frame"))   # bảng danh sách 10 PO cũ
loc = lambda: any(b.key == "po_register_clear" for b in a.button)   # nút trong Lọc = thanh lọc đang render
has_btn = lambda k: any(b.key == k for b in a.button)
res = {}
a.run()
res["0_list_hien"] = reg() and loc() and has_btn("po_open_editor") and not has_btn("po_back_to_register")
a.button(key="po_open_editor").click(); a.run()
res["1_nhap_moi_an_list"] = not reg() and not loc() and has_btn("po_back_to_register")
buf = io.BytesIO(); pd.DataFrame([[1, "NZ-20", "Nozzle 2.0/4.5", "2.0/4.5", 4, 300000]], columns=["No", "Item code", "Item name", "Specs", "Q'ty", "Unit price"]).to_excel(buf, index=False)
buf.seek(0); buf.name = "PO-NEW-1.xlsx"; UP[:] = [buf]
a.session_state["_pending_po_no"] = "PO-NEW-1"; a.session_state["_pending_po_cust"] = "NOZCO"; a.run()
a.button(key="btn_load_po_action").click(); a.run()
df = a.session_state["po_main_df"]
res["2_upload_co_nhap"] = len(df) == 1
res["2_upload_an_list"] = not reg() and not loc() and has_btn("po_back_to_register")
r0 = df.to_dict("records")[0] if len(df) else {}
res["2_gia_mua_tu_kho"] = round(r0.get("Buying price(VND)", 0) or 0) == 144000 and r0.get("Supplier") == "NCC NOZZLE"
ver = a.session_state["po_upload_ver"] if "po_upload_ver" in a.session_state else 0
UP[:] = []
a.button(key="po_back_to_register").click(); a.run()
res["3_quay_lai_huy_nhap"] = a.session_state["po_main_df"].empty and a.session_state["po_upload_ver"] == ver + 1 and not a.session_state["po_no_input_val"] if "po_no_input_val" in a.session_state else a.session_state["po_main_df"].empty
res["3_list_hien_lai"] = reg() and loc() and has_btn("po_open_editor")
# 4) Xem/Sửa 1 PO cũ: tick dòng (= chọn PO) -> chỉ hồ sơ PO, không danh sách / bộ lọc
g = next(k for k in [("nozco", "po-old-03")])
a.session_state["_po_reg_selected"] = (g, ""); a.run()
res["4_xem_po_an_list"] = not reg() and not loc() and has_btn("po_back_to_register") and has_btn("po_register_edit")
a.button(key="po_register_edit").click(); a.run(); a.run()
res["4_sua_po_an_list"] = not reg() and not loc() and len(a.session_state["po_main_df"]) == 1 and has_btn("po_back_to_register")
a.button(key="po_back_to_register").click(); a.run()
res["5_quay_lai_tu_sua"] = reg() and loc() and a.session_state["po_main_df"].empty and "_po_reg_selected" not in a.session_state
res["khong_loi"] = not a.exception
print(json.dumps(res, ensure_ascii=False, indent=1)); print("PASS" if all(res.values()) else "FAIL", f"{sum(res.values())}/{len(res)}")
if a.exception: print(a.exception)
